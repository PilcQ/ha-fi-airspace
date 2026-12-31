"""Shared fixtures."""

from __future__ import annotations

import asyncio
import functools
import importlib
from pathlib import Path

import pytest

FIXTURES = Path(__file__).parent / "fixtures"

# Slow parsing that must run in an executor thread, never in Home Assistant's event loop.
# Add every new parser here as "module used from.function".
PARSERS = [
    "custom_components.fi_airspace.adapters.traficom_uas.parse_uas_zones",
    "custom_components.fi_airspace.adapters.ais_notam.parse_bulletin",
    "custom_components.fi_airspace.adapters.ais_notam.parse_enr_5_1",
    "custom_components.fi_airspace.adapters.ais_notam.parse_supplement",
    "custom_components.fi_airspace.adapters.ais_notam.build",
    "custom_components.fi_airspace.coordinator.evaluate",
    "custom_components.fi_airspace.aircraft_coordinator.parse_payload",
    "custom_components.fi_airspace.adapters.adsb.parse_routes",
    "custom_components.fi_airspace.adapters.adsb.parse_airports",
    "custom_components.fi_airspace.bird_coordinator.parse_payload",
    "custom_components.fi_airspace.adapters.fintraffic_sky.parse_flights",
    "custom_components.fi_airspace.adapters.fintraffic_sky.find_token",
    "custom_components.fi_airspace.drone_coordinator.nearby",
]


def _only_outside_event_loop(func, name):
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        try:
            asyncio.get_running_loop()
        except RuntimeError:
            return func(*args, **kwargs)
        raise AssertionError(f"{name} ran in the event loop; use an executor job")

    return wrapper


@pytest.fixture(autouse=True)
def no_parsing_in_event_loop(monkeypatch):
    """Fail every test in which a parser blocks the event loop."""
    for name in PARSERS:
        module, _, attribute = name.rpartition(".")
        owner = importlib.import_module(module)
        monkeypatch.setattr(owner, attribute, _only_outside_event_loop(getattr(owner, attribute), name))
