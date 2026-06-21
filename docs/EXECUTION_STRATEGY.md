# OpenBlendKit Execution Strategy

## Phase 0 — Product and architecture validation

- [x] Confirm public working-name boundary for OpenBlendKit.
- [x] Use GPL-3.0-or-later unless a later legal review changes the decision.
- [x] Define initial recipe registry shape.
- [x] Define initial manifest shape.
- [x] Define safety policy and path boundary behavior.
- [ ] Select Blender version matrix.

## Phase 1 — Core runtime

- [x] Add installable Blender add-on skeleton.
- [x] Add importable Python package.
- [x] Implement checked operation runner.
- [x] Implement guarded Blender runtime helpers.
- [x] Implement operation manifests.
- [x] Add scene inspect and render preview capture.
- [x] Add controlled artifact/output boundary for generated files.
- [ ] Add viewport capture.

## Phase 2 — Native hard-surface recipes

- [x] First native hard-surface demo recipe:
  `hard_surface.control_panel_tile.v1`.
- [x] Headless Blender smoke scripts for the first demo and preview artifact.
- [x] Controlled boolean panel cut/inset with non-applied modifier path.
- [ ] Destructive boolean apply/slice workflows with mesh snapshot rollback.
- [x] Bevel weighted-normal cleanup recipe with modifier rollback snapshot.
- [ ] Panel line recipe.
- [x] Vent pattern recipe.
- [x] Bolt placement recipe.
- [x] Preview PNG artifact for the first demo.
- [x] General render preview API.
- [ ] General viewport capture API.
- [x] Minimal manifest rollback by generated collection.
- [x] Dependency-free controlled bridge for recipe invocation.

## Phase 3 — Optional MCP bridge

- [x] Controlled tool allowlist scaffold.
- [x] In-process controlled tool wrappers for apply/validate/rollback/job result.
- [x] Tool contract separates supported, planned, and banned tools.
- [x] Controlled in-process inspect/render-preview loop.
- [x] Dependency-free controlled bridge dispatcher.
- [ ] Full MCP server process.
- [ ] Session token.
- [ ] Capture/validate/rollback loop through external MCP client.

## Phase 4 — Human action recorder

- [ ] Record selected operator/context/parameter sequences.
- [ ] Export recipe candidates.
- [ ] Replay recipe.

## Canonical milestone taxonomy

The canonical M1-M7 release-contract taxonomy is maintained in
`docs/MILESTONES.md`. Phase labels in this document remain historical execution
groups.

## M1 acceptance

- [x] README and docs describe OpenBlendKit as a workflow automation toolkit,
  not an official Vastar.ai product and not a BlenderKit derivative.
- [x] License placeholder is resolved to GPL-3.0-or-later.
- [x] Package imports outside Blender.
- [x] Add-on `register()` and `unregister()` are safe outside Blender.
- [x] MCP capability surface has no raw execution tools.
- [x] First visible Blender-native demo recipe exists.
- [x] Lightweight non-Blender tests pass.
- [x] Blender runtime smoke test verified in local environment.

## Patch discipline

- Keep v0.1 API small.
- Do not add broad UI before recipes work.
- Do not expose raw code execution.
- Avoid background Blender data mutation.
- Prefer small patches with tests or fixture manifests.

## M7.1 release contract hardening

- [x] Push M5-M7 checkpoint to `origin/main` after explicit approval.
- [x] Audit README and docs for workflow-toolkit positioning.
- [x] Record M4A-M7 release notes.
- [x] Add validation matrix for tests, packaging, Blender smokes, and tool
  contracts.
- [x] Keep full MCP server, viewport capture, mesh-destructive `apply=True`, and
  public release claims deferred.

## M8C controlled panel cut

- [x] Preserve generated panel/inset primitive behavior for composition recipes.
- [x] Add target-object boolean modifier mode with tracked cutter collection.
- [x] Add composite rollback for modifier restore plus generated cutter cleanup.
- [x] Keep `apply=True` deferred until mesh snapshot rollback exists.
- [x] Add Blender smoke validation for target-object panel cut.

## M8A viewport capture constraints

- [x] Probe headless Blender OpenGL capture in local runtime.
- [x] Keep `capture_viewport` planned because background mode has no OpenGL
  context.
- [x] Document support boundary and future acceptance criteria.

## M8D evaluator readiness

- [x] Add getting-started documentation.
- [x] Add security model documentation.
- [x] Add release checklist.
- [x] Add runnable dry-run and bridge examples.
- [x] Add Blender-only render preview and panel-cut examples.
