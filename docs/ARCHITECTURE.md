# OpenBlendKit Architecture

```text
OpenBlendKit Core
  context resolver
  checked operation runner
  safety policy
  operation manifest layer
  scene graph inspection       # planned
  viewport/render capture      # planned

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

OpenBlendKit MCP
  optional MCP tool surface
  session token                # planned
  tool allowlist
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
