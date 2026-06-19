"""Headless Blender smoke test for controlled MCP-style tool wrappers.

Run with:
    blender --background --factory-startup --python tests/blender_smoke/control_panel_tile_mcp_tools_smoke.py
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import bpy  # type: ignore[import-not-found]

from openblendkit.mcp.tools import apply_recipe, rollback_operation, runtime_info, validate_scene
from openblendkit.recipes.hard_surface import CONTROL_PANEL_TILE_RECIPE_ID, register_hard_surface_recipes
from openblendkit.recipes.registry import RecipeRegistry


def main() -> None:
    registry = RecipeRegistry()
    register_hard_surface_recipes(registry)

    info = runtime_info()
    assert info["mcp_required"] is False
    assert info["blender_available"] is True
    assert info["raw_python_execution"] is False

    manifest = apply_recipe(registry, CONTROL_PANEL_TILE_RECIPE_ID, dry_run=False)
    assert manifest["operation"] == CONTROL_PANEL_TILE_RECIPE_ID
    assert manifest["status"] == "completed", manifest

    collection_name = manifest["inputs"]["collection_name"]
    validation = validate_scene(
        collection_name=collection_name,
        required_objects=["OBK_panel_base", "OBK_vent_slat_01", "OBK_bolt_01"],
    )
    assert validation["ok"] is True, validation
    assert validation["collection_exists"] is True
    assert validation["object_count"] >= 15

    rollback = rollback_operation(manifest)
    assert rollback["operation"] == "rollback.delete_collection.v1"
    assert rollback["status"] == "completed", rollback
    assert bpy.data.collections.get(collection_name) is None
    assert bpy.data.objects.get("OBK_panel_base") is None

    post_validation = validate_scene(collection_name=collection_name, required_objects=["OBK_panel_base"])
    assert post_validation["ok"] is False
    assert post_validation["collection_exists"] is False

    print(f"OpenBlendKit MCP-style smoke OK: {collection_name}")


if __name__ == "__main__":
    main()
