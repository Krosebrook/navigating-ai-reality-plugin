import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.skipif(sys.platform != "linux", reason="Linux Claude Desktop config path")
def test_installer_preserves_existing_config(tmp_path):
    config = tmp_path / ".config/Claude/claude_desktop_config.json"
    config.parent.mkdir(parents=True)

    def install():
        return subprocess.run(
            ["bash", str(ROOT / "install.sh")],
            env={**os.environ, "HOME": str(tmp_path)},
            capture_output=True,
            text=True,
            timeout=90,
        )

    config.write_text("{broken", encoding="utf-8")
    assert install().returncode != 0
    assert config.read_text(encoding="utf-8") == "{broken"

    existing = {"mcpServers": {"other": {"command": "example"}}, "theme": "dark"}
    config.write_text(json.dumps(existing), encoding="utf-8")
    proc = install()
    assert proc.returncode == 0, proc.stderr
    updated = json.loads(config.read_text(encoding="utf-8"))
    assert updated["mcpServers"].pop("reality_lens")
    assert updated == existing
    assert json.loads(config.with_suffix(".json.bak").read_text(encoding="utf-8")) == existing
