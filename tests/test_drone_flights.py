"""Parsing of the announced drone flights, and that the pilots' details never get through."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
import json

import pytest

from custom_components.fi_airspace.adapters.fintraffic_sky import SkyError, find_token
from custom_components.fi_airspace.drone_flights import flight_attributes, nearby, parse_flights

from .conftest import FIXTURES

RAW = (FIXTURES / "sky_flights.json").read_bytes()
HELSINKI = (60.17, 24.94)
NOW = datetime(2026, 12, 24, 8, 0, tzinfo=UTC)
DAY = timedelta(hours=24)


def test_parse_and_skip() -> None:
    flights = {f.id: f for f in parse_flights(RAW)}
    # The cancelled one and the one without a place are left out.
    assert set(flights) == {"1001", "1002", "1003", "1005", "1006"}
    first = flights["1001"]
    assert (first.status, first.altitude_m, first.drone, first.reason) == (
        "activated",
        120,
        "DJI MINI 5 PRO",
        "Aerial Filming",
    )
    assert first.start == datetime(2026, 12, 24, 7, tzinfo=UTC)
    # 04:50–04:49 runs past midnight.
    assert flights["1003"].end == datetime(2026, 12, 25, 4, 49, tzinfo=UTC)


def test_no_personal_data() -> None:
    found = nearby(parse_flights(RAW), HELSINKI, 100, NOW, DAY)
    text = json.dumps([flight_attributes(n) for n in found], ensure_ascii=False).lower()
    for private in ("testi", "lennättäjä", "0400000001", "358", "example.com", "pilot"):
        assert private not in text
    assert "kattokuvaus" in text


@pytest.mark.parametrize(
    ("reason", "kept"),
    [
        ("Other:Vesitorni 040-123 4567", "Vesitorni"),
        ("Other:Matti kuvaa siltaa", "kuvaa siltaa"),
        ("Other: +358401234567", None),
        ("", None),
        ("Other:Tarkastus 2026", "Tarkastus 2026"),
    ],
)
def test_free_text_is_cleaned(reason: str, kept: str | None) -> None:
    item = json.loads(RAW)[0] | {"flightReason": reason, "pilotName": "Matti Meikäläinen"}
    assert parse_flights(json.dumps([item]).encode())[0].reason == kept


def test_nearby_order_and_limits() -> None:
    flights = parse_flights(RAW)
    found = nearby(flights, HELSINKI, 15, NOW, DAY)
    # The ended one and the one in Lapland are out; the one under way is first.
    assert [n.flight.id for n in found] == ["1001", "1003", "1002"]
    assert [n.active for n in found] == [True, False, False]
    assert found[0].distance_km == pytest.approx(0.75, abs=0.05)
    # A circle counts from its edge: its centre is 1.25 km away.
    assert [n.flight.id for n in nearby(flights, HELSINKI, 1, NOW, DAY)] == ["1001"]
    assert nearby(flights, HELSINKI, 0.5, NOW, DAY) == []
    assert "1002" not in [n.flight.id for n in nearby(flights, HELSINKI, 15, NOW, timedelta(hours=1))]


def test_attributes_have_the_area() -> None:
    circle, _, polygon = (flight_attributes(n) for n in nearby(parse_flights(RAW), HELSINKI, 15, NOW, DAY))
    assert circle["radius_m"] == 500 and "polygon" not in circle
    assert polygon["polygon"][0] == [24.90, 60.20] and "radius_m" not in polygon


def test_bad_answers() -> None:
    with pytest.raises(ValueError):
        parse_flights(b"<html>login</html>")
    with pytest.raises(ValueError):
        parse_flights(b'{"error": 1}')
    with pytest.raises(SkyError):
        find_token(b"<html></html>")
