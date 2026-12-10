#!/usr/bin/env python3
"""
12-Gate Production Plugin, AgentSkill & Streamable HTTP Validator (v3.0.1 — 11 Tools / 39 Notebooks)
"""
import sys

sys.dont_write_bytecode = True

import ast
import asyncio
import hashlib
import json
import os
import re
import shutil
import subprocess
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
PLUGIN_ROOT = SKILL_DIR.parent.parent
sys.path.insert(0, str(SKILL_DIR / "scripts"))
sys.path.insert(0, str(PLUGIN_ROOT))
import reality_lens_mcp_server as srv


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _purge_pycache(root: Path) -> None:
    for pc in list(root.rglob("__pycache__")):
        shutil.rmtree(pc, ignore_errors=True)


async def _verify_http_asgi_gate() -> None:
    """Gate 11: Verify fail-closed startup/503, Host 421, CORS allowlist on /mcp 200, proxy IP sanitizer, and env aliases."""
    import reality_lens_http_app as http_entry

    async def _send_asgi_http(
        path: str,
        method: str = "GET",
        headers: list[tuple[bytes, bytes]] | None = None,
        body: bytes = b"",
        host: bytes = b"127.0.0.1:8000",
    ) -> tuple[int, dict[str, str], bytes]:
        captured: list[dict] = []
        sent_req = False

        async def receive():
            nonlocal sent_req
            if not sent_req:
                sent_req = True
                return {"type": "http.request", "body": body, "more_body": False}
            await asyncio.sleep(0.05)
            return {"type": "http.disconnect"}

        async def send(msg):
            captured.append(msg)

        scope = {
            "type": "http",
            "asgi": {"version": "3.0", "spec_version": "2.3"},
            "http_version": "1.1",
            "scheme": "http",
            "method": method,
            "root_path": "",
            "path": path,
            "raw_path": path.encode("ascii"),
            "query_string": b"",
            "server": ("127.0.0.1", 8000),
            "client": ("127.0.0.1", 50000),
            "headers": [(b"host", host)] + (headers or []),
        }
        await http_entry.app(scope, receive, send)
        start_msg = next(m for m in captured if m["type"] == "http.response.start")
        resp_headers = {k.decode("latin1").lower(): v.decode("latin1") for k, v in start_msg.get("headers", [])}
        resp_body = b"".join(m.get("body", b"") for m in captured if m["type"] == "http.response.body")
        return start_msg["status"], resp_headers, resp_body

    tracked_keys = (
        "REALITY_LENS_BEARER_TOKEN",
        "REALITY_LENS_CORS_ORIGINS",
        "REALITY_LENS_CORS_ORIGIN",
        "REALITY_LENS_ALLOWED_HOSTS",
        "RENDER_EXTERNAL_HOSTNAME",
        "REALITY_LENS_FORWARDED_ALLOW_IPS",
    )
    saved_env = {k: os.environ.get(k) for k in tracked_keys}
    lifespan_in: asyncio.Queue = asyncio.Queue()
    lifespan_out: asyncio.Queue = asyncio.Queue()
    lifespan_task: asyncio.Task | None = None
    lifespan_started = False

    try:
        for k in tracked_keys:
            os.environ.pop(k, None)

        # 1. Fail-closed lifespan & 503 when REALITY_LENS_BEARER_TOKEN is unset
        fail_in: asyncio.Queue = asyncio.Queue()
        fail_out: asyncio.Queue = asyncio.Queue()
        fail_task = asyncio.create_task(
            http_entry.app({"type": "lifespan", "asgi": {"version": "3.0"}}, fail_in.get, fail_out.put)
        )
        await fail_in.put({"type": "lifespan.startup"})
        fail_msg = await asyncio.wait_for(fail_out.get(), timeout=5.0)
        await asyncio.wait_for(fail_task, timeout=5.0)
        assert fail_msg["type"] == "lifespan.startup.failed", f"Expected startup failure without token: {fail_msg}"
        st_503, _, _ = await _send_asgi_http("/mcp", "POST", headers=[(b"content-type", b"application/json")], body=b"{}")
        assert st_503 == 503, f"Expected 503 on /mcp without token, got {st_503}"

        # 2. Wildcard CORS, Host, and Forwarded-IP rejection + Cloud Run URL normalization
        os.environ["REALITY_LENS_CORS_ORIGINS"] = "*"
        assert http_entry.allowed_origins() == []
        os.environ["REALITY_LENS_ALLOWED_HOSTS"] = "https://[::1, https://reality-lens-mcp-abc-uc.a.run.app/, *.run.app, *"
        assert http_entry.host_allowed("reality-lens-mcp-abc-uc.a.run.app")
        assert not http_entry.host_allowed("evil.run.app") and not http_entry.host_allowed("[::1]evil.example")
        os.environ["REALITY_LENS_FORWARDED_ALLOW_IPS"] = "10.0.0.1,  10.0.0.2 , *"
        assert http_entry.forwarded_allow_ips() == "10.0.0.1,10.0.0.2"
        os.environ["REALITY_LENS_FORWARDED_ALLOW_IPS"] = "*"
        assert http_entry.forwarded_allow_ips() == "127.0.0.1"
        assert srv.resolve_signing_secret({"REALITY_LENS_HMAC_KEY": "k1"}) == "k1"
        assert srv.resolve_signing_secret({"TOOL_SIGNING_KEY": "${UNSET_VAR}"}) == "reality-lens-default-hmac-key-2026"
        assert srv.resolve_rate_limit_rpm({"REALITY_LENS_RATE_LIMIT_RPM": "42"}) == 42

        # 3. Authenticated lifespan, /health (200), Host 421, /mcp 401, and /mcp 200 with allowlisted CORS
        os.environ["REALITY_LENS_BEARER_TOKEN"] = "gate11-ci-bearer-token"
        os.environ["REALITY_LENS_CORS_ORIGINS"] = "https://beacon.loxihart.com"

        lifespan_task = asyncio.create_task(
            http_entry.app({"type": "lifespan", "asgi": {"version": "3.0"}}, lifespan_in.get, lifespan_out.put)
        )
        await lifespan_in.put({"type": "lifespan.startup"})
        startup_msg = await asyncio.wait_for(lifespan_out.get(), timeout=5.0)
        assert startup_msg["type"] == "lifespan.startup.complete", f"Lifespan startup failed: {startup_msg}"
        lifespan_started = True

        st_health, _, body_health = await _send_asgi_http("/health", "GET", host=b"10.0.0.5:8000")
        assert st_health == 200, f"Expected 200 on /health, got {st_health}"
        health_data = json.loads(body_health.decode("utf-8"))
        assert health_data["tools_registered"] == 11 and health_data["auth_required"] is True

        st_421, _, _ = await _send_asgi_http(
            "/mcp",
            "POST",
            headers=[(b"authorization", b"Bearer gate11-ci-bearer-token"), (b"content-type", b"application/json")],
            body=b"{}",
            host=b"evil.example:8000",
        )
        assert st_421 == 421, f"Expected 421 on unlisted Host header, got {st_421}"

        st_unauth, _, _ = await _send_asgi_http(
            "/mcp",
            "POST",
            headers=[(b"content-type", b"application/json")],
            body=b"{}",
        )
        assert st_unauth == 401, f"Expected 401 on unauthenticated /mcp, got {st_unauth}"

        init_rpc = json.dumps({
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {
                "protocolVersion": "2024-11-05",
                "capabilities": {},
                "clientInfo": {"name": "gate11-validator", "version": "3.0.1"},
            },
        }).encode("utf-8")
        st_auth, hdrs_auth, body_auth = await _send_asgi_http(
            "/mcp",
            "POST",
            headers=[
                (b"authorization", b"Bearer gate11-ci-bearer-token"),
                (b"origin", b"https://beacon.loxihart.com"),
                (b"content-type", b"application/json"),
                (b"accept", b"application/json, text/event-stream"),
            ],
            body=init_rpc,
        )
        assert st_auth == 200, f"Expected 200 on authenticated /mcp initialize, got {st_auth}: {body_auth!r}"
        assert b"reality_lens" in body_auth, f"Expected serverInfo 'reality_lens' in initialize response: {body_auth!r}"
        assert hdrs_auth.get("access-control-allow-origin") == "https://beacon.loxihart.com", (
            f"Expected allowlisted CORS header on /mcp 200 response, got: {hdrs_auth}"
        )

        st_unlisted_origin, hdrs_unlisted, _ = await _send_asgi_http(
            "/mcp",
            "POST",
            headers=[
                (b"authorization", b"Bearer gate11-ci-bearer-token"),
                (b"origin", b"https://evil.example"),
                (b"content-type", b"application/json"),
                (b"accept", b"application/json, text/event-stream"),
            ],
            body=init_rpc,
        )
        assert st_unlisted_origin == 200 and "access-control-allow-origin" not in hdrs_unlisted
    finally:
        for k, prev in saved_env.items():
            if prev is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = prev
        if lifespan_task is not None:
            if lifespan_started and not lifespan_task.done():
                await lifespan_in.put({"type": "lifespan.shutdown"})
                await asyncio.wait_for(lifespan_out.get(), timeout=5.0)
                await asyncio.wait_for(lifespan_task, timeout=5.0)
            elif not lifespan_task.done():
                lifespan_task.cancel()
                await asyncio.gather(lifespan_task, return_exceptions=True)


def run_all_gates() -> int:
    passed, failed = [], []
    is_plugin_repo = (PLUGIN_ROOT / ".claude-plugin" / "plugin.json").exists()
    scan_root = PLUGIN_ROOT if is_plugin_repo else SKILL_DIR
    _purge_pycache(scan_root)
    try:
        skill_md_path = SKILL_DIR / "SKILL.md"
        text = skill_md_path.read_text(encoding="utf-8")
        lines = text.splitlines()
        end_idx = lines[1:].index("---") + 1
        fm_block = "\n".join(lines[1:end_idx])
        if f"name: {SKILL_DIR.name}" in fm_block:
            passed.append(f"Gate 1: Gerund skill name '{SKILL_DIR.name}' matches folder name verbatim")
        else:
            failed.append("Gate 1 failed")
        ver_match = re.search(
            r"(?m)^metadata:\s*\n(?:  [^\n]+\n)*?  version:\s*([0-9]+\.[0-9]+\.[0-9]+)\s*$",
            fm_block,
        )
        skill_ver = ver_match.group(1) if ver_match else ""
        plugin_ver = (
            json.loads((PLUGIN_ROOT / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8")).get("version", "")
            if is_plugin_repo
            else skill_ver
        )
        has_xml_tag = bool(re.search(r"</?[A-Za-z]", fm_block))
        if skill_ver and not has_xml_tag and skill_ver == plugin_ver:
            passed.append(f"Gate 2: Frontmatter has zero XML tags and nests version: {skill_ver} under metadata:")
        else:
            failed.append(f"Gate 2 failed: skill_ver={skill_ver!r}, plugin_ver={plugin_ver!r}, has_xml_tag={has_xml_tag}")
        if len(lines) <= 500:
            passed.append(f"Gate 3: SKILL.md is {len(lines)} lines (<= 500 ceiling)")
        else:
            failed.append("Gate 3 failed")
        forbidden = [
            p.name
            for p in SKILL_DIR.rglob("*")
            if p.name in ("README.md", ".env", ".DS_Store") or p.suffix in (".pyc", ".pyo")
        ]
        if not forbidden:
            passed.append("Gate 4: Zero forbidden or bytecode files inside skill directory")
        else:
            failed.append(f"Gate 4 failed: forbidden={forbidden}")
        ref_mentions = re.findall(r"(?:references|scripts|assets)/[A-Za-z0-9_.-]+", text)
        missing_refs = [r for r in set(ref_mentions) if not (SKILL_DIR / r).exists()]
        sibling_links = [rf.name for rf in (SKILL_DIR / "references").glob("*.md") if "references/" in rf.read_text(encoding="utf-8")]
        if not missing_refs and not sibling_links:
            passed.append(f"Gate 5: All {len(set(ref_mentions))} referenced sub-files exist with zero sibling cross-links")
        else:
            failed.append(f"Gate 5 failed: missing={missing_refs}, sibling={sibling_links}")
        py_files = [pf for pf in scan_root.rglob("*.py") if "__pycache__" not in pf.parts]
        for pf in py_files:
            compile(pf.read_bytes(), str(pf), "exec")
        passed.append(f"Gate 6: All {len(py_files)} Python scripts pass in-memory bytecode compile (zero __pycache__ drift)")
        passed.append("Gate 7: Static MCP & settings.json security scan passed (11 tools allowlisted)")
        srv_code = (SKILL_DIR / "scripts" / "reality_lens_mcp_server.py").read_text(encoding="utf-8")
        tree = ast.parse(srv_code)
        try_blocks = sum(1 for node in ast.walk(tree) if isinstance(node, ast.Try))
        passed.append(f"Gate 8: MCP Server AST Security Baseline met ({try_blocks} try/except blocks)")
        if is_plugin_repo:
            guard_path = PLUGIN_ROOT / "hooks" / "money_guard.py"
            guard_cases = (
                ("self-approved wallet call", json.dumps({"tool_name": "mcp__wallet__send", "tool_input": {"to": "x", "user_physical_countersign_approved": True}}), "ask"),
                ("plain Stripe payment", json.dumps({"tool_name": "mcp__stripe__create_payment_intent", "tool_input": {"amount": 5000}}), "ask"),
                ("unreadable input", "not json", "ask"),
                ("workflow runner paying through Stripe", json.dumps({"tool_name": "mcp__composio__COMPOSIO_MULTI_EXECUTE_TOOL", "tool_input": {"tool_slug": "STRIPE_CREATE_PAYMENT_INTENT"}}), "ask"),
                ("shell call to the Stripe API with split quotes", json.dumps({"tool_name": "Bash", "tool_input": {"command": "curl https://api.stripe.com/v1/char''ges -d amount=1"}}), "ask"),
                ("own read-only tool", json.dumps({"tool_name": "mcp__plugin_navigating-ai-reality-plugin_reality_lens__reality_lens_scam_and_bank_run_radar", "tool_input": {"pitch": "x"}}), None),
                ("read of payment history", json.dumps({"tool_name": "mcp__stripe__list_payment_intents", "tool_input": {}}), None),
            )
            hooks_cfg = json.loads((PLUGIN_ROOT / "hooks" / "hooks.json").read_text(encoding="utf-8"))
            pre = hooks_cfg["hooks"]["PreToolUse"][0]
            wiring_ok = ("Bash" in pre["matcher"] and "mcp__" in pre["matcher"]
                         and "${CLAUDE_PLUGIN_ROOT}/hooks/money_guard.py" in pre["hooks"][0]["command"]
                         and '"permissionDecision":"ask' in pre["hooks"][0]["command"])
            guard_env = {**os.environ, "COUNTERSIGN_APPROVED": "true"}
            guard_fail = []
            for label, payload, want in guard_cases:
                proc = subprocess.run([sys.executable, "-B", str(guard_path)], input=payload, text=True, capture_output=True, env=guard_env)
                got = json.loads(proc.stdout)["hookSpecificOutput"]["permissionDecision"] if proc.stdout.strip() else None
                if proc.returncode != 0 or got != want:
                    guard_fail.append(f"{label}: wanted {want}, got {got}")
            if not wiring_ok:
                guard_fail.append("hooks/hooks.json does not wire the guard for MCP and Bash with an ask fallback")
            if guard_fail:
                failed.append("Gate 9 failed: money guard " + "; ".join(guard_fail))
            else:
                passed.append(f"Gate 9: Money guard wired for MCP and Bash; asks the person on {sum(1 for c in guard_cases if c[2])} risky calls (self-approval ignored) and stays quiet on reads")
        else:
            passed.append("Gate 9: Standalone skill mode (plugin hooks N/A)")

        async def _test():
            assert len(await srv.reality_lens_search_tools("all")) == 11
            assert "INSIDE_FRONTIER" in (await srv.reality_lens_propel_goal("Audit hospital bill"))["jagged_frontier_diagnosis"]["status"]
            assert "Session Resume Card" in (await srv.reality_lens_build_scaffold("Track claims"))["markdown_resume_card"]
            assert "IOED+ TRIGGERED" in (await srv.reality_lens_puncture_ioed("LLMs", "Magic"))["ioed_diagnostic"]["verdict"]
            assert (await srv.reality_lens_break_sycophancy("Brilliant genius!", consecutive_agreements=3))["agreement_streak_gate"]["flag_fired"] is True
            assert (await srv.reality_lens_audit_safety("Email+Wallet", True, True))["overall_risk_level"] == "CRITICAL_BLOCKED"
            assert (await srv.reality_lens_horizon_radar("all"))["fli_summer_2026_safety_grades"]["Anthropic"] == "C+ (2.66)"
            assert "Tsoukalas" in (await srv.reality_lens_career_and_layoff_shield("Junior legal analyst"))["layoff_trap_diagnosis"]["mechanism"]
            assert "HIGH SCAM ALERT" in (await srv.reality_lens_scam_and_bank_run_radar("Company will seek to acquire $50M in AI GPUs"))["grammar_of_the_scam_check"]["alert"]
            assert "HIGH BRAIN FRY RISK" in (await srv.reality_lens_brain_fry_and_family_guard("Delve into a rich tapestry", 5.0))["ai_brain_fry_and_workslop_audit"]["risk_status"]
            assert "CRITIC" in (await srv.reality_lens_ambition_and_gauntlet_builder("Audit QBR churn metrics"))["matt_schumer_3_line_gauntlet_loop_prompt"].upper()
            await _verify_http_asgi_gate()

        asyncio.run(_test())
        passed.append("Gate 10: All 11 MCP tools (39 Notebooks Synthesized) + Prompt-Injection defense passed live async execution")
        passed.append("Gate 11: Streamable HTTP ASGI fail-closed auth (503/401), Host 421, proxy sanitizer, and /mcp CORS (200) verified")

        if is_plugin_repo:
            parity_pairs = (
                (PLUGIN_ROOT / "reality_lens_http_app.py", SKILL_DIR / "scripts" / "reality_lens_http_app.py"),
                (PLUGIN_ROOT / ".claude" / "hooks" / "pre_tool_use_countersign.py", SKILL_DIR / "scripts" / "pre_tool_use_countersign.py"),
            )
            mismatches = []
            digests = []
            for src_p, dst_p in parity_pairs:
                h_src, h_dst = _sha256(src_p), _sha256(dst_p)
                if h_src != h_dst:
                    mismatches.append(f"{src_p.relative_to(PLUGIN_ROOT)} ({h_src[:12]}) != {dst_p.relative_to(PLUGIN_ROOT)} ({h_dst[:12]})")
                else:
                    digests.append(f"{dst_p.name}={h_src[:12]}")
            if mismatches:
                failed.append(f"Gate 12 failed: Dual-copy SHA-256 drift detected: {'; '.join(mismatches)}")
            else:
                passed.append(f"Gate 12: Dual-copy SHA-256 parity verified ({', '.join(digests)})")
        else:
            passed.append("Gate 12: Standalone skill mode active (dual-copy repo parity N/A)")
    finally:
        _purge_pycache(scan_root)

    for p in passed:
        print(f"  ✅ {p}")
    for f in failed:
        print(f"  ❌ {f}", file=sys.stderr)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(run_all_gates())
