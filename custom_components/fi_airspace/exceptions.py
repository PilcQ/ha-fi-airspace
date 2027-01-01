"""Exceptions of the integration."""

from __future__ import annotations

import aiohttp
from homeassistant.exceptions import HomeAssistantError

# What a source can do wrong: no answer, a refusal, or an answer in a shape the parser does not know.
FETCH_ERRORS = (aiohttp.ClientError, TimeoutError, ValueError, LookupError, TypeError, AttributeError)


class FiAirspaceError(HomeAssistantError):
    """Base class."""


class NoSourcesAvailable(FiAirspaceError):
    """Every enabled source failed and nothing was kept from before."""


def error_text(err: BaseException) -> str:
    """An error for logs and the UI. aiohttp's own texts hold the URL, and with it the location,
    and those of a parser can hold a piece of the answer."""
    if isinstance(err, aiohttp.ClientResponseError):
        return f"HTTP {err.status}"
    if isinstance(err, aiohttp.ClientError | TimeoutError | LookupError | TypeError | AttributeError):
        return type(err).__name__
    return str(err) or type(err).__name__
