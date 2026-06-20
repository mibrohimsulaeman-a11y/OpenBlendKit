from __future__ import annotations

from openblendkit.mcp.bridge import create_default_bridge
from openblendkit.recipes.hard_surface import CONTROL_PANEL_TILE_V2_RECIPE_ID


def test_default_bridge_lists_supported_tools():
    names = create_default_bridge().list_tools()
    assert "runtime_info" in names
    assert "apply_recipe" in names


def test_default_bridge_calls_runtime_info():
    result = create_default_bridge().call("runtime_info")
    assert result["ok"] is True
    assert result["tool"] == "runtime_info"
    assert result["result"]["mcp_required"] is False


def test_default_bridge_applies_recipe():
    result = create_default_bridge().call(
        "apply_recipe",
        {"recipe_id": CONTROL_PANEL_TILE_V2_RECIPE_ID, "dry_run": True},
    )
    assert result["ok"] is True
    assert result["result"]["operation"] == CONTROL_PANEL_TILE_V2_RECIPE_ID


def test_default_bridge_rejects_unknown_tool():
    result = create_default_bridge().call("not_a_tool")
    assert result["ok"] is False
