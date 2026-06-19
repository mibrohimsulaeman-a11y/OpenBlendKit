"""Context helpers for reliable Blender operation execution."""

from __future__ import annotations

from contextlib import contextmanager
from typing import Iterator

try:  # pragma: no cover - only available inside Blender
    import bpy
except Exception:  # pragma: no cover - importable outside Blender
    bpy = None  # type: ignore[assignment]


class BlenderContextUnavailable(RuntimeError):
    """Raised when a required Blender UI context cannot be found."""


def find_area(area_type: str):  # type: ignore[no-untyped-def]
    """Find the first UI area matching ``area_type``.

    Returns a tuple ``(window, screen, area, region)`` when running inside Blender.
    """

    if bpy is None:
        raise BlenderContextUnavailable("Blender Python module is not available.")

    for window in bpy.context.window_manager.windows:
        screen = window.screen
        for area in screen.areas:
            if area.type != area_type:
                continue
            region = next((region for region in area.regions if region.type == "WINDOW"), None)
            return window, screen, area, region
    raise BlenderContextUnavailable(f"No Blender area found for type {area_type!r}.")


@contextmanager
def temp_area_override(area_type: str) -> Iterator[None]:
    """Temporarily override Blender context for a specific UI area type."""

    if bpy is None:
        raise BlenderContextUnavailable("Blender Python module is not available.")

    window, screen, area, region = find_area(area_type)
    override = {"window": window, "screen": screen, "area": area}
    if region is not None:
        override["region"] = region
    with bpy.context.temp_override(**override):
        yield
