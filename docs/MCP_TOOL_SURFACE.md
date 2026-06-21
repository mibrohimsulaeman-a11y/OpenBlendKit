# OpenBlendKit MCP Tool Surface

MCP is optional. OpenBlendKit must work without MCP.

## Supported tools

These tools are callable in-process today:

- `runtime_info`
- `list_capabilities`
- `apply_recipe`
- `validate_scene`
- `inspect_scene`
- `render_preview`
- `rollback_operation`
- `job_result`

## Planned tools

These names are reserved for the controlled tool contract, but are not exposed
as supported callables yet:

- `project_info`
- `capture_viewport`
- `commit_operation`
- `job_status`

## Not allowed by default

- `execute_python(code)`
- `eval_bpy(code)`
- `run_shell(command)`
- unbounded filesystem writes
- public arbitrary `bpy.ops` execution without policy controls

## Capability contract

The Python MCP surface reports:

- `mcp_required: false`
- `raw_python_execution: false`
- controlled tool names
- recipe ids and summaries
- banned public raw-execution tool names

## M3A in-process contract

Current MCP-style tools are plain Python functions in `openblendkit.mcp.tools`.
They are not a server process yet. `list_capabilities()` separates
`supported_tools`, `planned_tools`, and `banned_tools` so the surface does not
overclaim planned functions as callable. `apply_recipe()` and
`rollback_operation()` return JSON-safe `OperationManifest.to_dict()` payloads,
and `validate_scene()` returns a JSON-safe validation dictionary.

## Tool schema contract

Every supported tool has a schema in `TOOL_SCHEMAS`. Public bridge calls reject
unknown top-level params. Recipe-specific parameters for `apply_recipe` must be
nested under `kwargs` so the bridge contract stays explicit.

## M4A scene inspection contract

`inspect_scene(collection_name=None)` requires Blender at execution time and
does not mutate Blender data. Its output includes scene metadata, collections,
objects, object modifiers, materials, cameras, lights, counts, resource-limit
metadata, `truncated` status, and explicit errors when Blender or a requested
collection is unavailable.

## M4B render preview contract

`render_preview(output_dir, filename="preview.png", resolution_x=960,
resolution_y=540)` requires Blender at execution time and renders the
active scene camera to one controlled PNG artifact. The filename must be a
single `.png` basename and resolution is bounded by the public preview limits;
`capture_viewport` remains planned because viewport capture is more
context-sensitive.

## Recipe pack contract

The capability report includes the hard-surface primitive recipe IDs for panel,
vent, bolt, cleanup, and composed control-panel v2. MCP remains optional.

## M7 bridge contract

`openblendkit.mcp.bridge.ControlledMCPBridge` is a dependency-free in-process
dispatcher over the supported tool list. It validates tool schemas, rejects
unknown public params, supports request envelopes with optional `request_id`,
and returns structured JSON-safe response envelopes.

## Rule

Every MCP mutation should map to a controlled recipe or checked operation and
produce a manifest. Raw Python execution is not part of the public default MCP
surface.

## Release checkpoint notes

The supported list must stay synchronized with implemented Python callables and
bridge dispatch cases. `capture_viewport` remains planned until a real implementation and
Blender smoke test exist. See `docs/VIEWPORT_CAPTURE.md`. `commit_operation` remains planned
because current rollback hints are not a full transaction model.
