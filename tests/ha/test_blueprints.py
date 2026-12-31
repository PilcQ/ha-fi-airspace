"""The blueprints load, notify when they should and stay quiet otherwise."""

from __future__ import annotations

from datetime import timedelta
from pathlib import Path
from typing import Any
from urllib.parse import quote

from homeassistant.components.automation.config import AUTOMATION_BLUEPRINT_SCHEMA
from homeassistant.components.blueprint.models import Blueprint
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.setup import async_setup_component
from homeassistant.util.yaml import load_yaml_dict, substitute
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_capture_events, async_fire_time_changed

from custom_components.fi_airspace.const import (
    DOMAIN,
    EVENT_AIRCRAFT_NEARBY,
    EVENT_BIRD_SPECIES,
    EVENT_DRONE_FLIGHT,
    EVENT_NEW_RESTRICTION,
)

ROOT = Path(__file__).parents[2]
FOLDER = ROOT / "blueprints/automation/fi_airspace"
FILES = sorted(FOLDER.glob("*.yaml"))

RESTRICTED = "binary_sensor.fi_airspace_restricted_at_home"
STATUS = "sensor.fi_airspace_status"
ZONES = "sensor.fi_airspace_active_zones_count"
NOTAMS = "sensor.fi_airspace_notams_count"


@pytest.mark.parametrize("path", FILES, ids=lambda p: p.stem)
def test_blueprint_is_valid(path: Path) -> None:
    blueprint = Blueprint(load_yaml_dict(path), expected_domain="automation", schema=AUTOMATION_BLUEPRINT_SCHEMA)
    assert blueprint.metadata["author"] == "PilcQ"
    assert blueprint.metadata["source_url"].endswith(str(path.relative_to(ROOT)))


@pytest.mark.parametrize("path", FILES, ids=lambda p: p.stem)
def test_readme_has_import_badge(path: Path) -> None:
    """Every blueprint has its My Home Assistant import button and a file link in the README."""
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    url = load_yaml_dict(path)["blueprint"]["source_url"]
    assert f"blueprint_import/?blueprint_url={quote(url, safe='')}" in readme
    assert f"]({path.relative_to(ROOT)})" in readme


async def start(hass: HomeAssistant, name: str, **inputs: Any) -> list:
    """Run the blueprint with the phone replaced by an event."""
    raw = load_yaml_dict(FOLDER / name)
    defaults = {k: v["default"] for k, v in raw.pop("blueprint")["input"].items() if "default" in v}
    config = substitute(raw, {**defaults, "notify_device": "phone", **inputs})
    notify = config["actions"][-1]
    assert notify["device_id"] == "phone"
    config["actions"][-1] = {
        "event": "notified",
        "event_data": {"title": notify["title"], "message": notify["message"], **notify["data"]},
    }
    assert await async_setup_component(hass, "automation", {"automation": config})
    await hass.async_block_till_done()
    return async_capture_events(hass, "notified")


async def stop(hass: HomeAssistant) -> None:
    """Turn the automations off so the next day's time trigger does not linger."""
    await hass.services.async_call("automation", "turn_off", {"entity_id": "all"}, blocking=True)
    await hass.async_block_till_done()


async def test_home_restriction(hass: HomeAssistant) -> None:
    hass.states.async_set(RESTRICTED, "off")
    hass.states.async_set(STATUS, "free")
    events = await start(hass, "home_restriction.yaml", restricted_sensor=RESTRICTED, status_sensor=STATUS)
    hass.states.async_set(STATUS, "restricted", {"reason": "EFR1916", "valid_until": None})
    hass.states.async_set(RESTRICTED, "on")
    await hass.async_block_till_done()
    assert len(events) == 1
    assert "EFR1916" in events[0].data["message"]


@pytest.mark.parametrize("before", ["unavailable", "unknown"])
async def test_home_restriction_quiet_after_unavailable(hass: HomeAssistant, before: str) -> None:
    """A restart or a passing outage brings the old 'on' back from unavailable: no message."""
    hass.states.async_set(RESTRICTED, before)
    events = await start(hass, "home_restriction.yaml", restricted_sensor=RESTRICTED, status_sensor=STATUS)
    hass.states.async_set(RESTRICTED, "on")
    hass.states.async_set(RESTRICTED, "unavailable")
    await hass.async_block_till_done()
    assert events == []
    await stop(hass)


async def test_daily_briefing(hass: HomeAssistant, freezer) -> None:
    freezer.move_to("2026-12-21 05:59:00+00:00")
    await hass.config.async_set_time_zone("UTC")
    hass.states.async_set(STATUS, "caution", {"reason": "EFHK UAS C"})
    hass.states.async_set(ZONES, "3")
    hass.states.async_set(NOTAMS, "1")
    events = await start(
        hass, "daily_briefing.yaml", status_sensor=STATUS, zones_sensor=ZONES, notams_sensor=NOTAMS, time="06:00:00"
    )
    freezer.tick(timedelta(minutes=1))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert len(events) == 1
    assert "3 aktiivista" in events[0].data["message"]
    assert "huomio" in events[0].data["message"]
    await stop(hass)


@pytest.mark.parametrize(("zones", "status"), [("0", "free"), ("unavailable", "unavailable"), ("2", "unknown")])
async def test_daily_briefing_quiet(hass: HomeAssistant, freezer, zones: str, status: str) -> None:
    freezer.move_to("2026-12-21 05:59:00+00:00")
    await hass.config.async_set_time_zone("UTC")
    hass.states.async_set(STATUS, status)
    hass.states.async_set(ZONES, zones)
    events = await start(
        hass, "daily_briefing.yaml", status_sensor=STATUS, zones_sensor=ZONES, notams_sensor=NOTAMS, time="06:00:00"
    )
    freezer.tick(timedelta(minutes=1))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert events == []
    await stop(hass)


async def test_new_restriction(hass: HomeAssistant) -> None:
    entry = MockConfigEntry(domain=DOMAIN, title="Koti")
    entry.add_to_hass(hass)
    other = MockConfigEntry(domain=DOMAIN, title="Mökki")
    other.add_to_hass(hass)
    registry = dr.async_get(hass)
    device = registry.async_get_or_create(config_entry_id=entry.entry_id, identifiers={(DOMAIN, entry.entry_id)})
    events = await start(hass, "new_restriction.yaml", locations=[device.id], max_distance=20)

    base = {"id": "notam:A6890/26", "name": "EFR1916", "lower": "SFC", "upper": "600 ft AMSL", "active": False}
    hass.bus.async_fire(EVENT_NEW_RESTRICTION, base | {"entry_id": entry.entry_id, "location": "Koti", "dist_km": 4.2})
    # Too far, and another location.
    hass.bus.async_fire(EVENT_NEW_RESTRICTION, base | {"entry_id": entry.entry_id, "location": "Koti", "dist_km": 40})
    hass.bus.async_fire(EVENT_NEW_RESTRICTION, base | {"entry_id": other.entry_id, "location": "Mökki", "dist_km": 1})
    await hass.async_block_till_done()
    assert len(events) == 1
    assert "EFR1916" in events[0].data["message"]
    assert "alkaa pian" in events[0].data["message"]


HELI = {
    "hex": "4601d3",
    "callsign": "FHM10",
    "registration": "OH-HVJ",
    "type": "EC45",
    "description": "AIRBUS HELICOPTERS H-145",
    "kind": "helicopter",
    "altitude_m": 366,
    "distance_km": 2.43,
    "squawk": "7000",
    "emergency": False,
    "route": None,
}


async def aircraft_setup(hass: HomeAssistant, **inputs: Any):
    entry = MockConfigEntry(domain=DOMAIN, title="Koti")
    entry.add_to_hass(hass)
    other = MockConfigEntry(domain=DOMAIN, title="Mökki")
    other.add_to_hass(hass)
    device = dr.async_get(hass).async_get_or_create(
        config_entry_id=entry.entry_id, identifiers={(DOMAIN, entry.entry_id)}
    )
    events = await start(hass, "aircraft_nearby.yaml", locations=[device.id], **inputs)
    return entry, other, events


async def test_aircraft_nearby_helicopter(hass: HomeAssistant) -> None:
    entry, _other, events = await aircraft_setup(hass)
    hass.bus.async_fire(EVENT_AIRCRAFT_NEARBY, HELI | {"entry_id": entry.entry_id, "location": "Koti"})
    await hass.async_block_till_done()
    assert len(events) == 1
    msg = events[0].data["message"]
    assert "FHM10 (AIRBUS HELICOPTERS H-145), 370 m" in msg
    assert "2.4 km Koti-sijainnista" in msg
    assert events[0].data["tag"] == "fi-airspace-aircraft-4601d3"


@pytest.mark.parametrize(
    "change",
    [
        {"kind": "plane"},
        {"distance_km": 8.0},
        {"altitude_m": 3000},
        {"altitude_m": None},
    ],
    ids=["airliner", "too_far", "too_high", "no_altitude"],
)
async def test_aircraft_nearby_quiet(hass: HomeAssistant, change: dict[str, Any]) -> None:
    entry, other, events = await aircraft_setup(hass)
    hass.bus.async_fire(EVENT_AIRCRAFT_NEARBY, HELI | change | {"entry_id": entry.entry_id, "location": "Koti"})
    # Another location is not followed.
    hass.bus.async_fire(EVENT_AIRCRAFT_NEARBY, HELI | {"entry_id": other.entry_id, "location": "Mökki"})
    await hass.async_block_till_done()
    assert events == []


async def test_aircraft_nearby_emergency_and_route(hass: HomeAssistant) -> None:
    entry, _other, events = await aircraft_setup(hass, kinds=[])
    route = {"codes": "EFHK–ESSA", "airports": []}
    data = HELI | {"entry_id": entry.entry_id, "location": "Koti", "kind": "plane", "callsign": "FIN803"}
    hass.bus.async_fire(EVENT_AIRCRAFT_NEARBY, data | {"hex": "461f2a", "route": route})
    # An emergency far and high still notifies.
    hass.bus.async_fire(
        EVENT_AIRCRAFT_NEARBY,
        data
        | {
            "hex": "461f2b",
            "callsign": "FIN9",
            "squawk": "7700",
            "emergency": True,
            "distance_km": 30,
            "altitude_m": 9000,
        },
    )
    await hass.async_block_till_done()
    assert len(events) == 2
    assert "reitti EFHK–ESSA" in events[0].data["message"]
    assert events[1].data["message"].startswith("HÄTÄ 7700: FIN9")


async def test_aircraft_nearby_emergency_off(hass: HomeAssistant) -> None:
    entry, _other, events = await aircraft_setup(hass, always_emergency=False)
    hass.bus.async_fire(
        EVENT_AIRCRAFT_NEARBY,
        HELI | {"entry_id": entry.entry_id, "location": "Koti", "emergency": True, "squawk": "7700", "distance_km": 30},
    )
    await hass.async_block_till_done()
    assert events == []


OWL = {
    "species": "huuhkaja",
    "scientific_name": "Bubo bubo",
    "names": ["huuhkaja", "berguv", "Eurasian Eagle-Owl", "Bubo bubo"],
    "taxon": "MX.29038",
    "count": 1,
    "date": "2026-12-20",
    "distance_km": 3.24,
    "municipality": "Espoo",
    "observations": 1,
}


async def bird_setup(hass: HomeAssistant, **inputs: Any):
    entry = MockConfigEntry(domain=DOMAIN, title="Koti")
    entry.add_to_hass(hass)
    device = dr.async_get(hass).async_get_or_create(
        config_entry_id=entry.entry_id, identifiers={(DOMAIN, entry.entry_id)}
    )
    events = await start(hass, "bird_species.yaml", locations=[device.id], **inputs)
    return entry, events


async def test_bird_species_any(hass: HomeAssistant) -> None:
    entry, events = await bird_setup(hass)
    hass.bus.async_fire(EVENT_BIRD_SPECIES, OWL | {"entry_id": entry.entry_id, "location": "Koti"})
    await hass.async_block_till_done()
    assert len(events) == 1
    assert events[0].data["message"] == "huuhkaja (Bubo bubo), 1 yks., 3.2 km Koti-sijainnista (Espoo), 2026-12-20."
    assert events[0].data["url"] == "https://laji.fi/taxon/MX.29038"


@pytest.mark.parametrize("wanted", [["Berguv"], ["bubo bubo"], [" Huuhkaja "], ["eurasian eagle-owl"]])
async def test_bird_species_by_any_name(hass: HomeAssistant, wanted: list[str]) -> None:
    entry, events = await bird_setup(hass, species=wanted)
    hass.bus.async_fire(EVENT_BIRD_SPECIES, OWL | {"entry_id": entry.entry_id, "location": "Koti"})
    await hass.async_block_till_done()
    assert len(events) == 1


@pytest.mark.parametrize("change", [{"distance_km": 30}, {"entry_id": "other"}], ids=["too_far", "other_location"])
async def test_bird_species_quiet(hass: HomeAssistant, change: dict[str, Any]) -> None:
    entry, events = await bird_setup(hass)
    hass.bus.async_fire(EVENT_BIRD_SPECIES, OWL | {"entry_id": entry.entry_id, "location": "Koti"} | change)
    await hass.async_block_till_done()
    assert events == []


async def test_bird_species_not_wanted(hass: HomeAssistant) -> None:
    entry, events = await bird_setup(hass, species=["merikotka"])
    hass.bus.async_fire(EVENT_BIRD_SPECIES, OWL | {"entry_id": entry.entry_id, "location": "Koti"})
    await hass.async_block_till_done()
    assert events == []


FLIGHT = {
    "id": "1001",
    "change": "new",
    "status": "announced",
    "active": False,
    "start": "2026-12-24T10:00:00+00:00",
    "end": "2026-12-24T11:30:00+00:00",
    "altitude_m": 120,
    "reason": "Aerial Filming",
    "distance_km": 2.43,
    "location": "Koti",
}


@pytest.mark.parametrize(
    ("inputs", "change", "count"),
    [
        ({}, {}, 1),
        ({}, {"change": "started", "active": True}, 1),
        ({"when": "new"}, {"change": "started", "active": True}, 0),
        ({"when": "started"}, {}, 0),
        ({"when": "started"}, {"active": True}, 1),
        ({"max_distance": 2}, {}, 0),
        ({}, {"entry_id": "other"}, 0),
    ],
)
async def test_drone_flight(hass: HomeAssistant, inputs: dict, change: dict, count: int) -> None:
    await hass.config.async_set_time_zone("Europe/Helsinki")
    entry = MockConfigEntry(domain=DOMAIN, title="Koti")
    entry.add_to_hass(hass)
    device = dr.async_get(hass).async_get_or_create(
        config_entry_id=entry.entry_id, identifiers={(DOMAIN, entry.entry_id)}
    )
    events = await start(hass, "drone_flight.yaml", locations=[device.id], **inputs)
    hass.bus.async_fire(EVENT_DRONE_FLIGHT, FLIGHT | {"entry_id": entry.entry_id} | change)
    await hass.async_block_till_done()
    assert len(events) == count
    if not change and count:
        assert events[0].data["message"] == (
            "Uusi lennätysilmoitus: Aerial Filming, 24.12. 12:00–13:30, enintään 120 m maasta, 2.4 km (Koti)."
        )
