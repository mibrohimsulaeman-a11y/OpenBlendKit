from __future__ import annotations

import sys
from pathlib import Path

import bpy  # type: ignore[import-not-found]

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from openblendkit.core.blender_runtime import (  # noqa: E402
    create_cube_object,
    create_or_replace_collection,
)
from openblendkit.core.rollback import rollback_manifest  # noqa: E402
from openblendkit.recipes.hard_surface import (  # noqa: E402
    PANEL_CUT_RECIPE_ID,
    register_hard_surface_recipes,
)
from openblendkit.recipes.registry import RecipeRegistry  # noqa: E402


def _modifier_names(obj) -> list[str]:
    return [modifier.name for modifier in obj.modifiers]


def main() -> None:
    target_collection = create_or_replace_collection("OpenBlendKit_PanelCutTarget")
    target = create_cube_object(
        "OBK_panel_cut_target",
        dimensions=(2.0, 2.0, 2.0),
        location=(0.0, 0.0, 0.0),
        collection=target_collection,
    )
    registry = RecipeRegistry()
    register_hard_surface_recipes(registry)

    kwargs = {
        "target_object": target.name,
        "width": 0.8,
        "height": 0.8,
        "depth": 0.4,
        "location": (0.0, -0.75, 0.0),
        "collection_name": "OpenBlendKit_PanelCutCutter",
        "dry_run": False,
    }
    first = registry.apply(PANEL_CUT_RECIPE_ID, **kwargs)
    assert first.status == "completed", first.errors
    assert first.metadata["target_mutated"] is True
    assert first.metadata["modifier"] == "OBK_panel_cut_boolean"
    assert _modifier_names(target).count("OBK_panel_cut_boolean") == 1
    assert bpy.data.collections.get("OpenBlendKit_PanelCutCutter") is not None

    second = registry.apply(PANEL_CUT_RECIPE_ID, **kwargs)
    assert second.status == "completed", second.errors
    assert _modifier_names(target).count("OBK_panel_cut_boolean") == 1

    stale_rollback = rollback_manifest(first)
    assert stale_rollback.status == "failed", stale_rollback.errors
    assert stale_rollback.errors
    assert "lineage mismatch" in stale_rollback.errors[-1]
    assert "OBK_panel_cut_boolean" in _modifier_names(target)

    rollback = rollback_manifest(second)
    assert rollback.status == "completed", rollback.errors
    assert "OBK_panel_cut_boolean" in _modifier_names(target)

    first_after_second = rollback_manifest(first)
    assert first_after_second.status == "completed", first_after_second.errors
    assert "OBK_panel_cut_boolean" not in _modifier_names(target)
    assert bpy.data.collections.get("OpenBlendKit_PanelCutCutter") is None

    print("OpenBlendKit panel_cut smoke OK")


if __name__ == "__main__":
    main()
