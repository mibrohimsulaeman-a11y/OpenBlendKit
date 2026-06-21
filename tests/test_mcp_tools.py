from __future__ import annotations

from openblendkit.mcp.tools import (
    BANNED_PUBLIC_TOOL_NAMES,
    CONTROLLED_TOOL_NAMES,
    PLANNED_TOOL_NAMES,
    SUPPORTED_TOOL_NAMES,
    TOOL_SCHEMAS,
    apply_recipe,
    inspect_scene,
    job_result,
    list_capabilities,
    rollback_operation,
    render_preview,
    runtime_info,
    validate_scene,
    tool_schema_contracts,
    validate_tool_params,
)
from openblendkit.recipes.hard_surface import (
    CONTROL_PANEL_TILE_RECIPE_ID,
    CONTROL_PANEL_TILE_V2_RECIPE_ID,
    VENT_PATTERN_RECIPE_ID,
    BOLT_PATTERN_RECIPE_ID,
    BEVEL_WEIGHTED_NORMAL_RECIPE_ID,
    PANEL_CUT_RECIPE_ID,
    register_hard_surface_recipes,
)
from openblendkit.recipes.registry import RecipeRegistry


def test_mcp_surface_excludes_raw_execution_tools():
    assert BANNED_PUBLIC_TOOL_NAMES.isdisjoint(CONTROLLED_TOOL_NAMES)
    assert BANNED_PUBLIC_TOOL_NAMES.isdisjoint(SUPPORTED_TOOL_NAMES)
    assert BANNED_PUBLIC_TOOL_NAMES.isdisjoint(PLANNED_TOOL_NAMES)


def test_mcp_supported_and_planned_tools_are_separated():
    assert "runtime_info" in SUPPORTED_TOOL_NAMES
    assert "apply_recipe" in SUPPORTED_TOOL_NAMES
    assert "validate_scene" in SUPPORTED_TOOL_NAMES
    assert "rollback_operation" in SUPPORTED_TOOL_NAMES
    assert "inspect_scene" in SUPPORTED_TOOL_NAMES
    assert "render_preview" in SUPPORTED_TOOL_NAMES
    assert "job_result" in SUPPORTED_TOOL_NAMES

    assert "project_info" in PLANNED_TOOL_NAMES
    assert "capture_viewport" in PLANNED_TOOL_NAMES

    assert set(SUPPORTED_TOOL_NAMES).isdisjoint(PLANNED_TOOL_NAMES)


def test_mcp_runtime_info_is_not_mcp_required():
    info = runtime_info()

    assert info["package"] == "openblendkit"
    assert info["mcp_required"] is False
    assert info["raw_python_execution"] is False
    assert "blender_available" in info


def test_mcp_capabilities_are_recipe_based_and_not_mandatory():
    registry = RecipeRegistry()
    register_hard_surface_recipes(registry)

    capabilities = list_capabilities(registry)

    assert capabilities["mcp_required"] is False
    assert capabilities["raw_python_execution"] is False
    assert capabilities["tools"] == capabilities["supported_tools"]
    assert "project_info" not in capabilities["supported_tools"]
    assert "project_info" in capabilities["planned_tools"]
    assert PANEL_CUT_RECIPE_ID in capabilities["recipe_ids"]
    assert VENT_PATTERN_RECIPE_ID in capabilities["recipe_ids"]
    assert BOLT_PATTERN_RECIPE_ID in capabilities["recipe_ids"]
    assert BEVEL_WEIGHTED_NORMAL_RECIPE_ID in capabilities["recipe_ids"]
    assert CONTROL_PANEL_TILE_V2_RECIPE_ID in capabilities["recipe_ids"]
    assert CONTROL_PANEL_TILE_RECIPE_ID in capabilities["recipe_ids"]
    assert "apply_recipe" in capabilities["supported_tools"]
    assert capabilities["output_contracts"]["apply_recipe"] == "OperationManifest.to_dict()"
    assert "inspect_scene" in capabilities["supported_tools"]
    assert (
        capabilities["output_contracts"]["inspect_scene"]
        == "JSON-safe read-only scene inspection dict"
    )
    assert "render_preview" in capabilities["supported_tools"]
    assert capabilities["output_contracts"]["render_preview"] == "JSON-safe preview artifact dict"


def test_mcp_apply_recipe_returns_json_safe_manifest_dict():
    registry = RecipeRegistry()
    register_hard_surface_recipes(registry)

    manifest = apply_recipe(registry, CONTROL_PANEL_TILE_RECIPE_ID, dry_run=True)
    CONTROL_PANEL_TILE_V2_RECIPE_ID,
    VENT_PATTERN_RECIPE_ID,
    BOLT_PATTERN_RECIPE_ID,
    BEVEL_WEIGHTED_NORMAL_RECIPE_ID,

    assert manifest["operation"] == CONTROL_PANEL_TILE_RECIPE_ID
    assert manifest["status"] == "completed"
    assert manifest["inputs"]["dry_run"] is True
    assert manifest["rollback_hint"]["strategy"] == "delete_collection"


def test_mcp_rollback_operation_accepts_manifest_dict(monkeypatch):
    deleted_collections: list[str] = []

    def fake_delete_collection_with_objects(name: str) -> bool:
        deleted_collections.append(name)
        return True

    monkeypatch.setattr(
        "openblendkit.core.rollback.delete_collection_with_objects",
        fake_delete_collection_with_objects,
    )
    registry = RecipeRegistry()
    register_hard_surface_recipes(registry)
    manifest = apply_recipe(registry, CONTROL_PANEL_TILE_RECIPE_ID, dry_run=True)
    CONTROL_PANEL_TILE_V2_RECIPE_ID,
    VENT_PATTERN_RECIPE_ID,
    BOLT_PATTERN_RECIPE_ID,
    BEVEL_WEIGHTED_NORMAL_RECIPE_ID,

    rollback = rollback_operation(manifest)

    assert rollback["operation"] == "rollback.delete_collection.v1"
    assert rollback["status"] == "completed"
    assert rollback["inputs"]["source_job_id"] == manifest["job_id"]
    assert rollback["inputs"]["collection"] == "OpenBlendKit_ControlPanelTile"
    assert deleted_collections == ["OpenBlendKit_ControlPanelTile"]


def test_mcp_validate_scene_outside_blender_is_clear_failure():
    result = validate_scene(required_objects=["OBK_panel_base"])

    assert result["ok"] is False
    assert result["blender_available"] is False
    assert result["missing_objects"] == []
    assert result["errors"]


def test_mcp_inspect_scene_outside_blender_is_clear_failure():
    result = inspect_scene()

    assert result["ok"] is False
    assert result["read_only"] is True
    assert result["blender_available"] is False
    assert result["errors"]


def test_mcp_render_preview_outside_blender_is_clear_failure(tmp_path):
    result = render_preview(output_dir=tmp_path)

    assert result["ok"] is False
    assert result["blender_available"] is False
    assert result["path"] is None
    assert result["bytes"] == 0
    assert result["errors"]


def test_mcp_job_result_is_json_safe():
    result = job_result({"status": "completed", "paths": {"b", "a"}})

    assert result["status"] == "completed"
    assert result["result"]["paths"] == ["a", "b"]


def test_mcp_apply_composed_recipe_returns_json_safe_manifest_dict():
    registry = RecipeRegistry()
    register_hard_surface_recipes(registry)

    manifest = apply_recipe(registry, CONTROL_PANEL_TILE_V2_RECIPE_ID, dry_run=True)

    assert manifest["operation"] == CONTROL_PANEL_TILE_V2_RECIPE_ID
    assert manifest["status"] == "completed"
    assert manifest["metadata"]["geometry"] == "dry_run_composed_primitives"
    assert manifest["metadata"]["composition"] == [
        PANEL_CUT_RECIPE_ID,
        VENT_PATTERN_RECIPE_ID,
        BOLT_PATTERN_RECIPE_ID,
        BEVEL_WEIGHTED_NORMAL_RECIPE_ID,
    ]



def test_mcp_tool_schemas_match_supported_tools():
    assert set(TOOL_SCHEMAS) == set(SUPPORTED_TOOL_NAMES)
    contracts = tool_schema_contracts()
    assert set(contracts) == set(SUPPORTED_TOOL_NAMES)
    assert contracts["apply_recipe"]["required"] == ["recipe_id"]
    assert contracts["apply_recipe"]["unknown_keys"] == "rejected"


def test_mcp_tool_param_validation_rejects_unknown_params():
    try:
        validate_tool_params("render_preview", {"output_dir": "x", "extra": True})
    except ValueError as exc:
        assert "unknown params" in str(exc)
    else:
        raise AssertionError("unknown params should fail validation")
