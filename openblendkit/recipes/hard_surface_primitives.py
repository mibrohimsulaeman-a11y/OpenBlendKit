"""Reusable native hard-surface primitive recipes for OpenBlendKit."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from openblendkit.core.blender_runtime import (
    create_or_replace_collection,
    make_material,
    require_bpy,
)
from openblendkit.core.capture import render_preview as render_preview_artifact
from openblendkit.core.artifacts import resolve_artifact_file
from openblendkit.core.manifest import OperationManifest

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


# Compatibility exports for callers that imported primitive handlers from this module.
# New code should import from hard_surface_panel, hard_surface_patterns,
# hard_surface_modifiers, or hard_surface_tiles by concern.

_HANDLER_MODULES = {
    "panel_cut": ".hard_surface_panel",
    "vent_pattern": ".hard_surface_patterns",
    "bolt_pattern": ".hard_surface_patterns",
    "bevel_weighted_normal": ".hard_surface_modifiers",
    "control_panel_tile_v2": ".hard_surface_tiles",
}


def __getattr__(name: str) -> Any:
    module_name = _HANDLER_MODULES.get(name)
    if module_name is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")

    from importlib import import_module

    module = import_module(module_name, package=__package__)
    value = getattr(module, name)
    globals()[name] = value
    return value


__all__ = (
    "PANEL_CUT_RECIPE_ID",
    "VENT_PATTERN_RECIPE_ID",
    "BOLT_PATTERN_RECIPE_ID",
    "BEVEL_WEIGHTED_NORMAL_RECIPE_ID",
    "CONTROL_PANEL_TILE_V2_RECIPE_ID",
    "PANEL_CUT_DEFAULTS",
    "VENT_PATTERN_DEFAULTS",
    "BOLT_PATTERN_DEFAULTS",
    "BEVEL_WEIGHTED_NORMAL_DEFAULTS",
    "CONTROL_PANEL_TILE_V2_DEFAULTS",
    "panel_cut",
    "vent_pattern",
    "bolt_pattern",
    "bevel_weighted_normal",
    "control_panel_tile_v2",
)
