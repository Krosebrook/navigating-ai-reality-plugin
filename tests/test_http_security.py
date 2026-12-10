"""Release-blocking security behavior of the remote MCP server (reality_lens_http_app.py)."""
from __future__ import annotations

import asyncio
import json
from contextlib import asynccontextmanager
from pathlib import Path

import pytest

import reality_lens_http_app as http_app
import reality_lens_mcp_server as mcp_srv

ROOT = Path(__file__).resolve().parents[1]
TOKEN = "test-bearer-token-0123456789abcdef"
INIT_RPC = json.dumps(
    {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "initialize",
        "params": {"protocolVersion": "2024-11-05", "capabilities": {}, "clientInfo": {"name": "pytest", "version": "0"}},
    }
).encode()

SECURITY_ENV = (
    "REALITY_LENS_BEARER_TOKEN",
    "REALITY_LENS_CORS_ORIGINS",
    "REALITY_LENS_CORS_ORIGIN",
    "REALITY_LENS_ALLOWED_HOSTS",
    "RENDER_EXTERNAL_HOSTNAME",
    "REALITY_LENS_FORWARDED_ALLOW_IPS",
    "REALITY_LENS_HMAC_KEY",
    "TOOL_SIGNING_KEY",
    "REALITY_LENS_SIGNING_KEY",
    "REALITY_LENS_RATE_LIMIT_RPM",
    "MAX_CALLS_PER_MINUTE",
)


@pytest.fixture(autouse=True)
def clean_env(monkeypatch):
    for name in SECURITY_ENV:
        monkeypatch.delenv(name, raising=False)


async def _lifespan_start():
    inbox: asyncio.Queue = asyncio.Queue()
    outbox: asyncio.Queue = asyncio.Queue()
    task = asyncio.create_task(http_app.app({"type": "lifespan", "asgi": {"version": "3.0"}}, inbox.get, outbox.put))
    await inbox.put({"type": "lifespan.startup"})
    msg = await asyncio.wait_for(outbox.get(), timeout=5)
    return task, inbox, outbox, msg


@asynccontextmanager
async def running_app():
    task, inbox, outbox, msg = await _lifespan_start()
    assert msg["type"] == "lifespan.startup.complete", msg
    try:
        yield
    finally:
        await inbox.put({"type": "lifespan.shutdown"})
        await asyncio.wait_for(outbox.get(), timeout=5)
        await asyncio.wait_for(task, timeout=5)


async def request(path, method="POST", headers=None, body=b""):
    sent = []
    delivered = False

    async def receive():
        nonlocal delivered
        if not delivered:
            delivered = True
            return {"type": "http.request", "body": body, "more_body": False}
        await asyncio.sleep(3600)

    async def send(message):
        sent.append(message)

    scope = {
        "type": "http",
        "asgi": {"version": "3.0"},
        "http_version": "1.1",
        "method": method,
        "scheme": "http",
        "path": path,
        "raw_path": path.encode(),
        "query_string": b"",
        "root_path": "",
        "headers": [(k.encode(), v.encode()) for k, v in (headers or {}).items()],
        "client": ("127.0.0.1", 50000),
        "server": ("127.0.0.1", 8000),
    }
    await asyncio.wait_for(http_app.app(scope, receive, send), timeout=10)
    start = next(m for m in sent if m["type"] == "http.response.start")
    body_out = b"".join(m.get("body", b"") for m in sent if m["type"] == "http.response.body")
    resp_headers = {k.decode().lower(): v.decode() for k, v in start["headers"]}
    return start["status"], resp_headers, body_out


def mcp_headers(**extra):
    h = {"content-type": "application/json", "accept": "application/json, text/event-stream"}
    h.update(extra)
    return h


# ---- Auth is required by default -------------------------------------------------


def test_startup_fails_without_token():
    async def go():
        task, _, _, msg = await _lifespan_start()
        await asyncio.wait_for(task, timeout=5)
        return msg

    msg = asyncio.run(go())
    assert msg["type"] == "lifespan.startup.failed"
    assert "REALITY_LENS_BEARER_TOKEN" in msg["message"]


def test_blank_token_counts_as_unset(monkeypatch):
    monkeypatch.setenv("REALITY_LENS_BEARER_TOKEN", "   ")
    assert http_app.startup_config_errors()


def test_mcp_closed_with_503_when_token_unset():
    status, _, _ = asyncio.run(request("/mcp", headers=mcp_headers(), body=INIT_RPC))
    assert status == 503


def test_mcp_closed_even_with_a_bearer_header_when_token_unset():
    status, _, _ = asyncio.run(request("/mcp", headers=mcp_headers(authorization="Bearer anything"), body=INIT_RPC))
    assert status == 503


def test_health_stays_up_without_token_and_reports_it():
    status, _, body = asyncio.run(request("/health", method="GET"))
    data = json.loads(body)
    assert status == 200
    assert data["auth_required"] is True
    assert data["auth_configured"] is False


@pytest.mark.parametrize(
    "auth",
    [None, "Bearer ", "Bearer wrong-token", f"Basic {TOKEN}", f"Bearer {TOKEN}x"],
)
def test_mcp_rejects_missing_or_wrong_token(monkeypatch, auth):
    monkeypatch.setenv("REALITY_LENS_BEARER_TOKEN", TOKEN)
    headers = mcp_headers() if auth is None else mcp_headers(authorization=auth)
    status, resp_headers, _ = asyncio.run(request("/mcp", headers=headers, body=INIT_RPC))
    assert status == 401
    assert resp_headers["www-authenticate"].startswith("Bearer")


def test_mcp_accepts_correct_token(monkeypatch):
    monkeypatch.setenv("REALITY_LENS_BEARER_TOKEN", TOKEN)

    async def go():
        async with running_app():
            return await request("/mcp", headers=mcp_headers(authorization=f"Bearer {TOKEN}"), body=INIT_RPC)

    status, _, body = asyncio.run(go())
    assert status == 200, body
    assert b"reality_lens" in body


# ---- CORS is an explicit allowlist (including 200 /mcp responses) ----------------


def test_no_cors_headers_by_default(monkeypatch):
    monkeypatch.setenv("REALITY_LENS_BEARER_TOKEN", TOKEN)
    status, headers, _ = asyncio.run(request("/mcp", method="OPTIONS", headers={"origin": "https://evil.example"}))
    assert status == 204
    assert "access-control-allow-origin" not in headers


@pytest.mark.parametrize("var", ["REALITY_LENS_CORS_ORIGINS", "REALITY_LENS_CORS_ORIGIN"])
def test_wildcard_cors_is_ignored(monkeypatch, var):
    monkeypatch.setenv(var, "*")
    _, headers, _ = asyncio.run(request("/health", method="GET", headers={"origin": "https://evil.example"}))
    assert "access-control-allow-origin" not in headers
    assert http_app.allowed_origins() == []


def test_allowlisted_origin_is_reflected_and_others_are_not(monkeypatch):
    monkeypatch.setenv("REALITY_LENS_CORS_ORIGINS", "https://app.example.com, https://admin.example.com/")
    _, ok, _ = asyncio.run(request("/mcp", method="OPTIONS", headers={"origin": "https://admin.example.com"}))
    assert ok["access-control-allow-origin"] == "https://admin.example.com"
    assert ok["vary"] == "Origin"
    _, bad, _ = asyncio.run(request("/mcp", method="OPTIONS", headers={"origin": "https://app.example.com.evil.io"}))
    assert "access-control-allow-origin" not in bad


def test_allowlisted_origin_receives_cors_on_authenticated_mcp_response(monkeypatch):
    monkeypatch.setenv("REALITY_LENS_BEARER_TOKEN", TOKEN)
    monkeypatch.setenv("REALITY_LENS_CORS_ORIGINS", "https://app.example.com")

    async def go():
        async with running_app():
            ok = await request(
                "/mcp",
                headers=mcp_headers(authorization=f"Bearer {TOKEN}", origin="https://app.example.com"),
                body=INIT_RPC,
            )
            blocked = await request(
                "/mcp",
                headers=mcp_headers(authorization=f"Bearer {TOKEN}", origin="https://evil.example"),
                body=INIT_RPC,
            )
            return ok, blocked

    (ok_status, ok_hdrs, ok_body), (bad_status, bad_hdrs, _) = asyncio.run(go())
    assert ok_status == 200 and b"reality_lens" in ok_body
    assert ok_hdrs.get("access-control-allow-origin") == "https://app.example.com"
    assert "origin" in ok_hdrs.get("vary", "").lower()
    assert bad_status == 200
    assert "access-control-allow-origin" not in bad_hdrs
    assert "origin" in bad_hdrs.get("vary", "").lower()


# ---- Host header allowlist (DNS rebinding & Cloud Run URL normalization) ---------


@pytest.mark.parametrize("host", ["evil.example", "evil.example:8000", "localhost.evil.example"])
def test_unlisted_host_gets_421(monkeypatch, host):
    monkeypatch.setenv("REALITY_LENS_BEARER_TOKEN", TOKEN)
    headers = mcp_headers(host=host, authorization=f"Bearer {TOKEN}")
    status, _, _ = asyncio.run(request("/mcp", headers=headers, body=INIT_RPC))
    assert status == 421


@pytest.mark.parametrize("host", ["localhost:8000", "127.0.0.1", "[::1]:8000"])
def test_local_hosts_are_allowed(host):
    assert http_app.host_allowed(host)


def test_configured_render_and_cloud_run_url_hosts_are_allowed(monkeypatch):
    monkeypatch.setenv(
        "REALITY_LENS_ALLOWED_HOSTS",
        "beacon.example.com, https://reality-lens-mcp-abc123-uc.a.run.app/, *.run.app, *",
    )
    monkeypatch.setenv("RENDER_EXTERNAL_HOSTNAME", "reality-lens-mcp.onrender.com")
    assert http_app.host_allowed("Beacon.Example.com:443")
    assert http_app.host_allowed("reality-lens-mcp-abc123-uc.a.run.app")
    assert http_app.host_allowed("reality-lens-mcp.onrender.com")
    assert not http_app.host_allowed("other-service-abc123-uc.a.run.app")
    assert not http_app.host_allowed("anything.else")


def test_allowed_host_reaches_auth(monkeypatch):
    monkeypatch.setenv("REALITY_LENS_BEARER_TOKEN", TOKEN)
    monkeypatch.setenv("REALITY_LENS_ALLOWED_HOSTS", "beacon.example.com")
    status, _, _ = asyncio.run(request("/mcp", headers=mcp_headers(host="beacon.example.com"), body=INIT_RPC))
    assert status == 401


def test_health_ignores_host_for_platform_probes():
    status, _, _ = asyncio.run(request("/health", method="GET", headers={"host": "10.0.0.5:8000"}))
    assert status == 200


# ---- Forwarded headers are not trusted from everyone ------------------------------


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("", "127.0.0.1"),
        ("*", "127.0.0.1"),
        ("*, *", "127.0.0.1"),
        ("10.0.0.1,  10.0.0.2 , *", "10.0.0.1,10.0.0.2"),
        ("10.0.0.0/8", "10.0.0.0/8"),
    ],
)
def test_forwarded_allow_ips_rejects_wildcard_and_trims_spaces(monkeypatch, raw, expected):
    monkeypatch.setenv("REALITY_LENS_FORWARDED_ALLOW_IPS", raw)
    assert http_app.forwarded_allow_ips() == expected


def test_no_wildcard_or_unquoted_shell_forwarded_allow_ips_in_entrypoints():
    dockerfile_text = (ROOT / "Dockerfile").read_text()
    assert 'CMD ["python", "reality_lens_http_app.py"]' in dockerfile_text
    assert "sh -c" not in dockerfile_text
    for rel in ("Dockerfile", "reality_lens_http_app.py", "skills/navigating-ai-reality/scripts/reality_lens_http_app.py"):
        text = (ROOT / rel).read_text()
        assert "forwarded-allow-ips='*'" not in text, rel
        assert 'forwarded_allow_ips="*"' not in text, rel


def test_http_app_copies_are_identical():
    a = (ROOT / "reality_lens_http_app.py").read_bytes()
    b = (ROOT / "skills/navigating-ai-reality/scripts/reality_lens_http_app.py").read_bytes()
    assert a == b


# ---- MCP server honors Render/Docker/Plugin env-var aliases ----------------------


def test_mcp_server_honors_hmac_and_rate_limit_env_aliases(monkeypatch):
    monkeypatch.setenv("TOOL_SIGNING_KEY", "${REALITY_LENS_SIGNING_KEY}")
    assert mcp_srv.resolve_signing_secret() == "reality-lens-default-hmac-key-2026"

    monkeypatch.setenv("REALITY_LENS_HMAC_KEY", "render-generated-hmac-secret")
    assert mcp_srv.resolve_signing_secret() == "render-generated-hmac-secret"

    monkeypatch.setenv("MAX_CALLS_PER_MINUTE", "45")
    assert mcp_srv.resolve_rate_limit_rpm() == 45

    monkeypatch.setenv("REALITY_LENS_RATE_LIMIT_RPM", "12")
    assert mcp_srv.resolve_rate_limit_rpm() == 12

    limiter = mcp_srv.ToolRateLimiter()
    monkeypatch.setenv("REALITY_LENS_RATE_LIMIT_RPM", "2")
    limiter.check_rate_limit("session-a")
    limiter.check_rate_limit("session-a")
    with pytest.raises(PermissionError, match="Rate limit exceeded"):
        limiter.check_rate_limit("session-a")


# ---- Sourcery edge-case regressions (IPv6 suffix, malformed URL, empty PORT, caller rate limit) ----


@pytest.mark.parametrize(
    "bad_host",
    ["[::1]evil.example", "[::1]:notaport", "[::1]:99999", "localhost:0", "localhost:70000", "a:b:c"],
)
def test_malformed_bracketed_or_port_hosts_are_rejected(monkeypatch, bad_host):
    monkeypatch.setenv("REALITY_LENS_BEARER_TOKEN", TOKEN)
    assert not http_app.host_allowed(bad_host)
    status, _, _ = asyncio.run(
        request("/mcp", headers=mcp_headers(host=bad_host, authorization=f"Bearer {TOKEN}"), body=INIT_RPC)
    )
    assert status == 421


def test_malformed_allowed_hosts_env_does_not_raise(monkeypatch):
    monkeypatch.setenv("REALITY_LENS_ALLOWED_HOSTS", "https://[::1, [::1]evil, beacon.example.com")
    assert http_app.host_allowed("beacon.example.com")
    assert not http_app.host_allowed("evil.example")


def test_empty_port_env_falls_back_to_8000(monkeypatch):
    monkeypatch.setenv("PORT", "")
    assert http_app.resolve_port() == 8000
    monkeypatch.setenv("PORT", "  ")
    assert http_app.resolve_port() == 8000
    monkeypatch.setenv("PORT", "9090")
    assert http_app.resolve_port() == 9090


def test_session_id_rotation_cannot_bypass_caller_rate_limit(monkeypatch):
    monkeypatch.setenv("REALITY_LENS_RATE_LIMIT_RPM", "2")
    limiter = mcp_srv.ToolRateLimiter()
    tok = mcp_srv.CURRENT_CALLER_ID.set("http:caller-fixed")
    try:
        limiter.check_rate_limit("reality_lens_search_tools:session-1")
        limiter.check_rate_limit("reality_lens_search_tools:session-2")
        with pytest.raises(PermissionError, match="Rate limit exceeded \\(per-worker:"):
            limiter.check_rate_limit("reality_lens_search_tools:session-3")
    finally:
        mcp_srv.CURRENT_CALLER_ID.reset(tok)


def test_userinfo_in_allowed_hosts_url_is_stripped(monkeypatch):
    monkeypatch.setenv("REALITY_LENS_ALLOWED_HOSTS", "https://user:pw@beacon.example.com:8443/mcp")
    assert http_app.host_allowed("beacon.example.com")
    assert not http_app.host_allowed("user")
    assert not http_app.host_allowed("user@beacon.example.com")


def test_invalid_rate_limit_emits_warning_and_falls_back(monkeypatch, capsys):
    monkeypatch.setenv("REALITY_LENS_RATE_LIMIT_RPM", "0")
    assert mcp_srv.resolve_rate_limit_rpm() == 30
    err = capsys.readouterr().err
    assert "REALITY_LENS_RATE_LIMIT_RPM" in err
