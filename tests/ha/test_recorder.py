"""What the recorder would store: the long lists the card reads stay out of the database."""

from __future__ import annotations

from homeassistant.components.recorder.db_schema import MAX_STATE_ATTRS_BYTES
from homeassistant.core import HomeAssistant
from homeassistant.helpers.json import json_bytes

from custom_components.fi_airspace.const import CONF_BIRDS, CONF_DRONE_FLIGHTS, CONF_LAJI_TOKEN

from .conftest import EFHK
from .test_drone_flights import Sky
from .test_setup import make_entry, setup

# Read by the card or shown in the details, too long or too short-lived for the history.
NOT_RECORDED = {
    "drone_flights": {"flights", "listed", "center", "radius_km"},
    "active_zones_count": {"zones", "listed"},
    "notams_count": {"notams"},
    "geojson": {"geojson"},
    "aircraft_count": {"aircraft", "listed", "center", "radius_km", "source"},
    "nearest_aircraft": {"route", "lat", "lon", "track", "bearing", "hex"},
    "bird_observations": {"species", "observations", "listed", "days", "center", "radius_km"},
    "latest_bird": {"id", "taxon", "lat", "lon", "bearing", "accuracy_m", "license"},
}
STILL_RECORDED = {
    "drone_flights": {"active"},
    "status": {"reason", "color_code", "valid_until"},
    "aircraft_count": {"helicopters"},
    "nearest_aircraft": {"kind", "altitude_m", "distance_km"},
    "bird_observations": {"species_count"},
    "latest_bird": {"species", "date", "distance_km"},
}


async def test_long_attributes_stay_out_of_the_recorder(hass: HomeAssistant, sources, at_time) -> None:
    Sky(sources)
    await setup(hass, make_entry(EFHK, **{CONF_BIRDS: True, CONF_LAJI_TOKEN: "token", CONF_DRONE_FLIGHTS: True}))
    states = {s.entity_id.partition("fi_airspace_")[2]: s for s in hass.states.async_all("sensor")}
    recorded = {
        key: {k: v for k, v in state.attributes.items() if k not in state.state_info["unrecorded_attributes"]}
        for key, state in states.items()
    }
    for key, names in NOT_RECORDED.items():
        assert names <= states[key].attributes.keys(), key  # the card still gets them
        assert not names & recorded[key].keys(), key
    for key, names in STILL_RECORDED.items():
        assert names <= recorded[key].keys(), key
    for key, attributes in recorded.items():
        assert len(json_bytes(attributes)) < MAX_STATE_ATTRS_BYTES, key
