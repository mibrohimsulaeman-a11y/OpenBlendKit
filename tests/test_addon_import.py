from __future__ import annotations


def test_package_imports_and_registers_outside_blender():
    import openblendkit

    openblendkit.register()
    openblendkit.unregister()

    assert openblendkit.bl_info["name"] == "OpenBlendKit"


def test_preference_policy_helper_wires_workspace_and_mode(tmp_path):
    from openblendkit.addon.preferences import build_safety_policy

    strict = build_safety_policy(project_root=tmp_path, safety_mode="STRICT")
    assert strict.project_root == tmp_path
    assert strict.artifact_root == tmp_path / ".openblendkit" / "artifacts"
    assert strict.allow_unlisted_operations is False

    trusted = build_safety_policy(project_root=tmp_path, safety_mode="TRUSTED")
    assert trusted.allow_unlisted_operations is True
    assert trusted.allow_raw_python is False
