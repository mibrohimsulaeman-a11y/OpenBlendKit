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
