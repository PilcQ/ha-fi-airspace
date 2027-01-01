"""Suomen ilmatila: UAS zones and NOTAM restrictions around a location in Finland."""

from __future__ import annotations

import asyncio

from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.storage import Store

from .aircraft_coordinator import AircraftCoordinator
from .bird_coordinator import BirdCoordinator
from .const import AIRCRAFT_OFF, DOMAIN, SETUP_PATIENCE_S, STORAGE_KEY, STORAGE_VERSION
from .coordinator import FiAirspaceConfigEntry, FiAirspaceCoordinator
from .drone_coordinator import DroneCoordinator
from .frontend import async_register_card

PLATFORMS: list[Platform] = [Platform.BINARY_SENSOR, Platform.SENSOR]


async def async_setup_entry(hass: HomeAssistant, entry: FiAirspaceConfigEntry) -> bool:
    await async_register_card(hass)
    coordinator = FiAirspaceCoordinator(hass, entry)
    await coordinator.async_config_entry_first_refresh()
    s = coordinator.settings
    if s.aircraft_source != AIRCRAFT_OFF:
        coordinator.aircraft = AircraftCoordinator(hass, entry, s.aircraft_source, s.receiver_url, s.point, s.radius_km)
    if s.laji_token:
        coordinator.birds = BirdCoordinator(hass, entry, s.laji_token, s.point, s.radius_km, s.bird_days)
    if s.drone_flights:
        coordinator.drones = DroneCoordinator(hass, entry, s.point, s.radius_km)
    # Extras that cannot be read make only their own sensors unavailable, and slow ones
    # finish in the background: neither holds up the location or Home Assistant's start.
    extras = [c for c in (coordinator.aircraft, coordinator.birds, coordinator.drones) if c is not None]
    if extras:
        await asyncio.wait(
            [entry.async_create_background_task(hass, c.async_refresh(), f"{c.name} first refresh") for c in extras],
            timeout=SETUP_PATIENCE_S,
        )
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_async_reload))
    return True


async def _async_reload(hass: HomeAssistant, entry: FiAirspaceConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: FiAirspaceConfigEntry) -> bool:
    unloaded = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unloaded and entry.runtime_data.hub.detach(entry.entry_id):
        await entry.runtime_data.hub.async_flush()
        hass.data.get(DOMAIN, {}).pop("hub", None)
    return unloaded


async def async_remove_entry(hass: HomeAssistant, entry: FiAirspaceConfigEntry) -> None:
    """Delete the saved AIP areas with the last location; the others share them."""
    if any(other.entry_id != entry.entry_id for other in hass.config_entries.async_entries(DOMAIN)):
        return
    if hub := hass.data.get(DOMAIN, {}).pop("hub", None):
        await hub.async_flush()
    await Store(hass, STORAGE_VERSION, STORAGE_KEY).async_remove()
