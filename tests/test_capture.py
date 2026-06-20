from __future__ import annotations

import pytest

from openblendkit.core.capture import render_preview


def test_render_preview_rejects_path_traversal_filename(tmp_path):
    with pytest.raises(ValueError, match="path separators"):
        render_preview(output_dir=tmp_path, filename="nested/preview.png")


def test_render_preview_rejects_non_png_filename(tmp_path):
    with pytest.raises(ValueError, match=".png"):
        render_preview(output_dir=tmp_path, filename="preview.jpg")


def test_render_preview_rejects_nonpositive_resolution(tmp_path):
    with pytest.raises(ValueError, match="resolution_x must be positive"):
        render_preview(output_dir=tmp_path, resolution_x=0)


def test_render_preview_outside_blender_is_clear_failure(tmp_path):
    with pytest.raises(RuntimeError, match="Blender Python module is required"):
        render_preview(output_dir=tmp_path)

    assert not (tmp_path / "preview.png").exists()
