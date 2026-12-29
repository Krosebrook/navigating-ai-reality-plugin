"""Self-healing: the launcher fails loudly and the doctor stays in its lane."""
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LAUNCHER = ROOT / "scripts" / "launch_mcp.py"
DOCTOR = ROOT / "scripts" / "doctor.py"
SERVER = ROOT / "skills" / "navigating-ai-reality" / "scripts" / "reality_lens_mcp_server.py"


def _python_without_packages(tmp_path):
    env_dir = tmp_path / "bare"
    subprocess.run([sys.executable, "-m", "venv", "--without-pip", str(env_dir)], check=True)
    py = env_dir / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    return str(py)


def test_launcher_without_packages_exits_with_an_error_instead_of_serving_nothing(tmp_path):
    bare = _python_without_packages(tmp_path)
    env = {k: v for k, v in os.environ.items() if k != "CLAUDE_PLUGIN_DATA"}
    proc = subprocess.run([bare, "-I", str(LAUNCHER)], capture_output=True, text=True, env=env, timeout=60)
    assert proc.returncode == 1
    assert "doctor" in proc.stderr


def test_server_without_an_mcp_backend_exits_nonzero(tmp_path):
    code = (
        "import sys, types, runpy\n"
        "sys.modules['mcp'] = None\n"
        "sys.modules['mcp.server'] = None\n"
        "sys.modules['mcp.server.fastmcp'] = None\n"
        "sys.modules['fastmcp'] = None\n"
        f"runpy.run_path({str(SERVER)!r}, run_name='__main__')\n"
    )
    proc = subprocess.run([sys.executable, "-B", "-c", code], capture_output=True, text=True, timeout=60)
    assert proc.returncode == 1
    assert "Cannot start" in proc.stderr


def test_doctor_quiet_prints_nothing_when_healthy():
    proc = subprocess.run([sys.executable, "-B", str(DOCTOR), "--quiet"], capture_output=True, text=True, timeout=60)
    assert proc.returncode == 0
    assert proc.stdout.strip() == ""


def test_doctor_full_check_reaches_the_server_and_counts_eleven_tools():
    proc = subprocess.run([sys.executable, "-B", str(DOCTOR)], capture_output=True, text=True, timeout=120)
    assert "lists all 11 tools" in proc.stdout, proc.stdout
    assert proc.returncode == 0


def test_doctor_refuses_to_repair_outside_the_plugin_data_folder(tmp_path):
    proc = subprocess.run([sys.executable, "-B", str(DOCTOR), "--fix", "--data-dir", str(tmp_path)],
                          capture_output=True, text=True, timeout=60)
    assert proc.returncode == 2
    assert "Refusing" in proc.stdout
    assert not (tmp_path / "venv").exists()


def test_doctor_refuses_the_shared_data_folder_and_other_plugins_folders(tmp_path):
    for target in (tmp_path / ".claude" / "plugins" / "data",
                   tmp_path / ".claude" / "plugins" / "data" / "someone-elses-plugin",
                   tmp_path / ".claude" / "plugins" / "data" / "navigating-ai-reality-plugin-x" / ".." / "other"):
        proc = subprocess.run([sys.executable, "-B", str(DOCTOR), "--fix", "--data-dir", str(target)],
                              capture_output=True, text=True, timeout=60)
        assert proc.returncode == 2, target
        assert not (target / "venv").exists()


def test_doctor_waits_for_initialization_and_keeps_stdin_open(tmp_path, monkeypatch):
    from scripts import doctor

    monkeypatch.setattr(doctor, "SKILL_DIR", tmp_path)
    server = tmp_path / "scripts" / SERVER.name
    server.parent.mkdir()
    server.write_text("""
import json, queue, sys, threading

requests = queue.Queue()
def read_requests():
    for line in sys.stdin:
        requests.put(json.loads(line))
    requests.put(None)  # EOF

def expect_open_and_idle():
    try:
        message = requests.get(timeout=0.1)
    except queue.Empty:
        return
    raise AssertionError(f"Premature request or EOF: {message}")

threading.Thread(target=read_requests, daemon=True).start()
assert requests.get()["method"] == "initialize"
expect_open_and_idle()
print(json.dumps({"jsonrpc": "2.0", "id": 1, "result": {}}), flush=True)
assert requests.get()["method"] == "notifications/initialized"
assert requests.get()["method"] == "tools/list"
expect_open_and_idle()
print(json.dumps({"jsonrpc": "2.0", "id": 2, "result": {"tools": [{}] * 11}}), flush=True)
assert requests.get() is None
""", encoding="utf-8")
    report = doctor.Report()
    doctor.check_server(report, sys.executable)
    assert not report.problems
    assert report.ok


def test_doctor_names_how_the_server_stopped_and_shows_its_real_log(tmp_path, monkeypatch):
    """A server that exits before answering tools/list must not be reported with a blank reason.

    This mirrors the CI failure where the only "reason" shown was the wrapped
    tail of a startup log line, padded with spaces.
    """
    from scripts import doctor

    monkeypatch.setattr(doctor, "SKILL_DIR", tmp_path)
    server = tmp_path / "scripts" / SERVER.name
    server.parent.mkdir()
    server.write_text("""
import json, sys
sys.stderr.write("[12/14/26 20:46:41] INFO     Starting MCP server 'reality_lens' transport.py:295\\n")
sys.stderr.write("                             with transport 'stdio'                             \\n")
sys.stderr.flush()
line = sys.stdin.readline()
assert json.loads(line)["method"] == "initialize"
print(json.dumps({"jsonrpc": "2.0", "id": 1, "result": {}}), flush=True)
# Read the rest of the handshake first, so the client is waiting on a reply
# (EOF) rather than writing into a closed pipe when the server exits.
assert json.loads(sys.stdin.readline())["method"] == "notifications/initialized"
assert json.loads(sys.stdin.readline())["method"] == "tools/list"
sys.exit(3)
""", encoding="utf-8")
    report = doctor.Report()
    doctor.check_server(report, sys.executable)
    assert len(report.problems) == 1
    problem = report.problems[0]
    assert "exited with code 3" in problem
    assert "EOFError" in problem
    assert "Starting MCP server 'reality_lens'" in problem
    assert "with transport 'stdio'" in problem
    assert "  " not in problem, problem  # padding from wrapped log lines is collapsed


def test_doctor_never_reports_a_blank_reason_for_an_invalid_response(monkeypatch):
    """An error with no text still gets a readable reason, not an empty pair of brackets."""
    from scripts import doctor

    def raise_blank(proc):
        raise ValueError()

    monkeypatch.setattr(doctor, "list_tools", raise_blank)
    report = doctor.Report()
    doctor.check_server(report, sys.executable)
    assert report.problems == ["Invalid MCP response (ValueError: no message)."]


def test_server_log_tail_keeps_a_wrapped_record_whole_and_the_end_of_a_long_log():
    import io
    from scripts import doctor

    wrapped = io.StringIO(
        "[12/29/26 01:00:00] INFO     Unrelated earlier line\n"
        "[12/29/26 01:00:01] ERROR    Could not load the reference index\n"
        "                             because the file\n"
        "                             references/index.json\n"
        "                             is missing                         \n"
    )
    tail = doctor.server_log_tail(wrapped)
    assert ("ERROR Could not load the reference index because the file "
            "references/index.json is missing") in tail
    assert "  " not in tail

    traceback_lines = ["Traceback (most recent call last):"]
    traceback_lines += [f'  File "/srv/module_{i}.py", line {i}, in step_{i}' for i in range(200)]
    traceback_lines.append("RuntimeError: the real reason")
    tail = doctor.server_log_tail(io.StringIO("\n".join(traceback_lines) + "\n"))
    assert tail.endswith("RuntimeError: the real reason")
    assert len(tail) <= 600
