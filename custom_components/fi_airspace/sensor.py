"""Sensors: status, counts, nearest restriction, GeoJSON and last update."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import EntityCategory, UnitOfLength
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import STATUS_CAUTION, STATUS_FREE, STATUS_RESTRICTED
from .coordinator import FiAirspaceConfigEntry, FiAirspaceCoordinator
from .entity import FiAirspaceEntity
from .evaluate import AirspaceView, geojson, iso, notam_attributes, zones_attribute
from .geo import format_altitude

PARALLEL_UPDATES = 0


@dataclass(frozen=True, kw_only=True)
class FiAirspaceSensorDescription(SensorEntityDescription):
    value: Callable[[AirspaceView], Any]
    attributes: Callable[[AirspaceView, FiAirspaceCoordinator], dict[str, Any]] | None = None
    # Large attributes kept out of the recorder.
    unrecorded: frozenset[str] = frozenset()


def _nearest_attrs(view: AirspaceView, _c) -> dict[str, Any]:
    n = view.nearest_restriction
    if n is None:
        return {}
    return {
        "distance_km": round(n.distance_m / 1000, 1),
        "zone_type": n.zone.zone_type.value,
        "restriction": n.zone.restriction.value,
        "lower": format_altitude(n.zone.lower),
        "upper": format_altitude(n.zone.upper),
        "lower_m": round(n.zone.lower.metres),
        "upper_m": round(n.zone.upper.metres),
        "until": iso(n.next_change),
    }


SENSORS: tuple[FiAirspaceSensorDescription, ...] = (
    FiAirspaceSensorDescription(
        key="status",
        device_class=SensorDeviceClass.ENUM,
        options=[STATUS_FREE, STATUS_CAUTION, STATUS_RESTRICTED],
        value=lambda v: v.status,
        attributes=lambda v, _c: {"reason": v.reason, "color_code": v.color_code, "valid_until": iso(v.valid_until)},
    ),
    FiAirspaceSensorDescription(
        key="active_zones_count",
        state_class=SensorStateClass.MEASUREMENT,
        value=lambda v: len(v.active_zones),
        attributes=lambda v, _c: {"zones": zones_attribute(v), "listed": len(v.zones)},
        unrecorded=frozenset({"zones", "listed"}),
    ),
    FiAirspaceSensorDescription(
        key="notams_count",
        state_class=SensorStateClass.MEASUREMENT,
        value=lambda v: len(v.notams),
        attributes=lambda v, _c: {"notams": notam_attributes(v)},
        unrecorded=frozenset({"notams"}),
    ),
    FiAirspaceSensorDescription(
        key="nearest_restriction",
        value=lambda v: v.nearest_restriction.zone.name[:255] if v.nearest_restriction else None,
        attributes=_nearest_attrs,
    ),
    FiAirspaceSensorDescription(
        key="nearest_restriction_distance",
        device_class=SensorDeviceClass.DISTANCE,
        native_unit_of_measurement=UnitOfLength.KILOMETERS,
        suggested_display_precision=1,
        state_class=SensorStateClass.MEASUREMENT,
        value=lambda v: round(v.nearest_restriction.distance_m / 1000, 2) if v.nearest_restriction else None,
    ),
    FiAirspaceSensorDescription(
        key="geojson",
        device_class=SensorDeviceClass.TIMESTAMP,
        value=lambda v: v.updated,
        attributes=lambda v, c: {"geojson": geojson(v, c.settings.point, c.settings.radius_m)},
        unrecorded=frozenset({"geojson"}),
    ),
    FiAirspaceSensorDescription(
        key="last_updated",
        device_class=SensorDeviceClass.TIMESTAMP,
        entity_category=EntityCategory.DIAGNOSTIC,
        value=lambda v: v.updated,
        attributes=lambda v, _c: {"adapters_status": dict(v.adapters_status)},
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: FiAirspaceConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    coordinator = entry.runtime_data
    async_add_entities(FiAirspaceSensor(coordinator, d) for d in SENSORS)


class FiAirspaceSensor(FiAirspaceEntity, SensorEntity):
    entity_description: FiAirspaceSensorDescription

    def __init__(self, coordinator: FiAirspaceCoordinator, description: FiAirspaceSensorDescription) -> None:
        super().__init__(coordinator, description.key, "sensor")
        self.entity_description = description
        self._unrecorded_attributes = description.unrecorded

    @property
    def native_value(self) -> str | int | float | datetime | None:
        return self.entity_description.value(self.coordinator.data)

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        if self.entity_description.attributes is None:
            return None
        return self.entity_description.attributes(self.coordinator.data, self.coordinator)
