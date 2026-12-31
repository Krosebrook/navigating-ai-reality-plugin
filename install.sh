#!/usr/bin/env bash
set -euo pipefail
PLUGIN_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
echo "Installing Reality Lens (navigating-ai-reality-plugin v3.0.2)..."
PYTHONDONTWRITEBYTECODE=1 python3 -B "$PLUGIN_DIR/skills/navigating-ai-reality/scripts/validate_production_plugin.py"

OS_TYPE="$(uname -s)"
if [[ "$OS_TYPE" == "Darwin" ]]; then
  CONFIG_DIR="$HOME/Library/Application Support/Claude"
elif [[ "$OS_TYPE" == "Linux" ]]; then
  CONFIG_DIR="$HOME/.config/Claude"
else
  CONFIG_DIR="$HOME/AppData/Roaming/Claude"
fi
mkdir -p "$CONFIG_DIR"
CONFIG_FILE="$CONFIG_DIR/claude_desktop_config.json"

PYTHONDONTWRITEBYTECODE=1 python3 -B - "$CONFIG_FILE" "$PLUGIN_DIR/skills/navigating-ai-reality/scripts/reality_lens_mcp_server.py" << 'PYEOF'
import json, shutil, sys
from pathlib import Path
cfg = Path(sys.argv[1])
srv = str(Path(sys.argv[2]).resolve())
data = {"mcpServers": {}}
if cfg.exists():
    try:
        raw = cfg.read_text(encoding="utf-8-sig")
        data = json.loads(raw) if raw.strip() else {"mcpServers": {}}
    except (OSError, ValueError) as exc:
        sys.stderr.write(
            f"Stopped: your Claude Desktop config at {cfg} could not be read ({exc}).\n"
            "Nothing was changed, so your other connectors are still there.\n"
            "Fix or remove the broken file, then run this installer again.\n"
        )
        sys.exit(1)
    if not isinstance(data, dict) or not isinstance(data.get("mcpServers", {}), dict):
        sys.stderr.write(
            f"Stopped: {cfg} is not in the shape Claude Desktop uses (an object with an 'mcpServers' object).\n"
            "Nothing was changed.\n"
        )
        sys.exit(1)
    backup = cfg.with_suffix(".json.bak")
    shutil.copy2(cfg, backup)
    print("Backed up your existing config to:", backup)
data.setdefault("mcpServers", {})["reality_lens"] = {
    "command": "python3",
    "args": ["-B", srv],
    "env": {
        "PYTHONDONTWRITEBYTECODE": "1",
        "REALITY_LENS_MODE": "non_tech_citizen",
        "COUNTERSIGN_STRICT": "true",
        "REALITY_LENS_RATE_LIMIT_RPM": "30"
    }
}
cfg.write_text(json.dumps(data, indent=2) + "\n")
print("Registered 'reality_lens' MCP server in:", cfg)
PYEOF
echo "Done! Restart Claude Desktop or load in Claude Code / Cowork."
