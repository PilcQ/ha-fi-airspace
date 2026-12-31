"""Announced drone flights inside Home Assistant: sensor, events, shared fetch, token, errors, options."""

from __future__ import annotations

from datetime import timedelta
import json

from homeassistant.config_entries import SOURCE_USER, ConfigEntryState
from homeassistant.const import STATE_OFF, STATE_ON, STATE_UNAVAILABLE
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
import pytest
from pytest_homeassistant_custom_component.common import async_capture_events, async_fire_time_changed
from pytest_homeassistant_custom_component.test_util.aiohttp import AiohttpClientMockResponse

from custom_components.fi_airspace.adapters.fintraffic_sky import FLIGHTS_URL, PAGE_URL
from custom_components.fi_airspace.const import DOMAIN, EVENT_DRONE_FLIGHT
from custom_components.fi_airspace.diagnostics import async_get_config_entry_diagnostics

from ..conftest import FIXTURES
from .test_config_flow import FORM, _no_setup
from .test_setup import make_entry, setup

HELSINKI = (60.17, 24.94)
SENSOR = "sensor.fi_airspace_drone_flights"
FLYING = "binary_sensor.fi_airspace_drone_flying"
ON = {"radius": 15.0, "drone_flights": True, "aircraft_source": "off"}
PAGE = b'<input name="__RequestVerificationToken" type="hidden" value="tok-1" />'


class Sky:
    """The page and its flights; answers only to the date format and token the real one takes."""

    def __init__(self, mock) -> None:
        self.flights = json.loads((FIXTURES / "sky_flights.json").read_text(encoding="utf-8"))
        self.refuse = 0
        self.status = 200
        self.posts: list[str] = []
        self.pages = 0
        mock.get(PAGE_URL, side_effect=self._page)
        mock.post(FLIGHTS_URL, side_effect=self._post)
        self.headers: dict[str, str] = {}
        self.mock = mock

    async def _page(self, method, url, data):
        self.pages += 1
        return AiohttpClientMockResponse(method, url, response=PAGE, cookies={"af": "cookie-1"})

    async def _post(self, method, url, data):
        self.posts.append(data["date"])
        headers = self.mock.mock_calls[-1][3]
        assert headers["RequestVerificationToken"] == "tok-1"
        assert headers["Cookie"] == "af=cookie-1"
        if self.refuse:
            self.refuse -= 1
            return AiohttpClientMockResponse(method, url, status=400)
        month, day, _ = data["date"].split("/")
        assert month == "12"
        found = [f for f in self.flights if f["date"].startswith(day)]
        return AiohttpClientMockResponse(method, url, status=self.status, json=found)


@pytest.fixture
def sky(sources) -> Sky:
    return Sky(sources)


async def later(hass: HomeAssistant, freezer) -> None:
    freezer.tick(timedelta(minutes=5, seconds=5))
    async_fire_time_changed(hass)
    await hass.async_block_till_done(wait_background_tasks=True)


async def test_sensor(hass: HomeAssistant, sky: Sky, at_time) -> None:
    await setup(hass, make_entry(HELSINKI, **ON))
    state = hass.states.get(SENSOR)
    assert state.state == "3"
    assert state.attributes["active"] == 1
    assert [f["id"] for f in state.attributes["flights"]] == ["1001", "1003", "1002"]
    assert state.attributes["attribution"].startswith("Droonilennot: Fintraffic Sky")
    assert sky.posts == ["12/23/2026", "12/24/2026", "12/25/2026"]
    assert "0400000001" not in str(state.attributes) and "TESTI" not in str(state.attributes)


async def test_flying(hass: HomeAssistant, sky: Sky, at_time) -> None:
    await setup(hass, make_entry(HELSINKI, **ON))
    state = hass.states.get(FLYING)
    assert state.state == STATE_ON
    assert state.attributes["count"] == 1
    assert state.attributes["nearest_km"] == pytest.approx(0.75, abs=0.05)
    assert [f["id"] for f in state.attributes["flights"]] == ["1001"]
    assert "0400000001" not in str(state.attributes)
    # The flight ends at 12:00; one that is only announced does not count.
    at_time.move_to("2026-12-24 12:01:00+00:00")
    await later(hass, at_time)
    state = hass.states.get(FLYING)
    assert state.state == STATE_OFF
    assert state.attributes["count"] == 0 and state.attributes["nearest_km"] is None


async def test_off_by_default(hass: HomeAssistant, sky: Sky, at_time) -> None:
    await setup(hass, make_entry(HELSINKI, aircraft_source="off"))
    assert hass.states.get(SENSOR) is None
    assert hass.states.get(FLYING) is None
    assert sky.pages == 0 and sky.posts == []


async def test_events_for_new_and_started(hass: HomeAssistant, sky: Sky, at_time) -> None:
    events = async_capture_events(hass, EVENT_DRONE_FLIGHT)
    await setup(hass, make_entry(HELSINKI, **ON))
    assert events == []
    sky.flights.append(sky.flights[0] | {"id": 2001, "status": "Provisional"})
    await later(hass, at_time)
    assert [(e.data["id"], e.data["change"], e.data["active"]) for e in events] == [("2001", "new", False)]
    sky.flights[-1]["status"] = "Activated"
    await later(hass, at_time)
    assert [(e.data["id"], e.data["change"]) for e in events[1:]] == [("2001", "started")]
    await later(hass, at_time)
    assert len(events) == 2
    assert events[0].data["location"] == "Koti"
    assert "0400000001" not in str([e.data for e in events])


async def test_two_locations_share_one_fetch(hass: HomeAssistant, sky: Sky, at_time) -> None:
    await setup(hass, make_entry(HELSINKI, **ON))
    await setup(hass, make_entry((65.84, 24.14), title="Tornio", **ON))
    assert hass.states.get("sensor.fi_airspace_tornio_drone_flights").state == "1"
    assert len(sky.posts) == 3
    await later(hass, at_time)
    assert len(sky.posts) == 6
    assert sky.pages == 1


async def test_expired_token_is_renewed(hass: HomeAssistant, sky: Sky, at_time) -> None:
    await setup(hass, make_entry(HELSINKI, **ON))
    sky.refuse = 1
    await later(hass, at_time)
    assert hass.states.get(SENSOR).state == "3"
    assert sky.pages == 2


@pytest.mark.parametrize("fault", [{"refuse": 99}, {"status": 503}])
async def test_failure_touches_only_its_own_sensor(hass: HomeAssistant, sky: Sky, at_time, fault, caplog) -> None:
    for key, value in fault.items():
        setattr(sky, key, value)
    entry = make_entry(HELSINKI, **ON)
    await setup(hass, entry)
    assert entry.state is ConfigEntryState.LOADED
    assert hass.states.get(SENSOR).state == STATE_UNAVAILABLE
    assert hass.states.get(FLYING).state == STATE_UNAVAILABLE
    assert hass.states.get("sensor.fi_airspace_status").state != STATE_UNAVAILABLE
    # Refused at once: no hammering.
    assert len(sky.posts) == 1
    sky.refuse, sky.status = 0, 200
    await later(hass, at_time)
    assert hass.states.get(SENSOR).state == "3"


async def test_diagnostics_have_counts_only(hass: HomeAssistant, sky: Sky, at_time) -> None:
    entry = make_entry(HELSINKI, **ON)
    await setup(hass, entry)
    diag = await async_get_config_entry_diagnostics(hass, entry)
    assert diag["drone_flights"] == {"last_update_success": True, "failures": 0, "flights": 3, "active": 1}
    assert "MINI" not in json.dumps(diag)


async def test_flow_option(hass: HomeAssistant) -> None:
    for choice in ({}, {"drone_flights": True}):
        result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
        place = FORM["location"] | {"latitude": 61.0 + len(choice)}
        with _no_setup():
            result = await hass.config_entries.flow.async_configure(
                result["flow_id"], FORM | choice | {"location": place}
            )
        assert result["type"] is FlowResultType.CREATE_ENTRY
        assert result["options"]["drone_flights"] is bool(choice)
