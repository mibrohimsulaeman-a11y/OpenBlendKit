"""Native hard-surface recipe placeholders.

The first real implementation target is a hard-surface sci-fi crate/control-panel
workflow. These stubs establish API shape without claiming production quality yet.
"""

from __future__ import annotations

from typing import Any

from openblendkit.core.manifest import OperationManifest

from .registry import Recipe, RecipeRegistry


PANEL_CUT_RECIPE_ID = "hard_surface.panel_cut.v1"

PANEL_CUT_DEFAULTS = {
    "width": 0.25,
    "depth": 0.03,
    "dry_run": True,
}


def panel_cut(
    *,
    target: str | None = None,
    width: float = PANEL_CUT_DEFAULTS["width"],
    depth: float = PANEL_CUT_DEFAULTS["depth"],
    dry_run: bool = PANEL_CUT_DEFAULTS["dry_run"],
    **kwargs: Any,
) -> OperationManifest:
    """Create a manifest for the planned panel-cut workflow.

    Real geometry mutation will be implemented after the core operation runner and
    fixture scenes are in place.
    """

    if width <= 0:
        raise ValueError("Panel cut width must be positive.")
    if depth <= 0:
        raise ValueError("Panel cut depth must be positive.")

    inputs: dict[str, Any] = {
        "target": target,
        "width": width,
        "depth": depth,
        "dry_run": dry_run,
    }
    if kwargs:
        inputs["extra"] = kwargs

    manifest = OperationManifest(operation=PANEL_CUT_RECIPE_ID, inputs=inputs)
    manifest.record_event("preflight", recipe_id=PANEL_CUT_RECIPE_ID, target=target)
    manifest.record_event(
        "dry_run" if dry_run else "planned",
        message="Panel-cut geometry implementation pending; no Blender data mutated.",
    )
    manifest.complete()
    return manifest


def register_hard_surface_recipes(registry: RecipeRegistry) -> None:
    registry.register(
        Recipe(
            recipe_id=PANEL_CUT_RECIPE_ID,
            title="Hard Surface Panel Cut",
            description="Native OpenBlendKit panel-cut recipe scaffold.",
            handler=panel_cut,
            tags=("hard_surface", "panel", "scaffold"),
        )
    )
