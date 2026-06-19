"""Safety policy primitives for OpenBlendKit operations."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path


@dataclass(slots=True)
class SafetyPolicy:
    """Runtime policy for paths and exposed capabilities.

    The default policy is intentionally strict: raw Python execution is denied,
    and direct operation calls must be explicitly allowlisted unless the caller
    opts into ``allow_unlisted_operations`` for trusted local development.
    """

    project_root: Path | None = None
    allow_raw_python: bool = False
    allowed_operations: set[str] = field(default_factory=set)
    allow_unlisted_operations: bool = False

    def __post_init__(self) -> None:
        if self.project_root is not None:
            self.project_root = Path(self.project_root)

    def resolve_within_project(self, path: str | Path) -> Path:
        if self.project_root is None:
            raise ValueError("project_root is required for path-bound operations.")

        root = self.project_root.resolve()
        candidate = Path(path)
        if not candidate.is_absolute():
            candidate = root / candidate
        resolved = candidate.resolve()
        if root not in resolved.parents and resolved != root:
            raise ValueError(f"Path escapes project root: {resolved}")
        return resolved

    def assert_operation_allowed(self, operation: str) -> None:
        if operation in self.allowed_operations:
            return
        if self.allow_unlisted_operations:
            return
        raise PermissionError(f"Operation is not allowed by policy: {operation}")

    def assert_raw_python_allowed(self) -> None:
        if not self.allow_raw_python:
            raise PermissionError("Raw Python execution is not allowed by policy.")
