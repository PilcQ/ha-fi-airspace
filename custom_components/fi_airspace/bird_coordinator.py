"""Bird observations of one location from laji.fi, every 30 minutes."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
import logging
from typing import TYPE_CHECKING

from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .adapters.laji import LajiAuthError, fetch_observations
from .birds import BirdObservation, Species, observation_attributes, parse_payload, species_of
from .const import BIRD_INTERVAL, BIRD_RETRY_INTERVAL, DOMAIN, EVENT_BIRD_SPECIES
from .exceptions import FETCH_ERRORS, error_text

if TYPE_CHECKING:
    from homeassistant.config_entries import ConfigEntry

_LOGGER = logging.getLogger(__name__)


@dataclass(slots=True)
class BirdView:
    observations: list[BirdObservation] = field(default_factory=list)
    species: list[Species] = field(default_factory=list)
    updated: datetime | None = None

    @property
    def latest(self) -> BirdObservation | None:
        return self.observations[0] if self.observations else None


class BirdCoordinator(DataUpdateCoordinator[BirdView]):
    def __init__(
        self,
        hass: HomeAssistant,
        entry: ConfigEntry,
        token: str,
        center: tuple[float, float],
        radius_km: float,
        days: int,
    ) -> None:
        super().__init__(
            hass, _LOGGER, config_entry=entry, name=f"{DOMAIN} {entry.title} birds", update_interval=BIRD_INTERVAL
        )
        self._token = token
        self.center = center
        self.radius_km = radius_km
        self.days = days
        self.session = async_get_clientsession(hass)
        self.failures = 0
        self.token_refused = False
        # Species seen in the window; None until the first update, which fires no events.
        self._species: set[str] | None = None

    @property
    def language(self) -> str:
        return (self.hass.config.language or "fi")[:2]

    async def _async_update_data(self) -> BirdView:
        try:
            raw = await fetch_observations(self.session, self._token, self.center, self.radius_km, self.days)
            observations = await self.hass.async_add_executor_job(parse_payload, raw, self.center, self.radius_km)
        except LajiAuthError as err:
            self.failures += 1
            self.token_refused = True
            self.update_interval = BIRD_INTERVAL
            raise UpdateFailed(translation_domain=DOMAIN, translation_key="bird_token_refused") from err
        except FETCH_ERRORS as err:
            self.failures += 1
            self.update_interval = BIRD_RETRY_INTERVAL
            raise UpdateFailed(
                translation_domain=DOMAIN,
                translation_key="birds_failed",
                translation_placeholders={"error": error_text(err)},
            ) from None
        self.failures = 0
        self.token_refused = False
        self.update_interval = BIRD_INTERVAL
        species = species_of(observations)
        self._fire_new_species(species)
        return BirdView(observations=observations, species=species, updated=dt_util.utcnow())

    def _fire_new_species(self, species: list[Species]) -> None:
        """An event when a species is observed that was not in the window before; none on the first update."""
        taxa = {s.taxon for s in species}
        if self._species is None:
            self._species = taxa
            return
        entry = self.config_entry
        for s in species:
            if s.taxon in self._species:
                continue
            data = {"entry_id": entry.entry_id, "location": entry.title}
            data |= observation_attributes(s.observation, self.language)
            o = s.observation
            names = [n for n in (o.name_fi, o.name_sv, o.name_en, o.scientific) if n]
            data |= {"observations": s.observations, "names": names}
            self.hass.bus.async_fire(EVENT_BIRD_SPECIES, data)
        self._species = taxa
