"""Sources that hang, fail or answer in a new shape: nothing else waits for them or stops with them."""

from __future__ import annotations

import asyncio
from datetime import timedelta
import time

from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import STATE_UNAVAILABLE
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.util import dt as dt_util
import pytest
from pytest_homeassistant_custom_component.common import async_capture_events
from pytest_homeassistant_custom_component.test_util.aiohttp import AiohttpClientMockResponse

from custom_components import fi_airspace
from custom_components.fi_airspace import aircraft_coordinator, hub as hub_module
from custom_components.fi_airspace.adapters import adsb, ais_notam, fintraffic_sky
from custom_components.fi_airspace.adapters.ais.polling import BULLETIN_URL, ENR_5_1_URL
from custom_components.fi_airspace.adapters.traficom_uas import URL as UAS_URL
from custom_components.fi_airspace.const import BIRD_INTERVAL, BIRD_RETRY_INTERVAL, EVENT_NEW_RESTRICTION

from ..conftest import FIXTURES
from .conftest import ADSBFI, EFHK, LAJI_UNITS, TURKU_AREA
from .test_setup import make_entry, setup

COUNT = "sensor.fi_airspace_aircraft_count"
STATUS = "sensor.fi_airspace_status"
ROUTE_FILE = f"{adsb.STANDING_DATA}/routes/schema-01/F/FIN-all.csv"


class Gate:
    """An address that answers only once opened."""

    def __init__(self, body: bytes) -> None:
        self.body = body
        self.opened = asyncio.Event()
        self.calls = 0

    async def __call__(self, method, url, data):
        self.calls += 1
        await self.opened.wait()
        return AiohttpClientMockResponse(method, url, response=self.body)


def replace(mock, url, **kwargs) -> None:
    """A new answer for one address, before the ones already there."""
    mock.get(url, **kwargs)
    mock._mocks.insert(0, mock._mocks.pop())


@pytest.fixture(autouse=True)
def short_patience(monkeypatch) -> None:
    monkeypatch.setattr(fi_airspace, "SETUP_PATIENCE_S", 0.1)
    monkeypatch.setattr(hub_module, "SOURCE_PATIENCE_S", 0.1)
    monkeypatch.setattr(aircraft_coordinator, "ROUTE_PATIENCE_S", 0.05)


def routes(hass: HomeAssistant) -> dict[str, bool]:
    return {a["callsign"]: a["route"] is not None for a in hass.states.get(COUNT).attributes["aircraft"]}


async def test_positions_do_not_wait_for_routes(hass: HomeAssistant, sources) -> None:
    gate = Gate((FIXTURES / "standing_data" / "FIN-all.csv").read_bytes())
    replace(sources, ROUTE_FILE, side_effect=gate)
    entry = make_entry(EFHK)
    await setup(hass, entry)
    assert hass.states.get(COUNT).state == "2"
    assert routes(hass)["FIN145"] is False
    # Further updates go on, and do not ask for the same file again.
    await asyncio.wait_for(entry.runtime_data.aircraft.async_refresh(), 1)
    assert entry.runtime_data.aircraft.last_update_success
    assert gate.calls == 1
    gate.opened.set()
    await hass.async_block_till_done(wait_background_tasks=True)
    assert routes(hass)["FIN145"] is True


async def test_failed_routes_pause_for_every_location(hass: HomeAssistant, sources) -> None:
    replace(sources, ROUTE_FILE, exc=TimeoutError())
    first, second = make_entry(EFHK), make_entry((60.33, 24.97), title="Mökki")
    await setup(hass, first)
    await setup(hass, second)
    await first.runtime_data.aircraft.async_refresh()
    assert hass.states.get(COUNT).state == "2"
    assert sum(str(call[1]) == ROUTE_FILE for call in sources.mock_calls) == 1


async def test_unreadable_route_file_does_not_stop_aircraft(hass: HomeAssistant, sources) -> None:
    replace(sources, ROUTE_FILE, content=b"\xff\xfe\xff")
    await setup(hass, make_entry(EFHK))
    assert hass.states.get(COUNT).state == "2"


async def test_setup_does_not_wait_for_slow_aircraft(hass: HomeAssistant, sources) -> None:
    gate = Gate((FIXTURES / "adsbfi_v3.json").read_bytes())
    replace(sources, ADSBFI, side_effect=gate)
    entry = make_entry(EFHK)
    await asyncio.wait_for(setup(hass, entry), 5)
    assert entry.state is ConfigEntryState.LOADED
    assert hass.states.get(STATUS).state != STATE_UNAVAILABLE
    gate.opened.set()
    await hass.async_block_till_done(wait_background_tasks=True)
    assert hass.states.get(COUNT).state == "2"


async def test_unloading_stops_a_slow_fetch(hass: HomeAssistant, sources) -> None:
    replace(sources, ADSBFI, side_effect=Gate(b""))
    entry = make_entry(EFHK)
    await setup(hass, entry)
    hub = entry.runtime_data.hub
    replace(sources, BULLETIN_URL, side_effect=Gate(b""))
    hub.sources["ais"].fetched = None
    await entry.runtime_data.async_refresh()
    assert hub._tasks
    assert await hass.config_entries.async_unload(entry.entry_id)
    await asyncio.wait_for(hass.async_block_till_done(wait_background_tasks=True), 5)
    assert not hub._tasks


async def test_slow_source_does_not_hold_up_a_location(hass: HomeAssistant, sources) -> None:
    entry = make_entry(TURKU_AREA, aircraft_source="off")
    await setup(hass, entry)
    hub = entry.runtime_data.hub
    gate = Gate((FIXTURES / "efinen.htm").read_bytes())
    replace(sources, BULLETIN_URL, side_effect=gate)
    hub.sources["ais"].fetched = None
    before = entry.runtime_data.data.updated
    await asyncio.wait_for(entry.runtime_data.async_refresh(), 2)
    assert entry.runtime_data.last_update_success
    assert entry.runtime_data.data.updated > before
    gate.opened.set()
    await hass.async_block_till_done(wait_background_tasks=True)
    assert hub.sources["ais"].fetched is not None


async def test_source_in_a_new_shape_leaves_the_other(hass: HomeAssistant, sources) -> None:
    replace(sources, UAS_URL, text='{"features": [42]}', headers={"ETag": '"new"'})
    entry = make_entry(TURKU_AREA, aircraft_source="off")
    await setup(hass, entry)
    assert entry.state is ConfigEntryState.LOADED
    hub = entry.runtime_data.hub
    assert hub.status(["ais", "traficom_uas"]) == {"ais": "ok", "traficom_uas": "error"}
    # Asked for whole again: a 304 would hide that the page was never understood.
    assert hub.sources["traficom_uas"].adapter.etag is None


async def test_waiting_locations_do_not_repeat_a_failure(hass: HomeAssistant, sources) -> None:
    entry = make_entry(TURKU_AREA, aircraft_source="off")
    await setup(hass, entry)
    hub = entry.runtime_data.hub
    calls = 0

    async def fail(method, url, data):
        nonlocal calls
        calls += 1
        await asyncio.sleep(0.02)
        raise TimeoutError

    replace(sources, UAS_URL, side_effect=fail)
    hub.sources["traficom_uas"].fetched = None
    await asyncio.gather(*(hub.async_refresh() for _ in range(3)))
    assert calls == 1
    await hub.async_refresh()
    assert calls == 2


async def test_waiting_locations_do_not_repeat_failed_drone_flights(hass: HomeAssistant, aioclient_mock) -> None:
    async def fail(method, url, data):
        await asyncio.sleep(0.02)
        raise TimeoutError

    aioclient_mock.get(fintraffic_sky.PAGE_URL, side_effect=fail)
    client = fintraffic_sky.SkyClient(hass, async_get_clientsession(hass))
    now = dt_util.utcnow()
    results = await asyncio.gather(*(client.async_flights(now) for _ in range(3)), return_exceptions=True)
    assert all(isinstance(r, TimeoutError | ValueError) for r in results)
    assert len(aioclient_mock.mock_calls) == 1


async def test_slow_aip_pages_share_one_timeout(hass: HomeAssistant, sources, monkeypatch) -> None:
    monkeypatch.setattr(ais_notam, "REQUEST_TIMEOUT", 0.2)
    replace(sources, "https://www.ais.fi/slow", side_effect=Gate(b""))
    entry = make_entry(TURKU_AREA, aircraft_source="off")
    await setup(hass, entry)
    adapter = entry.runtime_data.hub.sources["ais"].adapter
    started = time.monotonic()
    pages = await adapter._get_all(["https://www.ais.fi/slow"] * 12 + [ENR_5_1_URL])
    assert time.monotonic() - started < 1
    assert len(pages) == 13
    assert all(isinstance(page, Exception) for page in pages)


async def test_birds_are_tried_again_soon(hass: HomeAssistant, sources) -> None:
    replace(sources, LAJI_UNITS, status=503)
    entry = make_entry((60.17, 24.94), aircraft_source="off", birds=True, laji_token="x")
    await setup(hass, entry)
    birds = entry.runtime_data.birds
    assert birds.update_interval == BIRD_RETRY_INTERVAL
    replace(sources, LAJI_UNITS, content=(FIXTURES / "laji_birds.json").read_bytes())
    await birds.async_refresh()
    assert birds.last_update_success
    assert birds.update_interval == BIRD_INTERVAL


async def test_no_false_news_when_ais_comes_back(hass: HomeAssistant, sources, at_time) -> None:
    events = async_capture_events(hass, EVENT_NEW_RESTRICTION)
    replace(sources, BULLETIN_URL, status=503)
    entry = make_entry(TURKU_AREA, aircraft_source="off")
    await setup(hass, entry)
    replace(sources, BULLETIN_URL, content=(FIXTURES / "efinen.htm").read_bytes())
    at_time.tick(timedelta(minutes=5))
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done(wait_background_tasks=True)
    assert hass.states.get(STATUS).state == "restricted"
    assert events == []
