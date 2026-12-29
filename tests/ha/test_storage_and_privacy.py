"""Storage is cleaned up, and error texts do not show where the user lives."""

from __future__ import annotations

from datetime import timedelta
from unittest.mock import MagicMock

import aiohttp
from homeassistant.core import HomeAssistant
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_fire_time_changed
from yarl import URL

from custom_components.fi_airspace import async_remove_entry
from custom_components.fi_airspace.const import DOMAIN, STORAGE_KEY, STORAGE_VERSION
from custom_components.fi_airspace.exceptions import error_text
from custom_components.fi_airspace.hub import SourceHub


def test_error_text_has_no_url() -> None:
    url = URL("https://opendata.adsb.fi/api/v3/lat/60.1234/lon/24.5678/dist/27")
    info = MagicMock(real_url=url)
    err = aiohttp.ClientResponseError(info, (), status=503, message="Service Unavailable")
    assert "60.1234" in str(err)
    assert error_text(err) == "HTTP 503"
    assert error_text(aiohttp.InvalidURL(url)) == "InvalidURL"


async def _later(hass: HomeAssistant) -> None:
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(minutes=5))
    await hass.async_block_till_done(wait_background_tasks=True)


async def test_removing_the_last_location_deletes_a_pending_save(hass: HomeAssistant, hass_storage: dict) -> None:
    entry = MockConfigEntry(domain=DOMAIN)
    entry.add_to_hass(hass)
    hub = SourceHub.get(hass)
    hub._save_pending = True
    hub._store.async_delay_save(hub._stored, 30)

    await async_remove_entry(hass, entry)
    await _later(hass)

    assert STORAGE_KEY not in hass_storage


async def test_another_location_keeps_the_save(hass: HomeAssistant, hass_storage: dict) -> None:
    first, second = MockConfigEntry(domain=DOMAIN), MockConfigEntry(domain=DOMAIN)
    first.add_to_hass(hass)
    second.add_to_hass(hass)
    await Store(hass, STORAGE_VERSION, STORAGE_KEY).async_save({})

    await async_remove_entry(hass, first)

    assert STORAGE_KEY in hass_storage
