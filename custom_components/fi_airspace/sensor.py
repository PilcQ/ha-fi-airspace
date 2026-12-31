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

from .aircraft import KIND_HELICOPTER, aircraft_attributes
from .aircraft_coordinator import AircraftCoordinator, AircraftView
from .bird_coordinator import BirdCoordinator, BirdView
from .birds import MAX_LISTED_OBSERVATIONS, observation_attributes, species_attributes
from .const import (
    AIRCRAFT_ADSBFI,
    AIRCRAFT_ATTRIBUTION,
    BIRD_ATTRIBUTION,
    DRONE_FLIGHT_ATTRIBUTION,
    RECEIVER_ATTRIBUTION,
    STATUS_CAUTION,
    STATUS_FREE,
    STATUS_RESTRICTED,
)
from .coordinator import FiAirspaceConfigEntry, FiAirspaceCoordinator
from .drone_coordinator import DroneCoordinator
from .drone_flights import MAX_LISTED_FLIGHTS, flight_attributes
from .entity import FiAirspaceEntity, LocationEntity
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


@dataclass(frozen=True, kw_only=True)
class AircraftSensorDescription(SensorEntityDescription):
    value: Callable[[AircraftView], Any]
    attributes: Callable[[AircraftView, AircraftCoordinator], dict[str, Any]] | None = None
    unrecorded: frozenset[str] = frozenset()


def _nearest_aircraft_attrs(view: AircraftView, _c) -> dict[str, Any]:
    a = view.nearest
    if a is None:
        return {}
    attrs = aircraft_attributes(a)
    attrs.pop("trail")
    return attrs


AIRCRAFT_SENSORS: tuple[AircraftSensorDescription, ...] = (
    AircraftSensorDescription(
        key="aircraft_count",
        state_class=SensorStateClass.MEASUREMENT,
        value=lambda v: v.total,
        attributes=lambda v, c: {
            "helicopters": v.count(KIND_HELICOPTER),
            "aircraft": [aircraft_attributes(a) for a in v.aircraft],
            "listed": len(v.aircraft),
            "center": [c.center[0], c.center[1]],
            "radius_km": c.radius_km,
            "source": c.source,
        },
        unrecorded=frozenset({"aircraft", "listed", "center", "radius_km", "source"}),
    ),
    AircraftSensorDescription(
        key="nearest_aircraft",
        value=lambda v: v.nearest.label if v.nearest else None,
        attributes=_nearest_aircraft_attrs,
        unrecorded=frozenset(
            {
                "route",
                "lat",
                "lon",
                "track",
                "bearing",
                "vertical_rate_ms",
                "speed_kmh",
                "hex",
                "selected_altitude_m",
                "wind_speed_ms",
                "wind_bearing",
                "outside_temperature_c",
            }
        ),
    ),
)


@dataclass(frozen=True, kw_only=True)
class BirdSensorDescription(SensorEntityDescription):
    value: Callable[[BirdView, BirdCoordinator], Any]
    attributes: Callable[[BirdView, BirdCoordinator], dict[str, Any]] | None = None
    unrecorded: frozenset[str] = frozenset()


def _latest_bird_attrs(view: BirdView, c: BirdCoordinator) -> dict[str, Any]:
    return {} if view.latest is None else observation_attributes(view.latest, c.language)


BIRD_SENSORS: tuple[BirdSensorDescription, ...] = (
    BirdSensorDescription(
        key="bird_observations",
        state_class=SensorStateClass.MEASUREMENT,
        value=lambda v, _c: len(v.observations),
        attributes=lambda v, c: {
            "species_count": len(v.species),
            "species": [species_attributes(s, c.language) for s in v.species],
            "observations": [observation_attributes(o, c.language) for o in v.observations[:MAX_LISTED_OBSERVATIONS]],
            "listed": min(len(v.observations), MAX_LISTED_OBSERVATIONS),
            "days": c.days,
            "center": [c.center[0], c.center[1]],
            "radius_km": c.radius_km,
        },
        unrecorded=frozenset({"species", "observations", "listed", "days", "center", "radius_km"}),
    ),
    BirdSensorDescription(
        key="latest_bird",
        value=lambda v, c: v.latest.name(c.language) if v.latest else None,
        attributes=_latest_bird_attrs,
        unrecorded=frozenset({"id", "taxon", "lat", "lon", "bearing", "accuracy_m", "license"}),
    ),
)


def _described[SensorT: type[SensorEntity]](base: SensorT, description: Any) -> SensorT:
    """The sensor class for one description; Home Assistant reads _unrecorded_attributes only from the class."""

    class DescribedSensor(base):
        _unrecorded_attributes = description.unrecorded

    return DescribedSensor


async def async_setup_entry(
    hass: HomeAssistant,
    entry: FiAirspaceConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    coordinator = entry.runtime_data
    entities: list[SensorEntity] = [_described(FiAirspaceSensor, d)(coordinator, d) for d in SENSORS]
    if coordinator.aircraft is not None:
        entities.extend(_described(AircraftSensor, d)(coordinator.aircraft, d) for d in AIRCRAFT_SENSORS)
    if coordinator.birds is not None:
        entities.extend(_described(BirdSensor, d)(coordinator.birds, d) for d in BIRD_SENSORS)
    if coordinator.drones is not None:
        entities.append(DroneFlightSensor(coordinator.drones))
    async_add_entities(entities)


class FiAirspaceSensor(FiAirspaceEntity, SensorEntity):
    entity_description: FiAirspaceSensorDescription

    def __init__(self, coordinator: FiAirspaceCoordinator, description: FiAirspaceSensorDescription) -> None:
        super().__init__(coordinator, description.key, "sensor")
        self.entity_description = description

    @property
    def native_value(self) -> str | int | float | datetime | None:
        return self.entity_description.value(self.coordinator.data)

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        if self.entity_description.attributes is None:
            return None
        return self.entity_description.attributes(self.coordinator.data, self.coordinator)


class AircraftSensor(LocationEntity[AircraftCoordinator], SensorEntity):
    entity_description: AircraftSensorDescription

    def __init__(self, coordinator: AircraftCoordinator, description: AircraftSensorDescription) -> None:
        super().__init__(coordinator, description.key, "sensor")
        self.entity_description = description
        self._attr_attribution = AIRCRAFT_ATTRIBUTION if coordinator.source == AIRCRAFT_ADSBFI else RECEIVER_ATTRIBUTION

    @property
    def native_value(self) -> str | int | None:
        if self.coordinator.data is None:
            return None
        return self.entity_description.value(self.coordinator.data)

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        if self.entity_description.attributes is None or self.coordinator.data is None:
            return None
        return self.entity_description.attributes(self.coordinator.data, self.coordinator)


class BirdSensor(LocationEntity[BirdCoordinator], SensorEntity):
    entity_description: BirdSensorDescription
    _attr_attribution = BIRD_ATTRIBUTION

    def __init__(self, coordinator: BirdCoordinator, description: BirdSensorDescription) -> None:
        super().__init__(coordinator, description.key, "sensor")
        self.entity_description = description

    @property
    def native_value(self) -> str | int | None:
        if self.coordinator.data is None:
            return None
        return self.entity_description.value(self.coordinator.data, self.coordinator)

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        if self.entity_description.attributes is None or self.coordinator.data is None:
            return None
        return self.entity_description.attributes(self.coordinator.data, self.coordinator)


class DroneFlightSensor(LocationEntity[DroneCoordinator], SensorEntity):
    """Announced drone flights within the radius, under way or starting within a day."""

    _attr_attribution = DRONE_FLIGHT_ATTRIBUTION
    _attr_state_class = SensorStateClass.MEASUREMENT
    _unrecorded_attributes = frozenset({"flights", "listed", "center", "radius_km"})

    def __init__(self, coordinator: DroneCoordinator) -> None:
        super().__init__(coordinator, "drone_flights", "sensor")

    @property
    def native_value(self) -> int | None:
        return None if self.coordinator.data is None else len(self.coordinator.data.flights)

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        view = self.coordinator.data
        if view is None:
            return None
        return {
            "active": view.active,
            "flights": [flight_attributes(n) for n in view.flights[:MAX_LISTED_FLIGHTS]],
            "listed": min(len(view.flights), MAX_LISTED_FLIGHTS),
            "center": list(self.coordinator.center),
            "radius_km": self.coordinator.radius_km,
        }
