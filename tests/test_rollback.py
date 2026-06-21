from __future__ import annotations

import pytest

from openblendkit.core.manifest import OperationManifest
from openblendkit.core.mutation import RESTORE_MODIFIERS_STRATEGY
from openblendkit.core.rollback import (
    COMPOSITE_STRATEGY,
    DELETE_COLLECTION_STRATEGY,
    ROLLBACK_COMPOSITE_ID,
    ROLLBACK_DELETE_COLLECTION_ID,
    rollback_manifest,
)


def test_rollback_manifest_requires_hint():
    manifest = OperationManifest(operation="hard_surface.control_panel_tile.v1")

    with pytest.raises(ValueError, match="rollback_hint is required"):
        rollback_manifest(manifest)


def test_rollback_manifest_rejects_unsupported_strategy():
    manifest = OperationManifest(operation="hard_surface.control_panel_tile.v1")
    manifest.set_rollback_hint(
        strategy="restore_everything",
        collection="OpenBlendKit_ControlPanelTile",
    )

    with pytest.raises(ValueError, match="Unsupported rollback strategy"):
        rollback_manifest(manifest)


def test_rollback_manifest_records_inputs(monkeypatch):
    deleted_collections: list[str] = []

    def fake_delete_collection_with_objects(name: str) -> bool:
        deleted_collections.append(name)
        return True

    monkeypatch.setattr(
        "openblendkit.core.rollback.delete_collection_with_objects",
        fake_delete_collection_with_objects,
    )
    source = OperationManifest(operation="hard_surface.control_panel_tile.v1")
    source.set_rollback_hint(
        strategy="delete_collection",
        collection="OpenBlendKit_ControlPanelTile",
    )

    rollback = rollback_manifest(source)

    assert rollback.operation == ROLLBACK_DELETE_COLLECTION_ID
    assert rollback.status == "completed"
    assert rollback.inputs == {
        "source_job_id": source.job_id,
        "strategy": "delete_collection",
        "collection": "OpenBlendKit_ControlPanelTile",
    }
    assert rollback.collections == ["OpenBlendKit_ControlPanelTile"]
    assert deleted_collections == ["OpenBlendKit_ControlPanelTile"]
    assert rollback.events[-1]["type"] == "completed"


def test_rollback_manifest_records_missing_collection_as_skipped(monkeypatch):
    monkeypatch.setattr(
        "openblendkit.core.rollback.delete_collection_with_objects",
        lambda name: False,
    )
    source = OperationManifest(operation="hard_surface.control_panel_tile.v1")
    source.set_rollback_hint(
        strategy="delete_collection",
        collection="OpenBlendKit_ControlPanelTile",
    )

    rollback = rollback_manifest(source)

    assert rollback.status == "completed"
    assert any(event["type"] == "delete_collection_skipped" for event in rollback.events)



def test_composite_rollback_runs_modifier_and_collection_steps(monkeypatch):
    restored_snapshots: list[dict[str, list[dict[str, object]]]] = []
    deleted_collections: list[str] = []

    def fake_restore_modifier_snapshot(snapshot):
        restored_snapshots.append(snapshot)
        return sorted(snapshot)

    def fake_delete_collection_with_objects(name: str) -> bool:
        deleted_collections.append(name)
        return True

    monkeypatch.setattr(
        "openblendkit.core.rollback.restore_modifier_snapshot",
        fake_restore_modifier_snapshot,
    )
    monkeypatch.setattr(
        "openblendkit.core.rollback.delete_collection_with_objects",
        fake_delete_collection_with_objects,
    )

    source = OperationManifest(operation="hard_surface.panel_cut.v1")
    snapshot = {"OBK_target": []}
    source.set_rollback_hint(
        strategy=COMPOSITE_STRATEGY,
        steps=[
            {
                "strategy": RESTORE_MODIFIERS_STRATEGY,
                "modifier_snapshot": snapshot,
            },
            {
                "strategy": DELETE_COLLECTION_STRATEGY,
                "collection": "OpenBlendKit_PanelCutCutter",
            },
        ],
    )

    rollback = rollback_manifest(source)

    assert rollback.operation == ROLLBACK_COMPOSITE_ID
    assert rollback.status == "completed"
    assert rollback.inputs["step_count"] == 2
    assert rollback.modified_objects == ["OBK_target"]
    assert rollback.collections == ["OpenBlendKit_PanelCutCutter"]
    assert restored_snapshots == [snapshot]
    assert deleted_collections == ["OpenBlendKit_PanelCutCutter"]
    step_events = [
        event["type"]
        for event in rollback.events
        if event["type"].startswith("rollback_step")
    ]
    assert step_events == ["rollback_step_completed", "rollback_step_completed"]


def test_composite_rollback_rejects_too_many_steps():
    source = OperationManifest(operation="hard_surface.panel_cut.v1")
    source.set_rollback_hint(
        strategy=COMPOSITE_STRATEGY,
        steps=[
            {"strategy": DELETE_COLLECTION_STRATEGY, "collection": f"c{i}"}
            for i in range(9)
        ],
    )

    with pytest.raises(ValueError, match="max composite rollback step count"):
        rollback_manifest(source)


def test_composite_rollback_rejects_invalid_step_shape():
    source = OperationManifest(operation="hard_surface.panel_cut.v1")
    source.set_rollback_hint(strategy=COMPOSITE_STRATEGY, steps=["not-a-mapping"])

    with pytest.raises(ValueError, match="entries must be mappings"):
        rollback_manifest(source)


def test_composite_rollback_records_partial_failure(monkeypatch):
    restored_snapshots: list[dict[str, list[dict[str, object]]]] = []

    def fake_restore_modifier_snapshot(snapshot):
        restored_snapshots.append(snapshot)
        return sorted(snapshot)

    def fake_delete_collection_with_objects(name: str) -> bool:
        raise RuntimeError("delete failed")

    monkeypatch.setattr(
        "openblendkit.core.rollback.restore_modifier_snapshot",
        fake_restore_modifier_snapshot,
    )
    monkeypatch.setattr(
        "openblendkit.core.rollback.delete_collection_with_objects",
        fake_delete_collection_with_objects,
    )

    snapshot = {"OBK_target": []}
    source = OperationManifest(operation="hard_surface.panel_cut.v1")
    source.set_rollback_hint(
        strategy=COMPOSITE_STRATEGY,
        steps=[
            {
                "strategy": RESTORE_MODIFIERS_STRATEGY,
                "modifier_snapshot": snapshot,
            },
            {
                "strategy": DELETE_COLLECTION_STRATEGY,
                "collection": "OpenBlendKit_PanelCutCutter",
            },
        ],
    )

    rollback = rollback_manifest(source)

    assert rollback.status == "partial"
    assert rollback.metadata["completed_steps"] == 1
    assert rollback.metadata["failed_step"] == 2
    assert restored_snapshots == [snapshot]
    assert any(event["type"] == "rollback_step_failed" for event in rollback.events)
