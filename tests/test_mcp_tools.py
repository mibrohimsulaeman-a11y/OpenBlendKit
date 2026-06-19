from __future__ import annotations

from openblendkit.mcp.tools import (
    BANNED_PUBLIC_TOOL_NAMES,
    CONTROLLED_TOOL_NAMES,
    list_capabilities,
)
from openblendkit.recipes.hard_surface import PANEL_CUT_RECIPE_ID, register_hard_surface_recipes
from openblendkit.recipes.registry import RecipeRegistry


def test_mcp_surface_excludes_raw_execution_tools():
    assert BANNED_PUBLIC_TOOL_NAMES.isdisjoint(CONTROLLED_TOOL_NAMES)


def test_mcp_capabilities_are_recipe_based_and_not_mandatory():
    registry = RecipeRegistry()
    register_hard_surface_recipes(registry)

    capabilities = list_capabilities(registry)

    assert capabilities["mcp_required"] is False
    assert capabilities["raw_python_execution"] is False
    assert PANEL_CUT_RECIPE_ID in capabilities["recipe_ids"]
    assert "apply_recipe" in capabilities["tools"]
