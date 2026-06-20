"""Controlled MCP-style tool surface for OpenBlendKit.

This module intentionally excludes raw Python execution tools. It is an
in-process contract layer, not a full MCP server.
"""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path
from typing import Any

from openblendkit import __version__
from openblendkit.core.blender_runtime import get_blender_version, require_bpy
from openblendkit.core.capture import render_preview as render_preview_artifact
from openblendkit.core.manifest import OperationManifest
from openblendkit.core.rollback import rollback_manifest
from openblendkit.core.scene_inspect import inspect_scene as inspect_blender_scene
from openblendkit.recipes.registry import RecipeRegistry

SUPPORTED_TOOL_NAMES = [
    "runtime_info",
    "list_capabilities",
    "apply_recipe",
    "validate_scene",
    "inspect_scene",
    "render_preview",
    "rollback_operation",
    "job_result",
]

PLANNED_TOOL_NAMES = [
    "project_info",
    "capture_viewport",
    "commit_operation",
    "job_status",
]

# Backward-compatible aggregate for safety checks only. Public capability output
# must distinguish supported tools from planned tools.
CONTROLLED_TOOL_NAMES = SUPPORTED_TOOL_NAMES + PLANNED_TOOL_NAMES
BANNED_PUBLIC_TOOL_NAMES = {
    "execute_python",
    "eval_bpy",
    "run_shell",
}


def _json_safe(value: Any) -> Any:
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    if isinstance(value, Path):
        return str(value)
    if isinstance(value, OperationManifest):
        return value.to_dict()
    if isinstance(value, Mapping):
        return {str(key): _json_safe(item) for key, item in value.items()}
    if isinstance(value, set):
        return [_json_safe(item) for item in sorted(value, key=repr)]
    if isinstance(value, (list, tuple)):
        return [_json_safe(item) for item in value]
    return repr(value)


def _manifest_from_dict(data: Mapping[str, Any]) -> OperationManifest:
    operation = data.get("operation")
    if not operation:
        raise ValueError("manifest.operation is required.")
    manifest = OperationManifest(
        operation=str(operation),
        schema_version=int(data.get("schema_version", 1)),
        job_id=str(data.get("job_id", "")) or OperationManifest(operation=str(operation)).job_id,
        created_at=(
            str(data.get("created_at", ""))
            or OperationManifest(operation=str(operation)).created_at
        ),
        completed_at=data.get("completed_at"),
        status=str(data.get("status", "started")),
        inputs=dict(data.get("inputs", {})),
        events=list(data.get("events", [])),
        artifacts=[str(path) for path in data.get("artifacts", [])],
        errors=[str(error) for error in data.get("errors", [])],
        created_objects=[str(name) for name in data.get("created_objects", [])],
        modified_objects=[str(name) for name in data.get("modified_objects", [])],
        collections=[str(name) for name in data.get("collections", [])],
        metadata=dict(data.get("metadata", {})),
        rollback_hint=dict(data.get("rollback_hint", {})),
    )
    return manifest


def _coerce_manifest(manifest_or_dict: OperationManifest | Mapping[str, Any]) -> OperationManifest:
    if isinstance(manifest_or_dict, OperationManifest):
        return manifest_or_dict
    if isinstance(manifest_or_dict, Mapping):
        return _manifest_from_dict(manifest_or_dict)
    raise TypeError("Expected OperationManifest or manifest dictionary.")


def assert_no_raw_execution_tools(
    tool_names: list[str] | tuple[str, ...] = CONTROLLED_TOOL_NAMES,
) -> None:
    blocked = sorted(BANNED_PUBLIC_TOOL_NAMES.intersection(tool_names))
    if blocked:
        raise AssertionError(f"Raw execution tools are not allowed: {blocked}")


assert_no_raw_execution_tools()


def runtime_info() -> dict[str, Any]:
    """Return runtime information for controlled tool clients."""

    blender_available = False
    blender_version: str | None = None
    try:
        blender_version = get_blender_version()
        blender_available = True
    except RuntimeError:
        blender_available = False

    return {
        "package": "openblendkit",
        "version": __version__,
        "mcp_required": False,
        "blender_available": blender_available,
        "blender_version": blender_version,
        "raw_python_execution": False,
    }


def list_capabilities(registry: RecipeRegistry) -> dict[str, Any]:
    return {
        "mcp_required": False,
        "tools": list(SUPPORTED_TOOL_NAMES),
        "supported_tools": list(SUPPORTED_TOOL_NAMES),
        "planned_tools": list(PLANNED_TOOL_NAMES),
        "banned_tools": sorted(BANNED_PUBLIC_TOOL_NAMES),
        "recipe_ids": registry.list_ids(),
        "recipes": registry.list_summaries(),
        "raw_python_execution": False,
        "banned_public_tools": sorted(BANNED_PUBLIC_TOOL_NAMES),
        "output_contracts": {
            "apply_recipe": "OperationManifest.to_dict()",
            "rollback_operation": "OperationManifest.to_dict()",
            "validate_scene": "JSON-safe validation dict",
            "inspect_scene": "JSON-safe read-only scene inspection dict",
            "render_preview": "JSON-safe preview artifact dict",
            "job_result": "JSON-safe result envelope",
        },
    }


def inspect_scene(*, collection_name: str | None = None) -> dict[str, Any]:
    """Inspect the active Blender scene without mutating data."""

    return _json_safe(inspect_blender_scene(collection_name=collection_name))


def render_preview(
    *,
    output_dir: str | Path,
    filename: str = "preview.png",
    resolution_x: int = 960,
    resolution_y: int = 540,
    artifact_root: str | Path | None = None,
) -> dict[str, Any]:
    """Render a controlled preview PNG artifact for the active Blender scene."""

    result: dict[str, Any] = {
        "ok": False,
        "blender_available": False,
        "path": None,
        "bytes": 0,
        "filename": filename,
        "resolution_x": resolution_x,
        "resolution_y": resolution_y,
        "errors": [],
    }
    try:
        get_blender_version()
        result["blender_available"] = True
        path = render_preview_artifact(
            output_dir=output_dir,
            filename=filename,
            resolution_x=resolution_x,
            resolution_y=resolution_y,
            artifact_root=artifact_root,
        )
    except (RuntimeError, ValueError) as exc:
        result["errors"].append(str(exc))
        return _json_safe(result)

    result.update(
        {
            "ok": True,
            "path": path,
            "bytes": path.stat().st_size,
        }
    )
    return _json_safe(result)


def apply_recipe(registry: RecipeRegistry, recipe_id: str, **kwargs: Any) -> dict[str, Any]:
    """Apply a registered recipe and return a JSON-safe manifest dict."""

    result = registry.apply(recipe_id, **kwargs)
    if isinstance(result, OperationManifest):
        return result.to_dict()
    return {"operation": recipe_id, "status": "completed", "result": _json_safe(result)}


def rollback_operation(manifest_or_dict: OperationManifest | Mapping[str, Any]) -> dict[str, Any]:
    """Rollback a manifest using the controlled core rollback implementation."""

    manifest = _coerce_manifest(manifest_or_dict)
    return rollback_manifest(manifest).to_dict()


def validate_scene(
    *,
    collection_name: str = "OpenBlendKit_ControlPanelTile",
    required_objects: list[str] | tuple[str, ...] | None = None,
) -> dict[str, Any]:
    """Validate demo scene objects inside Blender without mutating data."""

    required = list(required_objects or [])
    result: dict[str, Any] = {
        "ok": False,
        "blender_available": False,
        "collection": collection_name,
        "collection_exists": False,
        "object_count": 0,
        "required_objects": required,
        "missing_objects": [],
        "errors": [],
    }
    try:
        bpy = require_bpy()
    except RuntimeError as exc:
        result["errors"].append(str(exc))
        return result

    result["blender_available"] = True
    collection = bpy.data.collections.get(collection_name)
    if collection is None:
        result["errors"].append(f"Collection not found: {collection_name}")
        result["missing_objects"] = required
        return result

    object_names = {obj.name for obj in collection.objects}
    missing = [name for name in required if name not in object_names]
    result.update(
        {
            "collection_exists": True,
            "object_count": len(collection.objects),
            "missing_objects": missing,
            "ok": not missing,
        }
    )
    return result


def job_result(result: Any) -> dict[str, Any]:
    """Return a JSON-safe representation of an in-process tool result."""

    if result is None:
        return {"status": "missing", "result": None}
    if isinstance(result, OperationManifest):
        return {"status": result.status, "result": result.to_dict()}
    if isinstance(result, Mapping) and "status" in result:
        return {"status": str(result["status"]), "result": _json_safe(result)}
    return {"status": "completed", "result": _json_safe(result)}
