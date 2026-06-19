from __future__ import annotations

import pytest

from openblendkit.core.ops import OperationError, run_checked
from openblendkit.core.safety import SafetyPolicy


def test_run_checked_rejects_invalid_operator_path_before_blender_lookup():
    result = run_checked("__class__.__mro__")

    assert result.ok is False
    assert "Invalid Blender operator path" in result.errors[0]


def test_run_checked_can_raise_policy_denial():
    policy = SafetyPolicy(allowed_operations={"object.modifier_apply"})

    with pytest.raises(OperationError):
        run_checked("mesh.primitive_cube_add", policy=policy, raise_on_error=True)
