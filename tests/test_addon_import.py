from __future__ import annotations


def test_package_imports_and_registers_outside_blender():
    import openblendkit

    openblendkit.register()
    openblendkit.unregister()

    assert openblendkit.bl_info["name"] == "OpenBlendKit"
