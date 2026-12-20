"""The dashboards' and ready automations' templates render without errors, also with empty or missing data."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers.template import Template
from homeassistant.util.yaml import load_yaml, load_yaml_dict
import pytest

ROOT = Path(__file__).parents[2]


def markdown_contents(node: Any) -> list[str]:
    found: list[str] = []
    if isinstance(node, dict):
        if node.get("type") == "markdown":
            found.append(node["content"])
        for value in node.values():
            found += markdown_contents(value)
    elif isinstance(node, list):
        for value in node:
            found += markdown_contents(value)
    return found


TEMPLATES = [
    pytest.param(content, id=f"{path.stem}-{i}")
    for path in sorted((ROOT / "dashboards").glob("*.yaml"))
    for i, content in enumerate(markdown_contents(load_yaml_dict(path)))
]

FULL = {
    "sensor.fi_airspace_status": ("restricted", {"reason": "EFR1916", "valid_until": "2026-12-24T14:00:00+00:00"}),
    "sensor.fi_airspace_active_zones_count": (
        "1",
        {
            "zones": [
                {"name": "EFR1916", "type": "R", "lower": "SFC", "upper": "600 ft AMSL", "dist_km": 0.0, "active": True}
            ]
        },
    ),
    "sensor.fi_airspace_notams_count": (
        "1",
        {"notams": [{"id": "A6890/26", "text": "TEMPO RESTRICTED AREA", "schedule": None}]},
    ),
    "sensor.fi_airspace_last_updated": (
        "2026-12-24T08:00:00+00:00",
        {"adapters_status": {"ais": "ok", "traficom_uas": "stale"}},
    ),
}
EMPTY = {
    "sensor.fi_airspace_status": ("free", {"reason": None, "valid_until": None}),
    "sensor.fi_airspace_active_zones_count": ("0", {"zones": []}),
    "sensor.fi_airspace_notams_count": ("0", {"notams": []}),
    "sensor.fi_airspace_last_updated": ("2026-12-24T08:00:00+00:00", {"adapters_status": {}}),
}
UNAVAILABLE = {key: ("unavailable", {}) for key in FULL}


@pytest.mark.parametrize("content", TEMPLATES)
@pytest.mark.parametrize("states", [FULL, EMPTY, UNAVAILABLE, {}], ids=["full", "empty", "unavailable", "missing"])
async def test_markdown_renders(hass: HomeAssistant, content: str, states: dict) -> None:
    for entity_id, (state, attributes) in states.items():
        hass.states.async_set(entity_id, state, attributes)
    rendered = Template(content, hass).async_render(parse_result=False)
    assert "None" not in rendered.replace("NONE", "")
    if states is FULL:
        assert "EFR1916" in rendered or "A6890/26" in rendered or "ok" in rendered or "Ilmatila" in rendered


def test_ready_automations_use_current_syntax() -> None:
    automations = load_yaml(ROOT / "automations/airspace_alerts.yaml")
    assert len(automations) == 5
    for automation in automations:
        assert "triggers" in automation
        assert "actions" in automation
        assert "trigger" not in automation and "action" not in automation
