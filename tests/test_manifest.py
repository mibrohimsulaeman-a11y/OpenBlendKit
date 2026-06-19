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
