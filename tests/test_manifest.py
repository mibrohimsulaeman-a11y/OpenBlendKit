from __future__ import annotations

import json

from openblendkit.core.manifest import OperationManifest


def test_manifest_save_round_trip(tmp_path):
    manifest = OperationManifest(operation="test.operation", inputs={"value": 1, "path": tmp_path})
    manifest.record_event("step", name="created")
    manifest.complete()

    path = manifest.save(tmp_path)
    data = json.loads(path.read_text())

    assert data["operation"] == "test.operation"
    assert data["schema_version"] == 1
    assert data["status"] == "completed"
    assert data["completed_at"] is not None
    assert data["inputs"] == {"value": 1, "path": str(tmp_path)}
    assert data["events"][-1]["type"] == "completed"


def test_manifest_records_demo_runtime_fields():
    manifest = OperationManifest(operation="hard_surface.control_panel_tile.v1")
    manifest.record_collection("OpenBlendKit_ControlPanelTile")
    manifest.record_created_object("OBK_panel_base")
    manifest.record_modified_object("OBK_panel_base")
    manifest.set_metadata(blender_version="4.x", geometry="native_primitives")
    manifest.set_rollback_hint(
        strategy="delete_collection",
        collection="OpenBlendKit_ControlPanelTile",
    )

    data = manifest.to_dict()

    assert data["collections"] == ["OpenBlendKit_ControlPanelTile"]
    assert data["created_objects"] == ["OBK_panel_base"]
    assert data["modified_objects"] == ["OBK_panel_base"]
    assert data["metadata"] == {"blender_version": "4.x", "geometry": "native_primitives"}
    assert data["rollback_hint"] == {
        "strategy": "delete_collection",
        "collection": "OpenBlendKit_ControlPanelTile",
    }
