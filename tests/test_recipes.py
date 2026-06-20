from __future__ import annotations

import pytest

from openblendkit.recipes.hard_surface import (
    BEVEL_WEIGHTED_NORMAL_RECIPE_ID,
    BOLT_PATTERN_RECIPE_ID,
    CONTROL_PANEL_TILE_RECIPE_ID,
    CONTROL_PANEL_TILE_V2_RECIPE_ID,
    PANEL_CUT_RECIPE_ID,
    VENT_PATTERN_RECIPE_ID,
    bolt_pattern,
    control_panel_tile,
    control_panel_tile_v2,
    panel_cut,
    register_hard_surface_recipes,
    vent_pattern,
    bevel_weighted_normal,
)
from openblendkit.recipes.registry import RecipeRegistry


EXPECTED_HARD_SURFACE_RECIPE_IDS = {
    PANEL_CUT_RECIPE_ID,
    VENT_PATTERN_RECIPE_ID,
    BOLT_PATTERN_RECIPE_ID,
    BEVEL_WEIGHTED_NORMAL_RECIPE_ID,
    CONTROL_PANEL_TILE_RECIPE_ID,
    CONTROL_PANEL_TILE_V2_RECIPE_ID,
}


def test_registers_hard_surface_recipe_pack():
    registry = RecipeRegistry()
    register_hard_surface_recipes(registry)

    assert EXPECTED_HARD_SURFACE_RECIPE_IDS.issubset(set(registry.list_ids()))


def test_register_and_apply_panel_cut_recipe(tmp_path):
    registry = RecipeRegistry()
    register_hard_surface_recipes(registry)

    manifest = registry.apply(PANEL_CUT_RECIPE_ID, target="CrateBody", output_dir=tmp_path)

    assert manifest.operation == PANEL_CUT_RECIPE_ID
    assert manifest.inputs["target"] == "CrateBody"
    assert manifest.inputs["dry_run"] is True
    assert manifest.metadata["target_mutated"] is False
    assert manifest.status == "completed"
    assert (tmp_path / "manifest.json").exists()


def test_register_and_apply_control_panel_tile_dry_run(tmp_path):
    registry = RecipeRegistry()
    register_hard_surface_recipes(registry)

    assert CONTROL_PANEL_TILE_RECIPE_ID in registry.list_ids()
    manifest = registry.apply(
        CONTROL_PANEL_TILE_RECIPE_ID,
        dry_run=True,
        output_dir=tmp_path,
        collection_name="OpenBlendKit_ControlPanelTile",
    )

    assert manifest.operation == CONTROL_PANEL_TILE_RECIPE_ID
    assert manifest.status == "completed"
    assert manifest.inputs["dry_run"] is True
    assert manifest.collections == ["OpenBlendKit_ControlPanelTile"]
    assert manifest.rollback_hint == {
        "strategy": "delete_collection",
        "collection": "OpenBlendKit_ControlPanelTile",
    }
    assert (tmp_path / "manifest.json").exists()


def test_control_panel_tile_v2_dry_run_is_composed(tmp_path):
    manifest = control_panel_tile_v2(dry_run=True, output_dir=tmp_path)

    assert manifest.operation == CONTROL_PANEL_TILE_V2_RECIPE_ID
    assert manifest.status == "completed"
    assert manifest.inputs["dry_run"] is True
    assert manifest.rollback_hint["strategy"] == "delete_collection"
    assert manifest.metadata["geometry"] == "dry_run_composed_primitives"
    assert manifest.metadata["composition"] == [
        PANEL_CUT_RECIPE_ID,
        VENT_PATTERN_RECIPE_ID,
        BOLT_PATTERN_RECIPE_ID,
        BEVEL_WEIGHTED_NORMAL_RECIPE_ID,
    ]
    assert {event["type"] for event in manifest.events} >= {
        "subrecipe_completed",
        "dry_run",
        "completed",
    }
    assert (tmp_path / "manifest.json").exists()


def test_primitive_dry_run_manifests_are_json_safe(tmp_path):
    manifests = [
        panel_cut(output_dir=tmp_path / "panel"),
        vent_pattern(dry_run=True, output_dir=tmp_path / "vent"),
        bolt_pattern(dry_run=True, output_dir=tmp_path / "bolt"),
        bevel_weighted_normal(
            collection_name="Demo",
            dry_run=True,
            output_dir=tmp_path / "cleanup",
        ),
    ]

    assert [manifest.status for manifest in manifests] == ["completed"] * 4
    assert manifests[0].metadata["target_mutated"] is False
    assert manifests[1].rollback_hint["strategy"] == "delete_collection"
    assert manifests[2].rollback_hint["strategy"] == "delete_collection"
    assert manifests[3].metadata["rollback_supported"] is False
    for manifest in manifests:
        data = manifest.to_dict()
        assert data["operation"].startswith("hard_surface.")
        assert data["status"] == "completed"


def test_control_panel_tile_rejects_invalid_dimensions():
    with pytest.raises(ValueError):
        control_panel_tile(width=0, dry_run=True)
    with pytest.raises(ValueError):
        control_panel_tile(height=-1, dry_run=True)
    with pytest.raises(ValueError):
        control_panel_tile(depth=0, dry_run=True)


def test_control_panel_tile_rejects_invalid_counts():
    with pytest.raises(ValueError):
        control_panel_tile(vent_count=-1, dry_run=True)
    with pytest.raises(ValueError):
        control_panel_tile(vent_count=33, dry_run=True)
    with pytest.raises(ValueError):
        control_panel_tile(bolt_count=-1, dry_run=True)
    with pytest.raises(ValueError):
        control_panel_tile(bolt_count=65, dry_run=True)


def test_primitive_recipes_reject_invalid_parameters():
    with pytest.raises(ValueError):
        panel_cut(width=0)
    with pytest.raises(ValueError):
        panel_cut(inset_margin=1.0)
    with pytest.raises(ValueError):
        vent_pattern(slat_count=-1, dry_run=True)
    with pytest.raises(ValueError):
        vent_pattern(slat_thickness=0, dry_run=True)
    with pytest.raises(ValueError):
        bolt_pattern(bolt_count=65, dry_run=True)
    with pytest.raises(ValueError):
        bolt_pattern(pattern="grid", dry_run=True)
    with pytest.raises(ValueError):
        bevel_weighted_normal(dry_run=True)
    with pytest.raises(ValueError):
        bevel_weighted_normal(collection_name="Demo", amount=0, dry_run=True)
    with pytest.raises(ValueError):
        bevel_weighted_normal(collection_name="Demo", segments=9, dry_run=True)


def test_recipe_registry_rejects_duplicate_recipe():
    registry = RecipeRegistry()
    register_hard_surface_recipes(registry)

    with pytest.raises(ValueError):
        register_hard_surface_recipes(registry)
