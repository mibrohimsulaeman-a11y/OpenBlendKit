"""Controlled render/capture helpers for OpenBlendKit."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from .artifacts import resolve_artifact_file, validate_artifact_filename
from .blender_runtime import require_bpy


DEFAULT_PREVIEW_FILENAME = "preview.png"
DEFAULT_PREVIEW_RESOLUTION_X = 960
DEFAULT_PREVIEW_RESOLUTION_Y = 540
MAX_PREVIEW_RESOLUTION_X = 4096
MAX_PREVIEW_RESOLUTION_Y = 4096


def _validate_resolution(name: str, value: int, *, maximum: int) -> int:
    try:
        resolved = int(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{name} must be an integer.") from exc
    if resolved <= 0:
        raise ValueError(f"{name} must be positive.")
    if resolved > maximum:
        raise ValueError(f"{name} must be <= {maximum}.")
    return resolved


def _validate_png_filename(filename: str) -> str:
    return validate_artifact_filename(filename, suffix=".png")


def _preview_path(
    output_dir: str | Path,
    filename: str,
    *,
    artifact_root: str | Path | None = None,
) -> Path:
    return resolve_artifact_file(
        output_dir,
        _validate_png_filename(filename),
        artifact_root=artifact_root,
        operation_name="render_preview",
        suffix=".png",
    )


def _render_scene_to_path(
    bpy: Any,
    path: Path,
    *,
    resolution_x: int,
    resolution_y: int,
) -> None:
    scene = bpy.context.scene
    if scene.camera is None:
        raise RuntimeError("A camera is required before rendering a preview.")

    render = scene.render
    image_settings = render.image_settings
    previous = {
        "filepath": render.filepath,
        "file_format": image_settings.file_format,
        "resolution_x": render.resolution_x,
        "resolution_y": render.resolution_y,
        "resolution_percentage": render.resolution_percentage,
    }
    try:
        render.filepath = str(path)
        image_settings.file_format = "PNG"
        render.resolution_x = resolution_x
        render.resolution_y = resolution_y
        render.resolution_percentage = 100
        bpy.context.view_layer.update()
        bpy.ops.render.render(write_still=True)
    finally:
        render.filepath = previous["filepath"]
        image_settings.file_format = previous["file_format"]
        render.resolution_x = previous["resolution_x"]
        render.resolution_y = previous["resolution_y"]
        render.resolution_percentage = previous["resolution_percentage"]


def render_preview(
    *,
    output_dir: str | Path,
    filename: str = DEFAULT_PREVIEW_FILENAME,
    resolution_x: int = DEFAULT_PREVIEW_RESOLUTION_X,
    resolution_y: int = DEFAULT_PREVIEW_RESOLUTION_Y,
    artifact_root: str | Path | None = None,
) -> Path:
    """Render the active Blender scene to a controlled PNG preview artifact.

    The caller controls only the output directory, filename, and positive render
    resolution. The filename is constrained to a single `.png` basename so this
    helper writes exactly one artifact and does not permit path traversal through
    the filename.
    """

    resolved_x = _validate_resolution(
        "resolution_x",
        resolution_x,
        maximum=MAX_PREVIEW_RESOLUTION_X,
    )
    resolved_y = _validate_resolution(
        "resolution_y",
        resolution_y,
        maximum=MAX_PREVIEW_RESOLUTION_Y,
    )
    path = _preview_path(output_dir, filename, artifact_root=artifact_root)
    bpy = require_bpy()

    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        if not path.is_file():
            raise RuntimeError(f"Render preview target is not a file: {path}")
        path.unlink()

    _render_scene_to_path(bpy, path, resolution_x=resolved_x, resolution_y=resolved_y)
    if not path.exists() or path.stat().st_size <= 0:
        raise RuntimeError(f"Render preview was not created: {path}")
    return path
