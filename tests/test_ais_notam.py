"""The vendored NOTAM parsing turned into AirspaceZone and NotamMessage."""

from __future__ import annotations

from datetime import UTC, datetime, time, timedelta

import pytest

from custom_components.fi_airspace.adapters.ais.aip import Area
from custom_components.fi_airspace.adapters.ais.bulletin import Bulletin, Notam, parse_bulletin
from custom_components.fi_airspace.adapters.ais_notam import build, parse_height
from custom_components.fi_airspace.geo import FEET, contains
from custom_components.fi_airspace.models import (
    SURFACE,
    UNLIMITED,
    Restriction,
    VerticalReference,
    ZoneType,
)

from .ais.pages import page, table

NOW = datetime(2026, 11, 2, 12, 0, tzinfo=UTC)
HOME = (61.4978, 23.7610)  # Tampere


def square(lat: float, lon: float) -> list[tuple[float, float]]:
    return [(lat, lon), (lat, lon + 0.2), (lat - 0.1, lon + 0.2), (lat - 0.1, lon), (lat, lon)]


ENR = {
    "EFR901": Area("EFR901", "HONKANIEMI", square(61.6, 23.7), False, False, "FL 240", "SFC"),
    "EFD905A": Area("EFD905A", "ÄIJÄNSALO", square(61.0, 25.0), False, False, "3000 FT MSL", "SFC"),
    "EFP1": Area("EFP1", "LOVIISA", square(60.4, 26.3), False, False, "FL 50", "SFC", "H24"),
}


def notam(text: str, id: str = "A9001/26", **kw) -> Notam:
    defaults = {
        "lower": "SFC",
        "upper": "FL095",
        "start": NOW - timedelta(hours=1),
        "end": NOW + timedelta(hours=5),
        "estimated": False,
        "schedule": None,
    }
    return Notam(id=id, text=text, **(defaults | kw))


def zones_of(*notams: Notam):
    result = build(Bulletin(time(12, 30), list(notams), [], []), ENR, {}, HOME, NOW)
    return {z.id: z for z in result.zones}, result


@pytest.mark.parametrize(
    ("text", "metres", "reference"),
    [
        ("SFC", 0, VerticalReference.AGL),
        ("FL 95", 9500 * FEET, VerticalReference.FL),
        ("FL095", 9500 * FEET, VerticalReference.FL),
        ("3000 FT MSL", 3000 * FEET, VerticalReference.AMSL),
        ("2000 ft AMSL", 2000 * FEET, VerticalReference.AMSL),
        ("500 ft AGL", 500 * FEET, VerticalReference.AGL),
        ("150 M AGL", 150, VerticalReference.AGL),
    ],
)
def test_parse_height(text, metres, reference) -> None:
    got = parse_height(text, UNLIMITED)
    assert got.metres == pytest.approx(metres)
    assert got.reference is reference


def test_unknown_heights_fall_back() -> None:
    assert parse_height(None, SURFACE) is SURFACE
    assert parse_height("UNL", SURFACE) is UNLIMITED
    assert parse_height("whatever", SURFACE) is SURFACE


def test_activated_restricted_area() -> None:
    zones, result = zones_of(notam("RESTRICTED AREA EFR901 ACT"))
    z = zones["area:EFR901"]
    assert z.zone_type is ZoneType.RESTRICTED
    assert z.restriction is Restriction.AUTHORISATION
    assert z.name == "HONKANIEMI"
    assert z.notam_ids == ["A9001/26"]
    assert z.active_at(NOW)
    assert z.upper.reference is VerticalReference.FL
    assert [n.id for n in result.notams] == ["A9001/26"]


def test_new_area_with_its_own_circle() -> None:
    text = (
        "TEMPO RESTRICTED AREA EFR1901 ESTABLISHED AND ACT. PSN 613300N 0244500E, RADIUS 5KM. "
        "AIRSPACE RESTRICTION DUE TO A RESCUE OPERATION."
    )
    zones, _ = zones_of(notam(text, id="A2101/26", upper="2000FT AMSL"))
    (z,) = [z for z in zones.values() if z.notam_ids == ["A2101/26"]]
    assert z.reason == ["NEW_AREA"]
    assert contains(z.rings, (61.55, 24.75))
    assert z.upper.reference is VerticalReference.AMSL


def test_danger_area_is_information() -> None:
    zones, _ = zones_of(notam("DANGER AREA EFD905A ACT"))
    assert zones["area:EFD905A"].restriction is Restriction.INFO


def test_area_starting_tomorrow_is_kept_inactive() -> None:
    zones, _ = zones_of(notam("EFR901 ACT", start=NOW + timedelta(hours=20), end=NOW + timedelta(hours=26)))
    z = zones["area:EFR901"]
    assert not z.active_at(NOW)
    assert z.next_change(NOW) == NOW + timedelta(hours=20)


def test_area_starting_later_than_a_day_is_left_out() -> None:
    zones, _ = zones_of(notam("EFR901 ACT", start=NOW + timedelta(days=3), end=NOW + timedelta(days=3, hours=4)))
    assert "area:EFR901" not in zones


def test_area_without_a_shape_is_reported() -> None:
    _, result = zones_of(notam("RESTRICTED AREA EFR999 ACT"))
    assert any("EFR999" in s for s in result.skipped)


def test_standing_areas_are_always_in_force() -> None:
    zones, _ = zones_of()
    z = zones["enr:EFP1"]
    assert z.zone_type is ZoneType.PROHIBITED
    assert z.windows == []
    assert z.active_at(NOW)


def test_whole_bulletin_page_round_trip() -> None:
    html = page(
        table(
            ["RESTRICTED AREA EFR901 ACT."],
            "A9002/26",
            "02NOV26 1100",
            "02NOV26 1700",
            lower="SFC",
            upper="FL095",
        )
    )
    bulletin = parse_bulletin(html)
    result = build(bulletin, ENR, {}, HOME, NOW)
    assert "area:EFR901" in {z.id for z in result.zones}


def test_live_bulletin_markup_parses() -> None:
    """Real markup of 19.12.2026 (efinen.htm), trimmed to five area NOTAMs, phone numbers replaced."""
    from pathlib import Path

    html = (Path(__file__).parent / "fixtures" / "efinen.htm").read_text(encoding="iso-8859-1")
    bulletin = parse_bulletin(html)
    assert bulletin.next_update == time(20, 30)
    assert [n.id for n in bulletin.notams] == ["B2417/26", "A6890/26", "A5604/26", "A6923/26", "A6924/26"]
    now = datetime(2026, 12, 23, 12, 0, tzinfo=UTC)
    result = build(bulletin, {}, {}, (60.45, 22.27), now)
    # Only the new area has a shape without ENR 5.1 and the supplements; it starts within 24 h.
    (z,) = result.zones
    assert z.zone_type is ZoneType.RESTRICTED
    assert z.notam_ids == ["A6890/26"]
    assert not z.active_at(now)
    assert z.active_at(datetime(2026, 12, 24, 8, 0, tzinfo=UTC))
    assert contains(z.rings, (60.4505, 22.2758))
    assert {s.split(":")[1] for s in result.skipped if s.startswith("area:")} == {
        "EFD190E"
    }  # Ended ones (EFD114A, EFD528T) are gone.
