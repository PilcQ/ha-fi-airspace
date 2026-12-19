"""Exceptions of the integration."""

from __future__ import annotations

from homeassistant.exceptions import HomeAssistantError


class FiAirspaceError(HomeAssistantError):
    """Base class."""


class NoSourcesAvailable(FiAirspaceError):
    """Every enabled source failed and nothing was kept from before."""
