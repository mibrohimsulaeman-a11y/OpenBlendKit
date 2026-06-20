"""Panel and cut primitive recipes for OpenBlendKit."""

from __future__ import annotations

from pathlib import Path

from openblendkit.core.blender_runtime import create_cube_object, get_blender_version
from openblendkit.core.manifest import OperationManifest

from .hard_surface_primitives import (
    PANEL_CUT_DEFAULTS,
    PANEL_CUT_RECIPE_ID,
    Vector3,
    _ensure_bevel_modifier,
    _ensure_weighted_normal_modifier,
    _get_or_create_collection,
    _panel_materials,
    _record_created,
    _set_generated_rollback,
    _validate_collection_name,
    _validate_location,
    _validate_positive_dimension,
    _write_manifest_artifact,
)


def panel_cut(
    *,
    target: str | None = None,
    width: float = PANEL_CUT_DEFAULTS["width"],
    height: float = PANEL_CUT_DEFAULTS["height"],
    depth: float = PANEL_CUT_DEFAULTS["depth"],
    inset_margin: float = PANEL_CUT_DEFAULTS["inset_margin"],
    location: Vector3 = (0.0, 0.0, 0.0),
    collection_name: str = PANEL_CUT_DEFAULTS["collection_name"],
    replace_collection: bool = True,
    dry_run: bool = PANEL_CUT_DEFAULTS["dry_run"],
    output_dir: str | Path | None = None,
) -> OperationManifest:
    """Create a reusable generated panel/inset primitive without mutating target mesh."""

    _validate_positive_dimension("width", width)
    _validate_positive_dimension("height", height)
    _validate_positive_dimension("depth", depth)
    _validate_positive_dimension("inset_margin", inset_margin)
    _validate_collection_name(collection_name)
    _validate_location(location)
    if inset_margin * 2 >= min(width, height):
        raise ValueError("inset_margin must be smaller than half of width and height.")

    manifest = OperationManifest(
        operation=PANEL_CUT_RECIPE_ID,
        inputs={
            "target": target,
            "width": width,
            "height": height,
            "depth": depth,
            "inset_margin": inset_margin,
            "location": location,
            "collection_name": collection_name,
            "replace_collection": replace_collection,
            "dry_run": dry_run,
            "output_dir": output_dir,
        },
    )
    manifest.record_event("preflight", recipe_id=PANEL_CUT_RECIPE_ID, target=target)
    manifest.record_collection(collection_name)
    manifest.set_metadata(target=target, target_mutated=False)
    _set_generated_rollback(
        manifest,
        collection_name=collection_name,
        replace_collection=replace_collection,
    )

    if dry_run:
        manifest.set_metadata(blender_required=False, geometry="dry_run_generated_panel_cut")
        manifest.record_event("dry_run", message="No Blender data mutated.")
        manifest.complete()
        _write_manifest_artifact(manifest, output_dir)
        return manifest

    try:
        collection = _get_or_create_collection(
            collection_name,
            replace_collection=replace_collection,
        )
        manifest.set_metadata(blender_version=get_blender_version(), geometry="generated_panel_cut")
        materials = _panel_materials()
        x, y, z = location
        frame = create_cube_object(
            "OBK_panel_cut_frame",
            dimensions=(width, depth, height),
            location=(x, y, z + height / 2),
            collection=collection,
            material=materials["panel"],
        )
        recess = create_cube_object(
            "OBK_panel_cut_recess",
            dimensions=(width - 2 * inset_margin, depth * 0.45, height - 2 * inset_margin),
            location=(x, y - depth * 0.32, z + height / 2),
            collection=collection,
            material=materials["vent"],
        )
        edge_height = max(inset_margin * 0.18, 0.01)
        top_edge = create_cube_object(
            "OBK_panel_cut_top_edge",
            dimensions=(width - inset_margin, depth * 0.55, edge_height),
            location=(x, y - depth * 0.42, z + height - inset_margin / 2),
            collection=collection,
            material=materials["accent"],
        )
        bottom_edge = create_cube_object(
            "OBK_panel_cut_bottom_edge",
            dimensions=(width - inset_margin, depth * 0.55, edge_height),
            location=(x, y - depth * 0.42, z + inset_margin / 2),
            collection=collection,
            material=materials["accent"],
        )
        bevel_amount = min(width, height) * 0.015
        for obj in (frame, recess, top_edge, bottom_edge):
            _ensure_bevel_modifier(obj, amount=bevel_amount, segments=1)
            _ensure_weighted_normal_modifier(obj)
            _record_created(manifest, obj)
        manifest.record_event("geometry_created", collection=collection.name, object_count=4)
        manifest.complete()
        _write_manifest_artifact(manifest, output_dir)
    except Exception as exc:  # noqa: BLE001 - recipe returns failed manifests for runtime errors
        manifest.fail(f"{type(exc).__name__}: {exc}")
        _write_manifest_artifact(manifest, output_dir)
    return manifest
