"""Controlled MCP tool surface for OpenBlendKit.

This module intentionally excludes raw Python execution tools.
"""

from __future__ import annotations

from typing import Any

from openblendkit.recipes.registry import RecipeRegistry

CONTROLLED_TOOL_NAMES = [
    "runtime_info",
    "project_info",
    "list_capabilities",
    "inspect_scene",
    "capture_viewport",
    "apply_recipe",
    "validate_scene",
    "rollback_operation",
    "commit_operation",
    "render_preview",
    "job_status",
    "job_result",
]

BANNED_PUBLIC_TOOL_NAMES = {
    "execute_python",
    "eval_bpy",
    "run_shell",
}


def assert_no_raw_execution_tools(
    tool_names: list[str] | tuple[str, ...] = CONTROLLED_TOOL_NAMES,
) -> None:
    blocked = sorted(BANNED_PUBLIC_TOOL_NAMES.intersection(tool_names))
    if blocked:
        raise AssertionError(f"Raw execution tools are not allowed: {blocked}")


assert_no_raw_execution_tools()


def list_capabilities(registry: RecipeRegistry) -> dict[str, Any]:
    return {
        "mcp_required": False,
        "tools": list(CONTROLLED_TOOL_NAMES),
        "recipe_ids": registry.list_ids(),
        "recipes": registry.list_summaries(),
        "raw_python_execution": False,
        "banned_public_tools": sorted(BANNED_PUBLIC_TOOL_NAMES),
    }


def apply_recipe(registry: RecipeRegistry, recipe_id: str, **kwargs: Any) -> Any:
    return registry.apply(recipe_id, **kwargs)
