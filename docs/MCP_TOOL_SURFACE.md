# OpenBlendKit MCP Tool Surface

MCP is optional. OpenBlendKit must work without MCP.

## Allowed tool shape

- `runtime_info`
- `project_info`
- `list_capabilities`
- `inspect_scene`
- `capture_viewport`
- `apply_recipe`
- `validate_scene`
- `rollback_operation`
- `commit_operation`
- `render_preview`
- `job_status`
- `job_result`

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
They are not a server process yet. `apply_recipe()` and `rollback_operation()`
return JSON-safe `OperationManifest.to_dict()` payloads, and `validate_scene()`
returns a JSON-safe validation dictionary.

## Rule

Every MCP mutation should map to a controlled recipe or checked operation and
produce a manifest. Raw Python execution is not part of the public default MCP
surface.
