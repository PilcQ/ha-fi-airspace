"""Diagnostics without coordinates, place names or anything else that shows where the user lives."""

from __future__ import annotations

from typing import Any

from homeassistant.core import HomeAssistant

from .coordinator import FiAirspaceConfigEntry


async def async_get_config_entry_diagnostics(hass: HomeAssistant, entry: FiAirspaceConfigEntry) -> dict[str, Any]:
    coordinator = entry.runtime_data
    s = coordinator.settings
    view = coordinator.data
    return {
        "settings": {
            "radius_km": s.radius_km,
            "zone_types": s.zone_types,
            "altitude_band": s.band,
            "sources": s.sources,
            "aircraft_source": s.aircraft_source,
            "receiver_configured": bool(s.receiver_url),
            "birds": bool(s.laji_token),
            "bird_days": s.bird_days,
            "drone_flights": s.drone_flights,
        },
        "aircraft": _aircraft(coordinator),
        "birds": _birds(coordinator),
        "drone_flights": _drones(coordinator),
        "last_update_success": coordinator.last_update_success,
        "view": None
        if view is None
        else {
            "status": view.status,
            "zones": len(view.zones),
            "active_zones": len(view.active_zones),
            "restrictions_at_home": len(view.restrictions_at_home),
            "notams": len(view.notams),
            "zone_types_near": sorted({n.zone.zone_type.value for n in view.zones}),
            "adapters_status": view.adapters_status,
            "updated": view.updated.isoformat(),
        },
        # Errors are type names and HTTP texts, which carry no location.
        "sources": coordinator.hub.diagnostics(),
    }


def _aircraft(coordinator) -> dict[str, Any] | None:
    """Counts only: positions and callsigns near home would show where the user lives."""
    ac = coordinator.aircraft
    if ac is None:
        return None
    view = ac.data
    return {
        "last_update_success": ac.last_update_success,
        "failures": ac.failures,
        "route_errors": ac.routes.errors,
        "aircraft": None if view is None else view.total,
        "with_route": None if view is None else sum(1 for a in view.aircraft if a.route),
        "kinds": None if view is None else sorted({a.kind for a in view.aircraft}),
    }


def _birds(coordinator) -> dict[str, Any] | None:
    """Counts only: never the token, places or the observations themselves."""
    birds = coordinator.birds
    if birds is None:
        return None
    view = birds.data
    return {
        "last_update_success": birds.last_update_success,
        "failures": birds.failures,
        "token_refused": birds.token_refused,
        "observations": None if view is None else len(view.observations),
        "species": None if view is None else len(view.species),
    }


def _drones(coordinator) -> dict[str, Any] | None:
    """Counts only: the flights near home would show where the user lives."""
    drones = coordinator.drones
    if drones is None:
        return None
    view = drones.data
    return {
        "last_update_success": drones.last_update_success,
        "failures": drones.failures,
        "flights": None if view is None else len(view.flights),
        "active": None if view is None else view.active,
    }
