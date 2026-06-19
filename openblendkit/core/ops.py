"""Checked operation runner for Blender operators.

This module intentionally does not expose raw eval/exec. It wraps known operator
paths and returns structured results instead of opaque context failures.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from time import perf_counter
from typing import Any

try:  # pragma: no cover - only available inside Blender
    import bpy
except Exception:  # pragma: no cover - importable outside Blender
    bpy = None  # type: ignore[assignment]

from .context import temp_area_override
from .safety import SafetyPolicy


_OPERATOR_PATH_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_]*(\.[A-Za-z][A-Za-z0-9_]*)+$")


class OperationError(RuntimeError):
    """Raised when a checked operation cannot be executed safely."""


@dataclass(slots=True)
class CheckedOperationResult:
    """Structured result for a checked operation."""

    ok: bool
    operator: str
    duration_ms: float
    result: Any = None
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


def _validate_operator_path(operator_path: str) -> None:
    if not _OPERATOR_PATH_RE.fullmatch(operator_path):
        raise OperationError(f"Invalid Blender operator path: {operator_path!r}")


def _resolve_operator(operator_path: str):  # type: ignore[no-untyped-def]
    if bpy is None:
        raise OperationError("Blender Python module is not available.")

    _validate_operator_path(operator_path)

    current: Any = bpy.ops
    for part in operator_path.split("."):
        current = getattr(current, part, None)
        if current is None:
            raise OperationError(f"Unknown Blender operator: {operator_path}")
    return current


def run_checked(
    operator_path: str,
    *,
    area_type: str | None = None,
    policy: SafetyPolicy | None = None,
    raise_on_error: bool = False,
    **kwargs: Any,
) -> CheckedOperationResult:
    """Run a Blender operator with structured diagnostics.

    Parameters:
        operator_path: Operator path relative to ``bpy.ops`` such as
            ``object.modifier_apply``.
        area_type: Optional UI area override, for example ``VIEW_3D``.
        policy: Optional safety policy that can allowlist operator paths.
        raise_on_error: Raise ``OperationError`` instead of returning ``ok=False``.
        kwargs: Operator keyword arguments.
    """

    started = perf_counter()
    errors: list[str] = []
    warnings: list[str] = []

    try:
        _validate_operator_path(operator_path)
        if policy is not None:
            policy.assert_operation_allowed(operator_path)
        op = _resolve_operator(operator_path)
        if area_type:
            with temp_area_override(area_type):
                result = op(**kwargs)
        else:
            result = op(**kwargs)
        if isinstance(result, set) and "CANCELLED" in result:
            raise OperationError(f"Blender operator cancelled: {operator_path}")
        return CheckedOperationResult(
            ok=True,
            operator=operator_path,
            result=result,
            duration_ms=(perf_counter() - started) * 1000,
            errors=errors,
            warnings=warnings,
        )
    except Exception as exc:  # noqa: BLE001 - convert Blender/runtime failures to structured result
        message = f"{type(exc).__name__}: {exc}"
        errors.append(message)
        if raise_on_error:
            raise OperationError(message) from exc
        return CheckedOperationResult(
            ok=False,
            operator=operator_path,
            duration_ms=(perf_counter() - started) * 1000,
            errors=errors,
            warnings=warnings,
        )
