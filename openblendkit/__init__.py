"""OpenBlendKit: open-source Blender workflow automation toolkit.

The package is intentionally importable outside Blender for tests. Blender-specific
registration is guarded so non-Blender tooling can import core modules safely.
"""

from __future__ import annotations

__version__ = "0.0.0"

bl_info = {
    "name": "OpenBlendKit",
    "author": "OpenBlendKit Contributors",
    "version": (0, 0, 0),
    "blender": (4, 2, 0),
    "location": "Preferences > Add-ons > OpenBlendKit",
    "description": "Open-source Blender workflow automation toolkit with optional MCP support.",
    "category": "Development",
}


def register() -> None:
    """Register the Blender add-on entrypoints."""

    from .addon.preferences import register as register_preferences

    register_preferences()


def unregister() -> None:
    """Unregister the Blender add-on entrypoints."""

    from .addon.preferences import unregister as unregister_preferences

    unregister_preferences()
