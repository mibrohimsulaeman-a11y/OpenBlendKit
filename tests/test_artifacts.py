from __future__ import annotations

from pathlib import Path

import pytest

from openblendkit.core.artifacts import (
    DEFAULT_ARTIFACT_ROOT,
    resolve_artifact_dir,
    resolve_artifact_file,
    safe_artifact_segment,
    validate_artifact_filename,
)


def test_safe_artifact_segment_sanitizes_operation_names():
    assert safe_artifact_segment("hard_surface.control_panel_tile.v2") == (
        "hard_surface.control_panel_tile.v2"
    )
    assert safe_artifact_segment(" weird/op name ") == "weird_op_name"
    assert safe_artifact_segment("///") == "artifact"


def test_resolve_artifact_dir_defaults_under_cwd(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)

    result = resolve_artifact_dir(None, operation_name="hard_surface.demo.v1")

    assert result == tmp_path / DEFAULT_ARTIFACT_ROOT / "hard_surface.demo.v1"
    assert result.is_dir()


def test_resolve_artifact_dir_bounds_relative_output_to_artifact_root(tmp_path):
    result = resolve_artifact_dir(
        "nested/output",
        artifact_root=tmp_path,
        operation_name="demo",
    )

    assert result == tmp_path / "nested" / "output"
    assert result.is_dir()


def test_resolve_artifact_dir_rejects_parent_traversal(tmp_path):
    with pytest.raises(ValueError, match="parent traversal"):
        resolve_artifact_dir("../escape", artifact_root=tmp_path, operation_name="demo")


def test_resolve_artifact_dir_rejects_absolute_path_outside_root(tmp_path):
    outside = tmp_path.parent / "outside-artifacts"

    with pytest.raises(ValueError, match="escapes artifact root"):
        resolve_artifact_dir(outside, artifact_root=tmp_path, operation_name="demo")


def test_resolve_artifact_file_validates_basename_and_suffix(tmp_path):
    path = resolve_artifact_file(
        None,
        "preview.png",
        artifact_root=tmp_path,
        operation_name="demo",
        suffix=".png",
    )

    assert path == tmp_path / "demo" / "preview.png"


@pytest.mark.parametrize("filename", ["../preview.png", "nested/preview.png", "preview.jpg"])
def test_resolve_artifact_file_rejects_unsafe_filename(tmp_path, filename):
    with pytest.raises(ValueError):
        resolve_artifact_file(
            None,
            filename,
            artifact_root=tmp_path,
            operation_name="demo",
            suffix=".png",
        )


def test_validate_artifact_filename_accepts_expected_suffix():
    assert validate_artifact_filename("manifest.json", suffix=".json") == "manifest.json"


def test_validate_artifact_filename_rejects_empty_name():
    with pytest.raises(ValueError, match="must not be empty"):
        validate_artifact_filename("")
