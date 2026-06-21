# OpenBlendKit Product Spec

OpenBlendKit is an open-source Blender production toolkit and automation layer
with optional MCP support.

## Boundary

OpenBlendKit is a personal Founder R&D candidate related to Blender MCP. It is
not an official Vastar.ai product unless explicitly reclassified later.

It must not be positioned as a Blender fork, a `bpy` replacement, a raw Python
executor, an MCP-only demo, an asset marketplace, a BlenderKit derivative, or a
free clone of paid Blender add-ons.

## One-sentence spec

OpenBlendKit provides recipe-based hard-surface and scene workflows, reliable
`bpy` operation execution, operation manifests, human-action recording later,
and optional MCP tools so the same workflow can be used by humans, scripts, and
AI agents without public raw `bpy` execution.

## Product pillars

1. **Open-source workflow toolkit** — compete through transparency,
   extensibility, and recipe ecosystems rather than cloning paid add-ons.
2. **API-first, UI-light** — installable as a Blender add-on but primarily
   operated through Python API and optional MCP tools.
3. **Safe operation model** — no public raw `bpy` eval/exec by default; expose
   controlled operations and recipes.
4. **Recipe-based production workflows** — start with hard-surface modeling and
   scene setup.
5. **Observable execution** — manifests, captures, structured errors, and
   replay/debug artifacts.
6. **Human/script/agent symmetry** — the same recipe can be invoked manually,
   from Python, and from MCP.

## Initial canonical demo

Generate and refine a hard-surface sci-fi crate/control panel from a clean
Blender scene.

The demo should show native recipe execution, no paid add-on dependency,
operation manifests, controlled artifacts, optional controlled-bridge invocation,
rollback where a strategy is implemented, and final render setup. True viewport
capture remains planned until it has a reliable smoke-tested contract.

## Current implementation target

The current implementation includes:

- `hard_surface.panel_cut.v1` generated native panel/inset primitive
- `hard_surface.vent_pattern.v1` generated native vent/slat primitive
- `hard_surface.bolt_pattern.v1` generated native bolt/greeble placement primitive
- `hard_surface.bevel_weighted_normal.v1` modifier cleanup recipe for mesh
  objects
- `hard_surface.control_panel_tile.v1` first native Blender runtime demo
  recipe with preview output
- `hard_surface.control_panel_tile.v2` composed control-panel recipe
- importable Python package and Blender add-on entrypoints
- minimal add-on preferences/status configuration
- checked `bpy.ops` runner with structured results
- guarded Blender runtime helpers for native data API primitives
- controlled artifact path resolution for generated previews, manifests, and
  blend files
- strict safety policy primitives
- JSON-safe operation manifests with collections, created objects, metadata, and
  rollback hints
- optional MCP tool surface and dependency-free bridge that exclude raw
  execution tools and support controlled scene inspection, recipe calls,
  rollback, and render preview artifacts
- non-Blender tests for manifest, safety, registry, MCP, import behavior, and
  recipe dry-runs
- headless Blender smoke scripts for the control-panel tile demo, scene
  inspection, rollback, and render preview artifacts

## License decision

The current license decision is GPL-3.0-or-later. This is compatible with the
project's Blender add-on direction and is encoded in `pyproject.toml` and the
full `LICENSE` text.


## Current known limitations

- Full MCP transport/server, session token, and persistent job lifecycle remain
  deferred.
- `capture_viewport` is planned, not supported; headless OpenGL
  capture currently lacks a usable context in background Blender.
- `hard_surface.panel_cut.v1` supports a controlled target-object boolean
  modifier path with `apply=False`; generated panel/inset behavior remains
  available for composition recipes.
- Mesh-apply workflows require future mesh snapshot rollback before they should
  be advertised as safe.
- Blender version matrix, public release tags, and name/trademark clearance are
  still open.
