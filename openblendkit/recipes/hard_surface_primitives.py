"""Reusable native hard-surface primitive recipes for OpenBlendKit."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from openblendkit.core.blender_runtime import (
    create_cube_object,
    create_cylinder_object,
    create_or_replace_collection,
    get_blender_version,
    make_material,
    require_bpy,
)
from openblendkit.core.capture import render_preview as render_preview_artifact
from openblendkit.core.artifacts import resolve_artifact_file
from openblendkit.core.manifest import OperationManifest
from openblendkit.core.mutation import RESTORE_MODIFIERS_STRATEGY, capture_modifier_snapshot

PANEL_CUT_RECIPE_ID = "hard_surface.panel_cut.v1"
VENT_PATTERN_RECIPE_ID = "hard_surface.vent_pattern.v1"
BOLT_PATTERN_RECIPE_ID = "hard_surface.bolt_pattern.v1"
BEVEL_WEIGHTED_NORMAL_RECIPE_ID = "hard_surface.bevel_weighted_normal.v1"
CONTROL_PANEL_TILE_V2_RECIPE_ID = "hard_surface.control_panel_tile.v2"

PANEL_CUT_DEFAULTS = {
    "width": 1.0,
    "height": 0.35,
    "depth": 0.04,
    "inset_margin": 0.06,
    "collection_name": "OpenBlendKit_PanelCut",
    "dry_run": True,
}

VENT_PATTERN_DEFAULTS = {
    "slat_count": 6,
    "width": 1.36,
    "height": 0.8,
    "depth": 0.05,
    "slat_thickness": 0.045,
    "collection_name": "OpenBlendKit_VentPattern",
    "dry_run": False,
}

BOLT_PATTERN_DEFAULTS = {
    "bolt_count": 8,
    "width": 4.0,
    "height": 2.5,
    "depth": 0.03,
    "pattern": "perimeter",
    "collection_name": "OpenBlendKit_BoltPattern",
    "dry_run": False,
}

BEVEL_WEIGHTED_NORMAL_DEFAULTS = {
    "amount": 0.03,
    "segments": 1,
    "dry_run": False,
}

CONTROL_PANEL_TILE_V2_DEFAULTS = {
    "width": 4.0,
    "height": 2.5,
    "depth": 0.18,
    "vent_count": 6,
    "bolt_count": 8,
    "collection_name": "OpenBlendKit_ControlPanelTileV2",
    "dry_run": False,
}

DARK_PANEL_MATERIAL = (0.05, 0.055, 0.065, 1.0)
ACCENT_MATERIAL = (0.12, 0.18, 0.24, 1.0)
VENT_MATERIAL = (0.015, 0.017, 0.02, 1.0)
BOLT_MATERIAL = (0.45, 0.42, 0.36, 1.0)

Vector3 = tuple[float, float, float]


def _validate_positive_dimension(name: str, value: float) -> None:
    if value <= 0:
        raise ValueError(f"{name} must be positive.")


def _validate_count(name: str, value: int, maximum: int) -> None:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an integer.")
    if value < 0 or value > maximum:
        raise ValueError(f"{name} must be between 0 and {maximum}.")


def _validate_segments(segments: int) -> None:
    if isinstance(segments, bool) or not isinstance(segments, int):
        raise ValueError("segments must be an integer.")
    if segments < 1 or segments > 8:
        raise ValueError("segments must be between 1 and 8.")


def _validate_collection_name(collection_name: str) -> None:
    if not collection_name.strip():
        raise ValueError("collection_name must not be empty.")


def _validate_location(location: Vector3) -> None:
    if len(location) != 3:
        raise ValueError("location must contain three coordinates.")


def _write_manifest_artifact(
    manifest: OperationManifest,
    output_dir: str | Path | None,
    *,
    filename: str = "manifest.json",
) -> Path | None:
    if output_dir is None:
        return None
    manifest_path = resolve_artifact_file(
        output_dir,
        filename,
        operation_name=manifest.operation,
        suffix=".json",
    )
    if str(manifest_path) not in manifest.artifacts:
        manifest.record_artifact(manifest_path)
    manifest_path.write_text(
        json.dumps(manifest.to_dict(), indent=2, sort_keys=True),
        encoding="utf-8",
    )
    return manifest_path


def _get_or_create_collection(collection_name: str, *, replace_collection: bool) -> Any:
    if replace_collection:
        return create_or_replace_collection(collection_name)

    bpy = require_bpy()
    collection = bpy.data.collections.get(collection_name)
    if collection is None:
        collection = bpy.data.collections.new(collection_name)
        bpy.context.scene.collection.children.link(collection)
    return collection


def _ensure_bevel_modifier(obj: Any, amount: float, segments: int = 1) -> Any:
    modifier = obj.modifiers.get("OBK_bevel")
    if modifier is None:
        modifier = obj.modifiers.new(name="OBK_bevel", type="BEVEL")
    modifier.width = amount
    modifier.segments = segments
    return modifier


def _ensure_weighted_normal_modifier(obj: Any) -> Any:
    modifier = obj.modifiers.get("OBK_weighted_normal")
    if modifier is None:
        modifier = obj.modifiers.new(name="OBK_weighted_normal", type="WEIGHTED_NORMAL")
    if hasattr(modifier, "keep_sharp"):
        modifier.keep_sharp = True
    return modifier

def _record_created(manifest: OperationManifest, obj: Any, *, modified: bool = True) -> None:
    manifest.record_created_object(obj.name)
    if modified:
        manifest.record_modified_object(obj.name)


def _set_generated_rollback(
    manifest: OperationManifest,
    *,
    collection_name: str,
    replace_collection: bool,
) -> None:
    if replace_collection:
        manifest.set_rollback_hint(strategy="delete_collection", collection=collection_name)
        manifest.set_metadata(rollback_supported=True)
        return
    manifest.set_metadata(
        rollback_supported=False,
        rollback_reason="Recipe wrote into an existing or caller-owned collection.",
    )


def _panel_materials() -> dict[str, Any]:
    return {
        "panel": make_material("OBK_dark_panel", DARK_PANEL_MATERIAL),
        "accent": make_material("OBK_accent_bluegray", ACCENT_MATERIAL),
        "vent": make_material("OBK_vent_dark", VENT_MATERIAL),
        "bolt": make_material("OBK_bolt_warm_metal", BOLT_MATERIAL),
    }


def _bolt_positions(width: float, height: float, count: int) -> list[tuple[float, float]]:
    margin_x = width * 0.08
    margin_z = height * 0.10
    positions = [
        (-width / 2 + margin_x, margin_z),
        (0.0, margin_z),
        (width / 2 - margin_x, margin_z),
        (-width / 2 + margin_x, height / 2),
        (width / 2 - margin_x, height / 2),
        (-width / 2 + margin_x, height - margin_z),
        (0.0, height - margin_z),
        (width / 2 - margin_x, height - margin_z),
    ]
    if count <= len(positions):
        return positions[:count]

    extra = count - len(positions)
    for index in range(extra):
        t = index / max(1, extra)
        x = -width / 2 + margin_x + t * (width - 2 * margin_x)
        z = height * 0.5 + (0.08 if index % 2 == 0 else -0.08)
        positions.append((x, z))
    return positions


def _merge_child_manifest(parent: OperationManifest, child: OperationManifest) -> None:
    for name in child.created_objects:
        parent.record_created_object(name)
    for name in child.modified_objects:
        parent.record_modified_object(name)
    for collection_name in child.collections:
        parent.record_collection(collection_name)
    parent.record_event(
        "subrecipe_completed",
        recipe_id=child.operation,
        status=child.status,
        created_objects=len(child.created_objects),
        modified_objects=len(child.modified_objects),
        errors=list(child.errors),
    )
    if child.status != "completed":
        raise RuntimeError(f"Subrecipe failed: {child.operation}: {child.errors}")


def _add_camera_and_light(
    manifest: OperationManifest,
    collection: Any,
    *,
    width: float,
    height: float,
) -> None:
    bpy = require_bpy()
    camera_data = bpy.data.cameras.new("OBK_control_panel_v2_camera_data")
    camera = bpy.data.objects.new("OBK_control_panel_v2_camera", camera_data)
    collection.objects.link(camera)
    camera.location = (0.0, -max(width, height) * 2.2, height * 0.6)
    target = (0.0, 0.0, height * 0.5)
    direction = None
    if hasattr(bpy, "mathutils"):
        direction = bpy.mathutils.Vector(target) - camera.location
    if direction is None:
        from mathutils import Vector  # type: ignore[import-not-found]

        direction = Vector(target) - camera.location
    camera.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.camera = camera
    manifest.record_created_object(camera.name)

    light_data = bpy.data.lights.new("OBK_control_panel_v2_key_light_data", type="AREA")
    light_data.energy = 450
    light_data.size = max(width, height) * 1.5
    light = bpy.data.objects.new("OBK_control_panel_v2_key_light", light_data)
    collection.objects.link(light)
    light.location = (0.0, -height * 1.2, height * 1.4)
    manifest.record_created_object(light.name)


def _render_preview(manifest: OperationManifest, output_dir: str | Path | None) -> None:
    if output_dir is None:
        manifest.record_event("render_preview_skipped", reason="output_dir is required")
        return
    preview_path = render_preview_artifact(output_dir=output_dir)
    manifest.record_artifact(preview_path)
    manifest.record_event(
        "render_preview_saved",
        path=str(preview_path),
        bytes=preview_path.stat().st_size,
    )


def _save_blend_file(
    manifest: OperationManifest,
    output_dir: str | Path | None,
    *,
    filename: str,
) -> None:
    if output_dir is None:
        manifest.record_event("save_blend_skipped", reason="output_dir is required")
        return
    bpy = require_bpy()
    blend_path = resolve_artifact_file(
        output_dir,
        filename,
        operation_name=manifest.operation,
        suffix=".blend",
    )
    for stale_path in (blend_path, blend_path.with_suffix(".blend1")):
        if stale_path.exists():
            stale_path.unlink()
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))
    stale_backup = blend_path.with_suffix(".blend1")
    if stale_backup.exists():
        stale_backup.unlink()
    manifest.record_artifact(blend_path)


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


def vent_pattern(
    *,
    slat_count: int = VENT_PATTERN_DEFAULTS["slat_count"],
    width: float = VENT_PATTERN_DEFAULTS["width"],
    height: float = VENT_PATTERN_DEFAULTS["height"],
    depth: float = VENT_PATTERN_DEFAULTS["depth"],
    slat_thickness: float = VENT_PATTERN_DEFAULTS["slat_thickness"],
    location: Vector3 = (0.0, 0.0, 0.0),
    collection_name: str = VENT_PATTERN_DEFAULTS["collection_name"],
    replace_collection: bool = True,
    dry_run: bool = VENT_PATTERN_DEFAULTS["dry_run"],
    output_dir: str | Path | None = None,
) -> OperationManifest:
    """Create a deterministic generated vent/slat pattern."""

    _validate_count("slat_count", slat_count, 64)
    _validate_positive_dimension("width", width)
    _validate_positive_dimension("height", height)
    _validate_positive_dimension("depth", depth)
    _validate_positive_dimension("slat_thickness", slat_thickness)
    _validate_collection_name(collection_name)
    _validate_location(location)

    manifest = OperationManifest(
        operation=VENT_PATTERN_RECIPE_ID,
        inputs={
            "slat_count": slat_count,
            "width": width,
            "height": height,
            "depth": depth,
            "slat_thickness": slat_thickness,
            "location": location,
            "collection_name": collection_name,
            "replace_collection": replace_collection,
            "dry_run": dry_run,
            "output_dir": output_dir,
        },
    )
    manifest.record_event("preflight", recipe_id=VENT_PATTERN_RECIPE_ID)
    manifest.record_collection(collection_name)
    _set_generated_rollback(
        manifest,
        collection_name=collection_name,
        replace_collection=replace_collection,
    )

    if dry_run:
        manifest.set_metadata(blender_required=False, geometry="dry_run_vent_pattern")
        manifest.record_event("dry_run", message="No Blender data mutated.")
        manifest.complete()
        _write_manifest_artifact(manifest, output_dir)
        return manifest

    try:
        collection = _get_or_create_collection(
            collection_name,
            replace_collection=replace_collection,
        )
        manifest.set_metadata(
            blender_version=get_blender_version(),
            geometry="generated_vent_pattern",
        )
        material = make_material("OBK_vent_dark", VENT_MATERIAL)
        x, y, z = location
        spacing = height / max(slat_count, 1)
        start_z = z + (spacing / 2 if slat_count else 0.0)
        for index in range(slat_count):
            slat = create_cube_object(
                f"OBK_vent_slat_{index + 1:02d}",
                dimensions=(width, depth, slat_thickness),
                location=(x, y, start_z + index * spacing),
                collection=collection,
                material=material,
            )
            _ensure_bevel_modifier(slat, amount=slat_thickness * 0.35, segments=1)
            _ensure_weighted_normal_modifier(slat)
            _record_created(manifest, slat)
        manifest.record_event(
            "geometry_created",
            collection=collection.name,
            object_count=slat_count,
        )
        manifest.complete()
        _write_manifest_artifact(manifest, output_dir)
    except Exception as exc:  # noqa: BLE001
        manifest.fail(f"{type(exc).__name__}: {exc}")
        _write_manifest_artifact(manifest, output_dir)
    return manifest


def bolt_pattern(
    *,
    bolt_count: int = BOLT_PATTERN_DEFAULTS["bolt_count"],
    width: float = BOLT_PATTERN_DEFAULTS["width"],
    height: float = BOLT_PATTERN_DEFAULTS["height"],
    radius: float | None = None,
    depth: float = BOLT_PATTERN_DEFAULTS["depth"],
    location: Vector3 = (0.0, 0.0, 0.0),
    pattern: str = BOLT_PATTERN_DEFAULTS["pattern"],
    collection_name: str = BOLT_PATTERN_DEFAULTS["collection_name"],
    replace_collection: bool = True,
    dry_run: bool = BOLT_PATTERN_DEFAULTS["dry_run"],
    output_dir: str | Path | None = None,
) -> OperationManifest:
    """Create a deterministic generated bolt/greeble placement pattern."""

    _validate_count("bolt_count", bolt_count, 64)
    _validate_positive_dimension("width", width)
    _validate_positive_dimension("height", height)
    _validate_positive_dimension("depth", depth)
    if radius is not None:
        _validate_positive_dimension("radius", radius)
    if pattern != "perimeter":
        raise ValueError("pattern must be 'perimeter'.")
    _validate_collection_name(collection_name)
    _validate_location(location)

    resolved_radius = radius if radius is not None else min(width, height) * 0.025
    manifest = OperationManifest(
        operation=BOLT_PATTERN_RECIPE_ID,
        inputs={
            "bolt_count": bolt_count,
            "width": width,
            "height": height,
            "radius": resolved_radius,
            "depth": depth,
            "location": location,
            "pattern": pattern,
            "collection_name": collection_name,
            "replace_collection": replace_collection,
            "dry_run": dry_run,
            "output_dir": output_dir,
        },
    )
    manifest.record_event("preflight", recipe_id=BOLT_PATTERN_RECIPE_ID)
    manifest.record_collection(collection_name)
    _set_generated_rollback(
        manifest,
        collection_name=collection_name,
        replace_collection=replace_collection,
    )

    if dry_run:
        manifest.set_metadata(blender_required=False, geometry="dry_run_bolt_pattern")
        manifest.record_event("dry_run", message="No Blender data mutated.")
        manifest.complete()
        _write_manifest_artifact(manifest, output_dir)
        return manifest

    try:
        collection = _get_or_create_collection(
            collection_name,
            replace_collection=replace_collection,
        )
        manifest.set_metadata(
            blender_version=get_blender_version(),
            geometry="generated_bolt_pattern",
        )
        material = make_material("OBK_bolt_warm_metal", BOLT_MATERIAL)
        base_x, base_y, base_z = location
        for index, (x, z) in enumerate(_bolt_positions(width, height, bolt_count), start=1):
            bolt = create_cylinder_object(
                f"OBK_bolt_{index:02d}",
                radius=resolved_radius,
                depth=depth,
                location=(base_x + x, base_y, base_z + z),
                collection=collection,
                material=material,
                vertices=20,
                axis="Y",
            )
            _ensure_bevel_modifier(bolt, amount=resolved_radius * 0.15, segments=1)
            _ensure_weighted_normal_modifier(bolt)
            _record_created(manifest, bolt)
        manifest.record_event(
            "geometry_created",
            collection=collection.name,
            object_count=bolt_count,
        )
        manifest.complete()
        _write_manifest_artifact(manifest, output_dir)
    except Exception as exc:  # noqa: BLE001
        manifest.fail(f"{type(exc).__name__}: {exc}")
        _write_manifest_artifact(manifest, output_dir)
    return manifest


def _resolve_candidate_objects(
    *,
    collection_name: str | None,
    object_names: list[str] | tuple[str, ...] | None,
) -> list[Any]:
    bpy = require_bpy()
    objects: list[Any] = []
    seen: set[str] = set()
    if collection_name is not None:
        collection = bpy.data.collections.get(collection_name)
        if collection is None:
            raise ValueError(f"Collection not found: {collection_name}")
        for obj in collection.objects:
            if obj.name not in seen:
                objects.append(obj)
                seen.add(obj.name)
    for name in object_names or []:
        obj = bpy.data.objects.get(name)
        if obj is None:
            raise ValueError(f"Object not found: {name}")
        if obj.name not in seen:
            objects.append(obj)
            seen.add(obj.name)
    return objects


def bevel_weighted_normal(
    *,
    collection_name: str | None = None,
    object_names: list[str] | tuple[str, ...] | None = None,
    amount: float = BEVEL_WEIGHTED_NORMAL_DEFAULTS["amount"],
    segments: int = BEVEL_WEIGHTED_NORMAL_DEFAULTS["segments"],
    dry_run: bool = BEVEL_WEIGHTED_NORMAL_DEFAULTS["dry_run"],
    output_dir: str | Path | None = None,
) -> OperationManifest:
    """Apply or update idempotent bevel and weighted-normal modifiers."""

    _validate_positive_dimension("amount", amount)
    _validate_segments(segments)
    if collection_name is None and not object_names:
        raise ValueError("collection_name or object_names is required.")
    if collection_name is not None:
        _validate_collection_name(collection_name)

    manifest = OperationManifest(
        operation=BEVEL_WEIGHTED_NORMAL_RECIPE_ID,
        inputs={
            "collection_name": collection_name,
            "object_names": list(object_names or []),
            "amount": amount,
            "segments": segments,
            "dry_run": dry_run,
            "output_dir": output_dir,
        },
    )
    manifest.record_event("preflight", recipe_id=BEVEL_WEIGHTED_NORMAL_RECIPE_ID)
    if collection_name is not None:
        manifest.record_collection(collection_name)
    manifest.set_metadata(mutation_contract="modifier_stack")

    if dry_run:
        manifest.set_metadata(
            blender_required=False,
            geometry="dry_run_modifier_cleanup",
            rollback_supported=False,
            rollback_reason="No Blender data mutated during dry run.",
        )
        manifest.record_event("dry_run", message="No Blender data mutated.")
        manifest.complete()
        _write_manifest_artifact(manifest, output_dir)
        return manifest

    try:
        candidates = _resolve_candidate_objects(
            collection_name=collection_name,
            object_names=object_names,
        )
        mesh_objects = [obj for obj in candidates if getattr(obj, "type", None) == "MESH"]
        snapshot = capture_modifier_snapshot(mesh_objects)
        for obj in candidates:
            if getattr(obj, "type", None) != "MESH":
                manifest.record_event("object_skipped", object=obj.name, reason="not_mesh")
                continue
            _ensure_bevel_modifier(obj, amount=amount, segments=segments)
            _ensure_weighted_normal_modifier(obj)
            manifest.record_modified_object(obj.name)
        mesh_count = len(mesh_objects)
        if mesh_count:
            manifest.set_rollback_hint(
                strategy=RESTORE_MODIFIERS_STRATEGY,
                modifier_snapshot=snapshot,
            )
            manifest.set_metadata(rollback_supported=True)
        else:
            manifest.set_metadata(
                rollback_supported=False,
                rollback_reason="No mesh objects matched cleanup target.",
            )
        manifest.set_metadata(
            blender_version=get_blender_version(),
            geometry="modifier_cleanup",
        )
        manifest.record_event("modifiers_applied", object_count=mesh_count)
        manifest.complete()
        _write_manifest_artifact(manifest, output_dir)
    except Exception as exc:  # noqa: BLE001
        manifest.fail(f"{type(exc).__name__}: {exc}")
        _write_manifest_artifact(manifest, output_dir)
    return manifest


def _control_panel_v2_inputs(
    *,
    width: float,
    height: float,
    depth: float,
    vent_count: int,
    bolt_count: int,
    collection_name: str,
    output_dir: str | Path | None,
    save_blend: bool,
    render_preview: bool,
    dry_run: bool,
) -> dict[str, Any]:
    return {
        "width": width,
        "height": height,
        "depth": depth,
        "vent_count": vent_count,
        "bolt_count": bolt_count,
        "collection_name": collection_name,
        "output_dir": output_dir,
        "save_blend": save_blend,
        "render_preview": render_preview,
        "dry_run": dry_run,
    }


def control_panel_tile_v2(
    *,
    width: float = CONTROL_PANEL_TILE_V2_DEFAULTS["width"],
    height: float = CONTROL_PANEL_TILE_V2_DEFAULTS["height"],
    depth: float = CONTROL_PANEL_TILE_V2_DEFAULTS["depth"],
    vent_count: int = CONTROL_PANEL_TILE_V2_DEFAULTS["vent_count"],
    bolt_count: int = CONTROL_PANEL_TILE_V2_DEFAULTS["bolt_count"],
    collection_name: str = CONTROL_PANEL_TILE_V2_DEFAULTS["collection_name"],
    output_dir: str | Path | None = None,
    save_blend: bool = False,
    render_preview: bool = False,
    dry_run: bool = CONTROL_PANEL_TILE_V2_DEFAULTS["dry_run"],
) -> OperationManifest:
    """Compose the control-panel tile from reusable primitive recipes."""

    _validate_positive_dimension("width", width)
    _validate_positive_dimension("height", height)
    _validate_positive_dimension("depth", depth)
    _validate_count("vent_count", vent_count, 32)
    _validate_count("bolt_count", bolt_count, 64)
    _validate_collection_name(collection_name)

    manifest = OperationManifest(
        operation=CONTROL_PANEL_TILE_V2_RECIPE_ID,
        inputs=_control_panel_v2_inputs(
            width=width,
            height=height,
            depth=depth,
            vent_count=vent_count,
            bolt_count=bolt_count,
            collection_name=collection_name,
            output_dir=output_dir,
            save_blend=save_blend,
            render_preview=render_preview,
            dry_run=dry_run,
        ),
    )
    manifest.record_event("preflight", recipe_id=CONTROL_PANEL_TILE_V2_RECIPE_ID)
    manifest.record_collection(collection_name)
    manifest.set_rollback_hint(strategy="delete_collection", collection=collection_name)
    manifest.set_metadata(
        composition=[
            PANEL_CUT_RECIPE_ID,
            VENT_PATTERN_RECIPE_ID,
            BOLT_PATTERN_RECIPE_ID,
            BEVEL_WEIGHTED_NORMAL_RECIPE_ID,
        ],
        rollback_supported=True,
    )

    if dry_run:
        manifest.set_metadata(blender_required=False, geometry="dry_run_composed_primitives")
        for child in (
            panel_cut(
                width=width,
                height=height,
                depth=depth,
                collection_name=collection_name,
                replace_collection=False,
                dry_run=True,
            ),
            vent_pattern(
                slat_count=vent_count,
                width=width * 0.34,
                height=height * 0.32,
                depth=depth * 0.30,
                collection_name=collection_name,
                replace_collection=False,
                dry_run=True,
            ),
            bolt_pattern(
                bolt_count=bolt_count,
                width=width,
                height=height,
                depth=depth * 0.16,
                collection_name=collection_name,
                replace_collection=False,
                dry_run=True,
            ),
            bevel_weighted_normal(collection_name=collection_name, dry_run=True),
        ):
            _merge_child_manifest(manifest, child)
        manifest.record_event("dry_run", message="No Blender data mutated.")
        manifest.complete()
        _write_manifest_artifact(manifest, output_dir)
        return manifest

    try:
        bpy = require_bpy()
        collection = create_or_replace_collection(collection_name)
        manifest.set_metadata(blender_version=get_blender_version(), geometry="composed_primitives")
        front_y = -depth / 2
        child_specs = [
            (
                PANEL_CUT_RECIPE_ID,
                {
                    "width": width,
                    "height": height,
                    "depth": depth,
                    "inset_margin": min(width, height) * 0.06,
                    "location": (0.0, 0.0, 0.0),
                    "collection_name": collection_name,
                    "replace_collection": False,
                    "dry_run": False,
                },
            ),
            (
                VENT_PATTERN_RECIPE_ID,
                {
                    "slat_count": vent_count,
                    "width": width * 0.34,
                    "height": height * 0.32,
                    "depth": depth * 0.30,
                    "slat_thickness": max(height * 0.018, 0.018),
                    "location": (-width * 0.18, front_y - depth * 0.15, height * 0.36),
                    "collection_name": collection_name,
                    "replace_collection": False,
                    "dry_run": False,
                },
            ),
            (
                BOLT_PATTERN_RECIPE_ID,
                {
                    "bolt_count": bolt_count,
                    "width": width,
                    "height": height,
                    "radius": min(width, height) * 0.025,
                    "depth": depth * 0.16,
                    "location": (0.0, front_y - depth * 0.08, 0.0),
                    "collection_name": collection_name,
                    "replace_collection": False,
                    "dry_run": False,
                },
            ),
        ]
        for recipe_id, kwargs in child_specs:
            manifest.record_event("subrecipe_started", recipe_id=recipe_id)
            if recipe_id == PANEL_CUT_RECIPE_ID:
                child = panel_cut(**kwargs)
            elif recipe_id == VENT_PATTERN_RECIPE_ID:
                child = vent_pattern(**kwargs)
            else:
                child = bolt_pattern(**kwargs)
            _merge_child_manifest(manifest, child)

        manifest.record_event("subrecipe_started", recipe_id=BEVEL_WEIGHTED_NORMAL_RECIPE_ID)
        cleanup = bevel_weighted_normal(collection_name=collection_name, amount=0.03, segments=1)
        _merge_child_manifest(manifest, cleanup)
        _add_camera_and_light(manifest, collection, width=width, height=height)
        manifest.record_event(
            "geometry_created",
            collection=collection.name,
            object_count=len(collection.objects),
        )
        if render_preview:
            _render_preview(manifest, output_dir)
        if save_blend:
            _save_blend_file(manifest, output_dir, filename="control_panel_tile_v2.blend")
        manifest.complete()
        _write_manifest_artifact(manifest, output_dir)
        bpy.context.view_layer.update()
    except Exception as exc:  # noqa: BLE001
        manifest.fail(f"{type(exc).__name__}: {exc}")
        _write_manifest_artifact(manifest, output_dir)
    return manifest
