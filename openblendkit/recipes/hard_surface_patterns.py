"""Pattern primitive recipes for OpenBlendKit hard-surface workflows."""

from __future__ import annotations

from pathlib import Path

from openblendkit.core.blender_runtime import (
    create_cube_object,
    create_cylinder_object,
    get_blender_version,
    make_material,
)
from openblendkit.core.manifest import OperationManifest

from .hard_surface_primitives import (
    BOLT_MATERIAL,
    BOLT_PATTERN_DEFAULTS,
    BOLT_PATTERN_RECIPE_ID,
    VENT_MATERIAL,
    VENT_PATTERN_DEFAULTS,
    VENT_PATTERN_RECIPE_ID,
    Vector3,
    _bolt_positions,
    _ensure_bevel_modifier,
    _ensure_weighted_normal_modifier,
    _get_or_create_collection,
    _record_created,
    _set_generated_rollback,
    _validate_collection_name,
    _validate_count,
    _validate_location,
    _validate_positive_dimension,
    _write_manifest_artifact,
)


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
