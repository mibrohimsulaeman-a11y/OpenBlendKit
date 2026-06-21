"""Mutation snapshot helpers for reversible Blender object edits."""

from __future__ import annotations

from typing import Any

from openblendkit.core.blender_runtime import require_bpy

RESTORE_MODIFIERS_STRATEGY = "restore_modifiers"
ROLLBACK_RESTORE_MODIFIERS_ID = "rollback.restore_modifiers.v1"

_SUPPORTED_MODIFIER_PROPERTIES = (
    "width",
    "segments",
    "keep_sharp",
    "show_viewport",
    "show_render",
)


def capture_modifier_stack(obj: Any) -> list[dict[str, Any]]:
    """Capture a JSON-safe subset of an object's modifier stack."""

    stack: list[dict[str, Any]] = []
    for modifier in obj.modifiers:
        payload: dict[str, Any] = {
            "name": modifier.name,
            "type": modifier.type,
            "properties": {},
        }
        for property_name in _SUPPORTED_MODIFIER_PROPERTIES:
            if hasattr(modifier, property_name):
                payload["properties"][property_name] = getattr(modifier, property_name)
        stack.append(payload)
    return stack


def capture_modifier_snapshot(
    objects: list[Any] | tuple[Any, ...],
) -> dict[str, list[dict[str, Any]]]:
    """Capture modifier stacks keyed by object name."""

    return {obj.name: capture_modifier_stack(obj) for obj in objects}


def restore_modifier_stack(obj: Any, stack: list[dict[str, Any]]) -> None:
    """Restore a captured modifier stack on one Blender object."""

    while obj.modifiers:
        obj.modifiers.remove(obj.modifiers[-1])
    for item in stack:
        modifier = obj.modifiers.new(name=str(item["name"]), type=str(item["type"]))
        for property_name, value in dict(item.get("properties", {})).items():
            if hasattr(modifier, property_name):
                try:
                    setattr(modifier, property_name, value)
                except (TypeError, ValueError, AttributeError):
                    continue


def restore_modifier_snapshot(snapshot: dict[str, list[dict[str, Any]]]) -> list[str]:
    """Restore captured modifier stacks and return restored object names."""

    bpy = require_bpy()
    restored: list[str] = []
    for object_name, stack in snapshot.items():
        obj = bpy.data.objects.get(object_name)
        if obj is None:
            continue
        restore_modifier_stack(obj, stack)
        restored.append(object_name)
    return restored
