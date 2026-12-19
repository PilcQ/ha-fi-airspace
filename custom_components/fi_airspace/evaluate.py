"""What the zones mean at one location: the view the entities show.

Pure Python without Home Assistant, run in an executor thread: testing a few
hundred polygons against a point takes tens of milliseconds.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any

from .const import (
    AHEAD,
    MAX_LISTED_ZONES,
    STATUS_CAUTION,
    STATUS_COLORS,
    STATUS_FREE,
    STATUS_RESTRICTED,
)
from .geo import bounding_distance_m, distance_m, format_altitude, overlaps_band
from .models import AirspaceZone, NotamMessage, Restriction, ZoneType

# Zone types by the user's choice of what to follow.
TYPE_FILTER = {
    "prohibited": {ZoneType.PROHIBITED},
    "restricted": {ZoneType.RESTRICTED},
    "danger": {ZoneType.DANGER},
    "uas": {ZoneType.UAS},
}
# Restrictions that stop a flight at home without a permit.
BLOCKING = {Restriction.PROHIBITED, Restriction.AUTHORISATION}
SEVERITY = {
    Restriction.PROHIBITED: 3,
    Restriction.AUTHORISATION: 2,
    Restriction.CONDITIONAL: 1,
    Restriction.INFO: 1,
}


@dataclass(frozen=True, slots=True)
class NearbyZone:
    zone: AirspaceZone
    distance_m: float
    active: bool
    # When the zone next switches on or off, if known.
    next_change: datetime | None

    @property
    def at_home(self) -> bool:
        return self.distance_m == 0.0


@dataclass(slots=True)
class AirspaceView:
    status: str
    reason: str | None
    valid_until: datetime | None
    # Nearest first; in force or starting within AHEAD.
    zones: list[NearbyZone]
    notams: list[NotamMessage]
    # Active zones that hold the home inside them and stop a flight.
    restrictions_at_home: list[NearbyZone]
    updated: datetime
    adapters_status: dict[str, str] = field(default_factory=dict)

    @property
    def active_zones(self) -> list[NearbyZone]:
        return [z for z in self.zones if z.active]

    @property
    def nearest_restriction(self) -> NearbyZone | None:
        """The nearest active zone that stops a flight without a permit."""
        return next((z for z in self.zones if z.active and z.zone.restriction in BLOCKING), None)

    @property
    def severity(self) -> int:
        return max((SEVERITY[z.zone.restriction] for z in self.restrictions_at_home), default=0)

    @property
    def color_code(self) -> str:
        return STATUS_COLORS[self.status]


def wanted(zone: AirspaceZone, zone_types: list[str]) -> bool:
    if "NEW_AREA" in zone.reason:
        return "new_areas" in zone_types
    return any(zone.zone_type in TYPE_FILTER.get(t, ()) for t in zone_types)


def evaluate(
    zones: list[AirspaceZone],
    notams: list[NotamMessage],
    point: tuple[float, float],
    radius_m: float,
    band_m: tuple[float, float],
    zone_types: list[str],
    ground_elevation_m: float,
    now: datetime,
) -> AirspaceView:
    nearby: list[NearbyZone] = []
    for zone in zones:
        if not wanted(zone, zone_types) or not overlaps_band(zone, band_m, ground_elevation_m):
            continue
        active = zone.active_at(now)
        change = zone.next_change(now)
        if not active and (change is None or change > now + AHEAD):
            continue
        if bounding_distance_m(zone.rings, point) > radius_m:
            continue
        distance = distance_m(zone.rings, point)
        if distance > radius_m:
            continue
        nearby.append(NearbyZone(zone, round(distance, 0), active, change))
    nearby.sort(key=lambda n: (n.distance_m, -SEVERITY[n.zone.restriction], n.zone.name))

    at_home = [n for n in nearby if n.at_home and n.active and n.zone.restriction in BLOCKING]
    soft_at_home = [n for n in nearby if n.at_home and n.active and n.zone.restriction not in BLOCKING]
    coming_at_home = [n for n in nearby if n.at_home and not n.active and n.zone.restriction in BLOCKING]
    active_near = [n for n in nearby if n.active and not n.at_home]

    if at_home:
        status = STATUS_RESTRICTED
        reason = ", ".join(dict.fromkeys(n.zone.name for n in at_home))
        # Restricted until the last blocking zone at home switches off.
        ends = [n.next_change for n in at_home]
        valid_until = None if None in ends else max(e for e in ends if e is not None)
    elif soft_at_home or coming_at_home or active_near:
        status = STATUS_CAUTION
        first = (soft_at_home or coming_at_home or active_near)[0]
        reason = first.zone.name
        valid_until = first.next_change
    else:
        status = STATUS_FREE
        reason = None
        valid_until = min((n.next_change for n in nearby if n.next_change), default=None)

    wanted_ids = {i for n in nearby for i in n.zone.notam_ids}
    return AirspaceView(
        status=status,
        reason=reason,
        valid_until=valid_until,
        zones=nearby,
        notams=[n for n in notams if n.id in wanted_ids],
        restrictions_at_home=at_home,
        updated=now,
    )


# ---- attributes ------------------------------------------------------------


def iso(value: datetime | None) -> str | None:
    return value.isoformat() if value else None


def zone_attributes(n: NearbyZone, now: datetime) -> dict[str, Any]:
    z = n.zone
    if n.active:
        validity = f"until {iso(n.next_change)}" if n.next_change else "in force"
    else:
        validity = f"from {iso(n.next_change)}"
    return {
        "id": z.id,
        "name": z.name,
        "type": z.zone_type.value,
        "restriction": z.restriction.value,
        "source": z.source,
        "lower": format_altitude(z.lower),
        "upper": format_altitude(z.upper),
        "lower_m": round(z.lower.metres),
        "upper_m": round(z.upper.metres),
        "dist_km": round(n.distance_m / 1000, 1),
        "active": n.active,
        "next_change": iso(n.next_change),
        "validity": validity,
        "notams": z.notam_ids,
        "new_area": "NEW_AREA" in z.reason,
        "message": z.message,
    }


def zones_attribute(view: AirspaceView) -> list[dict[str, Any]]:
    return [zone_attributes(n, view.updated) for n in view.zones[:MAX_LISTED_ZONES]]


def notam_attributes(view: AirspaceView) -> list[dict[str, Any]]:
    return [
        {
            "id": n.id,
            "text": n.text,
            "start": iso(n.start),
            "end": iso(n.end),
            "estimated": n.estimated,
            "schedule": n.schedule,
        }
        for n in view.notams
    ]


def geojson(view: AirspaceView, point: tuple[float, float], radius_m: float) -> dict[str, Any]:
    """A FeatureCollection for maps: the zones near the location, coordinates as [lon, lat]."""
    features: list[dict[str, Any]] = []
    for n in view.zones[:MAX_LISTED_ZONES]:
        rings = [[[round(lon, 5), round(lat, 5)] for lat, lon in ring] for ring in n.zone.rings]
        features.append(
            {
                "type": "Feature",
                "id": n.zone.id,
                "geometry": (
                    {"type": "Polygon", "coordinates": rings[:1]}
                    if len(rings) == 1
                    else {"type": "MultiPolygon", "coordinates": [[r] for r in rings]}
                ),
                "properties": zone_attributes(n, view.updated),
            }
        )
    return {
        "type": "FeatureCollection",
        "features": features,
        "properties": {
            "status": view.status,
            "radius_km": round(radius_m / 1000, 1),
            "center": [round(point[1], 3), round(point[0], 3)],
            "updated": iso(view.updated),
        },
    }


def starts_within(n: NearbyZone, now: datetime, delta: timedelta) -> bool:
    return not n.active and n.next_change is not None and n.next_change <= now + delta
