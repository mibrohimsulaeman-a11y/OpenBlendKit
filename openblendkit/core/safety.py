"""Safety policy primitives for OpenBlendKit operations."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass(slots=True)
class SafetyPolicy:
    """Runtime policy for paths and exposed capabilities.

    The default policy is intentionally strict: raw Python execution is denied,
    planned public tools are disabled, and recipe calls must be explicitly
    allowlisted unless the caller opts into ``allow_unlisted_operations`` for
    trusted local development.
    """

    project_root: Path | None = None
    artifact_root: Path | None = None
    allow_raw_python: bool = False
    allowed_operations: set[str] = field(default_factory=set)
    allowed_recipe_ids: set[str] = field(default_factory=set)
    allow_unlisted_operations: bool = False
    allow_planned_tools: bool = False
    max_payload_depth: int = 8
    max_payload_items: int = 256

    def __post_init__(self) -> None:
        if self.project_root is not None:
            self.project_root = Path(self.project_root)
        if self.artifact_root is not None:
            self.artifact_root = Path(self.artifact_root)
        if self.max_payload_depth < 1:
            raise ValueError("max_payload_depth must be positive.")
        if self.max_payload_items < 1:
            raise ValueError("max_payload_items must be positive.")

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

    def assert_recipe_allowed(self, recipe_id: str) -> None:
        """Reject recipe invocations outside the explicit recipe allowlist."""

        if recipe_id in self.allowed_recipe_ids:
            return
        if recipe_id in self.allowed_operations:
            return
        if self.allow_unlisted_operations:
            return
        raise PermissionError(f"Recipe is not allowed by policy: {recipe_id}")

    def assert_tool_allowed(
        self,
        tool_name: str,
        *,
        supported_tools: Sequence[str],
        planned_tools: Sequence[str],
        banned_tools: set[str] | frozenset[str],
    ) -> None:
        """Validate a public tool name against supported/planned/banned policy."""

        if tool_name in banned_tools:
            raise PermissionError(f"Tool is blocked by policy: {tool_name}")
        if tool_name in planned_tools and not self.allow_planned_tools:
            raise PermissionError(f"Planned tool is not enabled by policy: {tool_name}")
        if tool_name not in supported_tools:
            raise PermissionError(f"Tool is not supported by policy: {tool_name}")

    def assert_payload_within_limits(self, payload: Any) -> None:
        """Reject excessive nested payloads before bridge dispatch."""

        item_count = 0

        def visit(value: Any, *, depth: int) -> None:
            nonlocal item_count
            if depth > self.max_payload_depth:
                raise ValueError("Payload exceeds max_payload_depth.")
            if isinstance(value, Mapping):
                item_count += len(value)
                if item_count > self.max_payload_items:
                    raise ValueError("Payload exceeds max_payload_items.")
                for key, item in value.items():
                    visit(key, depth=depth + 1)
                    visit(item, depth=depth + 1)
                return
            if isinstance(value, (list, tuple, set, frozenset)):
                item_count += len(value)
                if item_count > self.max_payload_items:
                    raise ValueError("Payload exceeds max_payload_items.")
                for item in value:
                    visit(item, depth=depth + 1)

        visit(payload, depth=1)

    def assert_raw_python_allowed(self) -> None:
        if not self.allow_raw_python:
            raise PermissionError("Raw Python execution is not allowed by policy.")
