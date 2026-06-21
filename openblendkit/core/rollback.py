"""Rollback helpers for OpenBlendKit operation manifests."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from openblendkit.core.blender_runtime import delete_collection_with_objects, require_bpy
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
SUPPORTED_ROLLBACK_STRATEGIES = frozenset(
    {
        DELETE_COLLECTION_STRATEGY,
        RESTORE_MODIFIERS_STRATEGY,
        COMPOSITE_STRATEGY,
    }
)
MAX_COMPOSITE_ROLLBACK_DEPTH = 1
MAX_COMPOSITE_ROLLBACK_STEPS = 8
LINEAGE_SOURCE_JOB_ID_KEY = "openblendkit_source_job_id"


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _require_hint_value(hint: dict[str, Any], key: str) -> Any:
    value = hint.get(key)
    if value is None or value == "":
        raise ValueError(f"rollback_hint.{key} is required.")
    return value


def _terminal_rollback_hint() -> dict[str, str]:
    return {"strategy": "none", "reason": "rollback manifests are terminal operations"}


def _finish_manifest(
    manifest: OperationManifest,
    *,
    status: str,
    event_type: str,
    message: str | None = None,
    **payload: Any,
) -> None:
    manifest.status = status
    manifest.completed_at = _utc_now()
    if message is not None:
        manifest.errors.append(message)
        payload["message"] = message
    manifest.record_event(event_type, **payload)


def _strategy_from_hint(hint: dict[str, Any]) -> str:
    strategy = str(_require_hint_value(hint, "strategy"))
    if strategy not in SUPPORTED_ROLLBACK_STRATEGIES:
        raise ValueError(f"Unsupported rollback strategy: {strategy}")
    return strategy


def _id_property(data_block: Any, key: str) -> Any:
    try:
        getter = getattr(data_block, "get", None)
        if getter is not None:
            return getter(key)
        return data_block[key]
    except Exception:  # noqa: BLE001 - Blender ID properties differ by data-block type
        return None


def _set_id_property(data_block: Any, key: str, value: str) -> None:
    try:
        data_block[key] = value
    except Exception:
        return


def _delete_id_property(data_block: Any, key: str) -> None:
    try:
        if key in data_block:
            del data_block[key]
    except Exception:
        return


def _sync_object_lineage_marker(hint: dict[str, Any]) -> None:
    lineage = hint.get("post_restore_lineage", hint.get("lineage"))
    if not isinstance(lineage, dict):
        return
    object_name = lineage.get("object") or lineage.get("object_name")
    modifier_name = lineage.get("modifier") or lineage.get("modifier_name")
    expected_job_id = lineage.get("source_job_id") or lineage.get("job_id")
    object_marker = lineage.get("object_marker")
    if not object_name or not modifier_name or not object_marker:
        return
    bpy = require_bpy()
    obj = bpy.data.objects.get(str(object_name))
    if obj is None:
        return
    if expected_job_id is None or obj.modifiers.get(str(modifier_name)) is None:
        _delete_id_property(obj, str(object_marker))
    else:
        _set_id_property(obj, str(object_marker), str(expected_job_id))


def _validate_modifier_lineage(hint: dict[str, Any], *, force: bool) -> None:
    if force or bool(hint.get("force", False)):
        return
    lineage = hint.get("lineage")
    if not isinstance(lineage, dict):
        return

    object_name = lineage.get("object") or lineage.get("object_name")
    modifier_name = lineage.get("modifier") or lineage.get("modifier_name")
    expected_job_id = lineage.get("source_job_id") or lineage.get("job_id")
    object_marker = lineage.get("object_marker")
    if not object_name or not modifier_name or not expected_job_id:
        return

    bpy = require_bpy()
    obj = bpy.data.objects.get(str(object_name))
    if obj is None:
        return
    modifier = obj.modifiers.get(str(modifier_name))
    if modifier is None:
        return

    observed_job_id = _id_property(modifier, LINEAGE_SOURCE_JOB_ID_KEY)
    if observed_job_id is None and object_marker:
        observed_job_id = _id_property(obj, str(object_marker))
    if observed_job_id is None:
        raise RuntimeError(
            "Rollback lineage marker missing for current modifier: "
            f"{object_name}.{modifier_name}"
        )
    if str(observed_job_id) != str(expected_job_id):
        raise RuntimeError(
            "Rollback lineage mismatch for current modifier: "
            f"{object_name}.{modifier_name} belongs to job {observed_job_id}, "
            f"not {expected_job_id}"
        )


def _rollback_delete_collection(
    manifest: OperationManifest,
    *,
    strategy: str,
) -> OperationManifest:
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


def _rollback_restore_modifiers(
    manifest: OperationManifest,
    *,
    strategy: str,
    force: bool,
) -> OperationManifest:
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

    _validate_modifier_lineage(manifest.rollback_hint, force=force)
    restored = restore_modifier_snapshot(snapshot)
    _sync_object_lineage_marker(manifest.rollback_hint)
    rollback.record_event("restore_modifiers_completed", object_names=restored)
    rollback.complete()
    return rollback


def _validate_composite_steps(steps: Any, *, depth: int) -> list[dict[str, Any]]:
    if not isinstance(steps, list) or not steps:
        raise ValueError("rollback_hint.steps must be a non-empty list.")
    if len(steps) > MAX_COMPOSITE_ROLLBACK_STEPS:
        raise ValueError(
            "rollback_hint.steps exceeds max composite rollback step count: "
            f"{MAX_COMPOSITE_ROLLBACK_STEPS}"
        )

    validated: list[dict[str, Any]] = []
    for step in steps:
        if not isinstance(step, dict):
            raise ValueError("rollback_hint.steps entries must be mappings.")
        step_strategy = _strategy_from_hint(step)
        if step_strategy == COMPOSITE_STRATEGY and depth >= MAX_COMPOSITE_ROLLBACK_DEPTH:
            raise ValueError("Nested composite rollback exceeds max depth.")
        validated.append(step)
    return validated


def _record_child_observability(parent: OperationManifest, child: OperationManifest) -> None:
    for collection_name in child.collections:
        parent.record_collection(collection_name)
    for object_name in child.modified_objects:
        parent.record_modified_object(object_name)


def _rollback_composite(
    manifest: OperationManifest,
    *,
    strategy: str,
    force: bool,
    depth: int,
) -> OperationManifest:
    steps = _validate_composite_steps(
        _require_hint_value(manifest.rollback_hint, "steps"),
        depth=depth,
    )

    rollback = OperationManifest(
        operation=ROLLBACK_COMPOSITE_ID,
        inputs={
            "source_job_id": manifest.job_id,
            "strategy": strategy,
            "step_count": len(steps),
            "max_depth": MAX_COMPOSITE_ROLLBACK_DEPTH,
            "max_steps": MAX_COMPOSITE_ROLLBACK_STEPS,
        },
    )
    rollback.set_rollback_hint(**_terminal_rollback_hint())
    rollback.record_event("rollback_started", source_operation=manifest.operation)

    completed_steps = 0
    for index, step in enumerate(steps, start=1):
        step_strategy = str(step["strategy"])
        step_manifest = OperationManifest(
            operation=manifest.operation,
            job_id=manifest.job_id,
        )
        step_manifest.rollback_hint = step
        try:
            child = rollback_manifest(
                step_manifest,
                force=force or bool(step.get("force", False)),
                _depth=depth + 1,
            )
        except Exception as exc:  # noqa: BLE001 - rollback reports bounded partial failure
            message = f"{type(exc).__name__}: {exc}"
            rollback.record_event(
                "rollback_step_failed",
                index=index,
                strategy=step_strategy,
                message=message,
            )
            rollback.set_metadata(completed_steps=completed_steps, failed_step=index)
            _finish_manifest(
                rollback,
                status="partial" if completed_steps else "failed",
                event_type="partial" if completed_steps else "failed",
                message=message,
                failed_step=index,
            )
            return rollback

        _record_child_observability(rollback, child)
        rollback.record_event(
            "rollback_step_completed",
            index=index,
            operation=child.operation,
            status=child.status,
        )
        if child.status != "completed":
            message = f"Rollback child step {index} ended with status: {child.status}"
            rollback.set_metadata(completed_steps=completed_steps, failed_step=index)
            _finish_manifest(
                rollback,
                status="partial" if completed_steps else "failed",
                event_type="partial" if completed_steps else "failed",
                message=message,
                failed_step=index,
            )
            return rollback
        completed_steps += 1

    rollback.set_metadata(completed_steps=completed_steps, failed_step=None)
    rollback.complete()
    return rollback


def rollback_manifest(
    manifest: OperationManifest,
    *,
    force: bool = False,
    _depth: int = 0,
) -> OperationManifest:
    """Rollback an operation manifest using its recorded rollback hint.

    The returned manifest is a new rollback operation manifest; the source
    manifest is not mutated.
    """

    if not manifest.rollback_hint:
        raise ValueError("rollback_hint is required for rollback.")

    strategy = _strategy_from_hint(manifest.rollback_hint)
    if strategy == DELETE_COLLECTION_STRATEGY:
        return _rollback_delete_collection(manifest, strategy=strategy)
    if strategy == RESTORE_MODIFIERS_STRATEGY:
        return _rollback_restore_modifiers(manifest, strategy=strategy, force=force)
    if strategy == COMPOSITE_STRATEGY:
        return _rollback_composite(
            manifest,
            strategy=strategy,
            force=force,
            depth=_depth,
        )
    raise AssertionError(f"Unhandled supported rollback strategy: {strategy}")
