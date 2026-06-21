"""Minimal rollback helpers for OpenBlendKit operation manifests."""

from __future__ import annotations

from typing import Any

from openblendkit.core.blender_runtime import delete_collection_with_objects
from openblendkit.core.manifest import OperationManifest
from openblendkit.core.mutation import (
    RESTORE_MODIFIERS_STRATEGY,
    ROLLBACK_RESTORE_MODIFIERS_ID,
    restore_modifier_snapshot,
)


ROLLBACK_DELETE_COLLECTION_ID = "rollback.delete_collection.v1"
ROLLBACK_COMPOSITE_ID = "rollback.composite.v1"
DELETE_COLLECTION_STRATEGY = "delete_collection"
COMPOSITE_STRATEGY = "composite"


def _require_hint_value(hint: dict[str, Any], key: str) -> Any:
    value = hint.get(key)
    if value is None or value == "":
        raise ValueError(f"rollback_hint.{key} is required.")
    return value


def _terminal_rollback_hint() -> dict[str, str]:
    return {"strategy": "none", "reason": "rollback manifests are terminal operations"}


def _rollback_delete_collection(manifest: OperationManifest, *, strategy: str) -> OperationManifest:
    collection = str(_require_hint_value(manifest.rollback_hint, "collection"))
    rollback = OperationManifest(
        operation=ROLLBACK_DELETE_COLLECTION_ID,
        inputs={
            "source_job_id": manifest.job_id,
            "strategy": strategy,
            "collection": collection,
        },
    )
    rollback.record_collection(collection)
    rollback.set_rollback_hint(**_terminal_rollback_hint())
    rollback.record_event("rollback_started", source_operation=manifest.operation)

    deleted = delete_collection_with_objects(collection)
    if deleted:
        rollback.record_event("delete_collection_completed", collection=collection)
    else:
        rollback.record_event("delete_collection_skipped", collection=collection, reason="missing")
    rollback.complete()
    return rollback


def _rollback_restore_modifiers(manifest: OperationManifest, *, strategy: str) -> OperationManifest:
    snapshot = _require_hint_value(manifest.rollback_hint, "modifier_snapshot")
    if not isinstance(snapshot, dict):
        raise ValueError("rollback_hint.modifier_snapshot must be a mapping.")

    object_names = sorted(str(name) for name in snapshot)
    rollback = OperationManifest(
        operation=ROLLBACK_RESTORE_MODIFIERS_ID,
        inputs={
            "source_job_id": manifest.job_id,
            "strategy": strategy,
            "object_names": object_names,
        },
    )
    for object_name in object_names:
        rollback.record_modified_object(object_name)
    rollback.set_rollback_hint(**_terminal_rollback_hint())
    rollback.record_event("rollback_started", source_operation=manifest.operation)

    restored = restore_modifier_snapshot(snapshot)
    rollback.record_event("restore_modifiers_completed", object_names=restored)
    rollback.complete()
    return rollback



def _rollback_composite(manifest: OperationManifest, *, strategy: str) -> OperationManifest:
    steps = _require_hint_value(manifest.rollback_hint, "steps")
    if not isinstance(steps, list) or not steps:
        raise ValueError("rollback_hint.steps must be a non-empty list.")

    rollback = OperationManifest(
        operation=ROLLBACK_COMPOSITE_ID,
        inputs={
            "source_job_id": manifest.job_id,
            "strategy": strategy,
            "step_count": len(steps),
        },
    )
    rollback.set_rollback_hint(**_terminal_rollback_hint())
    rollback.record_event("rollback_started", source_operation=manifest.operation)

    for index, step in enumerate(steps, start=1):
        if not isinstance(step, dict):
            raise ValueError("rollback_hint.steps entries must be mappings.")
        step_manifest = OperationManifest(
            operation=manifest.operation,
            job_id=manifest.job_id,
        )
        step_manifest.rollback_hint = step
        child = rollback_manifest(step_manifest)
        for collection_name in child.collections:
            rollback.record_collection(collection_name)
        for object_name in child.modified_objects:
            rollback.record_modified_object(object_name)
        rollback.record_event(
            "rollback_step_completed",
            index=index,
            operation=child.operation,
            status=child.status,
        )

    rollback.complete()
    return rollback

def rollback_manifest(manifest: OperationManifest) -> OperationManifest:
    """Rollback an operation manifest using its recorded rollback hint.

    The returned manifest is a new rollback operation manifest; the source
    manifest is not mutated.
    """

    if not manifest.rollback_hint:
        raise ValueError("rollback_hint is required for rollback.")

    strategy = _require_hint_value(manifest.rollback_hint, "strategy")
    if strategy == DELETE_COLLECTION_STRATEGY:
        return _rollback_delete_collection(manifest, strategy=strategy)
    if strategy == RESTORE_MODIFIERS_STRATEGY:
        return _rollback_restore_modifiers(manifest, strategy=strategy)
    if strategy == COMPOSITE_STRATEGY:
        return _rollback_composite(manifest, strategy=strategy)
    raise ValueError(f"Unsupported rollback strategy: {strategy}")
