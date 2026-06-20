"""Modifier cleanup recipes for OpenBlendKit hard-surface workflows."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from openblendkit.core.blender_runtime import get_blender_version, require_bpy
from openblendkit.core.manifest import OperationManifest
from openblendkit.core.mutation import RESTORE_MODIFIERS_STRATEGY, capture_modifier_snapshot

from .hard_surface_primitives import (
    BEVEL_WEIGHTED_NORMAL_DEFAULTS,
    BEVEL_WEIGHTED_NORMAL_RECIPE_ID,
    _ensure_bevel_modifier,
    _ensure_weighted_normal_modifier,
    _validate_collection_name,
    _validate_positive_dimension,
    _validate_segments,
    _write_manifest_artifact,
)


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
