"""Geometry: point in polygon, distances in TM35FIN metres, height filtering."""

from __future__ import annotations

import math

import pytest

from custom_components.fi_airspace.geo import (
    FEET,
    altitude,
    bounding_distance_m,
    circle,
    contains,
    distance_m,
    format_altitude,
    overlaps_band,
    to_tm35fin,
)
from custom_components.fi_airspace.models import (
    SURFACE,
    UNLIMITED,
    AirspaceZone,
    Altitude,
    Restriction,
    VerticalReference,
    ZoneType,
)

HELSINKI = (60.16867, 24.92746)
# About 1 km square north-east of Helsinki centre.
SQUARE = [(60.18, 24.94), (60.18, 24.96), (60.19, 24.96), (60.19, 24.94), (60.18, 24.94)]


def zone(lower: Altitude = SURFACE, upper: Altitude = UNLIMITED) -> AirspaceZone:
    return AirspaceZone("Z", "Z", ZoneType.UAS, Restriction.AUTHORISATION, "test", [SQUARE], lower, upper)


@pytest.mark.parametrize(
    ("lat", "lon", "easting", "northing"),
    [
        # On the central meridian the easting is the false easting.
        (60.0, 27.0, 500000.0, 6651411.2),
        # The point the Oma riista SRVA tests use, known in both systems.
        (60.16867, 24.92746, 385000.0, 6672000.0),
    ],
)
def test_tm35fin_forward(lat, lon, easting, northing) -> None:
    e, n = to_tm35fin(lat, lon)
    assert e == pytest.approx(easting, abs=1.0)
    assert n == pytest.approx(northing, abs=1.0)


def test_point_within_polygon() -> None:
    assert contains([SQUARE], (60.185, 24.95))
    assert not contains([SQUARE], HELSINKI)
    # An open ring is closed before testing.
    assert contains([SQUARE[:-1]], (60.185, 24.95))


def test_distance_is_zero_inside() -> None:
    assert distance_m([SQUARE], (60.185, 24.95)) == 0.0


def test_distance_to_nearest_edge_in_metres() -> None:
    # 0.01° of latitude south of the square's southern edge is about 1113 m.
    assert distance_m([SQUARE], (60.17, 24.95)) == pytest.approx(1113, rel=0.01)
    # East of the eastern edge: 0.01° of longitude at 60.185° is about 555 m.
    assert distance_m([SQUARE], (60.185, 24.97)) == pytest.approx(555, rel=0.01)


def test_distance_to_corner() -> None:
    d = distance_m([SQUARE], (60.17, 24.93))
    assert d == pytest.approx(math.hypot(1113, 555), rel=0.01)


def test_nearest_of_several_rings_and_degenerate_rings_are_skipped() -> None:
    far = [(61.0, 25.0), (61.0, 25.1), (61.1, 25.1), (61.0, 25.0)]
    assert distance_m([far, SQUARE, [(60.0, 24.0)]], (60.17, 24.95)) == pytest.approx(1113, rel=0.01)
    assert distance_m([], HELSINKI) == math.inf


def test_bounding_distance_is_a_lower_bound() -> None:
    for point in [(60.17, 24.95), (60.17, 24.93), (61.5, 23.0), (59.0, 27.0), (60.185, 24.95)]:
        assert bounding_distance_m([SQUARE], point) <= distance_m([SQUARE], point) + 1e-6


def test_circle_radius() -> None:
    ring = circle((61.5, 23.8), 5000)
    assert ring[0] == ring[-1]
    for point in ring[:-1:6]:
        e0, n0 = to_tm35fin(61.5, 23.8)
        e, n = to_tm35fin(*point)
        assert math.hypot(e - e0, n - n0) == pytest.approx(5000, rel=0.01)
    assert distance_m([ring], (61.5, 23.8)) == 0.0


@pytest.mark.parametrize(
    ("value", "unit", "ref", "expected"),
    [
        (120, "M", "AGL", Altitude(120, VerticalReference.AGL)),
        (2000, "FT", "AMSL", Altitude(2000 * FEET, VerticalReference.AMSL)),
        (95, "FL", None, Altitude(9500 * FEET, VerticalReference.FL)),
        (50, "M", None, Altitude(50, VerticalReference.AGL)),
        (None, "M", "AGL", SURFACE),
    ],
)
def test_altitude(value, unit, ref, expected) -> None:
    got = altitude(value, unit, ref, SURFACE)
    assert got.reference == expected.reference
    assert got.metres == pytest.approx(expected.metres)


@pytest.mark.parametrize(
    ("lower", "upper", "band", "elevation", "expected"),
    [
        # Surface to 50 m reaches into the drone band.
        (SURFACE, Altitude(50, VerticalReference.AGL), (0, 120), 0, True),
        # 50-120 m AGL (EFHK UAS C) too.
        (Altitude(50, VerticalReference.AGL), Altitude(120, VerticalReference.AGL), (0, 120), 0, True),
        # A lower limit at the band's top does not.
        (Altitude(120, VerticalReference.AGL), UNLIMITED, (0, 120), 0, False),
        # FL95 upwards is far above drones but inside "all heights".
        (Altitude(9500 * FEET, VerticalReference.FL), UNLIMITED, (0, 120), 0, False),
        (Altitude(9500 * FEET, VerticalReference.FL), UNLIMITED, (0, 20117), 0, True),
        # 1000 ft AMSL floor: above a drone at a seaside home, but within 120 m of a home 250 m above the sea.
        (Altitude(1000 * FEET, VerticalReference.AMSL), UNLIMITED, (0, 120), 0, False),
        (Altitude(1000 * FEET, VerticalReference.AMSL), UNLIMITED, (0, 120), 250, True),
        # A zone whose top is below the ground at home cannot affect it.
        (SURFACE, Altitude(100, VerticalReference.AMSL), (0, 120), 150, False),
    ],
)
def test_altitude_band(lower, upper, band, elevation, expected) -> None:
    assert overlaps_band(zone(lower, upper), band, elevation) is expected


@pytest.mark.parametrize(
    ("alt", "text"),
    [
        (SURFACE, "SFC"),
        (Altitude(120, VerticalReference.AGL), "120 m AGL"),
        (Altitude(2000 * FEET, VerticalReference.AMSL), "2000 ft AMSL"),
        (Altitude(9500 * FEET, VerticalReference.FL), "FL95"),
        (UNLIMITED, "UNL"),
        (Altitude(9500 * FEET * 2, VerticalReference.FL), "FL190"),
    ],
)
def test_format_altitude(alt, text) -> None:
    assert format_altitude(alt) == text
