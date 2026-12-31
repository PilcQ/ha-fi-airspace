"""Restrictions at the location, and announced drone flights under way around it."""

from __future__ import annotations

from typing import Any

from homeassistant.components.binary_sensor import BinarySensorDeviceClass, BinarySensorEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import DRONE_FLIGHT_ATTRIBUTION
from .coordinator import FiAirspaceConfigEntry, FiAirspaceCoordinator
from .drone_coordinator import DroneCoordinator
from .drone_flights import MAX_LISTED_FLIGHTS, flight_attributes
from .entity import FiAirspaceEntity, LocationEntity

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: FiAirspaceConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    coordinator = entry.runtime_data
    entities: list[BinarySensorEntity] = [RestrictedAtHome(coordinator)]
    if coordinator.drones is not None:
        entities.append(DroneFlying(coordinator.drones))
    async_add_entities(entities)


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


class DroneFlying(LocationEntity[DroneCoordinator], BinarySensorEntity):
    """On while an announced drone flight is under way within the radius."""

    _attr_attribution = DRONE_FLIGHT_ATTRIBUTION
    _unrecorded_attributes = frozenset({"flights"})

    def __init__(self, coordinator: DroneCoordinator) -> None:
        super().__init__(coordinator, "drone_flying", "binary_sensor")

    @property
    def is_on(self) -> bool | None:
        return None if self.coordinator.data is None else self.coordinator.data.active > 0

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        view = self.coordinator.data
        if view is None:
            return None
        active = [n for n in view.flights if n.active]
        return {
            "count": len(active),
            "nearest_km": min((n.distance_km for n in active), default=None),
            "flights": [flight_attributes(n) for n in active[:MAX_LISTED_FLIGHTS]],
        }
