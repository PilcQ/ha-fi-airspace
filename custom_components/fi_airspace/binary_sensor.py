"""Whether the location is inside an active zone that stops a flight without a permit."""

from __future__ import annotations

from typing import Any

from homeassistant.components.binary_sensor import BinarySensorDeviceClass, BinarySensorEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import FiAirspaceConfigEntry, FiAirspaceCoordinator
from .entity import FiAirspaceEntity

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: FiAirspaceConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    async_add_entities([RestrictedAtHome(entry.runtime_data)])


class RestrictedAtHome(FiAirspaceEntity, BinarySensorEntity):
    _attr_device_class = BinarySensorDeviceClass.PROBLEM

    def __init__(self, coordinator: FiAirspaceCoordinator) -> None:
        super().__init__(coordinator, "restricted_at_home", "binary_sensor")

    @property
    def is_on(self) -> bool:
        return bool(self.coordinator.data.restrictions_at_home)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        at_home = self.coordinator.data.restrictions_at_home
        return {
            "active_restrictions": [n.zone.name for n in at_home],
            "source_triggers": sorted({n.zone.source for n in at_home}),
            "severity": self.coordinator.data.severity,
        }
