"""Setup, entities, options, reconfigure, errors and diagnostics inside Home Assistant."""

from __future__ import annotations

from datetime import timedelta

from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import CONF_LATITUDE, CONF_LONGITUDE, STATE_OFF, STATE_ON, STATE_UNAVAILABLE
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_fire_time_changed

from custom_components.fi_airspace.adapters.traficom_uas import URL as UAS_URL
from custom_components.fi_airspace.const import (
    CONF_ALTITUDE_BAND,
    CONF_RADIUS,
    CONF_SOURCES,
    CONF_ZONE_TYPES,
    DOMAIN,
    EVENT_NEW_RESTRICTION,
)

from .conftest import HELSINKI_PRISON, NOW, TURKU_AREA


def make_entry(point, title="Koti", **overrides) -> MockConfigEntry:
    options = {
        CONF_LATITUDE: point[0],
        CONF_LONGITUDE: point[1],
        CONF_RADIUS: 15.0,
        CONF_ZONE_TYPES: ["prohibited", "restricted", "danger", "uas", "new_areas"],
        CONF_ALTITUDE_BAND: "drone",
        CONF_SOURCES: ["ais", "traficom_uas"],
    } | overrides
    return MockConfigEntry(
        domain=DOMAIN, title=title, data={}, options=options, unique_id=f"{point[0]:.3f},{point[1]:.3f}"
    )


async def setup(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()


async def test_restricted_inside_new_notam_area(hass: HomeAssistant, sources, at_time) -> None:
    entry = make_entry(TURKU_AREA)
    await setup(hass, entry)
    assert entry.state is ConfigEntryState.LOADED

    assert hass.states.get("binary_sensor.fi_airspace_restricted_at_home").state == STATE_ON
    status = hass.states.get("sensor.fi_airspace_status")
    assert status.state == "restricted"
    assert status.attributes["color_code"] == "red"
    assert status.attributes["valid_until"] == (NOW + timedelta(hours=6)).isoformat()
    zones = hass.states.get("sensor.fi_airspace_active_zones_count")
    assert zones.state == "1"
    assert zones.attributes["zones"][0]["notams"] == ["A6890/26"]
    assert zones.attributes["zones"][0]["dist_km"] == 0.0
    notams = hass.states.get("sensor.fi_airspace_notams_count")
    assert notams.state == "1"
    assert notams.attributes["notams"][0]["id"] == "A6890/26"
    assert hass.states.get("sensor.fi_airspace_nearest_restriction_distance").state == "0.0"
    geo = hass.states.get("sensor.fi_airspace_geojson").attributes["geojson"]
    assert geo["type"] == "FeatureCollection"
    assert geo["features"][0]["geometry"]["type"] == "Polygon"
    updated = hass.states.get("sensor.fi_airspace_last_updated")
    assert updated.attributes["adapters_status"] == {"ais": "ok", "traficom_uas": "ok"}


async def test_prohibited_uas_zone(hass: HomeAssistant, sources, at_time) -> None:
    await setup(hass, make_entry(HELSINKI_PRISON))
    assert hass.states.get("sensor.fi_airspace_status").state == "restricted"
    attrs = hass.states.get("binary_sensor.fi_airspace_restricted_at_home").attributes
    assert attrs["active_restrictions"] == ["Helsingin vankila UAS"]
    assert attrs["source_triggers"] == ["traficom_uas"]
    assert attrs["severity"] == 3
    assert hass.states.get("sensor.fi_airspace_nearest_restriction").state == "Helsingin vankila UAS"


async def test_free_far_away(hass: HomeAssistant, sources, at_time) -> None:
    await setup(hass, make_entry((63.0, 27.0), radius=5.0))
    assert hass.states.get("sensor.fi_airspace_status").state == "free"
    assert hass.states.get("binary_sensor.fi_airspace_restricted_at_home").state == STATE_OFF
    assert hass.states.get("sensor.fi_airspace_active_zones_count").state == "0"
    assert hass.states.get("sensor.fi_airspace_nearest_restriction").state == "unknown"


async def test_caution_near_but_outside(hass: HomeAssistant, sources, at_time) -> None:
    # 2 km from the circle.
    await setup(hass, make_entry((60.47, 22.29)))
    assert hass.states.get("sensor.fi_airspace_status").state == "caution"
    assert hass.states.get("binary_sensor.fi_airspace_restricted_at_home").state == STATE_OFF


async def test_only_one_source(hass: HomeAssistant, sources, at_time) -> None:
    await setup(hass, make_entry(TURKU_AREA, sources=["traficom_uas"]))
    assert hass.states.get("sensor.fi_airspace_status").state == "free"
    assert hass.states.get("sensor.fi_airspace_last_updated").attributes["adapters_status"]["ais"] == "disabled"
    assert not any("ais.fi" in str(call[1]) for call in sources.mock_calls)


async def test_second_location_gets_its_own_entity_ids(hass: HomeAssistant, sources, at_time) -> None:
    await setup(hass, make_entry(TURKU_AREA))
    second = make_entry(HELSINKI_PRISON, title="Mökki")
    await setup(hass, second)
    assert hass.states.get("sensor.fi_airspace_mokki_status").state == "restricted"
    # The shared sources were fetched once.
    assert sum(str(call[1]) == UAS_URL for call in sources.mock_calls) == 1


async def test_unavailable_when_no_source_can_be_read(hass: HomeAssistant, aioclient_mock, at_time) -> None:
    from custom_components.fi_airspace.adapters.ais.polling import BULLETIN_URL

    aioclient_mock.get(UAS_URL, status=500)
    aioclient_mock.get(BULLETIN_URL, status=500)
    entry = make_entry(TURKU_AREA)
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.SETUP_RETRY


async def test_failing_source_keeps_last_result(hass: HomeAssistant, sources, at_time) -> None:
    await setup(hass, make_entry(TURKU_AREA))
    sources.clear_requests()
    from custom_components.fi_airspace.adapters.ais.polling import BULLETIN_URL

    sources.get(BULLETIN_URL, status=500)
    sources.get(UAS_URL, status=500)
    at_time.tick(timedelta(minutes=20))
    async_fire_time_changed(hass)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert hass.states.get("sensor.fi_airspace_status").state == "restricted"
    assert hass.states.get("sensor.fi_airspace_last_updated").attributes["adapters_status"]["ais"] == "stale"


async def test_zone_ends_and_status_clears(hass: HomeAssistant, sources, at_time) -> None:
    await setup(hass, make_entry(TURKU_AREA))
    at_time.move_to(NOW + timedelta(hours=7))
    async_fire_time_changed(hass)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert hass.states.get("binary_sensor.fi_airspace_restricted_at_home").state == STATE_OFF


async def test_new_restriction_event(hass: HomeAssistant, sources, freezer) -> None:
    # Before the area is listed (more than 24 h ahead) nothing is near.
    freezer.move_to(NOW - timedelta(days=2))
    events = []
    hass.bus.async_listen(EVENT_NEW_RESTRICTION, events.append)
    await setup(hass, make_entry(TURKU_AREA))
    assert events == []
    freezer.move_to(NOW - timedelta(hours=12))
    async_fire_time_changed(hass)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert len(events) == 1
    assert events[0].data["notams"] == ["A6890/26"]
    assert events[0].data["active"] is False


async def test_options_change_reloads(hass: HomeAssistant, sources, at_time) -> None:
    entry = make_entry(TURKU_AREA)
    await setup(hass, entry)
    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {
            "location": {"latitude": 63.0, "longitude": 27.0, "radius": 5000},
            CONF_ZONE_TYPES: ["uas"],
            CONF_ALTITUDE_BAND: "all",
            CONF_SOURCES: ["traficom_uas"],
        },
    )
    assert result["type"] == "create_entry"
    await hass.async_block_till_done()
    assert entry.options[CONF_RADIUS] == 5.0
    assert entry.unique_id == "63.000,27.000"
    assert hass.states.get("sensor.fi_airspace_status").state == "free"


async def test_unload(hass: HomeAssistant, sources, at_time) -> None:
    entry = make_entry(TURKU_AREA)
    await setup(hass, entry)
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.NOT_LOADED
    assert "hub" not in hass.data.get(DOMAIN, {})
    assert hass.states.get("sensor.fi_airspace_status").state == STATE_UNAVAILABLE


async def test_diagnostics_hide_the_location(hass: HomeAssistant, sources, at_time) -> None:
    from custom_components.fi_airspace.diagnostics import async_get_config_entry_diagnostics

    entry = make_entry(TURKU_AREA, title="Isoäidin talo")
    await setup(hass, entry)
    diag = await async_get_config_entry_diagnostics(hass, entry)
    text = str(diag)
    assert diag["view"]["status"] == "restricted"
    assert diag["sources"]["traficom_uas"]["zones"] == 8
    for secret in ("60.45", "22.27", "Isoäidin", "Isoaidin"):
        assert secret not in text


async def test_entities_have_stable_unique_ids(hass: HomeAssistant, sources, at_time) -> None:
    entry = make_entry(TURKU_AREA)
    await setup(hass, entry)
    registry = er.async_get(hass)
    ids = {e.unique_id for e in er.async_entries_for_config_entry(registry, entry.entry_id)}
    assert f"{entry.entry_id}_status" in ids
    assert len(ids) == 10
    assert f"{entry.entry_id}_aircraft_count" in ids


@pytest.mark.parametrize("band", ["drone", "low", "all"])
async def test_every_band_sets_up(hass: HomeAssistant, sources, at_time, band) -> None:
    await setup(hass, make_entry(TURKU_AREA, altitude_band=band))
    assert hass.states.get("sensor.fi_airspace_status").state == "restricted"
