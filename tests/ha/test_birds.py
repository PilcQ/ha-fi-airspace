"""Bird observations inside Home Assistant: sensors, new species events, errors, options and diagnostics."""

from __future__ import annotations

from datetime import timedelta
import json

from homeassistant.config_entries import SOURCE_USER, ConfigEntryState
from homeassistant.const import STATE_UNAVAILABLE
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from pytest_homeassistant_custom_component.common import async_capture_events, async_fire_time_changed

from custom_components.fi_airspace.const import DOMAIN, EVENT_BIRD_SPECIES
from custom_components.fi_airspace.diagnostics import async_get_config_entry_diagnostics

from ..conftest import FIXTURES
from .conftest import LAJI_UNITS, LAJI_USER
from .test_config_flow import FORM, _no_setup
from .test_setup import make_entry, setup

HELSINKI = (60.17, 24.94)
TOKEN = "test-token-123"
OBSERVATIONS = "sensor.fi_airspace_bird_observations"
LATEST = "sensor.fi_airspace_latest_bird"
BIRDS = {"radius": 10.0, "birds": True, "laji_token": TOKEN, "bird_days": 7, "aircraft_source": "off"}


async def test_bird_sensors(hass: HomeAssistant, sources, at_time) -> None:
    hass.config.language = "fi"
    entry = make_entry(HELSINKI, **BIRDS)
    await setup(hass, entry)
    state = hass.states.get(OBSERVATIONS)
    assert state.state == "59"
    assert state.attributes["species_count"] == 21
    assert state.attributes["species"][0]["species"] == "mustarastas"
    assert state.attributes["observations"][0]["species"] == "varpunen"
    assert state.attributes["days"] == 7
    assert state.attributes["attribution"].startswith("Lintuhavainnot: laji.fi")
    latest = hass.states.get(LATEST)
    assert latest.state == "varpunen"
    assert latest.attributes["municipality"] == "Helsinki"
    # The token goes in the header, never in the address.
    call = next(c for c in sources.mock_calls if LAJI_UNITS.match(str(c[1])))
    assert TOKEN not in str(call[1])
    assert call[3]["Authorization"] == f"Bearer {TOKEN}"
    assert "time=-6/0" in str(call[1])


async def test_names_follow_the_language(hass: HomeAssistant, sources, at_time) -> None:
    hass.config.language = "en"
    await setup(hass, make_entry(HELSINKI, **BIRDS))
    assert hass.states.get(LATEST).state == "House Sparrow"


async def test_new_species_event(hass: HomeAssistant, sources, at_time) -> None:
    await setup(hass, make_entry(HELSINKI, **BIRDS))
    events = async_capture_events(hass, EVENT_BIRD_SPECIES)
    payload = json.loads((FIXTURES / "laji_birds.json").read_text(encoding="utf-8"))
    owl = json.loads(json.dumps(payload["results"][0]))
    owl["unit"]["unitId"] = "http://tun.fi/JX.1#1"
    owl["unit"]["linkings"]["taxon"] = {
        "qname": "MX.29038",
        "scientificName": "Bubo bubo",
        "vernacularName": {"fi": "huuhkaja", "sv": "berguv", "en": "Eurasian Eagle-Owl"},
    }
    payload["results"].insert(0, owl)
    sources.clear_requests()
    sources.get(LAJI_UNITS, text=json.dumps(payload))
    at_time.tick(timedelta(minutes=30))
    async_fire_time_changed(hass)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert hass.states.get(OBSERVATIONS).state == "60"
    assert [e.data["scientific_name"] for e in events] == ["Bubo bubo"]
    assert events[0].data["location"] == "Koti"
    assert events[0].data["observations"] == 1
    assert events[0].data["names"] == ["huuhkaja", "berguv", "Eurasian Eagle-Owl", "Bubo bubo"]


async def test_refused_token_makes_only_birds_unavailable(hass: HomeAssistant, sources, at_time) -> None:
    sources.clear_requests()
    sources.get(LAJI_UNITS, status=403)
    entry = make_entry(HELSINKI, **BIRDS)
    # The other sources are needed again after clearing.
    from .conftest import BULLETIN_URL, ENR_5_1_URL, UAS_URL

    sources.get(UAS_URL, text=(FIXTURES / "uas_reservations.json").read_text(encoding="utf-8"))
    sources.get(BULLETIN_URL, content=(FIXTURES / "efinen.htm").read_bytes())
    sources.get(ENR_5_1_URL, status=503)
    await setup(hass, entry)
    assert entry.state is ConfigEntryState.LOADED
    assert hass.states.get(OBSERVATIONS).state == STATE_UNAVAILABLE
    assert hass.states.get("sensor.fi_airspace_status").state != STATE_UNAVAILABLE
    diag = await async_get_config_entry_diagnostics(hass, entry)
    assert diag["birds"]["token_refused"] is True


async def test_birds_off_without_token(hass: HomeAssistant, sources, at_time) -> None:
    await setup(hass, make_entry(HELSINKI, **(BIRDS | {"laji_token": ""})))
    assert hass.states.get(OBSERVATIONS) is None
    await setup(hass, make_entry((60.45, 22.27), title="Mökki", **(BIRDS | {"birds": False})))
    assert hass.states.get("sensor.fi_airspace_mokki_bird_observations") is None


async def test_diagnostics_keep_token_and_birds_private(hass: HomeAssistant, sources, at_time) -> None:
    entry = make_entry(HELSINKI, **BIRDS)
    await setup(hass, entry)
    diag = await async_get_config_entry_diagnostics(hass, entry)
    text = json.dumps(diag)
    assert TOKEN not in text
    assert "varpunen" not in text and "60.24" not in text
    assert diag["birds"] == {
        "last_update_success": True,
        "failures": 0,
        "token_refused": False,
        "observations": 59,
        "species": 21,
    }
    assert diag["settings"]["birds"] is True


async def test_flow_checks_the_token(hass: HomeAssistant, aioclient_mock) -> None:
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    result = await hass.config_entries.flow.async_configure(result["flow_id"], FORM | {"birds": True})
    assert result["errors"] == {"laji_token": "token_required"}

    aioclient_mock.get(LAJI_USER, status=401)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], FORM | {"birds": True, "laji_token": "wrong"}
    )
    assert result["errors"] == {"laji_token": "invalid_token"}

    aioclient_mock.clear_requests()
    aioclient_mock.get(LAJI_USER, json={"email": "x"})
    with _no_setup():
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], FORM | {"birds": True, "laji_token": f" {TOKEN} ", "bird_days": 3}
        )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["options"]["laji_token"] == TOKEN
    assert result["options"]["bird_days"] == 3
    # The check sends no location.
    assert all("60." not in str(c[1]) and "61." not in str(c[1]) for c in aioclient_mock.mock_calls)


async def test_flow_cannot_connect(hass: HomeAssistant, aioclient_mock) -> None:
    aioclient_mock.get(LAJI_USER, exc=TimeoutError)
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], FORM | {"birds": True, "laji_token": TOKEN}
    )
    assert result["errors"] == {"laji_token": "cannot_connect"}
