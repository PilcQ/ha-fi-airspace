"""The config flow, reconfigure and their errors."""

from __future__ import annotations

from homeassistant.config_entries import SOURCE_USER
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.fi_airspace.const import CONF_ALTITUDE_BAND, CONF_RADIUS, CONF_SOURCES, CONF_ZONE_TYPES, DOMAIN

FORM = {
    "name": "Koti",
    "location": {"latitude": 61.4978, "longitude": 23.761, "radius": 20000},
    CONF_ZONE_TYPES: ["uas", "restricted"],
    CONF_ALTITUDE_BAND: "drone",
    CONF_SOURCES: ["ais", "traficom_uas"],
}


async def test_user_flow_creates_entry(hass: HomeAssistant) -> None:
    hass.config.latitude, hass.config.longitude = 61.5, 23.8
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    assert result["type"] is FlowResultType.FORM
    with _no_setup():
        result = await hass.config_entries.flow.async_configure(result["flow_id"], FORM)
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "Koti"
    assert result["options"][CONF_RADIUS] == 20.0
    assert result["result"].unique_id == "61.498,23.761"
    # Aircraft from adsb.fi unless chosen otherwise.
    assert result["options"]["aircraft_source"] == "adsbfi"


async def test_receiver_needs_an_address(hass: HomeAssistant) -> None:
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], FORM | {"aircraft_source": "receiver", "receiver_url": "192.168.1.20"}
    )
    assert result["errors"] == {"receiver_url": "invalid_receiver_url"}
    with _no_setup():
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            FORM | {"aircraft_source": "receiver", "receiver_url": " http://192.168.1.20:8080/data/aircraft.json "},
        )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["options"]["receiver_url"] == "http://192.168.1.20:8080/data/aircraft.json"


async def test_errors(hass: HomeAssistant) -> None:
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    bad = FORM | {
        "location": {"latitude": 40.0, "longitude": 3.0, "radius": 5000},
        CONF_ZONE_TYPES: [],
        CONF_SOURCES: [],
    }
    result = await hass.config_entries.flow.async_configure(result["flow_id"], bad)
    assert result["errors"] == {
        "location": "outside_finland",
        CONF_ZONE_TYPES: "no_zone_types",
        CONF_SOURCES: "no_sources",
    }
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], FORM | {"location": {"latitude": 61.5, "longitude": 23.8, "radius": 500}}
    )
    assert result["errors"] == {"location": "invalid_radius"}


async def test_same_place_twice_aborts(hass: HomeAssistant) -> None:
    MockConfigEntry(domain=DOMAIN, unique_id="61.498,23.761", options={}).add_to_hass(hass)
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    result = await hass.config_entries.flow.async_configure(result["flow_id"], FORM)
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"


async def test_reconfigure_moves_and_renames(hass: HomeAssistant) -> None:
    entry = MockConfigEntry(domain=DOMAIN, title="Koti", unique_id="61.498,23.761", options={})
    entry.add_to_hass(hass)
    result = await entry.start_reconfigure_flow(hass)
    assert result["type"] is FlowResultType.FORM
    with _no_setup():
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            FORM | {"name": "Mökki", "location": {"latitude": 62.0, "longitude": 25.0, "radius": 8000}},
        )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reconfigure_successful"
    assert entry.title == "Mökki"
    assert entry.unique_id == "62.000,25.000"
    assert entry.options[CONF_RADIUS] == 8.0


async def test_reconfigure_onto_another_place_aborts(hass: HomeAssistant) -> None:
    MockConfigEntry(domain=DOMAIN, unique_id="62.000,25.000", options={}).add_to_hass(hass)
    entry = MockConfigEntry(domain=DOMAIN, title="Koti", unique_id="61.498,23.761", options={})
    entry.add_to_hass(hass)
    result = await entry.start_reconfigure_flow(hass)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], FORM | {"location": {"latitude": 62.0, "longitude": 25.0, "radius": 8000}}
    )
    assert result["reason"] == "already_configured"


def _no_setup():
    from unittest.mock import patch

    return patch("custom_components.fi_airspace.async_setup_entry", return_value=True)
