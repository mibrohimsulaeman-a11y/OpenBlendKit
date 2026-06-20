"""Headless Blender smoke test for controlled render preview API.

Run with:
    blender --background --factory-startup --python \
        tests/blender_smoke/control_panel_tile_render_preview_smoke.py
"""

from __future__ import annotations

import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import bpy  # type: ignore[import-not-found]

from openblendkit.mcp.tools import (
    apply_recipe,
    inspect_scene,
    render_preview,
    rollback_operation,
)
from openblendkit.recipes.hard_surface import (
    CONTROL_PANEL_TILE_RECIPE_ID,
    register_hard_surface_recipes,
)
from openblendkit.recipes.registry import RecipeRegistry


def main() -> None:
    registry = RecipeRegistry()
    register_hard_surface_recipes(registry)

    with tempfile.TemporaryDirectory(prefix="openblendkit-render-preview-") as tmp:
        output_dir = Path(tmp)
        manifest = apply_recipe(registry, CONTROL_PANEL_TILE_RECIPE_ID, dry_run=False)
        assert manifest["status"] == "completed", manifest
        collection_name = manifest["inputs"]["collection_name"]

        inspection = inspect_scene(collection_name=collection_name)
        assert inspection["ok"] is True, inspection
        assert inspection["scene"]["camera"] == "OBK_control_panel_camera"

        preview = render_preview(output_dir=output_dir)
        assert preview["ok"] is True, preview
        assert preview["blender_available"] is True
        assert preview["path"].endswith("preview.png")
        assert preview["bytes"] > 0

        preview_path = Path(preview["path"])
        assert preview_path.exists(), preview
        assert preview_path.stat().st_size == preview["bytes"]

        rollback = rollback_operation(manifest)
        assert rollback["status"] == "completed", rollback
        assert bpy.data.collections.get(collection_name) is None

        print(
            "OpenBlendKit controlled render preview smoke OK: "
            f"{preview_path} bytes={preview_path.stat().st_size}"
        )


if __name__ == "__main__":
    main()
