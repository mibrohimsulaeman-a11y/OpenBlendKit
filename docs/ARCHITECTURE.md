# OpenBlendKit Architecture

```text
OpenBlendKit Core
  context resolver
  checked operation runner
  safety policy
  operation manifest layer
  scene graph inspection
  render preview capture
  viewport capture             # planned
  artifact/output boundaries
  rollback helpers

OpenBlendKit Recipes
  hard-surface modeling recipes
  detail generation recipes
  scene setup recipes
  validation recipes

OpenBlendKit Add-on Runtime
  add-on packaging
  preferences/config
  optional status panel
  local runtime bridge
  minimal preferences/status configuration

OpenBlendKit MCP
  optional MCP-style tool surface
  dependency-free controlled bridge
  tool allowlist
  session token                # planned
  job status/result            # planned

OpenBlendKit Adapter SDK
  capability detection         # planned
  optional adapters for installed third-party add-ons
  native fallback recipes
```

## Runtime model

The Python package remains importable outside Blender. Blender-only imports are
guarded so CI and local development can test manifests, safety policy, recipe
registration, and MCP-surface contracts without a Blender runtime.

Inside Blender, all direct Blender data mutation must stay on Blender's safe
execution path. External tasks may prepare work or communicate with a local
bridge, but they must not directly mutate Blender data from background threads.

## Recipe model

A recipe is a versioned callable registered under an id such as
`hard_surface.panel_cut.v1`. Recipes are the shared unit for manual, script, and
optional MCP execution. Each meaningful mutation should produce an operation
manifest.

## Safety invariants

- No public raw `bpy` eval/exec by default.
- Path-bound operations must stay within the configured project root.
- Direct operation calls should be allowlisted by policy when exposed publicly.
- MCP tools expose recipes and controlled operations, not arbitrary scripts.
- Add-on UI remains preferences/status first until recipes are useful.

## Current hard-surface package shape

The hard-surface layer keeps one stable public registration entrypoint:
`openblendkit.recipes.hard_surface.register_hard_surface_recipes()`.
Implementation is split by concern:

- `hard_surface_primitives` for shared constants, helpers, and compatibility
  exports
- `hard_surface_panel` for panel/cut/inset behavior
- `hard_surface_patterns` for vent and bolt patterns
- `hard_surface_modifiers` for bevel/weighted-normal cleanup
- `hard_surface_tiles` for composed control-panel workflows

The split preserves recipe IDs and dry-run manifest behavior.

## Rollback model

Rollback is manifest-driven and intentionally narrow. Current supported
strategies are:

- `delete_collection` for generated collections
- `restore_modifiers` for controlled modifier-stack changes
- `composite` for ordered rollback plans such as modifier restore plus
  generated cutter cleanup

OpenBlendKit does not yet provide full scene transactions or mesh snapshot
rollback. Destructive mesh apply remains deferred.
