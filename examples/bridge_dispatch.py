"""Call the controlled in-process bridge without starting an MCP server."""

from __future__ import annotations

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from openblendkit.mcp.bridge import create_default_bridge


def main() -> None:
    bridge = create_default_bridge()
    capabilities = bridge.call("list_capabilities")
    recipe = bridge.call(
        "apply_recipe",
        {
            "recipe_id": "hard_surface.panel_cut.v1",
            "kwargs": {"dry_run": True},
        },
    )
    blocked = bridge.call("eval_bpy", {"code": "1 + 1"})

    print(
        json.dumps(
            {
                "tools": bridge.list_tools(),
                "capabilities_ok": capabilities["ok"],
                "recipe_status": recipe["result"]["status"],
                "blocked_ok": blocked["ok"],
                "blocked_error": blocked["error"],
            },
            indent=2,
            sort_keys=True,
        )
    )


if __name__ == "__main__":
    main()
