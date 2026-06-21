# OpenBlendKit Milestones M1-M7

This file is the canonical M1-M7 taxonomy for the current pre-alpha hardening
line. Older phase labels remain useful for history, but M1-M7 below are the
release-contract names used for implementation, validation, and docs.

## M1 — Product/runtime baseline

Goal: establish OpenBlendKit as an installable, importable workflow automation
toolkit for Blender.

Acceptance:

- README positions OpenBlendKit as a workflow automation toolkit, not an asset
  marketplace, not a BlenderKit derivative, and not an official Vastar.ai
  product unless reclassified later.
- License is GPL-3.0-or-later.
- Package imports outside Blender.
- Add-on register/unregister are safe outside Blender.
- No supported public raw Python, shell, or arbitrary `bpy` execution tool.

## M2 — Core runtime, manifest, safety, and artifact baseline

Goal: make execution observable and bounded before adding more recipes.

Acceptance:

- `OperationManifest` records inputs, events, artifacts, created/modified
  objects, metadata, errors, and rollback hints.
- `SafetyPolicy` denies raw Python by default and can gate operations, recipes,
  planned tools, payload shape, project paths, and artifact roots.
- Generated artifacts use controlled path and filename helpers.
- Add-on preferences can be mapped into a `SafetyPolicy`; the preferences remain
  configuration/status, not a large modeling UI.

## M3 — Controlled in-process MCP-style surface

Goal: expose useful local tool contracts without starting a full MCP server.

Acceptance:

- Supported, planned, and banned tool lists are separated.
- `apply_recipe`, `validate_scene`, `rollback_operation`, and `job_result` are
  callable in-process.
- Every supported tool has a parameter schema.
- Unknown public bridge params are rejected unless nested under an explicit
  schema field such as `apply_recipe.kwargs`.
- Banned raw-execution names stay absent from supported tools.

## M4A — Read-only scene inspection

Goal: let humans/scripts/agents observe Blender state before mutating it.

Acceptance:

- `inspect_scene` is supported only after implementation.
- Output is JSON-safe and read-only.
- Collection/object/modifier/material/camera/light data are deterministic.
- Large-scene output is bounded by `max_objects` and `max_collections` and marks
  `truncated` when limits apply.
- Outside-Blender execution fails clearly without mutation.

## M4B — Controlled render preview

Goal: provide a general preview artifact path without unsafe viewport capture.

Acceptance:

- `render_preview` writes one PNG basename inside the controlled artifact/output
  boundary.
- Resolution must be positive and bounded.
- Bridge/default policy can provide the public artifact root.
- Render settings touched by preview are restored after execution.
- True viewport capture remains planned until smoke-testable in a Blender runtime
  with an appropriate OpenGL context.

## M5 — Hard-surface primitive recipe pack

Goal: move beyond a single demo into reusable native hard-surface primitives.

Acceptance:

- Recipe registry exposes contract metadata: input schema, mutation kind,
  rollback strategies, and Blender requirement.
- `hard_surface.panel_cut.v1` supports generated panel/inset mode and controlled
  target-object boolean modifier mode with `apply=False`.
- Vent, bolt, modifier cleanup, and composed control-panel recipes have dry-run
  manifests.
- No paid add-on code, branding, internals, or dependency is bundled.

## M6 — Mutation and rollback semantics

Goal: keep mutation rollback bounded, explicit, and honest.

Acceptance:

- Supported rollback strategies are registered: `delete_collection`,
  `restore_modifiers`, and bounded `composite`.
- Composite rollback has depth and step-count limits.
- Partial rollback failure is recorded as `partial` or `failed`; it must not be
  reported as completed.
- Target-object panel cut records lineage for rollback protection so an old
  manifest cannot silently roll back a newer boolean modifier unless forced.
- Mesh-destructive `apply=True` remains deferred until mesh snapshot rollback
  exists.

## M7 — Controlled bridge readiness

Goal: provide a local bridge that is useful for evaluators without broadening the
security surface into a full server.

Acceptance:

- `ControlledMCPBridge` dispatch is table-driven and synchronized with supported
  tool schemas.
- Calls support both direct tool invocation and request envelopes containing
  `tool`, `params`, and optional `request_id`.
- Responses use structured envelopes with `ok`, `tool`, `request_id`, `result`,
  and structured `error` fields.
- Banned and planned tools are rejected with explicit error codes.
- Full MCP transport, auth/session, persistent job lifecycle, viewport capture,
  and public release claims remain deferred.
