"""Exceptions of the integration."""

from __future__ import annotations

import aiohttp
from homeassistant.exceptions import HomeAssistantError


class FiAirspaceError(HomeAssistantError):
    """Base class."""


class NoSourcesAvailable(FiAirspaceError):
    """Every enabled source failed and nothing was kept from before."""


def error_text(err: BaseException) -> str:
    """An error for logs and the UI. aiohttp's own texts hold the URL, and with it the location."""
    if isinstance(err, aiohttp.ClientResponseError):
        return f"HTTP {err.status}"
    if isinstance(err, aiohttp.ClientError | TimeoutError):
        return type(err).__name__
    return str(err) or type(err).__name__
