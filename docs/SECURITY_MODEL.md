# Security Model

OpenBlendKit is designed around controlled workflow execution, not public raw
code execution.

## Supported public/default boundary

The public/default automation surface is limited to versioned recipes and
implemented MCP-style tools. Current supported tools are documented in
`docs/MCP_TOOL_SURFACE.md`.

## Explicitly banned public/default capabilities

- `execute_python`
- `eval_bpy`
- `run_shell`
- unbounded filesystem writes
- arbitrary public `bpy.ops` dispatch without policy controls

## Artifact boundary

Generated files must resolve through `openblendkit.core.artifacts`. Filename
inputs are basename-constrained, suffix-checked, and rejected when they try to
escape the artifact root.

## Blender mutation boundary

Blender data mutation happens only inside Blender runtime execution paths.
OpenBlendKit does not claim safe background-thread mutation.

## Rollback boundary

Rollback is manifest-driven and intentionally narrow. Current implemented
strategies are `delete_collection`, `restore_modifiers`, and ordered `composite`
rollback plans. OpenBlendKit does not yet provide full scene transactions or mesh
snapshot rollback.

## MCP stance

The current bridge is dependency-free and in-process. It is not a network server,
not an auth/session layer, and not a full MCP transport implementation.
