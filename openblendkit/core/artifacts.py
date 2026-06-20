"""Controlled artifact path helpers for OpenBlendKit."""

from __future__ import annotations

import re
from pathlib import Path

DEFAULT_ARTIFACT_ROOT = Path(".openblendkit") / "artifacts"

_SAFE_SEGMENT_RE = re.compile(r"[^A-Za-z0-9_.-]+")


def safe_artifact_segment(value: str, *, fallback: str = "artifact") -> str:
    """Return a deterministic path segment for artifact grouping."""

    segment = _SAFE_SEGMENT_RE.sub("_", str(value).strip()).strip("._-")
    return segment or fallback


def validate_artifact_filename(filename: str, *, suffix: str | None = None) -> str:
    """Validate a single artifact basename without traversal or separators."""

    if not isinstance(filename, str):
        raise ValueError("filename must be a string.")
    if not filename.strip():
        raise ValueError("filename must not be empty.")
    if filename in {".", ".."}:
        raise ValueError("filename must not be a directory marker.")
    if "/" in filename or "\\" in filename:
        raise ValueError("filename must not contain path separators.")
    name = Path(filename).name
    if name != filename:
        raise ValueError("filename must not contain path traversal.")
    if suffix is not None and Path(name).suffix.lower() != suffix.lower():
        raise ValueError(f"filename must use the {suffix} extension.")
    return name


def _contains_parent_reference(path: str | Path) -> bool:
    return ".." in Path(path).parts


def _resolve_root(artifact_root: str | Path | None) -> Path:
    root = DEFAULT_ARTIFACT_ROOT if artifact_root is None else Path(artifact_root)
    return root.expanduser().resolve()


def resolve_artifact_dir(
    output_dir: str | Path | None,
    *,
    artifact_root: str | Path | None = None,
    operation_name: str,
    create: bool = True,
) -> Path:
    """Resolve an artifact directory with an optional project/artifact boundary.

    When ``artifact_root`` is provided, ``output_dir`` must resolve inside it.
    When ``output_dir`` is omitted, artifacts are grouped under a safe segment
    derived from ``operation_name`` inside the root. With no explicit root, local
    scripts keep backward-compatible explicit output directories, while omitted
    output paths default to ``.openblendkit/artifacts/<operation>``.
    """

    if not operation_name or not str(operation_name).strip():
        raise ValueError("operation_name must not be empty.")

    if artifact_root is None and output_dir is not None:
        if _contains_parent_reference(output_dir):
            raise ValueError("output_dir must not contain parent traversal.")
        target = Path(output_dir).expanduser().resolve()
    else:
        root = _resolve_root(artifact_root)
        if output_dir is None:
            target = root / safe_artifact_segment(operation_name)
        else:
            if _contains_parent_reference(output_dir):
                raise ValueError("output_dir must not contain parent traversal.")
            candidate = Path(output_dir).expanduser()
            target = (candidate if candidate.is_absolute() else root / candidate).resolve()
        if target != root and root not in target.parents:
            raise ValueError(f"Artifact path escapes artifact root: {target}")

    if create:
        target.mkdir(parents=True, exist_ok=True)
    return target


def resolve_artifact_file(
    output_dir: str | Path | None,
    filename: str,
    *,
    artifact_root: str | Path | None = None,
    operation_name: str,
    suffix: str | None = None,
    create: bool = True,
) -> Path:
    """Resolve a single artifact file path inside a controlled directory."""

    directory = resolve_artifact_dir(
        output_dir,
        artifact_root=artifact_root,
        operation_name=operation_name,
        create=create,
    )
    return directory / validate_artifact_filename(filename, suffix=suffix)
