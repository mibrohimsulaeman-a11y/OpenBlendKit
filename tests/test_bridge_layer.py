from __future__ import annotations

from openblendkit.mcp.bridge import DISPATCH_TABLE, create_default_bridge
from openblendkit.mcp.tools import BANNED_PUBLIC_TOOL_NAMES, SUPPORTED_TOOL_NAMES
from openblendkit.recipes.hard_surface import CONTROL_PANEL_TILE_V2_RECIPE_ID



def test_default_bridge_lists_supported_tools():
    names = create_default_bridge().list_tools()
    assert "runtime_info" in names
    assert "apply_recipe" in names


def test_default_bridge_calls_runtime_info():
    result = create_default_bridge().call("runtime_info")
    assert result["ok"] is True
    assert result["tool"] == "runtime_info"
    assert result["error"] is None
    assert result["result"]["mcp_required"] is False


def test_default_bridge_applies_recipe_with_explicit_kwargs():
    result = create_default_bridge().call(
        "apply_recipe",
        {"recipe_id": CONTROL_PANEL_TILE_V2_RECIPE_ID, "kwargs": {"dry_run": True}},
    )
    assert result["ok"] is True
    assert result["result"]["operation"] == CONTROL_PANEL_TILE_V2_RECIPE_ID


def test_default_bridge_rejects_apply_recipe_unknown_top_level_kwargs():
    result = create_default_bridge().call(
        "apply_recipe",
        {"recipe_id": CONTROL_PANEL_TILE_V2_RECIPE_ID, "dry_run": True},
    )
    assert result["ok"] is False
    assert result["error"]["code"] == "invalid_params"


def test_default_bridge_rejects_unknown_tool():
    result = create_default_bridge().call("not_a_tool")
    assert result["ok"] is False
    assert result["error"]["code"] == "unsupported_tool"


def test_default_bridge_rejects_banned_raw_tool_with_structured_error():
    result = create_default_bridge().call("execute_python", {"code": "print(1)"})
    assert result["ok"] is False
    assert result["error"]["code"] == "blocked_tool"
    assert "execute_python" in BANNED_PUBLIC_TOOL_NAMES


def test_default_bridge_rejects_planned_tool_by_default():
    result = create_default_bridge().call("project_info")
    assert result["ok"] is False
    assert result["error"]["code"] == "planned_tool"


def test_default_bridge_preserves_request_id_from_envelope():
    result = create_default_bridge().call(
        {
            "tool": "runtime_info",
            "params": {},
            "request_id": "req-123",
        }
    )
    assert result["ok"] is True
    assert result["request_id"] == "req-123"


def test_bridge_dispatch_table_matches_supported_tools():
    assert set(DISPATCH_TABLE) == set(SUPPORTED_TOOL_NAMES)


def test_default_bridge_augments_strict_preference_policy_with_registered_recipes(tmp_path):
    from openblendkit.addon.preferences import build_safety_policy

    policy = build_safety_policy(project_root=tmp_path, safety_mode="STRICT")
    result = create_default_bridge(policy=policy).call(
        "apply_recipe",
        {"recipe_id": CONTROL_PANEL_TILE_V2_RECIPE_ID, "kwargs": {"dry_run": True}},
    )

    assert result["ok"] is True
    assert result["result"]["operation"] == CONTROL_PANEL_TILE_V2_RECIPE_ID
