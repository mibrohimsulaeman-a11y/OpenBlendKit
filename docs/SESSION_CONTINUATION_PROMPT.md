Kita lanjut project OpenBlendKit.

Context utama:
- OpenBlendKit adalah personal Founder R&D, bukan official Vastar.ai product.
- Ini terkait Blender MCP, tapi product candidate-nya harus dipisahkan sebagai open-source Blender production toolkit + automation layer.
- KnowledgeHub canonical candidate spec:
  /home/emp/Documents/KnowledgeHub/02_FOUNDER_RND/projects/blender-mcp/openblendkit-open-source-addon-candidate.md
- Local repo target:
  /home/emp/Documents/openblendkit
- GitHub remote target untuk initial commit:
  https://github.com/mibrohimsulaeman-a11y/OpenBlendKit.git

Product thesis:
OpenBlendKit is an open-source Blender production toolkit and automation layer with optional MCP support. It should provide recipe-based hard-surface and scene workflows, reliable bpy operation execution, operation manifests, human-action recording later, and optional MCP tools so the same workflow can be used by humans, scripts, and AI agents without public raw bpy execution.

Critical boundaries:
- Do not treat this as an official Vastar.ai product.
- Do not fork Blender.
- Do not replace bpy.
- Do not expose raw eval/exec Python as a public default.
- Do not clone paid add-on code, branding, or internals.
- Do not make MCP mandatory.
- Do not build a large UI first; UI is preferences/status only until recipes work.
- Do not mutate Blender data from unsafe background threads.
- Be careful with naming because BlenderKit is an established asset-library/add-on brand; OpenBlendKit must be positioned as a workflow automation toolkit, not an asset marketplace or BlenderKit derivative.

Current repo state from previous session:
- /home/emp/Documents/openblendkit has been created.
- Repo scaffold exists with README, docs, package modules, tests, CI skeleton, and optional MCP surface.
- Lightweight validation passed: `python3 -m pytest -q` returned 4 passed.
- Git repo has been initialized on branch main.
- Remote origin is set to https://github.com/mibrohimsulaeman-a11y/OpenBlendKit.git.
- Files are staged with `git add .`, but local commit/push should be verified in the new session.

Current execution goal:
1. Inspect /home/emp/Documents/openblendkit.
2. Review scaffold quality and repo status.
3. Patch toward an initial credible commit:
   - README accurate and non-confusing
   - GPL-compatible license decision/placeholder resolved
   - add-on skeleton import/register safe
   - core operation runner, context helper, manifest, safety policy clean
   - recipe registry and first hard_surface.panel_cut.v1 scaffold
   - optional MCP tool surface excludes raw Python execution
   - docs include product spec, architecture, MCP surface, execution strategy
4. Run lightweight tests that do not require Blender first.
5. Initialize git if needed, set remote origin to:
   https://github.com/mibrohimsulaeman-a11y/OpenBlendKit.git
6. Prepare or create initial commit only after checking diff.
7. Push only if explicitly instructed in that session and auth is available.

Preferred implementation order:
- First patch docs and package skeleton.
- Then add tests for manifest/safety/recipe registry.
- Then add package_addon script.
- Then add CI basics.
- Then prepare initial commit.

Use v-aer or mcp-workbench only for local computer access. Do not use other connectors.
