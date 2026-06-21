# Getting Started

OpenBlendKit is a pre-alpha Blender workflow automation toolkit. It is useful
without MCP and exposes controlled recipes rather than raw Python execution.

## Install for local development

```bash
cd /home/emp/Documents/openblendkit
python3 -m pytest -q tests
python3 scripts/package_addon.py
```

The add-on archive is written to `dist/openblendkit-addon.zip`.

## Run the dry-run recipe contract outside Blender

```bash
python3 examples/apply_recipe_dry_run.py
```

This validates recipe registration and manifest shape without mutating Blender
data.

## Run controlled bridge dispatch outside Blender

```bash
python3 examples/bridge_dispatch.py
```

This calls the dependency-free controlled bridge. Banned raw execution tools stay
blocked and planned tools are not dispatched.

## Run Blender smoke checks

When Blender is available locally:

```bash
blender --background --factory-startup --python tests/blender_smoke/control_panel_tile_smoke.py
blender --background --factory-startup --python tests/blender_smoke/panel_cut_smoke.py
```

Run the full smoke suite listed in `docs/VALIDATION_MATRIX.md` before release
checkpoints.

## Generate a controlled render preview

Use `examples/controlled_render_preview.py` inside Blender. It creates a simple
scene, renders one bounded PNG artifact, and writes no raw execution path.

## Current boundaries

- MCP is optional.
- Raw Python, shell, and arbitrary `bpy` execution are not public tools.
- Viewport capture is planned, not supported.
- Destructive mesh-apply panel cuts are deferred until mesh snapshot rollback
  exists.
