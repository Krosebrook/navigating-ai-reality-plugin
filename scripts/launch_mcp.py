#!/usr/bin/env python3
"""Start the Reality Lens MCP server with a Python that can actually serve it.

Order: the private environment that /doctor --fix builds in the plugin's data
folder, then the Python running this launcher. If neither has the packages the
server needs, stop with a plain message and exit 1, so Claude Code shows the
server as failed instead of quietly serving no tools.
"""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

PLUGIN_ROOT = Path(__file__).resolve().parents[1]
SERVER = PLUGIN_ROOT / "skills" / "navigating-ai-reality" / "scripts" / "reality_lens_mcp_server.py"
IMPORT_CHECK = (
    "import pydantic\n"
    "try:\n    import mcp.server.fastmcp\n"
    "except ImportError:\n    import fastmcp\n"
)


def venv_python(data_dir: str | None) -> Path | None:
    if not data_dir:
        return None
    base = Path(data_dir) / "venv"
    for candidate in (base / "bin" / "python", base / "Scripts" / "python.exe"):
        if candidate.exists():
            return candidate
    return None


def has_packages(python: str) -> bool:
    try:
        result = subprocess.run([python, "-c", IMPORT_CHECK], capture_output=True, timeout=30)
    except (OSError, subprocess.TimeoutExpired):
        return False
    return result.returncode == 0


def pick_python(data_dir: str | None) -> str | None:
    candidates = []
    venv = venv_python(data_dir)
    if venv is not None:
        candidates.append(str(venv))
    candidates.append(sys.executable)
    for python in candidates:
        if has_packages(python):
            return python
    return None


def main() -> int:
    python = pick_python(os.environ.get("CLAUDE_PLUGIN_DATA"))
    if python is None:
        sys.stderr.write(
            "Reality Lens cannot start its tools: Python is missing the 'pydantic' and 'mcp' packages. "
            "Run /navigating-ai-reality-plugin:doctor in Claude Code and choose the repair option.\n"
        )
        return 1
    args = [python, "-B", str(SERVER)]
    if os.name == "posix":
        os.execv(python, args)
    return subprocess.call(args)


if __name__ == "__main__":
    sys.exit(main())
