"""One coordinator per location: refreshes the shared sources when due and evaluates them here."""

from __future__ import annotations

from dataclasses import dataclass
import logging
from typing import TYPE_CHECKING, Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_LATITUDE, CONF_LONGITUDE
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .const import (
    AIRCRAFT_OFF,
    AIRCRAFT_RECEIVER,
    ALTITUDE_BANDS,
    CONF_AIRCRAFT_SOURCE,
    CONF_ALTITUDE_BAND,
    CONF_BIRD_DAYS,
    CONF_BIRDS,
    CONF_DRONE_FLIGHTS,
    CONF_LAJI_TOKEN,
    CONF_RADIUS,
    CONF_RECEIVER_URL,
    CONF_SOURCES,
    CONF_ZONE_TYPES,
    DEFAULT_AIRCRAFT_SOURCE,
    DEFAULT_ALTITUDE_BAND,
    DEFAULT_BIRD_DAYS,
    DEFAULT_RADIUS_KM,
    DEFAULT_ZONE_TYPES,
    DOMAIN,
    EVENT_NEW_RESTRICTION,
    SOURCE_AIS,
    SOURCE_OPTIONS,
    UPDATE_INTERVAL,
)
from .evaluate import BLOCKING, AirspaceView, evaluate, zone_attributes
from .hub import SourceHub

if TYPE_CHECKING:
    from .aircraft_coordinator import AircraftCoordinator
    from .bird_coordinator import BirdCoordinator
    from .drone_coordinator import DroneCoordinator

_LOGGER = logging.getLogger(__name__)

type FiAirspaceConfigEntry = ConfigEntry[FiAirspaceCoordinator]


@dataclass(frozen=True, slots=True)
class LocationSettings:
    latitude: float
    longitude: float
    radius_km: float
    zone_types: list[str]
    band: str
    sources: list[str]
    aircraft_source: str = AIRCRAFT_OFF
    receiver_url: str | None = None
    laji_token: str | None = None
    bird_days: int = DEFAULT_BIRD_DAYS
    drone_flights: bool = False

    @property
    def point(self) -> tuple[float, float]:
        return (self.latitude, self.longitude)

    @property
    def radius_m(self) -> float:
        return self.radius_km * 1000

    @classmethod
    def from_entry(cls, hass: HomeAssistant, entry: ConfigEntry) -> LocationSettings:
        o = entry.options
        return cls(
            latitude=float(o.get(CONF_LATITUDE, hass.config.latitude)),
            longitude=float(o.get(CONF_LONGITUDE, hass.config.longitude)),
            radius_km=float(o.get(CONF_RADIUS, DEFAULT_RADIUS_KM)),
            zone_types=list(o.get(CONF_ZONE_TYPES, DEFAULT_ZONE_TYPES)),
            band=o.get(CONF_ALTITUDE_BAND, DEFAULT_ALTITUDE_BAND),
            sources=list(o.get(CONF_SOURCES, SOURCE_OPTIONS)),
            aircraft_source=_aircraft_source(o),
            receiver_url=o.get(CONF_RECEIVER_URL) or None,
            # Birds need a token: without one they stay off.
            laji_token=(o.get(CONF_LAJI_TOKEN) or None) if o.get(CONF_BIRDS) else None,
            bird_days=int(o.get(CONF_BIRD_DAYS, DEFAULT_BIRD_DAYS)),
            drone_flights=bool(o.get(CONF_DRONE_FLIGHTS, False)),
        )


def _aircraft_source(options: Any) -> str:
    source = options.get(CONF_AIRCRAFT_SOURCE, DEFAULT_AIRCRAFT_SOURCE)
    # A receiver without an address cannot be read.
    if source == AIRCRAFT_RECEIVER and not options.get(CONF_RECEIVER_URL):
        return AIRCRAFT_OFF
    return source


class FiAirspaceCoordinator(DataUpdateCoordinator[AirspaceView]):
    config_entry: FiAirspaceConfigEntry

    def __init__(self, hass: HomeAssistant, entry: FiAirspaceConfigEntry) -> None:
        super().__init__(
            hass, _LOGGER, config_entry=entry, name=f"{DOMAIN} {entry.title}", update_interval=UPDATE_INTERVAL
        )
        self.settings = LocationSettings.from_entry(hass, entry)
        self.hub = SourceHub.get(hass)
        self.hub.attach(entry.entry_id, self.settings.sources)
        # Zone ids seen at this location; None until the first update, which fires no events.
        self._seen: set[str] | None = None
        self.aircraft: AircraftCoordinator | None = None
        self.birds: BirdCoordinator | None = None
        self.drones: DroneCoordinator | None = None

    async def _async_update_data(self) -> AirspaceView:
        now = dt_util.utcnow()
        s = self.settings
        await self.hub.async_refresh(now, s.sources)
        if not self.hub.any_data(s.sources):
            status = self.hub.status(s.sources)
            raise UpdateFailed(
                translation_domain=DOMAIN,
                translation_key="no_sources",
                translation_placeholders={"sources": ", ".join(f"{k}: {v}" for k, v in status.items())},
            )
        zones, notams = self.hub.results(s.sources)
        view = await self.hass.async_add_executor_job(
            evaluate,
            zones,
            notams,
            s.point,
            s.radius_m,
            ALTITUDE_BANDS.get(s.band, ALTITUDE_BANDS[DEFAULT_ALTITUDE_BAND]),
            s.zone_types,
            float(self.hass.config.elevation or 0),
            now,
        )
        view.adapters_status = self.hub.status(s.sources)
        self._fire_new(view)
        return view

    def _fire_new(self, view: AirspaceView) -> None:
        """An event for each restricted or prohibited zone that appears within the radius."""
        blocking = [n for n in view.zones if n.zone.restriction in BLOCKING and n.zone.source != "traficom_uas"]
        ids = {n.zone.id for n in blocking}
        if SOURCE_AIS in self.settings.sources and self.hub.sources[SOURCE_AIS].adapter.last is None:
            # Not read yet: otherwise every area in force would be news once it is.
            return
        if self._seen is None:
            self._seen = ids
            return
        for n in blocking:
            if n.zone.id not in self._seen:
                data: dict[str, Any] = {"entry_id": self.config_entry.entry_id, "location": self.config_entry.title}
                data |= zone_attributes(n, view.updated)
                self.hass.bus.async_fire(EVENT_NEW_RESTRICTION, data)
        # Zones that went away may come back as news later.
        self._seen = ids
