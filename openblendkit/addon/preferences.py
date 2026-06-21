"""Minimal Blender Add-on Preferences for OpenBlendKit.

OpenBlendKit is API-first. This preferences class exists for configuration and
status only, not as a full modeling UI.
"""

from __future__ import annotations

from pathlib import Path

from openblendkit.core.safety import SafetyPolicy

try:  # pragma: no cover - only available inside Blender
    import bpy
except Exception:  # pragma: no cover - importable outside Blender
    bpy = None  # type: ignore[assignment]


_CLASSES: list[type] = []
_REGISTERED_CLASSES: list[type] = []


STRICT_SAFETY_MODE = "STRICT"
TRUSTED_SAFETY_MODE = "TRUSTED"


def build_safety_policy(
    *,
    project_root: str | Path | None = None,
    safety_mode: str = STRICT_SAFETY_MODE,
) -> SafetyPolicy:
    root = Path(project_root).expanduser() if project_root else None
    artifact_root = root / ".openblendkit" / "artifacts" if root is not None else None
    trusted = safety_mode == TRUSTED_SAFETY_MODE
    return SafetyPolicy(
        project_root=root,
        artifact_root=artifact_root,
        allow_raw_python=False,
        allow_planned_tools=False,
        allow_unlisted_operations=trusted,
    )


def policy_from_preferences(preferences: object) -> SafetyPolicy:
    return build_safety_policy(
        project_root=getattr(preferences, "project_root", "") or None,
        safety_mode=str(getattr(preferences, "safety_mode", STRICT_SAFETY_MODE)),
    )


if bpy is not None:  # pragma: no cover - Blender runtime only

    class OpenBlendKitPreferences(bpy.types.AddonPreferences):  # type: ignore[misc]
        """Configuration for the OpenBlendKit runtime."""

        bl_idname = "openblendkit"

        project_root: bpy.props.StringProperty(  # type: ignore[valid-type]
            name="Project Root",
            subtype="DIR_PATH",
            description="Workspace boundary for OpenBlendKit operations and artifacts.",
            default="",
        )
        mcp_enabled: bpy.props.BoolProperty(  # type: ignore[valid-type]
            name="Enable MCP Bridge",
            description="Expose the optional local MCP bridge when explicitly enabled.",
            default=False,
        )
        safety_mode: bpy.props.EnumProperty(  # type: ignore[valid-type]
            name="Safety Mode",
            description="Controls which operations are exposed to scripts and MCP.",
            items=(
                ("STRICT", "Strict", "Only controlled recipes and safe operations."),
                ("TRUSTED", "Trusted", "Trusted local development mode."),
            ),
            default="STRICT",
        )

        def draw(self, context):  # type: ignore[no-untyped-def]
            layout = self.layout
            layout.prop(self, "project_root")
            layout.prop(self, "mcp_enabled")
            layout.prop(self, "safety_mode")

    _CLASSES.append(OpenBlendKitPreferences)


def register() -> None:
    """Register add-on preferences if running inside Blender."""

    if bpy is None:
        return
    for cls in _CLASSES:
        if cls in _REGISTERED_CLASSES:
            continue
        bpy.utils.register_class(cls)
        _REGISTERED_CLASSES.append(cls)


def unregister() -> None:
    """Unregister add-on preferences if running inside Blender."""

    if bpy is None:
        return
    for cls in reversed(_REGISTERED_CLASSES):
        bpy.utils.unregister_class(cls)
    _REGISTERED_CLASSES.clear()
