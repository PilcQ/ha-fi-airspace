"""Aircraft from ADS-B: parsing, tracks and route plausibility, without Home Assistant.

adsb.fi's open data API (v3) and a local readsb, dump1090 or tar1090 receiver
(aircraft.json) use the same field names, from the ADS-B Exchange v2 format:
alt_baro in feet or "ground", gs in knots, baro_rate in feet per minute.
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
import json
import math
import re
from typing import Any

from .icao_countries import country_of

FT = 0.3048
KT_KMH = 1.852
EARTH_R = 6371008.8

# Positions older than this are not shown: the aircraft has gone out of reach.
MAX_POSITION_AGE_S = 60
# Track points kept per aircraft, and the time they span.
TRACK_POINTS = 60
TRACK_SECONDS = 15 * 60
# Aircraft listed in attributes and on the card, nearest first.
MAX_LISTED_AIRCRAFT = 40

KIND_PLANE = "plane"
KIND_HELICOPTER = "helicopter"
KIND_GLIDER = "glider"
KIND_BALLOON = "balloon"
KIND_ULTRALIGHT = "ultralight"
KIND_DRONE = "drone"
KIND_OTHER = "other"
KINDS = [KIND_PLANE, KIND_HELICOPTER, KIND_GLIDER, KIND_BALLOON, KIND_ULTRALIGHT, KIND_DRONE, KIND_OTHER]

# ADS-B emitter categories (DO-260B). C1-C7 are vehicles and obstacles on the ground: left out.
_CATEGORY_KIND = {
    "A1": KIND_PLANE,
    "A2": KIND_PLANE,
    "A3": KIND_PLANE,
    "A4": KIND_PLANE,
    "A5": KIND_PLANE,
    "A6": KIND_PLANE,
    "A7": KIND_HELICOPTER,
    "B1": KIND_GLIDER,
    "B2": KIND_BALLOON,
    "B3": KIND_OTHER,
    "B4": KIND_ULTRALIGHT,
    "B6": KIND_DRONE,
    "B7": KIND_OTHER,
}
# Helicopter type designators, for transponders that send no category.
_HELICOPTER_TYPES = frozenset(
    [
        "A109",
        "A119",
        "A129",
        "A139",
        "A149",
        "A169",
        "A189",
        "AS32",
        "AS35",
        "AS50",
        "AS55",
        "AS65",
        "B06",
        "B06T",
        "B212",
        "B407",
        "B412",
        "B429",
        "B430",
        "B505",
        "BK17",
        "EC20",
        "EC25",
        "EC30",
        "EC35",
        "EC45",
        "EC55",
        "EC75",
        "H125",
        "H130",
        "H135",
        "H145",
        "H155",
        "H160",
        "H175",
        "H215",
        "H225",
        "H47",
        "H60",
        "MI8",
        "MI17",
        "NH90",
        "R22",
        "R44",
        "R66",
        "S61",
        "S76",
        "S92",
        "UH1",
        "G2CA",
        "HUCO",
    ]
)

_CALLSIGN = re.compile(r"^(?P<code>[A-Z]{3})(?P<number>\d[A-Z0-9]*)$")
_NUMBER = re.compile(r"^\d{1,4}$|^\d{1,3}[A-Z]$|^\d{1,2}[A-Z]{2}$")


@dataclass(slots=True)
class Aircraft:
    hex: str
    lat: float
    lon: float
    callsign: str | None = None
    registration: str | None = None
    # Where it is registered, ISO 3166-1 alpha-2.
    country: str | None = None
    type_code: str | None = None
    description: str | None = None
    kind: str = KIND_PLANE
    on_ground: bool = False
    altitude_m: float | None = None
    speed_kmh: float | None = None
    track: float | None = None
    vertical_rate_ms: float | None = None
    # The altitude set in the autopilot: where a climb or descent is going to end.
    selected_altitude_m: float | None = None
    # At the aircraft's height; wind_bearing is where the wind blows from.
    wind_speed_ms: float | None = None
    wind_bearing: float | None = None
    outside_temperature_c: float | None = None
    squawk: str | None = None
    emergency: str | None = None
    military: bool = False
    distance_km: float = 0.0
    bearing: float = 0.0
    seen_s: float = 0.0
    route: Route | None = None
    trail: list[tuple[float, float, float | None]] = field(default_factory=list)

    @property
    def label(self) -> str:
        return self.callsign or self.registration or self.hex.upper()


@dataclass(frozen=True, slots=True)
class Airport:
    code: str
    name: str
    iata: str | None
    location: str | None
    country: str | None
    lat: float
    lon: float


@dataclass(frozen=True, slots=True)
class Route:
    callsign: str
    airports: tuple[Airport, ...]

    @property
    def codes(self) -> str:
        return "–".join(a.code for a in self.airports)

    def as_dict(self) -> dict[str, Any]:
        return {
            "codes": self.codes,
            "airports": [
                {
                    "code": a.code,
                    "iata": a.iata,
                    "name": a.name,
                    "location": a.location,
                    "country": a.country,
                    "lat": a.lat,
                    "lon": a.lon,
                }
                for a in self.airports
            ],
        }


def haversine_m(a: tuple[float, float], b: tuple[float, float]) -> float:
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 2 * EARTH_R * math.asin(min(1.0, math.sqrt(h)))


def bearing_deg(a: tuple[float, float], b: tuple[float, float]) -> float:
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    y = math.sin(lo2 - lo1) * math.cos(la2)
    x = math.cos(la1) * math.sin(la2) - math.sin(la1) * math.cos(la2) * math.cos(lo2 - lo1)
    return (math.degrees(math.atan2(y, x)) + 360) % 360


def kind_of(item: dict[str, Any]) -> str | None:
    """What flies; None for vehicles and obstacles on the ground."""
    category = str(item.get("category") or "").upper()
    type_code = str(item.get("t") or "").upper()
    if category.startswith("C") or type_code in {"GND", "TWR"}:
        return None
    if type_code in _HELICOPTER_TYPES:
        return KIND_HELICOPTER
    return _CATEGORY_KIND.get(category, KIND_PLANE)


def _float(value: Any) -> float | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, int | float) and math.isfinite(value):
        return float(value)
    return None


def _text(value: Any) -> str | None:
    text = str(value).strip() if value is not None else ""
    return text or None


def parse_payload(raw: bytes, center: tuple[float, float], radius_km: float) -> list[Aircraft]:
    """Decode an adsb.fi or receiver response and parse it."""
    payload = json.loads(raw)
    if not isinstance(payload, dict):
        raise ValueError("unexpected response")
    return parse_aircraft(payload, center, radius_km)


def parse_aircraft(
    payload: dict[str, Any], center: tuple[float, float], radius_km: float, *, include_ground: bool = False
) -> list[Aircraft]:
    """Aircraft with a fresh position within the radius, nearest first."""
    items = payload.get("ac")
    if items is None:
        items = payload.get("aircraft")
    if not isinstance(items, list):
        raise ValueError("no aircraft list in the response")
    out: list[Aircraft] = []
    for item in items:
        if not isinstance(item, dict):
            continue
        lat, lon = _float(item.get("lat")), _float(item.get("lon"))
        hex_code = _text(item.get("hex"))
        if lat is None or lon is None or hex_code is None:
            continue
        seen = _float(item.get("seen_pos"))
        if seen is not None and seen > MAX_POSITION_AGE_S:
            continue
        kind = kind_of(item)
        if kind is None:
            continue
        alt_raw = item.get("alt_baro")
        on_ground = alt_raw == "ground"
        if on_ground and not include_ground:
            continue
        distance = haversine_m(center, (lat, lon)) / 1000
        if distance > radius_km:
            continue
        alt_ft = _float(alt_raw)
        if alt_ft is None:
            alt_ft = _float(item.get("alt_geom"))
        gs = _float(item.get("gs"))
        rate = _float(item.get("baro_rate"))
        if rate is None:
            rate = _float(item.get("geom_rate"))
        # "~" marks an address that is not a real ICAO one, so it tells no country.
        country = None if hex_code.startswith("~") else country_of(hex_code)
        selected_ft = _float(item.get("nav_altitude_mcp"))
        wind_kt = _float(item.get("ws"))
        hex_code = hex_code.lower().lstrip("~")
        out.append(
            Aircraft(
                hex=hex_code,
                lat=round(lat, 5),
                lon=round(lon, 5),
                callsign=_text(item.get("flight")),
                registration=_text(item.get("r")),
                country=country,
                type_code=_text(item.get("t")),
                description=_text(item.get("desc")),
                kind=kind,
                on_ground=on_ground,
                altitude_m=0.0 if on_ground else (round(alt_ft * FT) if alt_ft is not None else None),
                speed_kmh=round(gs * KT_KMH) if gs is not None else None,
                track=_float(item.get("track")),
                vertical_rate_ms=round(rate * FT / 60, 1) if rate is not None else None,
                selected_altitude_m=round(selected_ft * FT) if selected_ft is not None else None,
                wind_speed_ms=round(wind_kt * KT_KMH / 3.6, 1) if wind_kt is not None else None,
                wind_bearing=_float(item.get("wd")),
                outside_temperature_c=_float(item.get("oat")),
                squawk=_text(item.get("squawk")),
                emergency=e if (e := _text(item.get("emergency"))) not in (None, "none") else None,
                military=bool(int(item.get("dbFlags") or 0) & 1),
                distance_km=round(distance, 2),
                bearing=round(bearing_deg(center, (lat, lon))),
                seen_s=seen or 0.0,
            )
        )
    out.sort(key=lambda a: a.distance_km)
    return out


class Trails:
    """Where each aircraft has flown lately, kept between updates."""

    def __init__(self, points: int = TRACK_POINTS, seconds: float = TRACK_SECONDS) -> None:
        self._points = points
        self._seconds = seconds
        self._trails: dict[str, deque[tuple[float, float, float, float | None]]] = {}

    def update(self, aircraft: list[Aircraft], now: float) -> None:
        """Add the current positions, forget old points and aircraft that went away."""
        seen = set()
        for a in aircraft:
            seen.add(a.hex)
            trail = self._trails.setdefault(a.hex, deque(maxlen=self._points))
            if not trail or (trail[-1][1], trail[-1][2]) != (a.lat, a.lon):
                trail.append((now, a.lat, a.lon, a.altitude_m))
        for key in list(self._trails):
            trail = self._trails[key]
            while trail and now - trail[0][0] > self._seconds:
                trail.popleft()
            if not trail or (key not in seen and now - trail[-1][0] > self._seconds):
                del self._trails[key]
        for a in aircraft:
            a.trail = [(lat, lon, alt) for _, lat, lon, alt in self._trails.get(a.hex, ())]

    def __len__(self) -> int:
        return len(self._trails)


def normalise_callsign(callsign: str | None) -> tuple[str, str] | None:
    """(airline code, number) as the VRS standing data stores routes, or None for a registration."""
    if not callsign:
        return None
    m = _CALLSIGN.match(callsign.strip().upper())
    if not m:
        return None
    number = m.group("number").lstrip("0")
    if not number or not number[0].isdigit():
        number = "0" + number
    if not _NUMBER.match(number):
        return None
    return m.group("code"), number


def _cross_track_m(p: tuple[float, float], a: tuple[float, float], b: tuple[float, float]) -> float:
    """Distance from p to the great-circle segment a–b."""
    d_ab = haversine_m(a, b)
    d_ap = haversine_m(a, p)
    if d_ab < 1:
        return d_ap
    th_ap = math.radians(bearing_deg(a, p))
    th_ab = math.radians(bearing_deg(a, b))
    xt = math.asin(max(-1.0, min(1.0, math.sin(d_ap / EARTH_R) * math.sin(th_ap - th_ab)))) * EARTH_R
    at = math.acos(max(-1.0, min(1.0, math.cos(d_ap / EARTH_R) / max(1e-12, math.cos(xt / EARTH_R))))) * EARTH_R
    if math.cos(th_ap - th_ab) < 0:
        return d_ap
    if at > d_ab:
        return haversine_m(b, p)
    return abs(xt)


def plausible(route: Route, position: tuple[float, float]) -> bool:
    """True when the aircraft is near one leg of the route.

    Callsigns are reused and the stored route can be out of date, so a route
    is shown only when the aircraft could be flying it.
    """
    for a, b in zip(route.airports, route.airports[1:], strict=False):
        leg = haversine_m((a.lat, a.lon), (b.lat, b.lon))
        if _cross_track_m(position, (a.lat, a.lon), (b.lat, b.lon)) <= max(60_000.0, leg * 0.15):
            return True
    return False


def parse_csv_rows(text: str | bytes) -> list[dict[str, str]]:
    """The standing data CSV files: a header row, optionally quoted fields."""
    import csv
    import io

    if isinstance(text, bytes):
        text = text.decode("utf-8")
    return list(csv.DictReader(io.StringIO(text.lstrip("\ufeff"))))


def parse_routes(text: str | bytes) -> dict[str, str]:
    """Callsign → airport codes ("EFHK-EFVA")."""
    return {row["Callsign"]: row["AirportCodes"] for row in parse_csv_rows(text) if row.get("AirportCodes")}


def parse_airports(text: str | bytes) -> dict[str, Airport]:
    out: dict[str, Airport] = {}
    for row in parse_csv_rows(text):
        try:
            out[row["Code"]] = Airport(
                code=row["Code"],
                name=row.get("Name") or row["Code"],
                iata=row.get("IATA") or None,
                location=row.get("Location") or None,
                country=row.get("CountryISO2") or None,
                lat=float(row["Latitude"]),
                lon=float(row["Longitude"]),
            )
        except (KeyError, ValueError):
            continue
    return out


def aircraft_attributes(a: Aircraft) -> dict[str, Any]:
    return {
        "hex": a.hex,
        "callsign": a.callsign,
        "registration": a.registration,
        "country": a.country,
        "type": a.type_code,
        "description": a.description,
        "kind": a.kind,
        "lat": a.lat,
        "lon": a.lon,
        "on_ground": a.on_ground,
        "altitude_m": a.altitude_m,
        "speed_kmh": a.speed_kmh,
        "track": a.track,
        "vertical_rate_ms": a.vertical_rate_ms,
        "selected_altitude_m": a.selected_altitude_m,
        "wind_speed_ms": a.wind_speed_ms,
        "wind_bearing": a.wind_bearing,
        "outside_temperature_c": a.outside_temperature_c,
        "squawk": a.squawk,
        "emergency": a.emergency,
        "military": a.military,
        "distance_km": a.distance_km,
        "bearing": a.bearing,
        "route": a.route.as_dict() if a.route else None,
        "trail": [[round(lat, 5), round(lon, 5), round(alt) if alt is not None else None] for lat, lon, alt in a.trail],
    }
