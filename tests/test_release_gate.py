"""Human release gate: the release script never publishes unless a person asks.

The script runs against a throwaway copy of the repo with a fake `gh` that
records every call, so no real release is touched.
"""
import json
import os
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]

pytestmark = pytest.mark.skipif(
    shutil.which("unzip") is None or shutil.which("git") is None,
    reason="needs git and unzip",
)

FAKE_GH = r'''#!/usr/bin/env python3
import json, os, sys
state_path = os.environ["FAKE_GH_STATE"]
state = json.load(open(state_path))
args = sys.argv[1:]
state["calls"].append(args)
def save():
    json.dump(state, open(state_path, "w"))
if args[:2] == ["release", "view"]:
    if state["release"] is None:
        save(); sys.exit(1)
    if "isDraft" in args:
        print("true" if state["release"]["draft"] else "false")
    elif "assets" in args:
        print("\n".join(state["release"]["assets"]))
elif args[:2] == ["release", "create"]:
    state["release"] = {"draft": "--draft" in args, "assets": []}
elif args[:2] == ["release", "upload"]:
    files = [os.path.basename(a) for a in args[3:] if a.endswith((".md", ".csv", ".html", ".zip"))]
    for f in files:
        if f not in state["release"]["assets"]:
            state["release"]["assets"].append(f)
elif args[:2] == ["release", "edit"] and "--draft=false" in args:
    state["release"]["draft"] = False
save()
'''


def _setup(tmp_path, release=None):
    repo = tmp_path / "repo"
    subprocess.run(["git", "clone", "-q", str(ROOT), str(repo)], check=True)
    # Bring in uncommitted working-tree changes so the test covers what is on disk.
    for rel in subprocess.run(["git", "ls-files", "-mo", "--exclude-standard"], cwd=ROOT, capture_output=True, text=True).stdout.split():
        src = ROOT / rel
        if src.is_file():
            (repo / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, repo / rel)
    git = ["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid"]
    subprocess.run(git + ["add", "-A"], cwd=repo, check=True)
    subprocess.run(git + ["commit", "-q", "--allow-empty", "-m", "test"], cwd=repo, check=True)
    version = json.loads((repo / ".claude-plugin" / "plugin.json").read_text())["version"]
    subprocess.run(["git", "tag", "-f", f"v{version}"], cwd=repo, check=True, capture_output=True)
    bindir = tmp_path / "bin"
    bindir.mkdir()
    gh = bindir / "gh"
    gh.write_text(FAKE_GH.replace("#!/usr/bin/env python3", f"#!{sys.executable}"))
    gh.chmod(0o755)
    py = bindir / "python3"
    py.write_text(f"#!/bin/sh\nexec {sys.executable} \"$@\"\n")
    py.chmod(0o755)
    state = tmp_path / "state.json"
    state.write_text(json.dumps({"release": release, "calls": []}))
    env = {**os.environ, "PATH": f"{bindir}{os.pathsep}{os.environ['PATH']}", "FAKE_GH_STATE": str(state)}
    for k in ("PUBLISH", "KEEP_DRAFT", "ALLOW_PUBLISHED_UPDATE"):
        env.pop(k, None)
    return repo, env, state


def _run(repo, env):
    return subprocess.run(["bash", "scripts/attach_github_release_v3.sh"], cwd=repo, env=env,
                          capture_output=True, text=True, timeout=300)


def test_first_run_makes_a_draft_and_does_not_publish(tmp_path):
    repo, env, state = _setup(tmp_path)
    for rel in (".claude/memories/private.md", "scripts/__pycache__/local.pyc", "scripts/local.txt"):
        path = repo / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("local only", encoding="utf-8")
    proc = _run(repo, env)
    assert proc.returncode == 0, proc.stderr + proc.stdout
    with zipfile.ZipFile(next(repo.glob("navigating-ai-reality-plugin-*.zip"))) as archive:
        names = set(archive.namelist())
        assert ".claude/memories/private.md" not in names
        assert "scripts/local.txt" not in names
        assert not any(name.endswith(".pyc") for name in names)
        marketplace = json.loads(archive.read(".claude-plugin/marketplace.json"))
        for plugin in marketplace["plugins"]:
            manifest = Path(plugin["source"]) / ".claude-plugin/plugin.json"
            assert json.loads(archive.read(manifest.as_posix()))["name"] == plugin["name"]
        assert "mods/reality-lens-mods/hooks/register.js" in names
        assert "access/GUI.md" in names
        assert "SECURITY.md" in names
    data = json.loads(state.read_text())
    assert data["release"]["draft"] is True
    assert not any(c[:2] == ["release", "edit"] for c in data["calls"])
    assert "Nothing was published" in proc.stdout


def test_retry_on_an_existing_draft_does_not_publish(tmp_path):
    repo, env, state = _setup(tmp_path, release={"draft": True, "assets": []})
    proc = _run(repo, env)
    assert proc.returncode == 0, proc.stderr + proc.stdout
    assert json.loads(state.read_text())["release"]["draft"] is True


def test_publish_with_an_unexpected_extra_file_in_the_draft_is_refused(tmp_path):
    repo, env, state = _setup(tmp_path, release={"draft": True, "assets": ["secret-notes.txt"]})
    env["PUBLISH"] = "1"
    proc = _run(repo, env)
    assert proc.returncode == 1
    assert json.loads(state.read_text())["release"]["draft"] is True


def test_person_setting_publish_publishes_a_clean_draft(tmp_path):
    repo, env, state = _setup(tmp_path)
    env["PUBLISH"] = "1"
    proc = _run(repo, env)
    assert proc.returncode == 0, proc.stderr + proc.stdout
    assert json.loads(state.read_text())["release"]["draft"] is False


def test_already_public_release_is_not_overwritten(tmp_path):
    repo, env, state = _setup(tmp_path, release={"draft": False, "assets": []})
    proc = _run(repo, env)
    assert proc.returncode == 1
    assert not any(c[:2] == ["release", "upload"] for c in json.loads(state.read_text())["calls"])


def test_allowed_update_of_a_public_release_says_so_and_does_not_claim_nothing_was_published(tmp_path):
    repo, env, state = _setup(tmp_path, release={"draft": False, "assets": []})
    env["ALLOW_PUBLISHED_UPDATE"] = "1"
    proc = _run(repo, env)
    assert proc.returncode == 0, proc.stderr + proc.stdout
    assert "Nothing was published" not in proc.stdout
    assert "public release" in proc.stdout


def test_failed_package_run_preserves_existing_archive_and_handles_leading_dash(tmp_path):
    non_git = tmp_path / "not_a_repo"
    non_git.mkdir()
    existing = non_git / "existing-release.zip"
    existing.write_bytes(b"keep-previous-zip")
    failed = subprocess.run(
        ["bash", str(ROOT / "scripts/package_plugin.sh"), str(existing)],
        cwd=non_git,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert failed.returncode != 0
    assert existing.read_bytes() == b"keep-previous-zip"
    assert list(non_git.glob(".package-plugin.*")) == []

    dir_target = tmp_path / "dir_target"
    dir_target.mkdir()
    dir_failed = subprocess.run(
        ["bash", str(ROOT / "scripts/package_plugin.sh"), str(dir_target)],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert dir_failed.returncode != 0
    assert list(dir_target.iterdir()) == []

    dash_case = tmp_path / "dash_case"
    dash_case.mkdir()
    repo, _, _ = _setup(dash_case)
    dash_proc = subprocess.run(
        ["bash", "-c", "umask 0022 && bash scripts/package_plugin.sh -dash-release.zip"],
        cwd=repo,
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert dash_proc.returncode == 0, dash_proc.stderr + dash_proc.stdout
    dash_zip = repo / "-dash-release.zip"
    assert dash_zip.is_file()
    if os.name == "posix":
        assert (dash_zip.stat().st_mode & 0o777) == 0o644
