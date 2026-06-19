from __future__ import annotations

import pytest

from openblendkit.recipes.hard_surface import (
    CONTROL_PANEL_TILE_RECIPE_ID,
    PANEL_CUT_RECIPE_ID,
    control_panel_tile,
    register_hard_surface_recipes,
)
from openblendkit.recipes.registry import RecipeRegistry


def test_register_and_apply_panel_cut_recipe():
    registry = RecipeRegistry()
    register_hard_surface_recipes(registry)

    assert PANEL_CUT_RECIPE_ID in registry.list_ids()
    manifest = registry.apply(PANEL_CUT_RECIPE_ID, target="CrateBody")

    assert manifest.operation == PANEL_CUT_RECIPE_ID
    assert manifest.inputs["target"] == "CrateBody"
    assert manifest.inputs["dry_run"] is True
    assert manifest.status == "completed"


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


def test_recipe_registry_rejects_duplicate_recipe():
    registry = RecipeRegistry()
    register_hard_surface_recipes(registry)

    with pytest.raises(ValueError):
        register_hard_surface_recipes(registry)
