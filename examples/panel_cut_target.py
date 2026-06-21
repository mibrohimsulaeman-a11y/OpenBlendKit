"""Apply the controlled target-object panel cut inside Blender.

Run inside Blender:

    blender --background --factory-startup --python examples/panel_cut_target.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from openblendkit.core.blender_runtime import (  # noqa: E402
    create_cube_object,
    create_or_replace_collection,
)
from openblendkit.recipes.hard_surface import (  # noqa: E402
    PANEL_CUT_RECIPE_ID,
    register_hard_surface_recipes,
)
from openblendkit.recipes.registry import RecipeRegistry  # noqa: E402


def main() -> None:
    collection = create_or_replace_collection("OpenBlendKit_PanelCutExample")
    target = create_cube_object(
        "OBK_panel_cut_example_target",
        dimensions=(2.0, 2.0, 2.0),
        location=(0.0, 0.0, 0.0),
        collection=collection,
    )
    registry = RecipeRegistry()
    register_hard_surface_recipes(registry)
    manifest = registry.apply(
        PANEL_CUT_RECIPE_ID,
        target_object=target.name,
        width=0.8,
        height=0.8,
        depth=0.4,
        location=(0.0, -0.75, 0.0),
        collection_name="OpenBlendKit_PanelCutExampleCutter",
        dry_run=False,
    )
    print(json.dumps(manifest.to_dict(), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
