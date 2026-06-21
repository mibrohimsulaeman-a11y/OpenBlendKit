from __future__ import annotations

from pathlib import Path

import pytest

from openblendkit.core.safety import SafetyPolicy


def test_resolve_within_project_accepts_relative_path(tmp_path):
    policy = SafetyPolicy(project_root=tmp_path)
    resolved = policy.resolve_within_project("artifacts/job.json")
    assert resolved == (tmp_path / "artifacts" / "job.json").resolve()


def test_resolve_within_project_rejects_escape(tmp_path):
    policy = SafetyPolicy(project_root=tmp_path)
    with pytest.raises(ValueError):
        policy.resolve_within_project(Path("../escape.txt"))


def test_safety_policy_denies_unlisted_operations_by_default():
    policy = SafetyPolicy(allowed_operations={"object.modifier_apply"})

    policy.assert_operation_allowed("object.modifier_apply")
    with pytest.raises(PermissionError):
        policy.assert_operation_allowed("mesh.primitive_cube_add")


def test_safety_policy_denies_raw_python_by_default():
    policy = SafetyPolicy()

    with pytest.raises(PermissionError):
        policy.assert_raw_python_allowed()


def test_safety_policy_controls_recipe_allowlist():
    policy = SafetyPolicy(allowed_recipe_ids={"hard_surface.panel_cut.v1"})

    policy.assert_recipe_allowed("hard_surface.panel_cut.v1")
    with pytest.raises(PermissionError):
        policy.assert_recipe_allowed("hard_surface.vent_pattern.v1")


def test_safety_policy_blocks_planned_and_banned_tools():
    policy = SafetyPolicy()

    with pytest.raises(PermissionError, match="blocked"):
        policy.assert_tool_allowed(
            "execute_python",
            supported_tools=("runtime_info",),
            planned_tools=("project_info",),
            banned_tools={"execute_python"},
        )
    with pytest.raises(PermissionError, match="Planned"):
        policy.assert_tool_allowed(
            "project_info",
            supported_tools=("runtime_info",),
            planned_tools=("project_info",),
            banned_tools=set(),
        )


def test_safety_policy_payload_limits_are_enforced():
    policy = SafetyPolicy(max_payload_depth=2, max_payload_items=4)

    with pytest.raises(ValueError, match="max_payload_depth"):
        policy.assert_payload_within_limits({"a": {"b": {"c": True}}})
    with pytest.raises(ValueError, match="max_payload_items"):
        policy.assert_payload_within_limits({"a": 1, "b": 2, "c": 3, "d": 4, "e": 5})
