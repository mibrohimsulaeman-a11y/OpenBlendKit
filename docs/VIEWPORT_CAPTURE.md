# Viewport Capture Constraints

`capture_viewport` remains a planned capability. It must not be moved to the
supported MCP-style tool list until the implementation has a reliable Blender
smoke test.

## Current decision

OpenBlendKit currently supports controlled camera/render preview through
`openblendkit.core.capture.render_preview(...)`. True viewport capture is
separate and deferred.

## Probe result

A local Blender 4.5.10 LTS background probe was run with
`bpy.ops.render.opengl(write_still=True, view_context=False)`. Blender returned:

```text
Cannot use OpenGL render in background mode (no opengl context)
```

This means a real viewport/OpenGL capture path is not headless-smoke-testable in
the current environment. Rebranding camera render preview as viewport capture
would overclaim capability.

## Future acceptance criteria

Before `capture_viewport` becomes supported:

- It must write exactly one bounded PNG artifact through `core.artifacts`.
- It must reject traversal and unsafe filenames.
- It must fail clearly outside Blender or without a viewport/OpenGL context.
- It must have a Blender smoke test for the supported runtime mode.
- Its MCP-style contract must describe whether the capture is active viewport,
  camera view, or another explicitly named mode.

## Non-goal

Do not add brittle UI-context hacks or hidden foreground-window assumptions just
to make the feature appear supported.
