"""Controlled MCP-style tool surface for OpenBlendKit.

This module intentionally excludes raw Python execution tools. It is an
in-process contract layer, not a full MCP server.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from openblendkit import __version__
from openblendkit.core.blender_runtime import get_blender_version, require_bpy
from openblendkit.core.capture import render_preview as render_preview_artifact
from openblendkit.core.manifest import OperationManifest
from openblendkit.core.rollback import rollback_manifest
from openblendkit.core.safety import SafetyPolicy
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


@dataclass(frozen=True, slots=True)
class ToolSchema:
    """Minimal public parameter contract for a controlled in-process tool."""

    required_keys: tuple[str, ...] = ()
    optional_keys: tuple[str, ...] = ()
    max_string_length: int = 2048

    def validate(self, tool_name: str, params: Mapping[str, Any]) -> dict[str, Any]:
        if not isinstance(params, Mapping):
            raise TypeError("Tool params must be a mapping.")
        payload = dict(params)
        allowed = set(self.required_keys).union(self.optional_keys)
        missing = sorted(key for key in self.required_keys if key not in payload)
        if missing:
            raise ValueError(f"{tool_name} missing required params: {missing}")
        unknown = sorted(key for key in payload if key not in allowed)
        if unknown:
            raise ValueError(f"{tool_name} received unknown params: {unknown}")
        for key, value in payload.items():
            _check_string_lengths(value, path=key, maximum=self.max_string_length)
        return payload

    def to_dict(self) -> dict[str, Any]:
        return {
            "required": list(self.required_keys),
            "optional": list(self.optional_keys),
            "unknown_keys": "rejected",
            "max_string_length": self.max_string_length,
        }


TOOL_SCHEMAS: dict[str, ToolSchema] = {
    "runtime_info": ToolSchema(),
    "list_capabilities": ToolSchema(),
    "apply_recipe": ToolSchema(required_keys=("recipe_id",), optional_keys=("kwargs",)),
    "validate_scene": ToolSchema(optional_keys=("collection_name", "required_objects")),
    "inspect_scene": ToolSchema(
        optional_keys=(
            "collection_name",
            "max_objects",
            "max_collections",
            "include_materials",
            "include_modifiers",
        )
    ),
    "render_preview": ToolSchema(
        required_keys=("output_dir",),
        optional_keys=("filename", "resolution_x", "resolution_y", "artifact_root"),
    ),
    "rollback_operation": ToolSchema(required_keys=("manifest",), optional_keys=("force",)),
    "job_result": ToolSchema(optional_keys=("result",)),
}


def _check_schema_sync() -> None:
    supported = set(SUPPORTED_TOOL_NAMES)
    schemas = set(TOOL_SCHEMAS)
    if supported != schemas:
        missing = sorted(supported - schemas)
        extra = sorted(schemas - supported)
        raise AssertionError(f"Tool schema mismatch. missing={missing} extra={extra}")


def _check_string_lengths(value: Any, *, path: str, maximum: int) -> None:
    if isinstance(value, str):
        if len(value) > maximum:
            raise ValueError(f"{path} exceeds max string length: {maximum}")
        return
    if isinstance(value, Mapping):
        for key, item in value.items():
            _check_string_lengths(str(key), path=f"{path}.<key>", maximum=maximum)
            _check_string_lengths(item, path=f"{path}.{key}", maximum=maximum)
        return
    if isinstance(value, (list, tuple, set, frozenset)):
        for index, item in enumerate(value):
            _check_string_lengths(item, path=f"{path}[{index}]", maximum=maximum)


def validate_tool_params(tool_name: str, params: Mapping[str, Any] | None = None) -> dict[str, Any]:
    """Validate and normalize public tool params before dispatch."""

    try:
        schema = TOOL_SCHEMAS[tool_name]
    except KeyError as exc:
        raise KeyError(f"No tool schema registered for: {tool_name}") from exc
    return schema.validate(tool_name, params or {})


def tool_schema_contracts() -> dict[str, dict[str, Any]]:
    return {tool_name: schema.to_dict() for tool_name, schema in sorted(TOOL_SCHEMAS.items())}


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
_check_schema_sync()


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
        "tool_schemas": tool_schema_contracts(),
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


def inspect_scene(
    *,
    collection_name: str | None = None,
    max_objects: int = 512,
    max_collections: int = 128,
    include_materials: bool = True,
    include_modifiers: bool = True,
) -> dict[str, Any]:
    """Inspect the active Blender scene without mutating data."""

    return _json_safe(
        inspect_blender_scene(
            collection_name=collection_name,
            max_objects=max_objects,
            max_collections=max_collections,
            include_materials=include_materials,
            include_modifiers=include_modifiers,
        )
    )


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


def apply_recipe(
    registry: RecipeRegistry,
    recipe_id: str,
    *,
    policy: SafetyPolicy | None = None,
    **kwargs: Any,
) -> dict[str, Any]:
    """Apply a registered recipe and return a JSON-safe manifest dict."""

    result = registry.apply(recipe_id, policy=policy, **kwargs)
    if isinstance(result, OperationManifest):
        return result.to_dict()
    return {"operation": recipe_id, "status": "completed", "result": _json_safe(result)}


def rollback_operation(
    manifest_or_dict: OperationManifest | Mapping[str, Any],
    *,
    force: bool = False,
) -> dict[str, Any]:
    """Rollback a manifest using the controlled core rollback implementation."""

    manifest = _coerce_manifest(manifest_or_dict)
    return rollback_manifest(manifest, force=force).to_dict()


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
