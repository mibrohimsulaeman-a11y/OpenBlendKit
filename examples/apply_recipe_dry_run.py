"""Apply a recipe in dry-run mode outside Blender."""

from __future__ import annotations

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from openblendkit.recipes.hard_surface import (
    CONTROL_PANEL_TILE_V2_RECIPE_ID,
    register_hard_surface_recipes,
)
from openblendkit.recipes.registry import RecipeRegistry


def main() -> None:
    registry = RecipeRegistry()
    register_hard_surface_recipes(registry)
    manifest = registry.apply(CONTROL_PANEL_TILE_V2_RECIPE_ID, dry_run=True)
    print(json.dumps(manifest.to_dict(), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
