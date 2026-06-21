# OpenBlendKit Release Notes

This file records implementation checkpoints. It is not a public launch claim.

## M7 local/remote checkpoint

Status: pre-alpha Founder R&D checkpoint.

### M4A — Read-only scene inspection

- Added JSON-safe `inspect_scene()` for Blender scene, collection, object,
  modifier, material, camera, light, and count inspection.
- Exposed `inspect_scene` through the supported in-process MCP-style tool
  surface only after implementation and tests existed.
- Added outside-Blender failure behavior and a Blender smoke path.

### M4B — Controlled render preview API

- Added `openblendkit.core.capture.render_preview(...)` for one bounded PNG
  render-preview artifact.
- Added artifact filename and path validation through
  `openblendkit.core.artifacts`.
- Exposed `render_preview` as a supported MCP-style tool after smoke coverage.

### M5 — Hard-surface primitive recipe pack

- Added reusable recipe IDs for panel, vent, bolt, bevel/weighted-normal cleanup,
  and composed control-panel v2 workflows.
- Kept recipes native-only and free of paid add-on dependencies.
- Preserved dry-run manifests for non-Blender contract tests.

### M6 — Mutation and rollback semantics

- Kept generated collection rollback as the safe default for generated content.
- Added modifier-stack snapshot rollback for controlled modifier cleanup.
- Did not claim full scene transaction or mesh-apply rollback.

### M7 — Controlled bridge

- Added `openblendkit.mcp.bridge.ControlledMCPBridge` as a dependency-free
  in-process dispatcher over the supported tool list.
- Blocked banned raw-execution names and returned JSON-safe result envelopes.
- Kept full MCP transport, auth, session token, and persistent job lifecycle
  deferred.


### M8C — Controlled panel cut

- Added controlled target-object `hard_surface.panel_cut.v1` support.
- Default runtime path adds a tracked boolean difference modifier and generated
  cutter object instead of applying destructive mesh changes.
- Added composite rollback for restore-modifiers plus cutter-collection cleanup.
- Kept `apply=True` rejected until mesh snapshot rollback exists.


### M8A — Viewport capture constraints

- Probed Blender background OpenGL capture and found no usable OpenGL context.
- Kept `capture_viewport` planned instead of overclaiming support.
- Documented future acceptance criteria in `docs/VIEWPORT_CAPTURE.md`.


### M8D — Evaluator readiness

- Added getting-started, security-model, and release-checklist docs.
- Added dry-run recipe, controlled bridge, render-preview, and panel-cut examples.
- Kept docs explicit about pre-alpha status and unsupported raw execution paths.


## M1-M7 hardening checkpoint

Status: local implementation hardening for the pre-alpha contract.

- Added canonical `docs/MILESTONES.md` taxonomy for M1-M7.
- Threaded `SafetyPolicy` into recipe and bridge execution, including recipe
  allowlists, artifact roots, planned-tool blocking, and payload limits.
- Added supported-tool schemas and structured bridge request/response envelopes.
- Added render-preview resolution limits and inspect-scene output limits.
- Added recipe contract metadata to registry summaries and capability output.
- Hardened rollback with explicit supported strategies, bounded composite steps,
  partial failure status, and panel-cut lineage checks.

## Known limitations

- No full MCP server process yet.
- No public raw Python, raw shell, or arbitrary `bpy.ops` executor.
- `capture_viewport` remains planned until a headless-smoke-testable viewport
  contract exists.
- `hard_surface.panel_cut.v1` does not apply destructive mesh edits; it uses a
  reversible modifier/cutter workflow for target objects.
- `apply=True` mesh-destructive workflows are deferred until mesh snapshot
  rollback exists.
- Blender CI matrix and public release tags are not formalized.
- Name and trademark clearance remain open before public marketing.
