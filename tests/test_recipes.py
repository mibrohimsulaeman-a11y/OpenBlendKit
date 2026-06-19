from __future__ import annotations

import pytest

from openblendkit.recipes.hard_surface import PANEL_CUT_RECIPE_ID, register_hard_surface_recipes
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


def test_recipe_registry_rejects_duplicate_recipe():
    registry = RecipeRegistry()
    register_hard_surface_recipes(registry)

    with pytest.raises(ValueError):
        register_hard_surface_recipes(registry)
