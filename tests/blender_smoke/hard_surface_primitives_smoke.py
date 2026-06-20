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
    BEVEL_WEIGHTED_NORMAL_RECIPE_ID,
    BOLT_PATTERN_RECIPE_ID,
    PANEL_CUT_RECIPE_ID,
    VENT_PATTERN_RECIPE_ID,
    register_hard_surface_recipes,
)
from openblendkit.recipes.registry import RecipeRegistry  # noqa: E402


def _assert_mesh_modifiers(collection_name: str) -> None:
    collection = bpy.data.collections.get(collection_name)
    assert collection is not None, collection_name
    mesh_objects = [obj for obj in collection.objects if obj.type == "MESH"]
    assert mesh_objects, collection_name
    for obj in mesh_objects:
        modifier_names = {modifier.name for modifier in obj.modifiers}
        assert "OBK_bevel" in modifier_names, obj.name
        assert "OBK_weighted_normal" in modifier_names, obj.name


def main() -> None:
    registry = RecipeRegistry()
    register_hard_surface_recipes(registry)

    panel = registry.apply(
        PANEL_CUT_RECIPE_ID,
        dry_run=False,
        collection_name="OpenBlendKit_PrimitivePanelCheck",
    )
    assert panel.status == "completed", panel.errors
    assert panel.metadata["target_mutated"] is False
    _assert_mesh_modifiers("OpenBlendKit_PrimitivePanelCheck")

    vent = registry.apply(
        VENT_PATTERN_RECIPE_ID,
        dry_run=False,
        slat_count=4,
        collection_name="OpenBlendKit_PrimitiveVentCheck",
    )
    assert vent.status == "completed", vent.errors
    assert len(vent.created_objects) == 4
    _assert_mesh_modifiers("OpenBlendKit_PrimitiveVentCheck")

    bolt = registry.apply(
        BOLT_PATTERN_RECIPE_ID,
        dry_run=False,
        bolt_count=5,
        collection_name="OpenBlendKit_PrimitiveBoltCheck",
    )
    assert bolt.status == "completed", bolt.errors
    assert len(bolt.created_objects) == 5
    _assert_mesh_modifiers("OpenBlendKit_PrimitiveBoltCheck")

    cleanup_collection = create_or_replace_collection("OpenBlendKit_PrimitiveCleanupCheck")
    cube = create_cube_object(
        "OBK_cleanup_cube",
        dimensions=(1.0, 0.1, 1.0),
        location=(0.0, 0.0, 0.5),
        collection=cleanup_collection,
    )
    cleanup = registry.apply(
        BEVEL_WEIGHTED_NORMAL_RECIPE_ID,
        collection_name="OpenBlendKit_PrimitiveCleanupCheck",
        amount=0.02,
        segments=2,
    )
    assert cleanup.status == "completed", cleanup.errors
    modifier_names = [modifier.name for modifier in cube.modifiers]
    assert modifier_names.count("OBK_bevel") == 1
    assert modifier_names.count("OBK_weighted_normal") == 1
    rollback = rollback_manifest(cleanup)
    assert rollback.status == "completed", rollback.errors
    assert [modifier.name for modifier in cube.modifiers] == []

    for _ in range(2):
        cleanup = registry.apply(
            BEVEL_WEIGHTED_NORMAL_RECIPE_ID,
            collection_name="OpenBlendKit_PrimitiveCleanupCheck",
            amount=0.02,
            segments=2,
        )
        assert cleanup.status == "completed", cleanup.errors
    modifier_names = [modifier.name for modifier in cube.modifiers]
    assert modifier_names.count("OBK_bevel") == 1
    assert modifier_names.count("OBK_weighted_normal") == 1


if __name__ == "__main__":
    main()
