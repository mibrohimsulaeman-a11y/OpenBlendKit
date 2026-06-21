"""Headless Blender smoke test for collection rollback by manifest hint.

Run with:
    blender --background --factory-startup --python \
        tests/blender_smoke/control_panel_tile_rollback_smoke.py
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import bpy  # type: ignore[import-not-found]

from openblendkit.core.rollback import ROLLBACK_DELETE_COLLECTION_ID, rollback_manifest
from openblendkit.recipes.hard_surface import (
    CONTROL_PANEL_TILE_RECIPE_ID,
    register_hard_surface_recipes,
)
from openblendkit.recipes.registry import RecipeRegistry


def main() -> None:
    registry = RecipeRegistry()
    register_hard_surface_recipes(registry)

    manifest = registry.apply(CONTROL_PANEL_TILE_RECIPE_ID, dry_run=False)
    assert manifest.status == "completed", manifest.to_dict()
    collection_name = manifest.inputs["collection_name"]
    assert bpy.data.collections.get(collection_name) is not None
    assert bpy.data.objects.get("OBK_panel_base") is not None

    rollback = rollback_manifest(manifest)

    assert rollback.operation == ROLLBACK_DELETE_COLLECTION_ID
    assert rollback.status == "completed", rollback.to_dict()
    assert bpy.data.collections.get(collection_name) is None
    assert bpy.data.objects.get("OBK_panel_base") is None

    print(f"OpenBlendKit rollback smoke OK: {collection_name}")


if __name__ == "__main__":
    main()
