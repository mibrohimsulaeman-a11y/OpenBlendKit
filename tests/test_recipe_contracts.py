from __future__ import annotations

import json

import pytest

from openblendkit.core.manifest import OperationManifest
from openblendkit.mcp.tools import BANNED_PUBLIC_TOOL_NAMES, SUPPORTED_TOOL_NAMES
from openblendkit.recipes.hard_surface import (
    BEVEL_WEIGHTED_NORMAL_RECIPE_ID,
    BOLT_PATTERN_RECIPE_ID,
    CONTROL_PANEL_TILE_RECIPE_ID,
    CONTROL_PANEL_TILE_V2_RECIPE_ID,
    PANEL_CUT_RECIPE_ID,
    VENT_PATTERN_RECIPE_ID,
    register_hard_surface_recipes,
)
from openblendkit.recipes.registry import RECIPE_ID_RE, RecipeRegistry

DRY_RUN_RECIPE_KWARGS = {
    PANEL_CUT_RECIPE_ID: {"dry_run": True},
    VENT_PATTERN_RECIPE_ID: {"dry_run": True},
    BOLT_PATTERN_RECIPE_ID: {"dry_run": True},
    BEVEL_WEIGHTED_NORMAL_RECIPE_ID: {
        "collection_name": "OpenBlendKit_ContractDryRun",
        "dry_run": True,
    },
    CONTROL_PANEL_TILE_RECIPE_ID: {"dry_run": True},
    CONTROL_PANEL_TILE_V2_RECIPE_ID: {"dry_run": True},
}


def _registry() -> RecipeRegistry:
    registry = RecipeRegistry()
    register_hard_surface_recipes(registry)
    return registry


def test_registered_recipe_ids_are_valid_and_have_contract_inputs():
    registry = _registry()
    recipe_ids = registry.list_ids()

    assert set(recipe_ids) == set(DRY_RUN_RECIPE_KWARGS)
    for recipe_id in recipe_ids:
        assert RECIPE_ID_RE.fullmatch(recipe_id)


def test_registered_recipe_summaries_are_json_safe():
    summaries = _registry().list_summaries()

    json.dumps(summaries, sort_keys=True)
    assert all(summary["recipe_id"] for summary in summaries)
    assert all(summary["title"] for summary in summaries)
    assert all(isinstance(summary["tags"], list) for summary in summaries)


@pytest.mark.parametrize("recipe_id", sorted(DRY_RUN_RECIPE_KWARGS))
def test_dry_run_recipe_manifests_follow_contract(recipe_id):
    registry = _registry()

    manifest = registry.apply(recipe_id, **DRY_RUN_RECIPE_KWARGS[recipe_id])

    assert isinstance(manifest, OperationManifest)
    assert manifest.operation == recipe_id
    assert manifest.status == "completed"
    assert manifest.completed_at is not None
    assert any(event["type"] == "completed" for event in manifest.events)

    payload = manifest.to_dict()
    json.dumps(payload, sort_keys=True)
    assert payload["operation"] == recipe_id
    assert payload["schema_version"] == 1
    assert payload["status"] == "completed"
    assert isinstance(payload["inputs"], dict)
    assert isinstance(payload["events"], list)
    assert isinstance(payload["artifacts"], list)
    assert isinstance(payload["errors"], list)
    assert isinstance(payload["created_objects"], list)
    assert isinstance(payload["modified_objects"], list)
    assert isinstance(payload["collections"], list)
    assert isinstance(payload["metadata"], dict)
    assert isinstance(payload["rollback_hint"], dict)


def test_modifier_cleanup_does_not_advertise_rollback_for_existing_mutation():
    manifest = _registry().apply(
        BEVEL_WEIGHTED_NORMAL_RECIPE_ID,
        collection_name="OpenBlendKit_ContractDryRun",
        dry_run=True,
    )

    assert manifest.rollback_hint == {}
    assert manifest.metadata["rollback_supported"] is False


def test_generated_collection_recipes_advertise_delete_collection_rollback():
    for recipe_id in (
        PANEL_CUT_RECIPE_ID,
        VENT_PATTERN_RECIPE_ID,
        BOLT_PATTERN_RECIPE_ID,
        CONTROL_PANEL_TILE_RECIPE_ID,
        CONTROL_PANEL_TILE_V2_RECIPE_ID,
    ):
        manifest = _registry().apply(recipe_id, **DRY_RUN_RECIPE_KWARGS[recipe_id])
        assert manifest.rollback_hint["strategy"] == "delete_collection"
        assert manifest.rollback_hint["collection"] in manifest.collections


def test_supported_tool_surface_still_has_no_raw_execution_tools():
    assert BANNED_PUBLIC_TOOL_NAMES.isdisjoint(SUPPORTED_TOOL_NAMES)



def test_hard_surface_recipe_handlers_are_split_by_concern():
    from openblendkit.recipes import hard_surface_modifiers
    from openblendkit.recipes import hard_surface_panel
    from openblendkit.recipes import hard_surface_patterns
    from openblendkit.recipes import hard_surface_primitives
    from openblendkit.recipes import hard_surface_tiles

    assert hard_surface_panel.panel_cut is hard_surface_primitives.panel_cut
    assert hard_surface_patterns.vent_pattern is hard_surface_primitives.vent_pattern
    assert hard_surface_patterns.bolt_pattern is hard_surface_primitives.bolt_pattern
    assert (
        hard_surface_modifiers.bevel_weighted_normal
        is hard_surface_primitives.bevel_weighted_normal
    )
    assert hard_surface_tiles.control_panel_tile_v2 is hard_surface_primitives.control_panel_tile_v2


def test_hard_surface_module_exports_remain_stable():
    from openblendkit.recipes import hard_surface

    registry = _registry()
    for recipe_id in DRY_RUN_RECIPE_KWARGS:
        assert registry.get(recipe_id).recipe_id == recipe_id

    assert hard_surface.PANEL_CUT_RECIPE_ID == PANEL_CUT_RECIPE_ID
    assert hard_surface.VENT_PATTERN_RECIPE_ID == VENT_PATTERN_RECIPE_ID
    assert hard_surface.BOLT_PATTERN_RECIPE_ID == BOLT_PATTERN_RECIPE_ID
    assert hard_surface.BEVEL_WEIGHTED_NORMAL_RECIPE_ID == BEVEL_WEIGHTED_NORMAL_RECIPE_ID
    assert hard_surface.CONTROL_PANEL_TILE_V2_RECIPE_ID == CONTROL_PANEL_TILE_V2_RECIPE_ID



def test_panel_cut_target_dry_run_is_non_mutating_contract():
    manifest = _registry().apply(
        PANEL_CUT_RECIPE_ID,
        target_object="OBK_contract_target",
        dry_run=True,
    )

    assert manifest.status == "completed"
    assert manifest.metadata["target"] == "OBK_contract_target"
    assert manifest.metadata["target_mutated"] is False
    assert manifest.metadata["rollback_supported"] is False
    assert manifest.rollback_hint == {}


def test_panel_cut_rejects_destructive_apply_until_mesh_snapshot_exists():
    with pytest.raises(ValueError, match="apply=True"):
        _registry().apply(
            PANEL_CUT_RECIPE_ID,
            target_object="OBK_contract_target",
            apply=True,
            dry_run=True,
        )


def test_registered_recipe_summaries_include_contract_metadata():
    summaries = _registry().list_summaries()

    for summary in summaries:
        assert isinstance(summary["input_schema"], dict)
        assert isinstance(summary["mutation_kind"], str)
        assert isinstance(summary["rollback_strategies"], list)
        assert isinstance(summary["requires_blender"], bool)
    panel = next(summary for summary in summaries if summary["recipe_id"] == PANEL_CUT_RECIPE_ID)
    assert panel["mutation_kind"] == "creates_generated_collection_or_adds_target_modifier"
    assert "composite" in panel["rollback_strategies"]
