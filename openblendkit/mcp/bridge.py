"""Optional controlled bridge for OpenBlendKit tool calls."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from openblendkit.recipes.hard_surface import register_hard_surface_recipes
from openblendkit.recipes.registry import RecipeRegistry

from . import tools


@dataclass(slots=True)
class ToolCallResult:
    ok: bool
    tool: str
    result: dict[str, Any] | None = None
    error: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "ok": self.ok,
            "tool": self.tool,
            "result": self.result,
            "error": self.error,
        }


class ControlledMCPBridge:
    """Small in-process dispatcher for the supported tool surface."""

    def __init__(self, registry: RecipeRegistry) -> None:
        self.registry = registry
        tools.assert_no_raw_execution_tools()

    def list_tools(self) -> list[str]:
        return list(tools.SUPPORTED_TOOL_NAMES)

    def call(self, tool_name: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        payload = dict(params or {})
        if tool_name in tools.BANNED_PUBLIC_TOOL_NAMES:
            return ToolCallResult(
                ok=False,
                tool=tool_name,
                error=f"Blocked public tool: {tool_name}",
            ).to_dict()
        if tool_name not in tools.SUPPORTED_TOOL_NAMES:
            return ToolCallResult(
                ok=False,
                tool=tool_name,
                error=f"Unsupported controlled tool: {tool_name}",
            ).to_dict()

        try:
            result = self._dispatch(tool_name, payload)
        except Exception as exc:  # noqa: BLE001 - bridge returns structured errors
            return ToolCallResult(ok=False, tool=tool_name, error=str(exc)).to_dict()
        return ToolCallResult(ok=True, tool=tool_name, result=result).to_dict()

    def _dispatch(self, tool_name: str, params: dict[str, Any]) -> dict[str, Any]:
        if tool_name == "runtime_info":
            return tools.runtime_info()
        if tool_name == "list_capabilities":
            return tools.list_capabilities(self.registry)
        if tool_name == "apply_recipe":
            recipe_id = params.pop("recipe_id")
            recipe_kwargs = dict(params.pop("kwargs", {}))
            recipe_kwargs.update(params)
            return tools.apply_recipe(self.registry, recipe_id, **recipe_kwargs)
        if tool_name == "validate_scene":
            return tools.validate_scene(**params)
        if tool_name == "inspect_scene":
            return tools.inspect_scene(**params)
        if tool_name == "render_preview":
            return tools.render_preview(**params)
        if tool_name == "rollback_operation":
            return tools.rollback_operation(params["manifest"])
        if tool_name == "job_result":
            return tools.job_result(params.get("result"))
        raise AssertionError(f"Unhandled supported tool: {tool_name}")


def create_default_bridge() -> ControlledMCPBridge:
    registry = RecipeRegistry()
    register_hard_surface_recipes(registry)
    return ControlledMCPBridge(registry)
