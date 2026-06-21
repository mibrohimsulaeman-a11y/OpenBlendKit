"""Headless Blender smoke test for control-panel preview artifact generation.

Run with:
    blender --background --factory-startup --python \
        tests/blender_smoke/control_panel_tile_preview_smoke.py
"""

from __future__ import annotations

import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from openblendkit.recipes.hard_surface import (
    CONTROL_PANEL_TILE_RECIPE_ID,
    register_hard_surface_recipes,
)
from openblendkit.recipes.registry import RecipeRegistry


def main() -> None:
    registry = RecipeRegistry()
    register_hard_surface_recipes(registry)

    with tempfile.TemporaryDirectory(prefix="openblendkit-control-panel-preview-") as tmp:
        output_dir = Path(tmp)
        manifest = registry.apply(
            CONTROL_PANEL_TILE_RECIPE_ID,
            dry_run=False,
            output_dir=output_dir,
            render_preview=True,
        )

        preview_path = output_dir / "preview.png"
        manifest_path = output_dir / "manifest.json"
        assert manifest.status == "completed", manifest.to_dict()
        assert preview_path.exists(), f"Missing preview artifact: {preview_path}"
        assert preview_path.stat().st_size > 0, "Preview artifact is empty"
        assert manifest_path.exists(), f"Missing manifest artifact: {manifest_path}"
        assert str(preview_path) in manifest.artifacts
        assert any(event["type"] == "render_preview_saved" for event in manifest.events)

        print(f"OpenBlendKit preview smoke OK: {preview_path} bytes={preview_path.stat().st_size}")


if __name__ == "__main__":
    main()
