"""Aircraft inside Home Assistant: sensors, routes, trails, events, receiver, errors and options."""

from __future__ import annotations

import asyncio
from datetime import timedelta
import json

from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import STATE_UNAVAILABLE
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import async_capture_events, async_fire_time_changed
from pytest_homeassistant_custom_component.test_util.aiohttp import AiohttpClientMockResponse

from custom_components.fi_airspace.adapters import adsb
from custom_components.fi_airspace.const import (
    CONF_AIRCRAFT_SOURCE,
    CONF_RECEIVER_URL,
    EVENT_AIRCRAFT_NEARBY,
)
from custom_components.fi_airspace.diagnostics import async_get_config_entry_diagnostics

from ..conftest import FIXTURES
from .conftest import ADSBFI, BULLETIN_URL, EFHK, ENR_5_1_URL, UAS_URL
from .test_setup import make_entry, setup

COUNT = "sensor.fi_airspace_aircraft_count"
NEAREST = "sensor.fi_airspace_nearest_aircraft"
RECEIVER = "http://192.168.1.20:8080/data/aircraft.json"


async def test_aircraft_near_the_airport(hass: HomeAssistant, sources, at_time) -> None:
    entry = make_entry(EFHK)
    await setup(hass, entry)
    count = hass.states.get(COUNT)
    assert count.state == "2"
    assert count.attributes["helicopters"] == 1
    assert count.attributes["attribution"].startswith("adsb.fi")
    heli, fin = count.attributes["aircraft"]
    assert heli["callsign"] == "FHM10" and heli["kind"] == "helicopter"
    assert heli["route"] is None  # FHM is not in the standing data
    assert fin["callsign"] == "FIN145"
    assert fin["route"]["codes"] == "EFHK–VTBS–YMML"
    assert [a["iata"] for a in fin["route"]["airports"]] == ["HEL", "BKK", "MEL"]
    assert [a["country"] for a in fin["route"]["airports"]] == ["FI", "TH", "AU"]
    assert heli["country"] == fin["country"] == "FI"
    assert fin["trail"] == [[fin["lat"], fin["lon"], fin["altitude_m"]]]
    nearest = hass.states.get(NEAREST)
    assert nearest.state == "FHM10"
    assert nearest.attributes["kind"] == "helicopter"
    assert "trail" not in nearest.attributes
    # The adsb.fi request asks for the radius in nautical miles.
    assert any(ADSBFI.match(str(url)) and str(url).endswith("/dist/9") for _, url, *_ in sources.mock_calls)


async def test_trails_and_nearby_events(hass: HomeAssistant, sources, at_time) -> None:
    await setup(hass, make_entry(EFHK))
    events = async_capture_events(hass, EVENT_AIRCRAFT_NEARBY)
    payload = json.loads((FIXTURES / "adsbfi_v3.json").read_text(encoding="utf-8"))
    heli = next(a for a in payload["ac"] if a["flight"].strip() == "FHM10")
    heli["lon"] += 0.01
    payload["ac"].append(
        {"hex": "460000", "flight": "OHXYZ", "r": "OH-XYZ", "t": "C172", "category": "A1", "alt_baro": 900}
        | {"lat": 60.33, "lon": 24.99, "gs": 90, "track": 10, "seen_pos": 1}
    )
    sources.clear_requests()
    sources.get(ADSBFI, text=json.dumps(payload))
    at_time.tick(timedelta(seconds=15))
    async_fire_time_changed(hass)
    await hass.async_block_till_done(wait_background_tasks=True)

    count = hass.states.get(COUNT)
    assert count.state == "3"
    trails = {a["callsign"]: a["trail"] for a in count.attributes["aircraft"]}
    assert len(trails["FHM10"]) == 2
    # Only the new aircraft is news; none were on the first update.
    assert [e.data["callsign"] for e in events] == ["OHXYZ"]
    assert events[0].data["location"] == "Koti"
    assert events[0].data["altitude_m"] == round(900 * 0.3048)
    assert "trail" not in events[0].data


async def test_failure_makes_only_aircraft_unavailable(hass: HomeAssistant, sources, at_time) -> None:
    entry = make_entry(EFHK)
    await setup(hass, entry)
    sources.clear_requests()
    sources.get(ADSBFI, status=429)
    at_time.tick(timedelta(seconds=15))
    async_fire_time_changed(hass)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert hass.states.get(COUNT).state == STATE_UNAVAILABLE
    assert entry.state is ConfigEntryState.LOADED


async def test_one_rejected_request_is_tried_again(hass: HomeAssistant, sources, at_time) -> None:
    await setup(hass, make_entry(EFHK))
    payload = (FIXTURES / "adsbfi_v3.json").read_bytes()
    statuses = [429, 200]

    async def answer(method, url, data):
        return AiohttpClientMockResponse(method, url, status=statuses.pop(0), response=payload)

    sources.clear_requests()
    sources.get(ADSBFI, side_effect=answer)
    at_time.tick(timedelta(seconds=15))
    async_fire_time_changed(hass)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert statuses == []
    assert hass.states.get(COUNT).state == "2"


async def test_a_rejected_request_is_tried_again_only_once(hass: HomeAssistant, sources, at_time) -> None:
    await setup(hass, make_entry(EFHK))
    for status, requests in ((429, 2), (503, 1)):
        sources.clear_requests()
        sources.get(ADSBFI, status=status)
        at_time.tick(timedelta(seconds=15))
        async_fire_time_changed(hass)
        await hass.async_block_till_done(wait_background_tasks=True)
        assert sum(1 for _, url, *_ in sources.mock_calls if ADSBFI.match(str(url))) == requests
        assert hass.states.get(COUNT).state == STATE_UNAVAILABLE


async def test_locations_take_turns(monkeypatch) -> None:
    """Three locations asking at the same moment are sent three seconds apart."""
    monkeypatch.setattr(adsb, "ADSBFI_SPACING_S", 3.0)
    now = 100.0
    sent = []

    async def sleep(seconds: float) -> None:
        nonlocal now
        now += seconds

    monkeypatch.setattr(adsb.time, "monotonic", lambda: now)
    monkeypatch.setattr(adsb.asyncio, "sleep", sleep)
    limiter = adsb.AdsbFiLimiter()

    async def location() -> None:
        await limiter.wait()
        sent.append(now)

    await asyncio.gather(location(), location(), location())
    assert sent == [100.0, 103.0, 106.0]


async def test_setup_survives_aircraft_down(hass: HomeAssistant, sources, at_time) -> None:
    sources.clear_requests()
    sources.get(ADSBFI, exc=TimeoutError())
    sources.get(UAS_URL, text=(FIXTURES / "uas_reservations.json").read_text(encoding="utf-8"))
    sources.get(BULLETIN_URL, content=(FIXTURES / "efinen.htm").read_bytes())
    sources.get(ENR_5_1_URL, status=503)
    entry = make_entry(EFHK)
    await setup(hass, entry)
    assert entry.state is ConfigEntryState.LOADED
    assert hass.states.get(COUNT).state == STATE_UNAVAILABLE
    assert hass.states.get("sensor.fi_airspace_status").state != STATE_UNAVAILABLE


async def test_own_receiver(hass: HomeAssistant, sources, at_time) -> None:
    sources.get(RECEIVER, content=(FIXTURES / "receiver_aircraft.json").read_bytes())
    await setup(hass, make_entry(EFHK, **{CONF_AIRCRAFT_SOURCE: "receiver", CONF_RECEIVER_URL: RECEIVER}))
    count = hass.states.get(COUNT)
    assert count.state == "2"
    assert count.attributes["source"] == "receiver"
    assert count.attributes["attribution"].startswith("Oma")
    assert not any(ADSBFI.match(str(url)) for _, url, *_ in sources.mock_calls)


async def test_aircraft_off(hass: HomeAssistant, sources, at_time) -> None:
    entry = make_entry(EFHK, **{CONF_AIRCRAFT_SOURCE: "off"})
    await setup(hass, entry)
    assert hass.states.get(COUNT) is None
    ids = {e.unique_id for e in er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id)}
    assert len(ids) == 8
    assert not any(ADSBFI.match(str(url)) for _, url, *_ in sources.mock_calls)


async def test_receiver_without_address_is_off(hass: HomeAssistant, sources, at_time) -> None:
    await setup(hass, make_entry(EFHK, **{CONF_AIRCRAFT_SOURCE: "receiver", CONF_RECEIVER_URL: ""}))
    assert hass.states.get(COUNT) is None


async def test_diagnostics_show_no_aircraft_positions(hass: HomeAssistant, sources, at_time) -> None:
    entry = make_entry(EFHK, **{CONF_AIRCRAFT_SOURCE: "receiver", CONF_RECEIVER_URL: RECEIVER})
    sources.get(RECEIVER, content=(FIXTURES / "receiver_aircraft.json").read_bytes())
    await setup(hass, entry)
    diag = await async_get_config_entry_diagnostics(hass, entry)
    assert diag["aircraft"]["aircraft"] == 2
    assert diag["aircraft"]["with_route"] == 1
    assert diag["settings"]["receiver_configured"] is True
    text = json.dumps(diag)
    for secret in ("192.168.1.20", "60.3", "24.9", "FHM10", "FIN145", "OH-HVJ"):
        assert secret not in text
