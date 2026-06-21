# OpenBlendKit

OpenBlendKit is an open-source Blender production toolkit and automation layer
with optional MCP support.

It is designed around recipe-based Blender workflows, reliable `bpy` operation
execution, operation manifests, and controlled human/script/agent invocation.
It is not a `bpy` replacement, not a raw Python executor, not an asset
marketplace, and not a clone of paid Blender add-ons.

## Status

Founder R&D active candidate. This repository is a pre-alpha implementation
checkpoint, not a public product launch. It is not an official Vastar.ai product
unless explicitly reclassified later.

## Product thesis

OpenBlendKit makes Blender workflows:

- installable as a Blender add-on
- scriptable through a Python API
- callable through optional MCP tools
- inspectable through manifests and captures
- safer than public raw `bpy` eval/exec surfaces
- extendable through recipes and adapters

The same recipe should eventually be usable by a human, a script, a Blender
operator wrapper, and an MCP client without exposing arbitrary Python execution
as the public default.

## Initial focus

The first canonical workflow target is a hard-surface sci-fi crate/control-panel
demo from a clean Blender scene:

1. inspect scene
2. apply native hard-surface recipes
3. write operation manifest and controlled artifacts
4. optionally invoke the same recipe through the controlled bridge
5. support rollback where the manifest records a strategy
6. set up final render preview
7. keep true viewport capture planned until it is smoke-testable

Current recipes:

- `hard_surface.panel_cut.v1` — generated panel/inset primitive and controlled
  target-object boolean modifier workflow with `apply=False`.
- `hard_surface.vent_pattern.v1` — generated vent/slat primitive.
- `hard_surface.bolt_pattern.v1` — generated bolt placement primitive.
- `hard_surface.bevel_weighted_normal.v1` — modifier cleanup recipe for mesh
  objects.
- `hard_surface.control_panel_tile.v1` — first native Blender runtime demo using
  deterministic primitives, bevels, weighted normals, materials, camera, light,
  and manifest output.
- `hard_surface.control_panel_tile.v2` — composed control-panel recipe built
  from the primitive pack.

## First Blender runtime demo

Run the headless smoke tests inside Blender:

```bash
blender --background --factory-startup --python tests/blender_smoke/control_panel_tile_smoke.py
blender --background --factory-startup --python tests/blender_smoke/control_panel_tile_preview_smoke.py
blender --background --factory-startup --python tests/blender_smoke/control_panel_tile_rollback_smoke.py
blender --background --factory-startup --python tests/blender_smoke/control_panel_tile_mcp_tools_smoke.py
blender --background --factory-startup --python tests/blender_smoke/control_panel_tile_render_preview_smoke.py
blender --background --factory-startup --python tests/blender_smoke/hard_surface_primitives_smoke.py
blender --background --factory-startup --python tests/blender_smoke/tile_v2_smoke.py
blender --background --factory-startup --python tests/blender_smoke/panel_cut_smoke.py
```

Generate reproducible demo outputs:

```bash
blender --background --factory-startup --python scripts/run_control_panel_demo.py
```

The demo creates a native Blender hard-surface control panel tile using
OpenBlendKit recipes. It does not require MCP, paid add-ons, or raw Python
execution tools. Controlled artifacts use `openblendkit.core.artifacts`.
Generated collections can be rolled back by passing the operation manifest to
`openblendkit.core.rollback.rollback_manifest()`. Current rollback support is
explicitly scoped to `delete_collection`, `restore_modifiers`, and bounded
`composite` rollback plans; it is not a full scene transaction engine. The generated files are written under:

```text
demo_outputs/control_panel_tile/
  control_panel_tile.blend
  manifest.json
  preview.png
```

## Non-goals

- Do not fork Blender.
- Do not replace `bpy`.
- Do not expose unrestricted Python execution as a public default.
- Do not clone paid add-on code, branding, or internals.
- Do not make MCP mandatory.
- Do not build a large UI before the API/recipe engine works.
- Do not mutate Blender data from background threads or other non-main-thread
  execution paths.

## Naming note

OpenBlendKit is close in naming shape to BlenderKit, an established Blender
asset-library/add-on brand. This project is not an asset marketplace and is not
a BlenderKit derivative. Public positioning should consistently describe it as
an open-source Blender workflow automation toolkit.

## Repository layout

```text
openblendkit/
  addon/       Blender add-on preferences/runtime hooks
  core/        checked operations, context, safety, manifest primitives
  recipes/     reusable workflow recipes
  mcp/         optional MCP tool surface
  adapters/    optional third-party add-on adapter SDK

docs/          product spec, architecture, execution strategy
scripts/       local packaging/development scripts
tests/         non-Blender unit tests and Blender smoke scripts
```

## Controlled MCP-style tools

`openblendkit.mcp.tools` exposes in-process controlled tool functions for
capability listing, recipe application, scene validation, scene inspection,
render preview, rollback, and simple job-result formatting. Capability output
separates supported, planned, and banned tools and reports schema/recipe
contracts. This is not a full MCP server yet, and it does not expose raw
Python, shell, or arbitrary `bpy` execution tools.

## Development

Run the lightweight test suite without Blender:

```bash
python3 -m pytest -q
```

Package the current add-on scaffold:

```bash
python3 scripts/package_addon.py
```

The package is intentionally importable outside Blender so CI can validate core
manifest, safety, registry, and MCP-surface behavior before Blender integration
tests exist.

## License

GPL-3.0-or-later. The `LICENSE` file contains the full GPLv3 license text; the
project metadata uses the SPDX expression `GPL-3.0-or-later`.

## Optional controlled bridge

`openblendkit.mcp.bridge.ControlledMCPBridge` adapts the supported in-process
tool surface to JSON-safe request/response calls. MCP transport remains optional.

Viewport capture remains planned; see `docs/VIEWPORT_CAPTURE.md`.

## Evaluator docs and examples

- `docs/MILESTONES.md` for the canonical M1-M7 milestone taxonomy.
- `docs/GETTING_STARTED.md` for local setup and first commands.
- `docs/SECURITY_MODEL.md` for execution, artifact, and rollback boundaries.
- `docs/RELEASE_CHECKLIST.md` for pre-release contract checks.
- `examples/` for dry-run recipes, bridge dispatch, render preview, and panel cut.
