"""Panel and cut primitive recipes for OpenBlendKit."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from openblendkit.core.blender_runtime import (
    create_cube_object,
    get_blender_version,
    require_bpy,
)
from openblendkit.core.manifest import OperationManifest
from openblendkit.core.mutation import (
    RESTORE_MODIFIERS_STRATEGY,
    capture_modifier_snapshot,
)
from openblendkit.core.rollback import (
    COMPOSITE_STRATEGY,
    DELETE_COLLECTION_STRATEGY,
    LINEAGE_SOURCE_JOB_ID_KEY,
)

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

PANEL_CUT_BOOLEAN_MODIFIER = "OBK_panel_cut_boolean"
PANEL_CUT_CUTTER_OBJECT = "OBK_panel_cut_cutter"
PANEL_CUT_LINEAGE_OBJECT_KEY = "openblendkit_panel_cut_boolean_source_job_id"
SUPPORTED_PANEL_CUT_AXES = frozenset({"X", "Y", "Z"})


def _set_lineage_marker(
    data_block: Any,
    manifest: OperationManifest,
    *,
    key: str = LINEAGE_SOURCE_JOB_ID_KEY,
) -> None:
    try:
        data_block[key] = manifest.job_id
        data_block["openblendkit_operation"] = manifest.operation
    except Exception as exc:  # noqa: BLE001 - some Blender data-blocks may reject ID props
        manifest.record_event(
            "lineage_marker_skipped",
            data_block=getattr(data_block, "name", repr(data_block)),
            error=f"{type(exc).__name__}: {exc}",
        )


def _resolve_target_name(target: str | None, target_object: str | None) -> str | None:
    if target and target_object and target != target_object:
        raise ValueError("target and target_object must refer to the same object.")
    return target_object or target


def _validate_axis(axis: str) -> str:
    normalized = axis.upper()
    if normalized not in SUPPORTED_PANEL_CUT_AXES:
        raise ValueError("axis must be one of X, Y, or Z.")
    return normalized


def _cutter_dimensions(
    *,
    width: float,
    height: float,
    depth: float,
    axis: str,
) -> Vector3:
    if axis == "X":
        return (depth, width, height)
    if axis == "Z":
        return (width, height, depth)
    return (width, depth, height)


def _create_cutter_object(
    *,
    width: float,
    height: float,
    depth: float,
    axis: str,
    location: Vector3,
    collection: Any,
) -> Any:
    materials = _panel_materials()
    cutter = create_cube_object(
        PANEL_CUT_CUTTER_OBJECT,
        dimensions=_cutter_dimensions(
            width=width,
            height=height,
            depth=depth,
            axis=axis,
        ),
        location=location,
        collection=collection,
        material=materials["accent"],
    )
    cutter.display_type = "WIRE"
    cutter.hide_render = True
    return cutter


def _create_generated_panel(
    manifest: OperationManifest,
    *,
    width: float,
    height: float,
    depth: float,
    inset_margin: float,
    location: Vector3,
    collection_name: str,
    replace_collection: bool,
    output_dir: str | Path | None,
) -> OperationManifest:
    collection = _get_or_create_collection(
        collection_name,
        replace_collection=replace_collection,
    )
    manifest.set_metadata(
        blender_version=get_blender_version(),
        geometry="generated_panel_cut",
    )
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
    return manifest


def _create_target_panel_cut(
    manifest: OperationManifest,
    *,
    target_object: str,
    width: float,
    height: float,
    depth: float,
    axis: str,
    location: Vector3,
    collection_name: str,
    replace_collection: bool,
    output_dir: str | Path | None,
) -> OperationManifest:
    if not replace_collection:
        raise ValueError("target panel cuts require replace_collection=True for safe rollback.")

    bpy = require_bpy()
    target = bpy.data.objects.get(target_object)
    if target is None:
        raise ValueError(f"target_object not found: {target_object}")
    if target.type != "MESH":
        raise ValueError(f"target_object must be a mesh object: {target_object}")

    modifier_snapshot = capture_modifier_snapshot([target])
    try:
        previous_lineage_job_id = target.get(PANEL_CUT_LINEAGE_OBJECT_KEY)
    except Exception:
        previous_lineage_job_id = None
    collection = _get_or_create_collection(
        collection_name,
        replace_collection=replace_collection,
    )
    cutter = _create_cutter_object(
        width=width,
        height=height,
        depth=depth,
        axis=axis,
        location=location,
        collection=collection,
    )
    existing = target.modifiers.get(PANEL_CUT_BOOLEAN_MODIFIER)
    if existing is not None:
        target.modifiers.remove(existing)
    boolean = target.modifiers.new(name=PANEL_CUT_BOOLEAN_MODIFIER, type="BOOLEAN")
    boolean.operation = "DIFFERENCE"
    boolean.object = cutter
    if hasattr(boolean, "solver"):
        boolean.solver = "FAST"
    _set_lineage_marker(boolean, manifest)
    _set_lineage_marker(cutter, manifest)
    _set_lineage_marker(target, manifest, key=PANEL_CUT_LINEAGE_OBJECT_KEY)

    manifest.record_created_object(cutter.name)
    manifest.record_modified_object(target.name)
    manifest.set_rollback_hint(
        strategy=COMPOSITE_STRATEGY,
        steps=[
            {
                "strategy": RESTORE_MODIFIERS_STRATEGY,
                "modifier_snapshot": modifier_snapshot,
                "lineage": {
                    "object": target.name,
                    "modifier": PANEL_CUT_BOOLEAN_MODIFIER,
                    "source_job_id": manifest.job_id,
                    "object_marker": PANEL_CUT_LINEAGE_OBJECT_KEY,
                },
                "post_restore_lineage": {
                    "object": target.name,
                    "modifier": PANEL_CUT_BOOLEAN_MODIFIER,
                    "source_job_id": previous_lineage_job_id,
                    "object_marker": PANEL_CUT_LINEAGE_OBJECT_KEY,
                },
            },
            {
                "strategy": DELETE_COLLECTION_STRATEGY,
                "collection": collection.name,
            },
        ],
    )
    manifest.set_metadata(
        blender_version=get_blender_version(),
        geometry="controlled_boolean_panel_cut",
        target=target.name,
        target_mutated=True,
        apply=False,
        axis=axis,
        modifier=PANEL_CUT_BOOLEAN_MODIFIER,
        cutter_object=cutter.name,
        rollback_supported=True,
    )
    manifest.record_event(
        "boolean_modifier_created",
        target=target.name,
        modifier=PANEL_CUT_BOOLEAN_MODIFIER,
        cutter=cutter.name,
        collection=collection.name,
    )
    bpy.context.view_layer.update()
    manifest.complete()
    _write_manifest_artifact(manifest, output_dir)
    return manifest


def panel_cut(
    *,
    target: str | None = None,
    target_object: str | None = None,
    width: float = PANEL_CUT_DEFAULTS["width"],
    height: float = PANEL_CUT_DEFAULTS["height"],
    depth: float = PANEL_CUT_DEFAULTS["depth"],
    inset_margin: float = PANEL_CUT_DEFAULTS["inset_margin"],
    location: Vector3 = (0.0, 0.0, 0.0),
    axis: str = "Y",
    apply: bool = False,
    collection_name: str = PANEL_CUT_DEFAULTS["collection_name"],
    replace_collection: bool = True,
    dry_run: bool = PANEL_CUT_DEFAULTS["dry_run"],
    output_dir: str | Path | None = None,
) -> OperationManifest:
    """Create a generated panel primitive or controlled target boolean cut."""

    _validate_positive_dimension("width", width)
    _validate_positive_dimension("height", height)
    _validate_positive_dimension("depth", depth)
    _validate_positive_dimension("inset_margin", inset_margin)
    _validate_collection_name(collection_name)
    _validate_location(location)
    normalized_axis = _validate_axis(axis)
    resolved_target = _resolve_target_name(target, target_object)
    if apply:
        raise ValueError("apply=True is not supported until mesh snapshot rollback exists.")
    if inset_margin * 2 >= min(width, height):
        raise ValueError("inset_margin must be smaller than half of width and height.")

    manifest = OperationManifest(
        operation=PANEL_CUT_RECIPE_ID,
        inputs={
            "target": target,
            "target_object": target_object,
            "resolved_target": resolved_target,
            "width": width,
            "height": height,
            "depth": depth,
            "inset_margin": inset_margin,
            "location": location,
            "axis": normalized_axis,
            "apply": apply,
            "collection_name": collection_name,
            "replace_collection": replace_collection,
            "dry_run": dry_run,
            "output_dir": output_dir,
        },
    )
    manifest.record_event(
        "preflight",
        recipe_id=PANEL_CUT_RECIPE_ID,
        target=resolved_target,
    )
    manifest.record_collection(collection_name)

    if resolved_target is None:
        manifest.set_metadata(target=None, target_mutated=False)
        _set_generated_rollback(
            manifest,
            collection_name=collection_name,
            replace_collection=replace_collection,
        )
        dry_run_geometry = "dry_run_generated_panel_cut"
        runtime_geometry = _create_generated_panel
    else:
        manifest.set_metadata(
            target=resolved_target,
            target_mutated=False,
            rollback_supported=False,
            apply=False,
            axis=normalized_axis,
        )
        dry_run_geometry = "dry_run_controlled_panel_cut"
        runtime_geometry = None

    if dry_run:
        manifest.set_metadata(blender_required=False, geometry=dry_run_geometry)
        manifest.record_event("dry_run", message="No Blender data mutated.")
        manifest.complete()
        _write_manifest_artifact(manifest, output_dir)
        return manifest

    try:
        if resolved_target is None:
            return runtime_geometry(
                manifest,
                width=width,
                height=height,
                depth=depth,
                inset_margin=inset_margin,
                location=location,
                collection_name=collection_name,
                replace_collection=replace_collection,
                output_dir=output_dir,
            )
        return _create_target_panel_cut(
            manifest,
            target_object=resolved_target,
            width=width,
            height=height,
            depth=depth,
            axis=normalized_axis,
            location=location,
            collection_name=collection_name,
            replace_collection=replace_collection,
            output_dir=output_dir,
        )
    except Exception as exc:  # noqa: BLE001 - recipe returns failed manifests for runtime errors
        manifest.fail(f"{type(exc).__name__}: {exc}")
        _write_manifest_artifact(manifest, output_dir)
    return manifest
