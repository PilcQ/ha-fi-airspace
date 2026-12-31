"""Announced drone flights around one location, every 5 minutes."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
import logging
from typing import TYPE_CHECKING

import aiohttp
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .adapters.fintraffic_sky import SkyClient
from .const import AHEAD, DOMAIN, DRONE_FLIGHT_INTERVAL, EVENT_DRONE_FLIGHT
from .drone_flights import NearbyFlight, flight_attributes, nearby
from .exceptions import error_text

if TYPE_CHECKING:
    from homeassistant.config_entries import ConfigEntry

_LOGGER = logging.getLogger(__name__)

FETCH_ERRORS = (aiohttp.ClientError, TimeoutError, ValueError)


@dataclass(slots=True)
class DroneView:
    flights: list[NearbyFlight] = field(default_factory=list)
    updated: datetime | None = None

    @property
    def active(self) -> int:
        return sum(1 for n in self.flights if n.active)


class DroneCoordinator(DataUpdateCoordinator[DroneView]):
    def __init__(self, hass: HomeAssistant, entry: ConfigEntry, center: tuple[float, float], radius_km: float) -> None:
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=f"{DOMAIN} {entry.title} drone flights",
            update_interval=DRONE_FLIGHT_INTERVAL,
        )
        self.center = center
        self.radius_km = radius_km
        self.client = SkyClient.get(hass, async_get_clientsession(hass))
        self.failures = 0
        # Flight id -> under way; None until the first update, which fires no events.
        self._seen: dict[str, bool] | None = None

    async def _async_update_data(self) -> DroneView:
        now = dt_util.utcnow()
        try:
            flights = await self.client.async_flights(now)
        except FETCH_ERRORS as err:
            self.failures += 1
            raise UpdateFailed(
                translation_domain=DOMAIN,
                translation_key="drone_flights_failed",
                translation_placeholders={"error": error_text(err)},
            ) from None
        self.failures = 0
        found = await self.hass.async_add_executor_job(nearby, flights, self.center, self.radius_km, now, AHEAD)
        self._fire(found)
        return DroneView(flights=found, updated=now)

    def _fire(self, found: list[NearbyFlight]) -> None:
        """An event for a new flight and another when it gets under way; none on the first update."""
        seen, self._seen = self._seen, {n.flight.id: n.active for n in found}
        if seen is None:
            return
        entry = self.config_entry
        for n in found:
            if n.flight.id not in seen:
                change = "new"
            elif n.active and not seen[n.flight.id]:
                change = "started"
            else:
                continue
            data = {"entry_id": entry.entry_id, "location": entry.title, "change": change} | flight_attributes(n)
            data.pop("polygon", None)
            self.hass.bus.async_fire(EVENT_DRONE_FLIGHT, data)
