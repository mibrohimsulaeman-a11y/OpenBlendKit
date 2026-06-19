"""Operation manifest primitives for inspectable Blender automation."""

from __future__ import annotations

import json
from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from uuid import uuid4


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _json_safe(value: Any) -> Any:
    """Convert common runtime values into JSON-safe manifest payloads."""

    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    if isinstance(value, Path):
        return str(value)
    if isinstance(value, Mapping):
        return {str(key): _json_safe(item) for key, item in value.items()}
    if isinstance(value, set):
        return [_json_safe(item) for item in sorted(value, key=repr)]
    if isinstance(value, (list, tuple)):
        return [_json_safe(item) for item in value]
    return repr(value)


@dataclass(slots=True)
class OperationManifest:
    """A replay/debug manifest for an OpenBlendKit operation or recipe."""

    operation: str
    schema_version: int = 1
    job_id: str = field(default_factory=lambda: uuid4().hex)
    created_at: str = field(default_factory=_utc_now)
    completed_at: str | None = None
    status: str = "started"
    inputs: dict[str, Any] = field(default_factory=dict)
    events: list[dict[str, Any]] = field(default_factory=list)
    artifacts: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    created_objects: list[str] = field(default_factory=list)
    modified_objects: list[str] = field(default_factory=list)
    collections: list[str] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)
    rollback_hint: dict[str, Any] = field(default_factory=dict)

    def record_event(self, event_type: str, **payload: Any) -> None:
        self.events.append(
            {
                "type": event_type,
                "timestamp": _utc_now(),
                "payload": payload,
            }
        )

    def record_artifact(self, path: str | Path) -> None:
        self.artifacts.append(str(path))

    def record_created_object(self, name: str) -> None:
        if name not in self.created_objects:
            self.created_objects.append(name)

    def record_modified_object(self, name: str) -> None:
        if name not in self.modified_objects:
            self.modified_objects.append(name)

    def record_collection(self, name: str) -> None:
        if name not in self.collections:
            self.collections.append(name)

    def set_metadata(self, **payload: Any) -> None:
        self.metadata.update(payload)

    def set_rollback_hint(self, **payload: Any) -> None:
        self.rollback_hint = payload

    def fail(self, message: str) -> None:
        self.status = "failed"
        self.completed_at = _utc_now()
        self.errors.append(message)
        self.record_event("failed", message=message)

    def complete(self) -> None:
        self.status = "completed"
        self.completed_at = _utc_now()
        self.record_event("completed")

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "job_id": self.job_id,
            "operation": self.operation,
            "created_at": self.created_at,
            "completed_at": self.completed_at,
            "status": self.status,
            "inputs": _json_safe(self.inputs),
            "events": _json_safe(self.events),
            "artifacts": _json_safe(self.artifacts),
            "errors": _json_safe(self.errors),
            "created_objects": _json_safe(self.created_objects),
            "modified_objects": _json_safe(self.modified_objects),
            "collections": _json_safe(self.collections),
            "metadata": _json_safe(self.metadata),
            "rollback_hint": _json_safe(self.rollback_hint),
        }

    def save(self, directory: str | Path) -> Path:
        target_dir = Path(directory)
        target_dir.mkdir(parents=True, exist_ok=True)
        path = target_dir / f"{self.job_id}.manifest.json"
        path.write_text(json.dumps(self.to_dict(), indent=2, sort_keys=True), encoding="utf-8")
        return path
