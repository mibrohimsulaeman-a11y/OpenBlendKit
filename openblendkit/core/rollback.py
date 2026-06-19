"""Minimal rollback helpers for OpenBlendKit operation manifests."""

from __future__ import annotations

from typing import Any

from openblendkit.core.blender_runtime import delete_collection_with_objects
from openblendkit.core.manifest import OperationManifest


ROLLBACK_DELETE_COLLECTION_ID = "rollback.delete_collection.v1"
DELETE_COLLECTION_STRATEGY = "delete_collection"


def _require_hint_value(hint: dict[str, Any], key: str) -> Any:
    value = hint.get(key)
    if value is None or value == "":
        raise ValueError(f"rollback_hint.{key} is required.")
    return value


def rollback_manifest(manifest: OperationManifest) -> OperationManifest:
    """Rollback an operation manifest using its recorded rollback hint.

    Only ``delete_collection`` is supported for now. The returned manifest is a
    new rollback operation manifest; the source manifest is not mutated.
    """

    if not manifest.rollback_hint:
        raise ValueError("rollback_hint is required for rollback.")

    strategy = _require_hint_value(manifest.rollback_hint, "strategy")
    if strategy != DELETE_COLLECTION_STRATEGY:
        raise ValueError(f"Unsupported rollback strategy: {strategy}")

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
    rollback.set_rollback_hint(strategy="none", reason="rollback manifests are terminal operations")
    rollback.record_event("rollback_started", source_operation=manifest.operation)

    deleted = delete_collection_with_objects(collection)
    if deleted:
        rollback.record_event("delete_collection_completed", collection=collection)
    else:
        rollback.record_event("delete_collection_skipped", collection=collection, reason="missing")
    rollback.complete()
    return rollback
