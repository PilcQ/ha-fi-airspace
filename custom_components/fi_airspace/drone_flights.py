"""Drone flights that pilots have announced in Fintraffic Sky.

Fintraffic's response also holds every pilot's name and phone number. They are
dropped here, in the first step after download: nothing else in the integration
ever sees them, and they are cut out of the free texts too.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
import json
import re
from typing import Any

from .aircraft import bearing_deg
from .geo import circle, closed, distance_m
from .models import Point, Ring

STATUS_ACTIVATED = "activated"
# Shown while they may still be flown; cancelled and terminated ones are left out.
STATUSES = ("self_declared", "provisional", "announced", STATUS_ACTIVATED)
MONTHS = ("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec")
# Flights listed in attributes; the rest are counted.
MAX_LISTED_FLIGHTS = 50
MAX_TEXT = 100

_PHONE = re.compile(r"\+?\(?\d(?:[\s().-]*\d){5,}")
_EMAIL = re.compile(r"\S+@\S+")


@dataclass(frozen=True, slots=True)
class DroneFlight:
    id: str
    status: str
    start: datetime
    end: datetime
    altitude_m: int | None
    drone: str | None
    reason: str | None
    center: Point
    radius_m: float | None  # None for a polygon
    ring: Ring


@dataclass(frozen=True, slots=True)
class NearbyFlight:
    flight: DroneFlight
    distance_km: float
    bearing: int
    active: bool


def _clean(text: Any, private: list[str]) -> str | None:
    """A free text without the pilot's name, phone numbers and e-mail addresses."""
    out = _EMAIL.sub("", str(text or ""))
    for part in private:
        # Whole words, with a short Finnish case ending such as "Lennättäjältä".
        out = re.sub(rf"(?<!\w){re.escape(part)}\w{{0,4}}(?!\w)", "", out, flags=re.IGNORECASE)
    out = _PHONE.sub("", out)
    return " ".join(out.split()).strip(" ,;:-")[:MAX_TEXT] or None


def _private(item: dict[str, Any]) -> list[str]:
    """The pilot's full name, its parts and the phone number, longest first."""
    name = str(item.get("pilotName") or "").strip()
    parts = {name, str(item.get("pilotTel") or "").strip(), *re.split(r"[\s,]+", name)}
    return sorted((p for p in parts if len(p) >= 3), key=len, reverse=True)


def _day(text: str) -> datetime:
    """'31-Dec-2026'. Not strptime: %b follows the system's language."""
    day, month, year = text.strip().split("-")
    return datetime(int(year), MONTHS.index(month.lower()[:3]) + 1, int(day), tzinfo=UTC)


def _clock(text: Any) -> timedelta:
    digits = re.sub(r"\D", "", str(text))[:4].zfill(4)
    return timedelta(hours=int(digits[:2]), minutes=int(digits[2:]))


def _points(text: str) -> list[Point]:
    points = []
    for pair in text.split(","):
        lat, lon = (float(v) for v in pair.split()[:2])
        if not (-90 <= lat <= 90 and -180 <= lon <= 180):
            raise ValueError("coordinates out of range")
        points.append((round(lat, 5), round(lon, 5)))
    return points


def _flight(item: dict[str, Any]) -> DroneFlight | None:
    status = str(item["status"]).strip().lower().replace(" ", "_")
    if status not in STATUSES:
        return None
    day = _day(item["date"])
    # The clocks are UTC. An end at or before the start is on the next day.
    start, end = day + _clock(item["startTime"]), day + _clock(item["endTime"])
    if end <= start:
        end += timedelta(days=1)
    points = _points(item["coordinates"])
    radius: float | None = None
    if str(item["pathMode"]).lower() == "circle":
        center, radius = points[0], float(item["radius"])
        if radius <= 0:
            return None
        ring = circle(center, radius)
    else:
        if len(points) < 3:
            return None
        lats, lons = [p[0] for p in points], [p[1] for p in points]
        center = (round((min(lats) + max(lats)) / 2, 5), round((min(lons) + max(lons)) / 2, 5))
        ring = closed(points)
    altitude = re.match(r"\d+", str(item.get("altitude") or "").strip())
    private = _private(item)
    reason = re.sub(r"^other\s*:\s*", "", str(item.get("flightReason") or "").strip(), flags=re.IGNORECASE)
    return DroneFlight(
        id=str(int(item["id"])),
        status=status,
        start=start,
        end=end,
        altitude_m=int(altitude[0]) if altitude else None,
        drone=_clean(item.get("drone"), private),
        reason=_clean(reason, private),
        center=center,
        radius_m=radius,
        ring=ring,
    )


def parse_flights(raw: bytes) -> list[DroneFlight]:
    """Decode one day's response. A flight that cannot be read is skipped."""
    payload = json.loads(raw)
    if not isinstance(payload, list):
        raise ValueError("unexpected response")
    flights = []
    for item in payload:
        try:
            flight = _flight(item)
        except (AttributeError, IndexError, KeyError, TypeError, ValueError):
            continue
        if flight:
            flights.append(flight)
    return flights


def nearby(
    flights: list[DroneFlight], center: Point, radius_km: float, now: datetime, ahead: timedelta
) -> list[NearbyFlight]:
    """Flights whose area reaches inside the radius, under way or starting soon; those under way first."""
    found: dict[str, NearbyFlight] = {}
    for f in flights:
        if f.end <= now or f.start > now + ahead:
            continue
        distance = distance_m([f.ring], center) / 1000
        if distance > radius_km:
            continue
        active = f.status == STATUS_ACTIVATED and f.start <= now
        found[f.id] = NearbyFlight(f, round(distance, 2), round(bearing_deg(center, f.center)), active)
    return sorted(found.values(), key=lambda n: (not n.active, n.flight.start, n.distance_km))


def flight_attributes(n: NearbyFlight) -> dict[str, Any]:
    f = n.flight
    out: dict[str, Any] = {
        "id": f.id,
        "status": f.status,
        "active": n.active,
        "start": f.start.isoformat(),
        "end": f.end.isoformat(),
        "altitude_m": f.altitude_m,
        "drone": f.drone,
        "reason": f.reason,
        "distance_km": n.distance_km,
        "bearing": n.bearing,
        "lat": f.center[0],
        "lon": f.center[1],
    }
    if f.radius_m is None:
        out["polygon"] = [[lon, lat] for lat, lon in f.ring]
    else:
        out["radius_m"] = round(f.radius_m)
    return out
