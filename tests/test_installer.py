"""Plain-English attack cases for install.sh and the Claude Desktop config it edits."""
import json
import os
import platform
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]

pytestmark = pytest.mark.skipif(platform.system() != "Linux", reason="config path checked here is the Linux one")


def run_installer(home: Path):
    env = dict(os.environ, HOME=str(home))
    return subprocess.run(["bash", str(ROOT / "install.sh")], env=env, capture_output=True, text=True, timeout=240)


def config_path(home: Path) -> Path:
    return home / ".config" / "Claude" / "claude_desktop_config.json"


def test_broken_config_is_left_alone_and_the_user_is_told(tmp_path):
    # Give the installer a config that does not parse. It must stop, change nothing, and say so.
    cfg = config_path(tmp_path)
    cfg.parent.mkdir(parents=True)
    broken = '{"mcpServers": {"my_other_server": {"command": "x"}},,}'
    cfg.write_text(broken)
    proc = run_installer(tmp_path)
    assert proc.returncode != 0
    assert cfg.read_text() == broken
    assert "could not be read" in proc.stderr and "Nothing was changed" in proc.stderr
    assert not cfg.with_suffix(".json.bak").exists()


def test_broken_config_does_not_overwrite_an_earlier_good_backup(tmp_path):
    # Install once on a good config, then break it and install again. The good backup must survive.
    cfg = config_path(tmp_path)
    cfg.parent.mkdir(parents=True)
    good = json.dumps({"mcpServers": {"my_other_server": {"command": "x"}}})
    cfg.write_text(good)
    assert run_installer(tmp_path).returncode == 0
    cfg.write_text("{broken")
    assert run_installer(tmp_path).returncode != 0
    assert json.loads(cfg.with_suffix(".json.bak").read_text()) == json.loads(good)


def test_windows_notepad_bom_and_empty_file_are_accepted(tmp_path):
    # A config saved with a byte-order mark, or an empty file, must install without losing anything.
    cfg = config_path(tmp_path)
    cfg.parent.mkdir(parents=True)
    cfg.write_text("\ufeff" + json.dumps({"mcpServers": {"my_other_server": {"command": "x"}}}), encoding="utf-8")
    assert run_installer(tmp_path).returncode == 0
    assert "my_other_server" in json.loads(cfg.read_text())["mcpServers"]
    cfg.write_text("")
    assert run_installer(tmp_path).returncode == 0
    assert "reality_lens" in json.loads(cfg.read_text())["mcpServers"]


def test_existing_connectors_are_kept(tmp_path):
    # Give the installer a valid config with another connector. That connector must still be there afterwards.
    cfg = config_path(tmp_path)
    cfg.parent.mkdir(parents=True)
    cfg.write_text(json.dumps({"mcpServers": {"my_other_server": {"command": "x"}}, "theme": "dark"}))
    proc = run_installer(tmp_path)
    assert proc.returncode == 0, proc.stderr
    data = json.loads(cfg.read_text())
    assert data["mcpServers"]["my_other_server"] == {"command": "x"}
    assert "reality_lens" in data["mcpServers"]
    assert data["theme"] == "dark"
    assert "Backed up your existing config" in proc.stdout


def test_wrong_shape_config_is_left_alone(tmp_path):
    # Give the installer a config whose mcpServers is a list. It must stop and change nothing.
    cfg = config_path(tmp_path)
    cfg.parent.mkdir(parents=True)
    odd = json.dumps({"mcpServers": ["not", "an", "object"]})
    cfg.write_text(odd)
    proc = run_installer(tmp_path)
    assert proc.returncode != 0
    assert cfg.read_text() == odd


def test_no_config_creates_one(tmp_path):
    # With no config yet, the installer must create one holding only this server.
    proc = run_installer(tmp_path)
    assert proc.returncode == 0, proc.stderr
    data = json.loads(config_path(tmp_path).read_text())
    assert list(data["mcpServers"]) == ["reality_lens"]
