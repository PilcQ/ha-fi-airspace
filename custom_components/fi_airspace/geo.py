"""Point-in-polygon, distances and height filtering, in pure Python.

Distances are measured in ETRS-TM35FIN (EPSG:3067) metres. The forward
transverse Mercator below follows the Krüger series of the Finnish public
administration recommendation JHS 154, so neither shapely nor pyproj is needed.
Accuracy is far below a metre inside Finland and stays good a few hundred
kilometres outside it.
"""

from __future__ import annotations

from collections.abc import Iterable
import itertools
import math

from .models import UNLIMITED, AirspaceZone, Altitude, Point, Ring, VerticalReference

FEET = 0.3048

# GRS80 ellipsoid and the TM35FIN projection.
_A = 6378137.0
_F = 1 / 298.257222101
_K0 = 0.9996
_E0 = 500000.0
_LON0 = math.radians(27.0)
_N = _F / (2 - _F)
_A1 = _A / (1 + _N) * (1 + _N**2 / 4 + _N**4 / 64)
_E = math.sqrt(2 * _F - _F**2)
_H = (
    _N / 2 - 2 / 3 * _N**2 + 5 / 16 * _N**3 + 41 / 180 * _N**4,
    13 / 48 * _N**2 - 3 / 5 * _N**3 + 557 / 1440 * _N**4,
    61 / 240 * _N**3 - 103 / 140 * _N**4,
    49561 / 161280 * _N**4,
)


def to_tm35fin(lat: float, lon: float) -> tuple[float, float]:
    """WGS84 degrees to ETRS-TM35FIN (easting, northing) metres."""
    phi = math.radians(lat)
    q = math.asinh(math.tan(phi)) - _E * math.atanh(_E * math.sin(phi))
    beta = math.atan(math.sinh(q))
    dlon = math.radians(lon) - _LON0
    eta_p = math.atanh(math.cos(beta) * math.sin(dlon))
    xi_p = math.atan(math.tan(beta) / math.cos(dlon))
    xi, eta = xi_p, eta_p
    for i, h in enumerate(_H, start=1):
        xi += h * math.sin(2 * i * xi_p) * math.cosh(2 * i * eta_p)
        eta += h * math.cos(2 * i * xi_p) * math.sinh(2 * i * eta_p)
    return _A1 * eta * _K0 + _E0, _A1 * xi * _K0


def closed(ring: list[Point]) -> Ring:
    return ring if ring and ring[0] == ring[-1] else [*ring, ring[0]]


def circle(center: Point, radius_m: float, points: int = 48) -> Ring:
    """A circle as a ring, good to a few metres for areas up to tens of kilometres."""
    lat, lon = center
    dlat = radius_m / 111_320
    dlon = radius_m / (111_320 * math.cos(math.radians(lat)))
    return closed(
        [
            (lat + dlat * math.cos(2 * math.pi * i / points), lon + dlon * math.sin(2 * math.pi * i / points))
            for i in range(points)
        ]
    )


def _projected(ring: Ring, origin: tuple[float, float]) -> list[tuple[float, float]]:
    x0, y0 = origin
    return [(x - x0, y - y0) for x, y in (to_tm35fin(lat, lon) for lat, lon in ring)]


def _to_segment(x1: float, y1: float, x2: float, y2: float) -> float:
    """From the origin to the segment between two points."""
    dx, dy = x2 - x1, y2 - y1
    length = dx * dx + dy * dy
    t = 0.0 if length == 0 else max(0.0, min(1.0, -(x1 * dx + y1 * dy) / length))
    return math.hypot(x1 + t * dx, y1 + t * dy)


def _inside_and_edge(flat: list[tuple[float, float]]) -> tuple[bool, float]:
    inside = False
    nearest = math.inf
    for (x1, y1), (x2, y2) in itertools.pairwise(flat):
        # A ray from the origin to the east crosses the edge.
        if (y1 > 0) != (y2 > 0) and x1 + (x2 - x1) * -y1 / (y2 - y1) > 0:
            inside = not inside
        nearest = min(nearest, _to_segment(x1, y1, x2, y2))
    return inside, nearest


def contains(rings: Iterable[Ring], point: Point) -> bool:
    """Whether the point is inside any of the rings."""
    origin = to_tm35fin(*point)
    return any(_inside_and_edge(_projected(closed(r), origin))[0] for r in rings if len(r) >= 3)


def distance_m(rings: Iterable[Ring], point: Point) -> float:
    """From the point to the nearest edge of the rings in metres, 0 inside one."""
    origin = to_tm35fin(*point)
    nearest = math.inf
    for ring in rings:
        if len(ring) < 3:
            continue
        inside, edge = _inside_and_edge(_projected(closed(ring), origin))
        if inside:
            return 0.0
        nearest = min(nearest, edge)
    return nearest


def bounding_distance_m(rings: Iterable[Ring], point: Point) -> float:
    """A quick lower bound of distance_m, to skip far areas before the exact test."""
    lat0, lon0 = point
    best = math.inf
    for ring in rings:
        if not ring:
            continue
        lats = [p[0] for p in ring]
        lons = [p[1] for p in ring]
        dlat = max(min(lats) - lat0, 0.0, lat0 - max(lats)) * 111_000
        # The cosine of the area's latitude nearest the equator keeps this a lower bound.
        cos = math.cos(math.radians(min(abs(min(lats)), abs(max(lats)), abs(lat0))))
        dlon = max(min(lons) - lon0, 0.0, lon0 - max(lons)) * 111_000 * cos
        best = min(best, math.hypot(dlat, dlon) * 0.95)
    return best


# ---- heights -------------------------------------------------------------


def altitude(value: float | None, unit: str, reference: str | None, default: Altitude) -> Altitude:
    """A height from a value, a unit (M, FT or FL) and a reference (AGL, AMSL, SFC, STD)."""
    if value is None:
        return default
    unit = (unit or "M").upper()
    ref = (reference or "").upper()
    if unit == "FL" or ref in ("STD", "FL"):
        return Altitude(float(value) * 100 * FEET, VerticalReference.FL)
    metres = float(value) * FEET if unit == "FT" else float(value)
    if ref in ("AMSL", "MSL", "ALT"):
        return Altitude(metres, VerticalReference.AMSL)
    return Altitude(metres, VerticalReference.AGL)


def above_ground(alt: Altitude, ground_elevation_m: float) -> float:
    """A height as metres above the ground at home.

    AMSL heights subtract the home's elevation. Flight levels are taken as
    altitude on the standard pressure, which is close enough for filtering.
    """
    if alt.reference is VerticalReference.AGL:
        return alt.metres
    return alt.metres - ground_elevation_m


def overlaps_band(zone: AirspaceZone, band_m: tuple[float, float], ground_elevation_m: float = 0.0) -> bool:
    """Whether the zone reaches into a height band given above ground at home.

    For example a drone band (0, 120) keeps a zone from the surface to 50 m but
    drops one whose lower limit is FL95.
    """
    low, high = band_m
    lower = above_ground(zone.lower, ground_elevation_m)
    upper = above_ground(zone.upper, ground_elevation_m)
    return lower < high and upper > low


def format_altitude(alt: Altitude) -> str:
    """A short text such as 'SFC', '120 m AGL', '2000 ft AMSL' or 'FL95'."""
    if alt.is_surface:
        return "SFC"
    if alt == UNLIMITED:
        return "UNL"
    if alt.reference is VerticalReference.FL:
        return f"FL{round(alt.metres / FEET / 100)}"
    if alt.reference is VerticalReference.AMSL:
        return f"{round(alt.metres / FEET)} ft AMSL"
    return f"{round(alt.metres)} m AGL"
