"""One aircraft coordinator per location: positions every few seconds, trails and routes."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from datetime import datetime
import logging
import time
from typing import TYPE_CHECKING

import aiohttp
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .adapters.adsb import ROUTE_LOOKUPS_PER_UPDATE, AdsbFiLimiter, RouteLookup, fetch_adsbfi, fetch_receiver
from .aircraft import MAX_LISTED_AIRCRAFT, Aircraft, Route, Trails, aircraft_attributes, parse_payload
from .const import AIRCRAFT_ADSBFI, AIRCRAFT_INTERVALS, DOMAIN, EVENT_AIRCRAFT_NEARBY
from .exceptions import FETCH_ERRORS, error_text

if TYPE_CHECKING:
    from homeassistant.config_entries import ConfigEntry

_LOGGER = logging.getLogger(__name__)

# A route found (or not found) for a callsign is trusted this long.
ROUTE_TTL_S = 3 * 3600
# How long an update waits for routes not known yet.
ROUTE_PATIENCE_S = 2
# An aircraft that comes back within this is not news again.
NEARBY_MEMORY_S = 30 * 60


@dataclass(slots=True)
class AircraftView:
    aircraft: list[Aircraft] = field(default_factory=list)
    total: int = 0
    updated: datetime | None = None

    @property
    def nearest(self) -> Aircraft | None:
        return self.aircraft[0] if self.aircraft else None

    def count(self, kind: str) -> int:
        return sum(1 for a in self.aircraft if a.kind == kind)


def shared(hass: HomeAssistant) -> tuple[AdsbFiLimiter, RouteLookup]:
    data = hass.data.setdefault(DOMAIN, {})
    if "adsb_limiter" not in data:
        data["adsb_limiter"] = AdsbFiLimiter()
    if "routes" not in data:
        data["routes"] = RouteLookup(hass, async_get_clientsession(hass))
    return data["adsb_limiter"], data["routes"]


class AircraftCoordinator(DataUpdateCoordinator[AircraftView]):
    def __init__(
        self,
        hass: HomeAssistant,
        entry: ConfigEntry,
        source: str,
        receiver_url: str | None,
        center: tuple[float, float],
        radius_km: float,
    ) -> None:
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=f"{DOMAIN} {entry.title} aircraft",
            update_interval=AIRCRAFT_INTERVALS[source],
        )
        self.source = source
        self.receiver_url = receiver_url
        self.center = center
        self.radius_km = radius_km
        self.session = async_get_clientsession(hass)
        self.limiter, self.routes = shared(hass)
        self.trails = Trails()
        self._routes: dict[str, tuple[float, Route | None]] = {}
        self._route_task: asyncio.Task[None] | None = None
        self._nearby: dict[str, float] | None = None
        self.failures = 0

    async def _fetch(self) -> bytes:
        if self.source == AIRCRAFT_ADSBFI:
            return await fetch_adsbfi(self.session, self.limiter, self.center, self.radius_km)
        assert self.receiver_url
        return await fetch_receiver(self.session, self.receiver_url)

    async def _async_update_data(self) -> AircraftView:
        try:
            payload = await self._fetch()
            aircraft = await self.hass.async_add_executor_job(parse_payload, payload, self.center, self.radius_km)
        except FETCH_ERRORS as err:
            self.failures += 1
            raise UpdateFailed(
                translation_domain=DOMAIN,
                translation_key="aircraft_failed",
                translation_placeholders={"error": error_text(err)},
            ) from None
        self.failures = 0
        now = time.monotonic()
        total = len(aircraft)
        aircraft = aircraft[:MAX_LISTED_AIRCRAFT]
        self.trails.update(aircraft, now)
        await self._add_routes(aircraft, now)
        self._fire_nearby(aircraft, now)
        return AircraftView(aircraft=aircraft, total=total, updated=dt_util.utcnow())

    async def _add_routes(self, aircraft: list[Aircraft], now: float) -> None:
        """Known routes at once, new ones in the background: positions never wait long for them."""
        for key in [k for k, (at, _) in self._routes.items() if now - at > ROUTE_TTL_S]:
            del self._routes[key]
        missing = [a for a in aircraft if a.callsign and not a.on_ground and a.callsign not in self._routes]
        if missing and not self.routes.paused and (self._route_task is None or self._route_task.done()):
            assert self.config_entry
            self._route_task = self.config_entry.async_create_background_task(
                self.hass, self._look_up(missing[:ROUTE_LOOKUPS_PER_UPDATE]), f"{self.name} routes"
            )
            # Files read before answer at once, so most routes still come with the position.
            await asyncio.wait({self._route_task}, timeout=ROUTE_PATIENCE_S)
            if not self._route_task.done():
                self._route_task.add_done_callback(self._late_routes)
        self._set_routes(aircraft)

    async def _look_up(self, aircraft: list[Aircraft]) -> None:
        for a in aircraft:
            if self.routes.paused:
                return
            assert a.callsign
            try:
                route = await self.routes.lookup(a.callsign, (a.lat, a.lon))
            except (aiohttp.ClientError, TimeoutError) as err:
                self.routes.pause()
                _LOGGER.debug("Route lookup failed: %s", error_text(err))
                return
            except FETCH_ERRORS as err:  # A file that cannot be read: this flight has no route.
                self.routes.errors += 1
                _LOGGER.debug("Route file not understood: %s", error_text(err))
                route = None
            self._routes[a.callsign] = (time.monotonic(), route)

    def _set_routes(self, aircraft: list[Aircraft]) -> None:
        for a in aircraft:
            if a.callsign and not a.on_ground and (known := self._routes.get(a.callsign)):
                a.route = known[1]

    @callback
    def _late_routes(self, task: asyncio.Task[None]) -> None:
        """Routes that came after their positions were already shown."""
        if task.cancelled() or self.data is None:
            return
        self._set_routes(self.data.aircraft)
        self.async_update_listeners()

    def _fire_nearby(self, aircraft: list[Aircraft], now: float) -> None:
        """An event the first time an aircraft is seen within the radius; none on the first update."""
        if self._nearby is None:
            self._nearby = {a.hex: now for a in aircraft}
            return
        for key in [k for k, at in self._nearby.items() if now - at > NEARBY_MEMORY_S]:
            del self._nearby[key]
        entry = self.config_entry
        for a in aircraft:
            if a.hex not in self._nearby:
                data = {"entry_id": entry.entry_id, "location": entry.title} | aircraft_attributes(a)
                data.pop("trail", None)
                self.hass.bus.async_fire(EVENT_AIRCRAFT_NEARBY, data)
            self._nearby[a.hex] = now
