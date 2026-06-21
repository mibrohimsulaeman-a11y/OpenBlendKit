# OpenBlendKit Validation Matrix

This matrix is the release-contract checklist for the current pre-alpha
checkpoint.

## Core validation commands

| Layer | Command | Expected result |
| --- | --- | --- |
| Unit tests | `python3 -m pytest` | All non-Blender tests pass. |
| Syntax | `python3 -m compileall openblendkit tests scripts` | No syntax errors. |
| Packaging | `python3 scripts/package_addon.py` | Builds `dist/openblendkit-addon.zip`. |
| Diff hygiene | `git diff --check` | No whitespace errors. |
| Lint | `python3 -m ruff check .` | Pass if installed; otherwise NotEvaluated. |

## Blender smoke suite

Run these only when a local Blender runtime is available:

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

## Capability contract assertions

| Contract area | Required condition |
| --- | --- |
| MCP optional | Runtime and capability reports state that MCP is not required. |
| No raw execution | Raw Python, raw shell, and arbitrary `bpy` execution are not supported. |
| Supported tools | Supported list matches implemented callables, schemas, and bridge dispatch cases. |
| Planned tools | Planned names are reserved and rejected by the bridge unless policy explicitly enables them. |
| Recipe IDs | Registry exposes only valid lowercase dotted IDs ending in `.vN`. |
| Manifest output | Mutation and dry-run recipes return JSON-safe manifest payloads. |
| Artifact boundary | Generated artifacts resolve through controlled path and filename helpers. |
| Rollback honesty | Rollback hints advertise only implemented strategies; composite rollback is bounded and partial failure is explicit. |
| Blender mutation | Any new Blender data mutation path has a headless smoke test. |

## Current supported MCP-style tools

- `runtime_info`
- `list_capabilities`
- `apply_recipe`
- `validate_scene`
- `inspect_scene`
- `render_preview`
- `rollback_operation`
- `job_result`

## Current planned MCP-style tools

- `project_info`
- `capture_viewport`
- `commit_operation`
- `job_status`

## Release-readiness interpretation

Passing this matrix means the local pre-alpha contract is internally coherent. It
does not mean OpenBlendKit is production-ready, legally cleared for public
marketing, or validated across a formal Blender version matrix.
