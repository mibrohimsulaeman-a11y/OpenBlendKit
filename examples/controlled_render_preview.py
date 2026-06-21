"""Create a simple Blender scene and write a controlled render preview.

Run inside Blender:

    blender --background --factory-startup --python examples/controlled_render_preview.py
"""

from __future__ import annotations

import sys
import tempfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from openblendkit.core.blender_runtime import (  # noqa: E402
    create_cube_object,
    create_or_replace_collection,
    make_material,
    require_bpy,
)
from openblendkit.core.capture import render_preview  # noqa: E402


def main() -> None:
    bpy = require_bpy()
    collection = create_or_replace_collection("OpenBlendKit_RenderPreviewExample")
    material = make_material("OBK_example_blue", (0.2, 0.35, 0.75, 1.0))
    create_cube_object(
        "OBK_preview_cube",
        dimensions=(1.0, 1.0, 1.0),
        location=(0.0, 0.0, 0.5),
        collection=collection,
        material=material,
    )
    camera_data = bpy.data.cameras.new("OBK_preview_camera_data")
    camera = bpy.data.objects.new("OBK_preview_camera", camera_data)
    bpy.context.scene.collection.objects.link(camera)
    camera.location = (2.0, -4.0, 2.2)
    camera.rotation_euler = (1.1, 0.0, 0.45)
    bpy.context.scene.camera = camera

    output_dir = Path(tempfile.mkdtemp(prefix="openblendkit-example-preview-"))
    path = render_preview(output_dir=output_dir, filename="preview.png")
    print(path)


if __name__ == "__main__":
    main()
