"""In-process controlled bridge for OpenBlendKit tool calls."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from openblendkit.core.safety import SafetyPolicy
from openblendkit.mcp import tools
from openblendkit.recipes.hard_surface import register_hard_surface_recipes
from openblendkit.recipes.registry import RecipeRegistry


@dataclass(frozen=True, slots=True)
class ToolCallError:
    code: str
    message: str
    details: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "code": self.code,
            "message": self.message,
            "details": self.details,
        }


@dataclass(slots=True)
class ToolCallResult:
    ok: bool
    tool: str
    result: dict[str, Any] | None = None
    error: ToolCallError | None = None
    request_id: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "ok": self.ok,
            "tool": self.tool,
            "request_id": self.request_id,
            "result": self.result,
            "error": self.error.to_dict() if self.error is not None else None,
        }


DispatchFn = Callable[["ControlledMCPBridge", dict[str, Any]], dict[str, Any]]


def _default_policy_for_registry(
    registry: RecipeRegistry,
    *,
    artifact_root: str | Path | None = None,
) -> SafetyPolicy:
    return SafetyPolicy(
        artifact_root=Path(artifact_root) if artifact_root is not None else None,
        allowed_operations=set(tools.SUPPORTED_TOOL_NAMES),
        allowed_recipe_ids=set(registry.list_ids()),
        allow_raw_python=False,
        allow_planned_tools=False,
        allow_unlisted_operations=False,
    )


def _error(code: str, message: str, **details: Any) -> ToolCallError:
    return ToolCallError(code=code, message=message, details=details)


class ControlledMCPBridge:
    """Controlled in-process tool bridge with policy and schema validation."""

    def __init__(self, registry: RecipeRegistry, *, policy: SafetyPolicy | None = None) -> None:
        self.registry = registry
        self.policy = policy or _default_policy_for_registry(registry)
        if policy is not None and not self.policy.allow_unlisted_operations:
            if not self.policy.allowed_recipe_ids:
                self.policy.allowed_recipe_ids.update(registry.list_ids())
            if not self.policy.allowed_operations:
                self.policy.allowed_operations.update(tools.SUPPORTED_TOOL_NAMES)
        tools.assert_no_raw_execution_tools()
        _assert_dispatch_sync()

    def list_tools(self) -> list[str]:
        return list(tools.SUPPORTED_TOOL_NAMES)

    def call(
        self,
        tool_name: str | Mapping[str, Any],
        params: Mapping[str, Any] | None = None,
    ) -> dict[str, Any]:
        try:
            resolved_tool, payload, request_id = self._coerce_call(tool_name, params)
        # Invalid request envelopes become structured responses.
        except Exception as exc:  # noqa: BLE001
            return ToolCallResult(
                ok=False,
                tool="",
                error=_error("invalid_request", str(exc)),
            ).to_dict()

        blocked = self._preflight_tool_name(resolved_tool)
        if blocked is not None:
            blocked.request_id = request_id
            return blocked.to_dict()

        try:
            self.policy.assert_tool_allowed(
                resolved_tool,
                supported_tools=tools.SUPPORTED_TOOL_NAMES,
                planned_tools=tools.PLANNED_TOOL_NAMES,
                banned_tools=tools.BANNED_PUBLIC_TOOL_NAMES,
            )
            self.policy.assert_payload_within_limits(payload)
            validated = tools.validate_tool_params(resolved_tool, payload)
            result = DISPATCH_TABLE[resolved_tool](self, validated)
        except (TypeError, ValueError) as exc:
            return ToolCallResult(
                ok=False,
                tool=resolved_tool,
                request_id=request_id,
                error=_error("invalid_params", str(exc)),
            ).to_dict()
        except PermissionError as exc:
            return ToolCallResult(
                ok=False,
                tool=resolved_tool,
                request_id=request_id,
                error=_error("blocked_tool", str(exc)),
            ).to_dict()
        except Exception as exc:  # noqa: BLE001 - bridge returns structured tool errors
            return ToolCallResult(
                ok=False,
                tool=resolved_tool,
                request_id=request_id,
                error=_error("tool_error", str(exc), exception=type(exc).__name__),
            ).to_dict()
        return ToolCallResult(
            ok=True,
            tool=resolved_tool,
            request_id=request_id,
            result=result,
        ).to_dict()

    def _coerce_call(
        self,
        tool_name: str | Mapping[str, Any],
        params: Mapping[str, Any] | None,
    ) -> tuple[str, dict[str, Any], str | None]:
        if isinstance(tool_name, Mapping):
            envelope = dict(tool_name)
            resolved_tool = envelope.get("tool")
            if not resolved_tool:
                raise ValueError("Request envelope requires tool.")
            request_id_value = envelope.get("request_id")
            request_id = str(request_id_value) if request_id_value is not None else None
            payload = envelope.get("params", {})
            if payload is None:
                payload = {}
            if not isinstance(payload, Mapping):
                raise TypeError("Request envelope params must be a mapping.")
            return str(resolved_tool), dict(payload), request_id
        if params is None:
            payload = {}
        elif isinstance(params, Mapping):
            payload = dict(params)
        else:
            raise TypeError("Tool params must be a mapping.")
        return str(tool_name), payload, None

    def _preflight_tool_name(self, tool_name: str) -> ToolCallResult | None:
        if tool_name in tools.BANNED_PUBLIC_TOOL_NAMES:
            return ToolCallResult(
                ok=False,
                tool=tool_name,
                error=_error("blocked_tool", f"Tool is blocked by policy: {tool_name}"),
            )
        if tool_name in tools.PLANNED_TOOL_NAMES and not self.policy.allow_planned_tools:
            return ToolCallResult(
                ok=False,
                tool=tool_name,
                error=_error("planned_tool", f"Planned tool is not enabled by policy: {tool_name}"),
            )
        if tool_name not in tools.SUPPORTED_TOOL_NAMES:
            return ToolCallResult(
                ok=False,
                tool=tool_name,
                error=_error("unsupported_tool", f"Unsupported tool: {tool_name}"),
            )
        return None


def _dispatch_runtime_info(
    bridge: ControlledMCPBridge,
    payload: dict[str, Any],
) -> dict[str, Any]:
    return tools.runtime_info()


def _dispatch_list_capabilities(
    bridge: ControlledMCPBridge,
    payload: dict[str, Any],
) -> dict[str, Any]:
    return tools.list_capabilities(bridge.registry)


def _dispatch_apply_recipe(
    bridge: ControlledMCPBridge,
    payload: dict[str, Any],
) -> dict[str, Any]:
    kwargs = payload.get("kwargs", {})
    if kwargs is None:
        kwargs = {}
    if not isinstance(kwargs, Mapping):
        raise TypeError("apply_recipe.kwargs must be a mapping.")
    return tools.apply_recipe(
        bridge.registry,
        str(payload["recipe_id"]),
        policy=bridge.policy,
        **dict(kwargs),
    )


def _dispatch_validate_scene(
    bridge: ControlledMCPBridge,
    payload: dict[str, Any],
) -> dict[str, Any]:
    return tools.validate_scene(**payload)


def _dispatch_inspect_scene(
    bridge: ControlledMCPBridge,
    payload: dict[str, Any],
) -> dict[str, Any]:
    return tools.inspect_scene(**payload)


def _dispatch_render_preview(
    bridge: ControlledMCPBridge,
    payload: dict[str, Any],
) -> dict[str, Any]:
    render_payload = dict(payload)
    if (
        "artifact_root" not in render_payload
        and bridge.policy.artifact_root is not None
    ):
        render_payload["artifact_root"] = bridge.policy.artifact_root
    return tools.render_preview(**render_payload)


def _dispatch_rollback_operation(
    bridge: ControlledMCPBridge,
    payload: dict[str, Any],
) -> dict[str, Any]:
    return tools.rollback_operation(
        payload["manifest"],
        force=bool(payload.get("force", False)),
    )


def _dispatch_job_result(bridge: ControlledMCPBridge, payload: dict[str, Any]) -> dict[str, Any]:
    return tools.job_result(payload.get("result"))


DISPATCH_TABLE: dict[str, DispatchFn] = {
    "runtime_info": _dispatch_runtime_info,
    "list_capabilities": _dispatch_list_capabilities,
    "apply_recipe": _dispatch_apply_recipe,
    "validate_scene": _dispatch_validate_scene,
    "inspect_scene": _dispatch_inspect_scene,
    "render_preview": _dispatch_render_preview,
    "rollback_operation": _dispatch_rollback_operation,
    "job_result": _dispatch_job_result,
}


def _assert_dispatch_sync() -> None:
    supported = set(tools.SUPPORTED_TOOL_NAMES)
    dispatched = set(DISPATCH_TABLE)
    if supported != dispatched:
        missing = sorted(supported - dispatched)
        extra = sorted(dispatched - supported)
        raise AssertionError(f"Bridge dispatch mismatch. missing={missing} extra={extra}")


def create_default_bridge(
    *,
    policy: SafetyPolicy | None = None,
    artifact_root: str | Path | None = None,
) -> ControlledMCPBridge:
    registry = RecipeRegistry()
    register_hard_surface_recipes(registry)
    bridge_policy = policy or _default_policy_for_registry(registry, artifact_root=artifact_root)
    return ControlledMCPBridge(registry, policy=bridge_policy)
