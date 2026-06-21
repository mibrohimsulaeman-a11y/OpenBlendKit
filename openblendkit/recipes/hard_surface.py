"""Native hard-surface recipes for OpenBlendKit."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from openblendkit.core.capture import render_preview as render_preview_artifact
from openblendkit.core.artifacts import resolve_artifact_file
from openblendkit.core.blender_runtime import (
    add_bevel_modifier,
    add_weighted_normal_modifier,
    create_cube_object,
    create_cylinder_object,
    create_or_replace_collection,
    get_blender_version,
    make_material,
    require_bpy,
)
from openblendkit.core.manifest import OperationManifest

from .registry import Recipe, RecipeRegistry
from .hard_surface_modifiers import bevel_weighted_normal
from .hard_surface_panel import panel_cut
from .hard_surface_patterns import bolt_pattern, vent_pattern
from .hard_surface_primitives import (
    BEVEL_WEIGHTED_NORMAL_RECIPE_ID,
    BOLT_PATTERN_RECIPE_ID,
    CONTROL_PANEL_TILE_V2_RECIPE_ID,
    VENT_PATTERN_RECIPE_ID,
)
from .hard_surface_tiles import control_panel_tile_v2


PANEL_CUT_RECIPE_ID = "hard_surface.panel_cut.v1"
CONTROL_PANEL_TILE_RECIPE_ID = "hard_surface.control_panel_tile.v1"


CONTROL_PANEL_TILE_DEFAULTS = {
    "width": 4.0,
    "height": 2.5,
    "depth": 0.18,
    "vent_count": 6,
    "bolt_count": 8,
    "collection_name": "OpenBlendKit_ControlPanelTile",
    "dry_run": False,
}


# Basic material palette. These values are intentionally simple and native-only.
DARK_PANEL_MATERIAL = (0.05, 0.055, 0.065, 1.0)
ACCENT_MATERIAL = (0.12, 0.18, 0.24, 1.0)
VENT_MATERIAL = (0.015, 0.017, 0.02, 1.0)
BOLT_MATERIAL = (0.45, 0.42, 0.36, 1.0)


def _validate_positive_dimension(name: str, value: float) -> None:
    if value <= 0:
        raise ValueError(f"{name} must be positive.")


def _validate_count(name: str, value: int, maximum: int) -> None:
    if value < 0 or value > maximum:
        raise ValueError(f"{name} must be between 0 and {maximum}.")


def _control_panel_inputs(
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


def _validate_control_panel_parameters(
    *,
    width: float,
    height: float,
    depth: float,
    vent_count: int,
    bolt_count: int,
    collection_name: str,
) -> None:
    _validate_positive_dimension("width", width)
    _validate_positive_dimension("height", height)
    _validate_positive_dimension("depth", depth)
    _validate_count("vent_count", vent_count, 32)
    _validate_count("bolt_count", bolt_count, 64)
    if not collection_name.strip():
        raise ValueError("collection_name must not be empty.")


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


def _record_created(manifest: OperationManifest, obj: Any, *, modified: bool = False) -> None:
    manifest.record_created_object(obj.name)
    if modified:
        manifest.record_modified_object(obj.name)


def _write_manifest_artifact(
    manifest: OperationManifest,
    output_dir: str | Path | None,
) -> Path | None:
    if output_dir is None:
        return None
    manifest_path = resolve_artifact_file(
        output_dir,
        "manifest.json",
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


def _add_camera_and_light(
    manifest: OperationManifest,
    collection: Any,
    *,
    width: float,
    height: float,
) -> None:
    bpy = require_bpy()
    camera_data = bpy.data.cameras.new("OBK_control_panel_camera_data")
    camera = bpy.data.objects.new("OBK_control_panel_camera", camera_data)
    collection.objects.link(camera)
    camera.location = (0.0, -max(width, height) * 2.2, height * 0.6)
    target = (0.0, 0.0, height * 0.5)
    direction = (
        bpy.mathutils.Vector(target) - camera.location
        if hasattr(bpy, "mathutils")
        else None
    )
    if direction is None:
        from mathutils import Vector  # type: ignore[import-not-found]

        direction = Vector(target) - camera.location
    camera.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.camera = camera
    manifest.record_created_object(camera.name)

    light_data = bpy.data.lights.new("OBK_control_panel_key_light_data", type="AREA")
    light_data.energy = 450
    light_data.size = max(width, height) * 1.5
    light = bpy.data.objects.new("OBK_control_panel_key_light", light_data)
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


def _save_blend_file(manifest: OperationManifest, output_dir: str | Path | None) -> None:
    if output_dir is None:
        manifest.record_event("save_blend_skipped", reason="output_dir is required")
        return
    bpy = require_bpy()
    blend_path = resolve_artifact_file(
        output_dir,
        "control_panel_tile.blend",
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


def control_panel_tile(
    *,
    width: float = CONTROL_PANEL_TILE_DEFAULTS["width"],
    height: float = CONTROL_PANEL_TILE_DEFAULTS["height"],
    depth: float = CONTROL_PANEL_TILE_DEFAULTS["depth"],
    vent_count: int = CONTROL_PANEL_TILE_DEFAULTS["vent_count"],
    bolt_count: int = CONTROL_PANEL_TILE_DEFAULTS["bolt_count"],
    collection_name: str = CONTROL_PANEL_TILE_DEFAULTS["collection_name"],
    output_dir: str | Path | None = None,
    save_blend: bool = False,
    render_preview: bool = False,
    dry_run: bool = CONTROL_PANEL_TILE_DEFAULTS["dry_run"],
) -> OperationManifest:
    """Create a repeatable native Blender hard-surface control-panel tile."""

    _validate_control_panel_parameters(
        width=width,
        height=height,
        depth=depth,
        vent_count=vent_count,
        bolt_count=bolt_count,
        collection_name=collection_name,
    )
    manifest = OperationManifest(
        operation=CONTROL_PANEL_TILE_RECIPE_ID,
        inputs=_control_panel_inputs(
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
    manifest.record_event("preflight", recipe_id=CONTROL_PANEL_TILE_RECIPE_ID)
    manifest.record_collection(collection_name)
    manifest.set_rollback_hint(strategy="delete_collection", collection=collection_name)

    if dry_run:
        manifest.set_metadata(blender_required=False, geometry="dry_run_manifest_only")
        manifest.record_event("dry_run", message="No Blender data mutated.")
        manifest.complete()
        _write_manifest_artifact(manifest, output_dir)
        return manifest

    try:
        bpy = require_bpy()
        collection = create_or_replace_collection(collection_name)
        manifest.set_metadata(blender_version=get_blender_version(), geometry="native_primitives")

        panel_material = make_material("OBK_dark_panel", DARK_PANEL_MATERIAL)
        accent_material = make_material("OBK_accent_bluegray", ACCENT_MATERIAL)
        vent_material = make_material("OBK_vent_dark", VENT_MATERIAL)
        bolt_material = make_material("OBK_bolt_warm_metal", BOLT_MATERIAL)

        front_y = -depth / 2
        base = create_cube_object(
            "OBK_panel_base",
            dimensions=(width, depth, height),
            location=(0.0, 0.0, height / 2),
            collection=collection,
            material=panel_material,
        )
        add_bevel_modifier(base, amount=min(width, height) * 0.025, segments=2)
        add_weighted_normal_modifier(base)
        _record_created(manifest, base, modified=True)

        strip_depth = depth * 0.22
        strip_height = height * 0.035
        top_strip = create_cube_object(
            "OBK_panel_top_inset",
            dimensions=(width * 0.84, strip_depth, strip_height),
            location=(0.0, front_y - strip_depth / 2, height * 0.82),
            collection=collection,
            material=accent_material,
        )
        bottom_strip = create_cube_object(
            "OBK_panel_bottom_inset",
            dimensions=(width * 0.84, strip_depth, strip_height),
            location=(0.0, front_y - strip_depth / 2, height * 0.18),
            collection=collection,
            material=accent_material,
        )
        for strip in (top_strip, bottom_strip):
            add_bevel_modifier(strip, amount=strip_height * 0.4, segments=1)
            add_weighted_normal_modifier(strip)
            _record_created(manifest, strip, modified=True)

        if vent_count:
            slat_width = width * 0.34
            slat_height = max(height * 0.018, 0.018)
            slat_depth = depth * 0.30
            spacing = height * 0.32 / max(vent_count, 1)
            start_z = height * 0.36
            for index in range(vent_count):
                z = start_z + index * spacing
                slat = create_cube_object(
                    f"OBK_vent_slat_{index + 1:02d}",
                    dimensions=(slat_width, slat_depth, slat_height),
                    location=(-width * 0.18, front_y - slat_depth / 2, z),
                    collection=collection,
                    material=vent_material,
                )
                add_bevel_modifier(slat, amount=slat_height * 0.35, segments=1)
                add_weighted_normal_modifier(slat)
                _record_created(manifest, slat, modified=True)

        bolt_radius = min(width, height) * 0.025
        bolt_depth = depth * 0.16
        for index, (x, z) in enumerate(_bolt_positions(width, height, bolt_count), start=1):
            bolt = create_cylinder_object(
                f"OBK_bolt_{index:02d}",
                radius=bolt_radius,
                depth=bolt_depth,
                location=(x, front_y - bolt_depth / 2, z),
                collection=collection,
                material=bolt_material,
                vertices=20,
                axis="Y",
            )
            add_bevel_modifier(bolt, amount=bolt_radius * 0.15, segments=1)
            add_weighted_normal_modifier(bolt)
            _record_created(manifest, bolt, modified=True)

        _add_camera_and_light(manifest, collection, width=width, height=height)
        manifest.record_event(
            "geometry_created",
            collection=collection.name,
            object_count=len(collection.objects),
        )
        if render_preview:
            _render_preview(manifest, output_dir)
        if save_blend:
            _save_blend_file(manifest, output_dir)
        manifest.complete()
        _write_manifest_artifact(manifest, output_dir)
        bpy.context.view_layer.update()
    except Exception as exc:  # noqa: BLE001 - return failed manifest for runtime recipe failures
        manifest.fail(f"{type(exc).__name__}: {exc}")
        _write_manifest_artifact(manifest, output_dir)
    return manifest


def _contract_schema(
    *,
    optional: tuple[str, ...],
    required: tuple[str, ...] = (),
    modes: dict[str, Any] | None = None,
) -> dict[str, Any]:
    return {
        "required": list(required),
        "optional": list(optional),
        "unknown_keys": "rejected by recipe signature",
        "modes": modes or {},
    }


PANEL_CUT_INPUT_SCHEMA = _contract_schema(
    optional=(
        "target",
        "target_object",
        "width",
        "height",
        "depth",
        "inset_margin",
        "location",
        "axis",
        "apply",
        "collection_name",
        "replace_collection",
        "dry_run",
        "output_dir",
    ),
    modes={
        "generated": "No target; creates generated panel/inset objects in a collection.",
        "target_modifier": (
            "target/target_object; creates a boolean cutter and non-applied "
            "modifier."
        ),
    },
)
PATTERN_INPUT_SCHEMA = _contract_schema(
    optional=(
        "width",
        "height",
        "depth",
        "count",
        "radius",
        "location",
        "collection_name",
        "replace_collection",
        "dry_run",
        "output_dir",
    )
)
MODIFIER_CLEANUP_INPUT_SCHEMA = _contract_schema(
    optional=(
        "collection_name",
        "object_names",
        "bevel_amount",
        "bevel_segments",
        "dry_run",
        "output_dir",
    )
)
CONTROL_PANEL_TILE_INPUT_SCHEMA = _contract_schema(
    optional=(
        "width",
        "height",
        "depth",
        "vent_count",
        "bolt_count",
        "collection_name",
        "output_dir",
        "save_blend",
        "render_preview",
        "artifact_root",
        "dry_run",
    )
)


def register_hard_surface_recipes(registry: RecipeRegistry) -> None:
    registry.register(
        Recipe(
            recipe_id=PANEL_CUT_RECIPE_ID,
            title="Hard Surface Panel Cut",
            description=(
                "Generated panel/inset primitive or controlled target boolean modifier."
            ),
            handler=panel_cut,
            tags=("hard_surface", "panel", "primitive"),
            input_schema=PANEL_CUT_INPUT_SCHEMA,
            mutation_kind="creates_generated_collection_or_adds_target_modifier",
            rollback_strategies=("delete_collection", "composite"),
            requires_blender=True,
        )
    )
    registry.register(
        Recipe(
            recipe_id=VENT_PATTERN_RECIPE_ID,
            title="Hard Surface Vent Pattern",
            description="Generated native vent/slat pattern primitive.",
            handler=vent_pattern,
            tags=("hard_surface", "vent", "primitive"),
            input_schema=PATTERN_INPUT_SCHEMA,
            mutation_kind="creates_generated_collection",
            rollback_strategies=("delete_collection",),
            requires_blender=True,
        )
    )
    registry.register(
        Recipe(
            recipe_id=BOLT_PATTERN_RECIPE_ID,
            title="Hard Surface Bolt Pattern",
            description="Generated native bolt/greeble placement primitive.",
            handler=bolt_pattern,
            tags=("hard_surface", "bolt", "primitive"),
            input_schema=PATTERN_INPUT_SCHEMA,
            mutation_kind="creates_generated_collection",
            rollback_strategies=("delete_collection",),
            requires_blender=True,
        )
    )
    registry.register(
        Recipe(
            recipe_id=BEVEL_WEIGHTED_NORMAL_RECIPE_ID,
            title="Hard Surface Bevel Weighted Normal",
            description="Idempotent bevel and weighted-normal modifier cleanup recipe.",
            handler=bevel_weighted_normal,
            tags=("hard_surface", "modifiers", "cleanup"),
            input_schema=MODIFIER_CLEANUP_INPUT_SCHEMA,
            mutation_kind="modifies_existing_objects",
            rollback_strategies=(),
            requires_blender=True,
        )
    )
    registry.register(
        Recipe(
            recipe_id=CONTROL_PANEL_TILE_RECIPE_ID,
            title="Hard Surface Control Panel Tile",
            description="Native Blender hard-surface control-panel tile demo recipe.",
            handler=control_panel_tile,
            tags=("hard_surface", "control_panel", "demo"),
            input_schema=CONTROL_PANEL_TILE_INPUT_SCHEMA,
            mutation_kind="creates_generated_collection",
            rollback_strategies=("delete_collection",),
            requires_blender=True,
        )
    )
    registry.register(
        Recipe(
            recipe_id=CONTROL_PANEL_TILE_V2_RECIPE_ID,
            title="Hard Surface Control Panel Tile V2",
            description="Composed control-panel tile built from reusable primitive recipes.",
            handler=control_panel_tile_v2,
            tags=("hard_surface", "control_panel", "composition"),
            input_schema=CONTROL_PANEL_TILE_INPUT_SCHEMA,
            mutation_kind="creates_generated_collection_composition",
            rollback_strategies=("delete_collection",),
            requires_blender=True,
        )
    )
