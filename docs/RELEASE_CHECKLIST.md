# Release Checklist

Use this before public evaluator checkpoints. Passing this checklist does not
mean the project is production-ready.

## Required checks

```bash
git status -sb
python3 -m pytest -q tests
python3 -m compileall openblendkit tests scripts examples
python3 scripts/package_addon.py
git diff --check
```

## Blender smoke checks

Run the smoke suite from `docs/VALIDATION_MATRIX.md` on the target Blender
version. Record the Blender version in release notes.

## Contract checks

- README positions OpenBlendKit as a workflow automation toolkit.
- README does not imply BlenderKit affiliation or marketplace behavior.
- MCP remains optional.
- Raw execution tools remain banned and unsupported.
- Planned tools are not listed as supported.
- New mutation paths have Blender smoke coverage.
- Rollback claims match implemented strategies.

## Public-readiness checks still open

- Name and trademark/basic conflict review.
- Blender version matrix.
- Blender Extensions packaging requirements.
- CI coverage for Blender smoke tests.
