# OpenBlendKit Execution Strategy

## Phase 0 — Product and architecture validation

- Confirm public naming clearance for OpenBlendKit.
- Use GPL-3.0-or-later unless a later legal review changes the decision.
- Define recipe schema and manifest schema.
- Define safety policy and path boundary behavior.
- Select Blender version matrix.

## Phase 1 — Core runtime

- Add installable Blender add-on skeleton.
- Add importable Python package.
- Implement checked operation runner.
- Implement context resolver diagnostics.
- Implement operation manifests.
- Add scene inspect and viewport capture.

## Phase 2 — Native hard-surface recipes

- Boolean cut/slice/inset.
- Bevel/sharpen/weighted normal.
- Panel line recipe.
- Vent pattern recipe.
- Bolt/greeble recipe.
- Sci-fi crate/control panel demo.

## Phase 3 — Optional MCP bridge

- Controlled tool allowlist.
- Session token.
- Apply recipe through MCP.
- Capture/validate/rollback/job result.

## Phase 4 — Human action recorder

- Record selected operator/context/parameter sequences.
- Export recipe candidates.
- Replay recipe.

## Initial commit acceptance criteria

- README and docs describe OpenBlendKit as a workflow automation toolkit, not an
  official Vastar.ai product and not a BlenderKit derivative.
- License placeholder is resolved to GPL-3.0-or-later.
- Package imports outside Blender.
- Add-on `register()` and `unregister()` are safe outside Blender.
- MCP capability surface has no raw execution tools.
- Lightweight non-Blender tests pass.

## Patch discipline

- Keep v0.1 API small.
- Do not add broad UI before recipes work.
- Do not expose raw code execution.
- Avoid background Blender data mutation.
- Prefer small patches with tests or fixture manifests.
