"""Composed hard-surface tile recipes for OpenBlendKit."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from openblendkit.core.blender_runtime import (
    create_or_replace_collection,
    get_blender_version,
    require_bpy,
)
from openblendkit.core.manifest import OperationManifest

from .hard_surface_modifiers import bevel_weighted_normal
from .hard_surface_panel import panel_cut
from .hard_surface_patterns import bolt_pattern, vent_pattern
from .hard_surface_primitives import (
    BEVEL_WEIGHTED_NORMAL_RECIPE_ID,
    BOLT_PATTERN_RECIPE_ID,
    CONTROL_PANEL_TILE_V2_DEFAULTS,
    CONTROL_PANEL_TILE_V2_RECIPE_ID,
    PANEL_CUT_RECIPE_ID,
    VENT_PATTERN_RECIPE_ID,
    _add_camera_and_light,
    _merge_child_manifest,
    _render_preview,
    _save_blend_file,
    _validate_collection_name,
    _validate_count,
    _validate_positive_dimension,
    _write_manifest_artifact,
)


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
