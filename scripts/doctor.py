#!/usr/bin/env python3
"""Reality Lens doctor: check the plugin and, when asked, repair what it can.

    doctor.py              full check, plain-English report
    doctor.py --quiet      fast check for the SessionStart hook; prints only if broken
    doctor.py --fix        build a private Python environment in the plugin's
                           data folder and install the packages in requirements.txt

Repairs touch only the plugin's own data folder (CLAUDE_PLUGIN_DATA). The
doctor never edits the plugin's files, the user's project or system Python.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
import venv
from concurrent.futures import ThreadPoolExecutor, TimeoutError
from datetime import date, datetime
from pathlib import Path

PLUGIN_ROOT = Path(__file__).resolve().parents[1]
SKILL_DIR = PLUGIN_ROOT / "skills" / "navigating-ai-reality"
LAUNCHER = PLUGIN_ROOT / "scripts" / "launch_mcp.py"
REQUIREMENTS = PLUGIN_ROOT / "requirements.txt"
EXPECTED_TOOLS = 11
FRESHNESS_DAYS = 180

JSON_FILES = (
    ".claude-plugin/plugin.json",
    ".claude-plugin/marketplace.json",
    ".mcp.json",
    "hooks/hooks.json",
)
REQUIRED_FILES = (
    "skills/navigating-ai-reality/SKILL.md",
    "skills/navigating-ai-reality/scripts/reality_lens_mcp_server.py",
    "hooks/money_guard.py",
    "scripts/launch_mcp.py",
    "requirements.txt",
)

sys.path.insert(0, str(PLUGIN_ROOT / "scripts"))
from launch_mcp import has_packages, pick_python, venv_python  # noqa: E402


class Report:
    def __init__(self) -> None:
        self.problems: list[str] = []
        self.notes: list[str] = []
        self.ok: list[str] = []

    def bad(self, msg: str) -> None:
        self.problems.append(msg)

    def good(self, msg: str) -> None:
        self.ok.append(msg)

    def note(self, msg: str) -> None:
        self.notes.append(msg)


def check_python(r: Report) -> None:
    if sys.version_info < (3, 10):
        r.bad(f"Python {sys.version.split()[0]} is too old; Reality Lens needs 3.10 or newer.")
    else:
        r.good(f"Python {sys.version.split()[0]}")


def check_files(r: Report) -> None:
    for rel in JSON_FILES:
        p = PLUGIN_ROOT / rel
        try:
            json.loads(p.read_text(encoding="utf-8"))
        except FileNotFoundError:
            r.bad(f"{rel} is missing.")
        except (OSError, ValueError) as exc:
            r.bad(f"{rel} is not valid JSON ({exc}).")
    missing = [rel for rel in REQUIRED_FILES if not (PLUGIN_ROOT / rel).exists()]
    for rel in missing:
        r.bad(f"{rel} is missing.")
    skill = SKILL_DIR / "SKILL.md"
    if skill.exists():
        refs = set(re.findall(r"references/[A-Za-z0-9_.-]+\.md", skill.read_text(encoding="utf-8")))
        for ref in sorted(refs):
            if not (SKILL_DIR / ref).exists():
                r.bad(f"SKILL.md points to {ref}, which is missing.")
    if not r.problems:
        r.good("Manifests and required files are present")


def check_runtime(r: Report, data_dir: str | None) -> str | None:
    python = pick_python(data_dir)
    if python is None:
        r.bad("Python is missing the 'pydantic' and 'mcp' packages, so the Reality Lens tools cannot start. "
              "Run the doctor with the repair option to install them in a private environment.")
        return None
    where = "private environment" if venv_python(data_dir) and python == str(venv_python(data_dir)) else "system Python"
    r.good(f"Server packages found ({where})")
    return python


def read_result(stream, request_id: int) -> dict:
    for line in stream:
        try:
            msg = json.loads(line)
        except ValueError:
            continue
        if isinstance(msg, dict) and msg.get("id") == request_id:
            if not isinstance(msg.get("result"), dict):
                raise ValueError(msg.get("error", "missing result"))
            return msg["result"]
    raise EOFError


def server_log_tail(errors, records: int = 3, limit: int = 600) -> str:
    """The last few log records the server wrote to stderr, as one line.

    Log libraries wrap one record over several indented lines, so the last raw
    line alone can be a fragment such as "with transport 'stdio'". Indented
    lines are joined to the record they continue, banner borders and padding
    are dropped, and the result keeps its end (where the error is) within
    `limit` characters.
    """
    box = "\u2500\u2502\u256d\u256e\u256f\u2570"  # banner border characters
    errors.seek(0)
    joined: list[str] = []
    for raw in errors.read().splitlines():
        text = " ".join(raw.strip(box + " \t").split())
        if not text:
            continue
        if joined and raw[:1] in (" ", "\t"):
            joined[-1] += " " + text
        else:
            joined.append(text)
    tail = " / ".join(joined[-records:])
    if len(tail) > limit:
        tail = "..." + tail[-(limit - 3):]
    return tail or "no output"


def list_tools(proc: subprocess.Popen) -> list:
    messages = [
        {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {
            "protocolVersion": "2025-06-18", "capabilities": {},
            "clientInfo": {"name": "reality-lens-doctor", "version": "1"}}},
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
    ]
    # Wait for initialization before notifying the server. Closing stdin early
    # can cancel in-flight requests, so keep it open until tools/list replies.
    for message in messages:
        proc.stdin.write(json.dumps(message) + "\n")
        proc.stdin.flush()
        if "id" in message:
            result = read_result(proc.stdout, message["id"])
    return result.get("tools", [])


def check_server(r: Report, python: str) -> None:
    server = SKILL_DIR / "scripts" / "reality_lens_mcp_server.py"
    try:
        # Redirect stderr so startup logs cannot block the protocol exchange.
        with tempfile.TemporaryFile(mode="w+t") as errors, subprocess.Popen(
            [python, "-B", str(server)], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=errors, text=True,
        ) as proc, ThreadPoolExecutor(max_workers=1) as worker:
            try:
                tools = worker.submit(list_tools, proc).result(timeout=20)
            except TimeoutError:
                proc.kill()
                proc.wait()
                r.bad("The MCP server did not answer within 20 seconds.")
                return
            except (EOFError, BrokenPipeError) as exc:
                try:
                    code = proc.wait(timeout=2)
                    how = f"exited with code {code}"
                except subprocess.TimeoutExpired:
                    how = "stopped answering but is still running"
                r.bad(f"The MCP server {how} before it listed its tools ({type(exc).__name__}). "
                      f"Last server output: {server_log_tail(errors)}")
                return
            finally:
                if proc.poll() is None:
                    try:
                        proc.communicate(timeout=2)
                    except subprocess.TimeoutExpired:
                        proc.kill()
    except OSError as exc:
        r.bad(f"Could not start the MCP server ({exc}).")
        return
    except ValueError as exc:
        r.bad(f"Invalid MCP response ({type(exc).__name__}: {str(exc) or 'no message'}).")
        return
    if len(tools) != EXPECTED_TOOLS:
        r.bad(f"The MCP server lists {len(tools)} tools; {EXPECTED_TOOLS} were expected.")
    else:
        r.good(f"MCP server answers and lists all {EXPECTED_TOOLS} tools")


def check_freshness(r: Report) -> None:
    today = date.today()
    undated, stale = [], []
    for ref in sorted((SKILL_DIR / "references").glob("*.md")):
        m = re.search(r"Last verified:\s*(\d{4}-\d{2}-\d{2})", ref.read_text(encoding="utf-8"))
        if not m:
            undated.append(ref.name)
            continue
        age = (today - datetime.strptime(m.group(1), "%Y-%m-%d").date()).days
        if age > FRESHNESS_DAYS:
            stale.append(f"{ref.name} ({age} days)")
    if undated:
        r.note(f"{len(undated)} reference files have no 'Last verified:' date yet; the content-verifier agent can add them.")
    if stale:
        r.note("These reference files were last verified more than "
               f"{FRESHNESS_DAYS} days ago: " + ", ".join(stale))


def in_plugin_data(data_dir: Path) -> bool:
    """True only for this plugin's own folder directly under ~/.claude/plugins/data/."""
    resolved = data_dir.resolve()
    parent = resolved.parent
    return (
        parent.name == "data"
        and parent.parent.name == "plugins"
        and parent.parent.parent.name == ".claude"
        and resolved.name.startswith("navigating-ai-reality-plugin")
    )


def repair(data_dir: str | None) -> int:
    if not data_dir:
        print("Repair needs the plugin's data folder. Run it through /navigating-ai-reality-plugin:doctor in Claude Code.")
        return 2
    target = Path(data_dir)
    if not in_plugin_data(target):
        print(f"Refusing to repair: {target} is not a Claude Code plugin data folder.")
        return 2
    env_dir = target / "venv"
    print(f"Building a private Python environment in {env_dir} ...")
    venv.EnvBuilder(with_pip=True, clear=False).create(env_dir)
    python = venv_python(str(target))
    if python is None:
        print("The environment was created but its Python could not be found.")
        return 1
    cmd = [str(python), "-m", "pip", "install", "--disable-pip-version-check", "-r", str(REQUIREMENTS)]
    print("Installing:", ", ".join(l.strip() for l in REQUIREMENTS.read_text().splitlines() if l.strip()))
    result = subprocess.run(cmd)
    if result.returncode != 0 or not has_packages(str(python)):
        print("Install did not finish. The error is above; nothing outside the data folder was changed.")
        return 1
    print("Repair done. Restart Claude Code, or run /mcp and reconnect reality_lens, to load the tools.")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--quiet", action="store_true", help="fast check, print only when something is broken")
    ap.add_argument("--fix", action="store_true", help="install the server packages in the plugin data folder")
    ap.add_argument("--data-dir", default=os.environ.get("CLAUDE_PLUGIN_DATA"), help="plugin data folder")
    args = ap.parse_args()
    data_dir = args.data_dir or None

    if args.fix:
        return repair(data_dir)

    r = Report()
    check_python(r)
    check_files(r)
    python = check_runtime(r, data_dir)

    if args.quiet:
        if r.problems:
            print("Reality Lens health check found a problem: " + " ".join(r.problems)
                  + " Tell the user, and suggest running /navigating-ai-reality-plugin:doctor.")
        return 0

    if python is not None:
        check_server(r, python)
    check_freshness(r)

    print("Reality Lens doctor")
    for item in r.ok:
        print(f"  OK       {item}")
    for item in r.problems:
        print(f"  PROBLEM  {item}")
    for item in r.notes:
        print(f"  NOTE     {item}")
    if not r.problems:
        print("Everything the plugin needs is working.")
    return 1 if r.problems else 0


if __name__ == "__main__":
    sys.exit(main())
