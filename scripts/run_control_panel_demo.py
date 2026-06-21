#!/usr/bin/env python3
"""Run the OpenBlendKit control-panel tile demo inside Blender.

Run with:
    blender --background --factory-startup --python scripts/run_control_panel_demo.py
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from openblendkit.recipes.hard_surface import (
    CONTROL_PANEL_TILE_RECIPE_ID,
    register_hard_surface_recipes,
)
from openblendkit.recipes.registry import RecipeRegistry


OUTPUT_DIR = ROOT / "demo_outputs" / "control_panel_tile"


def main() -> None:
    registry = RecipeRegistry()
    register_hard_surface_recipes(registry)
    manifest = registry.apply(
        CONTROL_PANEL_TILE_RECIPE_ID,
        dry_run=False,
        output_dir=OUTPUT_DIR,
        save_blend=True,
        render_preview=True,
    )
    if manifest.status != "completed":
        raise RuntimeError(f"Control panel demo failed: {manifest.to_dict()}")
    print(f"Manifest: {OUTPUT_DIR / 'manifest.json'}")
    print(f"Blend file: {OUTPUT_DIR / 'control_panel_tile.blend'}")
    print(f"Preview: {OUTPUT_DIR / 'preview.png'}")


if __name__ == "__main__":
    main()
