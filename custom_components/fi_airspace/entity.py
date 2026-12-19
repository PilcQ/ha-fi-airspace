"""The base entity: one device per location, entity ids as in the spec."""

from __future__ import annotations

from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity, DataUpdateCoordinator
from homeassistant.util import slugify

from .const import ATTRIBUTION, DOMAIN, NAME
from .coordinator import FiAirspaceConfigEntry, FiAirspaceCoordinator


def object_id(hass: HomeAssistant, entry: FiAirspaceConfigEntry, key: str) -> str:
    """fi_airspace_<key> for the first location, fi_airspace_<location>_<key> for the others."""
    entries = hass.config_entries.async_entries(DOMAIN)
    first = min(entries, key=lambda e: e.created_at).entry_id if entries else entry.entry_id
    if entry.entry_id == first:
        return f"{DOMAIN}_{key}"
    return f"{DOMAIN}_{slugify(entry.title)}_{key}"


def device_info(entry: ConfigEntry) -> DeviceInfo:
    return DeviceInfo(
        identifiers={(DOMAIN, entry.entry_id)},
        name=f"{NAME} ({entry.title})",
        manufacturer="Traficom, Fintraffic ANS",
        model="UAS-vyöhykkeet ja NOTAM",
        entry_type=DeviceEntryType.SERVICE,
        configuration_url="https://sky.fintraffic.fi/",
    )


class LocationEntity[CoordinatorT: DataUpdateCoordinator[Any]](CoordinatorEntity[CoordinatorT]):
    """An entity of one location, on its device, with the entity id from the spec."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: CoordinatorT, key: str, platform: str) -> None:
        super().__init__(coordinator)
        entry = coordinator.config_entry
        assert entry is not None
        self._attr_translation_key = key
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        # Only a suggestion for a new entity; the registry keeps whatever the user renames it to.
        self.entity_id = f"{platform}.{object_id(coordinator.hass, entry, key)}"
        self._attr_device_info = device_info(entry)


class FiAirspaceEntity(LocationEntity[FiAirspaceCoordinator]):
    _attr_attribution = ATTRIBUTION
