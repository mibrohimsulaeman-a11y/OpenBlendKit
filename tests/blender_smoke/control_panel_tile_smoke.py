"""Headless Blender smoke test for the native control-panel tile recipe.

Run with:
    blender --background --factory-startup --python \
        tests/blender_smoke/control_panel_tile_smoke.py
"""

from __future__ import annotations

import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import bpy  # type: ignore[import-not-found]

from openblendkit.recipes.hard_surface import (
    CONTROL_PANEL_TILE_RECIPE_ID,
    register_hard_surface_recipes,
)
from openblendkit.recipes.registry import RecipeRegistry


def main() -> None:
    registry = RecipeRegistry()
    register_hard_surface_recipes(registry)

    with tempfile.TemporaryDirectory(prefix="openblendkit-control-panel-") as tmp:
        output_dir = Path(tmp)
        manifest = registry.apply(
            CONTROL_PANEL_TILE_RECIPE_ID,
            dry_run=False,
            output_dir=output_dir,
            save_blend=True,
        )

        assert manifest.status == "completed", manifest.to_dict()
        collection_name = manifest.inputs["collection_name"]
        collection = bpy.data.collections.get(collection_name)
        assert collection is not None, f"Missing collection: {collection_name}"

        objects = list(collection.objects)
        assert len(objects) >= 1 + manifest.inputs["vent_count"] + manifest.inputs["bolt_count"]
        assert bpy.data.objects.get("OBK_panel_base") is not None
        assert any(mod.type == "BEVEL" for obj in objects for mod in obj.modifiers)
        assert any(mod.type == "WEIGHTED_NORMAL" for obj in objects for mod in obj.modifiers)
        assert (output_dir / "manifest.json").exists()
        assert (output_dir / "control_panel_tile.blend").exists()

        print(f"OpenBlendKit smoke OK: {manifest.operation} objects={len(objects)}")


if __name__ == "__main__":
    main()
