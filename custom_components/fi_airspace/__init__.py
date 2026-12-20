"""Suomen ilmatila: UAS zones and NOTAM restrictions around a location in Finland."""

from __future__ import annotations

from homeassistant.const import Platform
from homeassistant.core import HomeAssistant

from .aircraft_coordinator import AircraftCoordinator
from .bird_coordinator import BirdCoordinator
from .const import AIRCRAFT_OFF, DOMAIN
from .coordinator import FiAirspaceConfigEntry, FiAirspaceCoordinator
from .frontend import async_register_card

PLATFORMS: list[Platform] = [Platform.BINARY_SENSOR, Platform.SENSOR]


async def async_setup_entry(hass: HomeAssistant, entry: FiAirspaceConfigEntry) -> bool:
    await async_register_card(hass)
    coordinator = FiAirspaceCoordinator(hass, entry)
    await coordinator.async_config_entry_first_refresh()
    s = coordinator.settings
    if s.aircraft_source != AIRCRAFT_OFF:
        coordinator.aircraft = AircraftCoordinator(hass, entry, s.aircraft_source, s.receiver_url, s.point, s.radius_km)
        # Aircraft that cannot be read make their sensors unavailable, never the whole location.
        await coordinator.aircraft.async_refresh()
    if s.laji_token:
        coordinator.birds = BirdCoordinator(hass, entry, s.laji_token, s.point, s.radius_km, s.bird_days)
        # Birds that cannot be read make only their own sensors unavailable.
        await coordinator.birds.async_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_async_reload))
    return True


async def _async_reload(hass: HomeAssistant, entry: FiAirspaceConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: FiAirspaceConfigEntry) -> bool:
    unloaded = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unloaded and entry.runtime_data.hub.detach(entry.entry_id):
        hass.data.get(DOMAIN, {}).pop("hub", None)
    return unloaded
