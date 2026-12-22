"""The dashboard card is registered once, even when several locations start together."""

from __future__ import annotations

import asyncio
from unittest.mock import AsyncMock, MagicMock, patch

from homeassistant.components.frontend import DATA_EXTRA_MODULE_URL
from homeassistant.core import HomeAssistant

from custom_components.fi_airspace import frontend


async def test_two_locations_starting_together_register_the_card_once(hass: HomeAssistant) -> None:
    registered: list[str] = []

    async def register(configs) -> None:
        await asyncio.sleep(0)
        for config in configs:
            if config.url_path in registered:
                raise RuntimeError("Added route will never be executed, method GET is already registered")
            registered.append(config.url_path)

    hass.http = MagicMock(async_register_static_paths=AsyncMock(side_effect=register))
    hass.data[DATA_EXTRA_MODULE_URL] = MagicMock()
    with patch.object(frontend, "add_extra_js_url") as add_url:
        await asyncio.gather(frontend.async_register_card(hass), frontend.async_register_card(hass))

    assert registered == [frontend.CARD_URL, frontend.FLAGS_URL]
    add_url.assert_called_once()


async def test_path_already_served_is_not_an_error(hass: HomeAssistant) -> None:
    hass.http = MagicMock(async_register_static_paths=AsyncMock(side_effect=RuntimeError("already registered")))
    hass.data[DATA_EXTRA_MODULE_URL] = MagicMock()
    with patch.object(frontend, "add_extra_js_url"):
        await frontend.async_register_card(hass)
