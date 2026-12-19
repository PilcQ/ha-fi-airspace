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
        },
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
