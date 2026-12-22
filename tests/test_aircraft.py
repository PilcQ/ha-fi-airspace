"""Aircraft parsing, trails, callsigns and route plausibility, with the saved adsb.fi response."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from custom_components.fi_airspace.adapters.adsb import nautical_miles
from custom_components.fi_airspace.aircraft import (
    KIND_HELICOPTER,
    KIND_PLANE,
    Airport,
    Route,
    Trails,
    aircraft_attributes,
    kind_of,
    normalise_callsign,
    parse_aircraft,
    parse_airports,
    parse_payload,
    parse_routes,
    plausible,
)
from custom_components.fi_airspace.icao_countries import country_of

from .conftest import FIXTURES

EFHK = (60.3179, 24.9496)
PAYLOAD = json.loads((FIXTURES / "adsbfi_v3.json").read_text(encoding="utf-8"))
STANDING = FIXTURES / "standing_data"


def test_parses_flying_aircraft_near_the_airport() -> None:
    aircraft = parse_aircraft(PAYLOAD, EFHK, 15)
    # Ground vehicles and towers (category C) and aircraft on the ground are left out.
    assert [a.label for a in aircraft] == ["FHM10", "FIN145"]
    heli, fin = aircraft
    assert heli.kind == KIND_HELICOPTER
    assert heli.registration == "OH-HVJ"
    assert heli.altitude_m == round(1200 * 0.3048)
    assert heli.speed_kmh == round(110 * 1.852)
    assert fin.kind == KIND_PLANE
    assert fin.altitude_m == round(2375 * 0.3048)
    assert fin.distance_km == pytest.approx(8.0, abs=0.1)
    assert 0 <= fin.bearing < 90
    assert fin.registration is None


def test_wide_radius_and_order() -> None:
    aircraft = parse_aircraft(PAYLOAD, EFHK, 400)
    assert {a.label for a in aircraft} >= {"FIN321", "LOT7208", "FIN4B", "FIN145", "FHM10"}
    assert [a.distance_km for a in aircraft] == sorted(a.distance_km for a in aircraft)
    assert all(a.altitude_m and a.altitude_m > 0 for a in aircraft)


def test_ground_can_be_included() -> None:
    labels = {a.label for a in parse_aircraft(PAYLOAD, EFHK, 15, include_ground=True)}
    # The airport's ground vehicles stay out even then.
    assert "KUNTO2" not in labels and "MR1" not in labels


def test_receiver_format_and_raw_bytes() -> None:
    raw = (FIXTURES / "receiver_aircraft.json").read_bytes()
    assert [a.label for a in parse_payload(raw, EFHK, 15)] == ["FHM10", "FIN145"]


@pytest.mark.parametrize("raw", [b"[]", b'{"msg": "error"}'])
def test_bad_payload(raw: bytes) -> None:
    with pytest.raises(ValueError):
        parse_payload(raw, EFHK, 15)


def test_stale_and_incomplete_positions_are_skipped() -> None:
    payload = {
        "ac": [
            {"hex": "1", "lat": 60.32, "lon": 24.95, "alt_baro": 1000, "seen_pos": 120},
            {"hex": "2", "lat": 60.32, "alt_baro": 1000},
            {"hex": "3", "lat": 60.32, "lon": 24.95, "alt_baro": 1000, "emergency": "general", "category": "A1"},
        ]
    }
    [a] = parse_aircraft(payload, EFHK, 15)
    assert a.hex == "3" and a.emergency == "general" and a.callsign is None and a.label == "3"


@pytest.mark.parametrize(
    ("item", "kind"),
    [
        ({"category": "A7"}, "helicopter"),
        ({"t": "EC35"}, "helicopter"),
        ({"category": "B1"}, "glider"),
        ({"category": "B6"}, "drone"),
        ({"category": "A3"}, "plane"),
        ({}, "plane"),
        ({"category": "C2"}, None),
        ({"t": "GND"}, None),
    ],
)
def test_kinds(item, kind) -> None:
    assert kind_of(item) == kind


def test_trails_grow_and_forget() -> None:
    trails = Trails(points=3, seconds=100)
    first = parse_aircraft(PAYLOAD, EFHK, 15)
    trails.update(first, 0)
    assert first[0].trail == [(first[0].lat, first[0].lon, first[0].altitude_m)]
    moved = parse_aircraft(PAYLOAD, EFHK, 15)
    moved[0].lat += 0.01
    trails.update(moved, 10)
    assert len(moved[0].trail) == 2
    # The same position again adds nothing.
    trails.update(moved, 20)
    assert len(moved[0].trail) == 2
    # Gone for longer than the window: forgotten.
    trails.update([], 200)
    assert len(trails) == 0


@pytest.mark.parametrize(
    ("callsign", "expected"),
    [
        ("FIN321", ("FIN", "321")),
        ("FIN0321 ", ("FIN", "321")),
        ("FIN4B", ("FIN", "4B")),
        ("EZY0000", ("EZY", "0")),
        ("EZY00AB", ("EZY", "0AB")),
        ("OHABC", None),
        ("FIN12345", None),
        ("", None),
        (None, None),
    ],
)
def test_normalise_callsign(callsign, expected) -> None:
    assert normalise_callsign(callsign) == expected


def _airports() -> dict[str, Airport]:
    out: dict[str, Airport] = {}
    for prefix in ("EF", "VT", "YM"):
        out |= parse_airports((STANDING / f"{prefix}.csv").read_text(encoding="utf-8"))
    return out


def test_standing_data_files() -> None:
    routes = parse_routes((STANDING / "FIN-all.csv").read_text(encoding="utf-8"))
    assert routes["FIN321"] == "EFHK-EFVA"
    assert routes["FIN145"] == "EFHK-VTBS-YMML"
    airports = _airports()
    assert airports["EFHK"].iata == "HEL"
    assert airports["EFVA"].lat == pytest.approx(63.0507)


def test_plausible_routes() -> None:
    ap = _airports()
    vaasa = Route("FIN321", (ap["EFHK"], ap["EFVA"]))
    # The real FIN321 was between Helsinki and Vaasa.
    assert plausible(vaasa, (61.828354, 23.400585))
    # Over Oulu it would be some other flight with a reused callsign.
    assert not plausible(vaasa, (64.9, 25.4))
    melbourne = Route("FIN145", (ap["EFHK"], ap["VTBS"], ap["YMML"]))
    assert plausible(melbourne, (60.366102, 25.058147))
    assert melbourne.codes == "EFHK–VTBS–YMML"
    assert melbourne.as_dict()["airports"][0]["iata"] == "HEL"


@pytest.mark.parametrize(("km", "nm"), [(0.5, 1), (15, 9), (100, 54), (1000, 250)])
def test_nautical_miles(km, nm) -> None:
    assert nautical_miles(km) == nm


@pytest.mark.parametrize(
    ("address", "country"),
    [
        ("460000", "FI"),
        ("4a8000", "SE"),
        ("5110ff", "EE"),
        ("a12345", "US"),
        ("345678", "ES"),
        ("000000", None),
        ("ffffff", None),
        ("4d03c0", None),  # NATO
        ("not hex", None),
    ],
)
def test_country_of_registration(address: str, country: str | None) -> None:
    assert country_of(address) == country


def _one(**fields) -> dict:
    item = {"hex": "461f2a", "lat": EFHK[0], "lon": EFHK[1], "alt_baro": 5000, "seen_pos": 1} | fields
    return aircraft_attributes(parse_aircraft({"ac": [item]}, EFHK, 15)[0])


def test_country_selected_altitude_wind_and_temperature() -> None:
    a = _one(nav_altitude_mcp=10016, wd=270, ws=40, oat=-49)
    assert a["country"] == "FI"
    assert a["selected_altitude_m"] == 3053
    assert a["wind_bearing"] == 270
    assert a["wind_speed_ms"] == 20.6
    assert a["outside_temperature_c"] == -49


def test_what_the_aircraft_does_not_send_is_none() -> None:
    a = _one(hex="~461f2a")
    # An address that is not a real ICAO one tells no country.
    assert a["hex"] == "461f2a" and a["country"] is None
    for key in ("selected_altitude_m", "wind_speed_ms", "wind_bearing", "outside_temperature_c"):
        assert a[key] is None


def test_every_country_has_a_flag() -> None:
    from custom_components.fi_airspace import icao_countries
    from custom_components.fi_airspace.frontend import FLAGS_DIR, __file__ as frontend_file

    folder = Path(frontend_file).parent / FLAGS_DIR
    missing = {c for _, _, c in icao_countries._BLOCKS if not (folder / f"{c}.svg").is_file()}
    assert not missing
