"""Traficom's UAS zones (ED-269 JSON) normalised to AirspaceZone."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

import pytest

from custom_components.fi_airspace.adapters.traficom_uas import parse_uas_zones, windows
from custom_components.fi_airspace.geo import FEET, contains, distance_m, overlaps_band
from custom_components.fi_airspace.models import Restriction, VerticalReference, ZoneType

FIXTURE = Path(__file__).parent / "fixtures" / "uas_reservations.json"
NOW = datetime(2026, 12, 19, 12, 0, tzinfo=UTC)  # A Saturday.


@pytest.fixture
def zones():
    result = parse_uas_zones(FIXTURE.read_text(encoding="utf-8"), NOW)
    return {z.id: z for z in result.zones}


def test_every_feature_becomes_a_zone(zones) -> None:
    assert len(zones) == 8
    assert all(z.zone_type is ZoneType.UAS and z.source == "traficom_uas" for z in zones.values())


def test_restrictions(zones) -> None:
    assert zones["FIN306"].restriction is Restriction.PROHIBITED
    assert zones["EFHKUASA"].restriction is Restriction.AUTHORISATION
    assert zones["FIN167"].restriction is Restriction.CONDITIONAL


def test_heights_in_metres_with_reference(zones) -> None:
    c = zones["EFHKUASC"]
    assert (c.lower.metres, c.lower.reference) == (50, VerticalReference.AGL)
    assert (c.upper.metres, c.upper.reference) == (120, VerticalReference.AGL)
    vehmas = zones["FIN431"]
    assert vehmas.upper.metres == pytest.approx(8000 * FEET)
    assert vehmas.upper.reference is VerticalReference.AMSL
    # No limits given: from the surface up.
    assert zones["EFPTUAS"].lower.is_surface


def test_coordinates_are_lat_lon(zones) -> None:
    # The Helsinki-Vantaa A zone covers the airport.
    assert contains(zones["EFHKUASA"].rings, (60.3172, 24.9633))
    assert distance_m(zones["FIN306"].rings, (60.1940, 24.9690)) == 0.0


def test_message_and_reason(zones) -> None:
    assert zones["FIN306"].message == "UAS-toiminta kielletty"
    assert zones["FIN306"].reason == ["SENSITIVE"]
    assert zones["FIN431"].message is None


def test_permanent_zone_is_active_within_its_validity(zones) -> None:
    z = zones["EFHKUASA"]
    assert z.active_at(NOW)
    # The dataset's validity end is not the zone ending: the file is read again long before it.
    assert z.active_at(datetime(2027, 5, 1, tzinfo=UTC))
    assert z.next_change(NOW) is None


def test_circle_geometry_and_weekly_schedule(zones) -> None:
    z = zones["TESTSCHED"]
    assert contains(z.rings, (60.17, 24.93))
    assert distance_m(z.rings, (60.17, 24.95)) == pytest.approx(1110 - 500, abs=30)
    assert not z.active_at(NOW)  # The window is on the 20th.
    assert z.active_at(datetime(2026, 12, 20, 9, 0, tzinfo=UTC))
    assert z.next_change(NOW) == datetime(2026, 12, 20, 8, 0, tzinfo=UTC)


def test_drone_band_filter(zones) -> None:
    # EFHK UAS C starts at 50 m AGL and reaches into the 0-120 m band.
    assert overlaps_band(zones["EFHKUASC"], (0, 120))
    # A 50 m ceiling does not reach into a band above it.
    assert not overlaps_band(zones["EFHKUASA"], (60, 500))


def test_weekly_windows_are_opened_ahead() -> None:
    got = windows(
        [
            {
                "permanent": "NO",
                "startDateTime": "2026-12-01T00:00:00Z",
                "endDateTime": "2027-01-31T00:00:00Z",
                "schedule": [{"day": ["MON", "WED"], "startTime": "06:00:00Z", "endTime": "14:00:00Z"}],
            }
        ],
        NOW,
    )
    starts = [w.start for w in got]
    assert starts == [
        datetime(2026, 12, 21, 6, tzinfo=UTC),
        datetime(2026, 12, 23, 6, tzinfo=UTC),
    ]  # The 28th is past the 8-day horizon.


def test_unknown_restriction_and_geometry_are_skipped() -> None:
    text = (
        '{"features": [{"identifier": "X1", "restriction": "SOMETHING", "geometry": []},'
        ' {"identifier": "X2", "restriction": "PROHIBITED", "applicability": [],'
        ' "geometry": [{"horizontalProjection": {"type": "LineString"}}]}]}'
    )
    result = parse_uas_zones(text, NOW)
    assert result.zones == []
    assert result.skipped == ["X1: restriction SOMETHING", "X2: geometry LineString"]
