from __future__ import annotations

import sys
import tempfile
from pathlib import Path

import bpy  # type: ignore[import-not-found]

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from openblendkit.core.scene_inspect import inspect_scene  # noqa: E402
from openblendkit.recipes.hard_surface import (  # noqa: E402
    BEVEL_WEIGHTED_NORMAL_RECIPE_ID,
    BOLT_PATTERN_RECIPE_ID,
    CONTROL_PANEL_TILE_V2_RECIPE_ID,
    PANEL_CUT_RECIPE_ID,
    VENT_PATTERN_RECIPE_ID,
    register_hard_surface_recipes,
)
from openblendkit.recipes.registry import RecipeRegistry  # noqa: E402


def main() -> None:
    registry = RecipeRegistry()
    register_hard_surface_recipes(registry)

    with tempfile.TemporaryDirectory() as tmpdir:
        output_dir = Path(tmpdir)
        manifest = registry.apply(
            CONTROL_PANEL_TILE_V2_RECIPE_ID,
            collection_name="OpenBlendKit_ControlPanelTileV2Check",
            output_dir=output_dir,
            render_preview=True,
        )
        assert manifest.status == "completed", manifest.errors
        assert manifest.metadata["geometry"] == "composed_primitives"
        assert manifest.metadata["composition"] == [
            PANEL_CUT_RECIPE_ID,
            VENT_PATTERN_RECIPE_ID,
            BOLT_PATTERN_RECIPE_ID,
            BEVEL_WEIGHTED_NORMAL_RECIPE_ID,
        ]
        preview_path = output_dir / "preview.png"
        assert preview_path.exists()
        assert preview_path.stat().st_size > 0
        assert (output_dir / "manifest.json").exists()

        collection = bpy.data.collections.get("OpenBlendKit_ControlPanelTileV2Check")
        assert collection is not None
        object_names = {obj.name for obj in collection.objects}
        assert "OBK_panel_cut_frame" in object_names
        assert "OBK_vent_slat_01" in object_names
        assert "OBK_bolt_01" in object_names
        assert "OBK_control_panel_v2_camera" in object_names
        assert "OBK_control_panel_v2_key_light" in object_names

        inspection = inspect_scene(collection_name="OpenBlendKit_ControlPanelTileV2Check")
        assert inspection["ok"] is True


if __name__ == "__main__":
    main()
