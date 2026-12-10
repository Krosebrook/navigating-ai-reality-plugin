#!/usr/bin/env python3
"""
Reality Lens v3.0.1 — Remote Streamable HTTP ASGI Entrypoint
============================================================
Exposes all 11 Reality Lens MCP tools over MCP Streamable HTTP at `/mcp`
with a `<2s` `/health` probe.

Security posture (fail closed):
- `REALITY_LENS_BEARER_TOKEN` is required. Without it the server refuses to start
  (ASGI lifespan startup fails) and every non-health route answers 503.
- CORS is off unless `REALITY_LENS_CORS_ORIGINS` lists exact origins (comma separated).
  A wildcard `*` is ignored, and allowlisted CORS headers are applied to `/mcp` responses.
- The Host header must be localhost, `RENDER_EXTERNAL_HOSTNAME`, or a name/URL listed in
  `REALITY_LENS_ALLOWED_HOSTS` (comma separated). Anything else gets 421.
- Forwarded headers are trusted only from `REALITY_LENS_FORWARDED_ALLOW_IPS`
  (default 127.0.0.1), never from `*`.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import sys
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urlsplit

# Ensure reality_lens_mcp_server is importable from repo root OR standalone skill scripts/
HERE = Path(__file__).resolve().parent
for _cand in (HERE, HERE / "skills" / "navigating-ai-reality" / "scripts"):
    if (_cand / "reality_lens_mcp_server.py").exists() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))

import reality_lens_mcp_server as srv  # noqa: E402

_LOCAL_HOSTS = ("localhost", "127.0.0.1", "[::1]")
_HEALTH_PATHS = ("/", "/health", "/api/health")


def _env_list(*names: str) -> list[str]:
    """Merge comma-separated env vars into one de-duplicated list, dropping blanks."""
    items: list[str] = []
    for name in names:
        for part in os.environ.get(name, "").split(","):
            value = part.strip()
            if value and value not in items:
                items.append(value)
    return items


def bearer_token() -> str:
    return os.environ.get("REALITY_LENS_BEARER_TOKEN", "").strip()


def resolve_port() -> int:
    """Resolve listening TCP port, falling back to 8000 when PORT is unset or empty."""
    raw = (os.environ.get("PORT") or "").strip()
    return int(raw) if raw else 8000


def allowed_origins() -> list[str]:
    """Exact origins allowed for CORS. `*` is never honored."""
    return [o.rstrip("/") for o in _env_list("REALITY_LENS_CORS_ORIGINS", "REALITY_LENS_CORS_ORIGIN") if o != "*"]


def _valid_port_suffix(port_str: str) -> bool:
    if not port_str.isdigit():
        return False
    port_num = int(port_str)
    return 1 <= port_num <= 65535


def _parse_host_authority(authority: str) -> str:
    """Extract validated lowercase hostname (without port), or '' if malformed/wildcarded."""
    host = authority.strip().lower()
    if not host or "*" in host or "@" in host or any(ch.isspace() for ch in host):
        return ""
    if host.startswith("["):
        end_idx = host.find("]")
        if end_idx <= 1:
            return ""
        addr = host[: end_idx + 1]
        rest = host[end_idx + 1 :]
        if rest:
            if not rest.startswith(":") or not _valid_port_suffix(rest[1:]):
                return ""
        return addr
    if "]" in host:
        return ""
    if ":" in host:
        if host.count(":") != 1:
            return ""
        name, port_part = host.rsplit(":", 1)
        if not name or not _valid_port_suffix(port_part):
            return ""
        return name
    return host


def _normalize_host_entry(raw: str) -> str:
    """Extract lowercase hostname from a configured hostname or URL while rejecting wildcards/malformed values."""
    val = raw.strip().lower()
    if not val or "*" in val:
        return ""
    if "://" in val:
        try:
            authority = (urlsplit(val).netloc or "").strip().lower()
        except ValueError:
            return ""
        if "@" in authority:
            authority = authority.rsplit("@", 1)[-1]
    else:
        authority = val.split("/", 1)[0].strip()
    return _parse_host_authority(authority)


def allowed_hosts() -> list[str]:
    """Host names (no port) allowed in the Host header. `*` is never honored."""
    configured: list[str] = []
    for item in _env_list("REALITY_LENS_ALLOWED_HOSTS", "RENDER_EXTERNAL_HOSTNAME"):
        norm = _normalize_host_entry(item)
        if norm and norm not in configured and norm not in _LOCAL_HOSTS:
            configured.append(norm)
    return [*_LOCAL_HOSTS, *configured]


def host_allowed(host_header: str) -> bool:
    if not host_header:
        # HTTP/1.0 or in-process callers; browsers (the DNS rebinding vector) always send Host.
        return True
    parsed = _parse_host_authority(host_header)
    if not parsed:
        return False
    return parsed in allowed_hosts()


def forwarded_allow_ips() -> str:
    """Comma-separated proxy IPs/CIDRs trusted for X-Forwarded-* headers. `*` is never honored."""
    ips = [ip for ip in _env_list("REALITY_LENS_FORWARDED_ALLOW_IPS") if ip != "*" and "*" not in ip]
    return ",".join(ips) if ips else "127.0.0.1"


def startup_config_errors() -> list[str]:
    errors = []
    if not bearer_token():
        errors.append("REALITY_LENS_BEARER_TOKEN is not set; refusing to serve /mcp without authentication.")
    return errors


def _build_inner_mcp_asgi_app() -> Any:
    """Build the underlying Streamable HTTP ASGI app across FastMCP v2/v3 & MCP SDK."""
    sdk = getattr(srv.mcp, "_sdk", None)
    if sdk is not None:
        # The SDK's localhost-only Host lock is replaced by the allowlist in `app` below,
        # which also covers the deployed hostname.
        settings = getattr(sdk, "settings", None)
        if settings is not None:
            if hasattr(settings, "stateless_http"):
                settings.stateless_http = True
            if hasattr(settings, "host"):
                settings.host = "0.0.0.0"
            transport_sec = getattr(settings, "transport_security", None)
            if transport_sec is not None and hasattr(transport_sec, "enable_dns_rebinding_protection"):
                transport_sec.enable_dns_rebinding_protection = False

        # FastMCP 2.3+ / 3.x canonical ASGI factory
        if hasattr(sdk, "http_app"):
            try:
                return sdk.http_app(path="/mcp", stateless_http=True, transport="streamable-http")
            except TypeError:
                return sdk.http_app(path="/mcp")

        # Official `mcp.server.fastmcp` Python SDK ASGI factory
        if hasattr(sdk, "streamable_http_app"):
            return sdk.streamable_http_app()

    # Deterministic JSON-RPC 2.0 Streamable HTTP fallback if neither SDK HTTP helper is installed
    async def _minimal_jsonrpc_mcp_app(scope: dict[str, Any], receive: Callable, send: Callable) -> None:
        if scope["type"] == "lifespan":
            while True:
                msg = await receive()
                if msg["type"] == "lifespan.startup":
                    await send({"type": "lifespan.startup.complete"})
                elif msg["type"] == "lifespan.shutdown":
                    await send({"type": "lifespan.shutdown.complete"})
                    return
        if scope["type"] != "http":
            return
        body = b""
        while True:
            msg = await receive()
            body += msg.get("body", b"")
            if not msg.get("more_body", False):
                break
        try:
            req = json.loads(body.decode("utf-8") or "{}")
            req_id = req.get("id")
            method = req.get("method", "")
            params = req.get("params") or {}
            if method == "initialize":
                result = {
                    "protocolVersion": "2025-11-25",
                    "capabilities": {"tools": {}, "resources": {}},
                    "serverInfo": {"name": "reality_lens", "version": "3.0.1"},
                }
            elif method == "tools/list":
                result = {
                    "tools": [
                        {
                            "name": name,
                            "description": f"{meta['plain_name']} — {meta['summary']}",
                            "inputSchema": {"type": "object", "additionalProperties": True},
                        }
                        for name, meta in srv.TOOL_CATALOG.items()
                    ]
                }
            elif method == "tools/call":
                t_name = params.get("name", "")
                t_args = params.get("arguments") or {}
                out = await srv.mcp.call_tool(t_name, **t_args)
                result = {"content": [{"type": "text", "text": json.dumps(out, indent=2)}], "isError": False}
            else:
                result = {"status": "ok", "method": method}
            payload = json.dumps({"jsonrpc": "2.0", "id": req_id, "result": result}).encode("utf-8")
            status = 200
        except Exception as exc:
            payload = json.dumps(
                {"jsonrpc": "2.0", "id": None, "error": {"code": -32000, "message": str(exc)}}
            ).encode("utf-8")
            status = 400

        await send(
            {
                "type": "http.response.start",
                "status": status,
                "headers": [(b"content-type", b"application/json")],
            }
        )
        await send({"type": "http.response.body", "body": payload})

    return _minimal_jsonrpc_mcp_app


_inner_app = _build_inner_mcp_asgi_app()


def _cors_headers(origin: str) -> list[tuple[bytes, bytes]]:
    headers = [(b"vary", b"Origin")]
    if origin and origin.rstrip("/") in allowed_origins():
        headers += [
            (b"access-control-allow-origin", origin.encode("latin1")),
            (b"access-control-allow-headers", b"authorization, content-type, mcp-session-id, mcp-protocol-version"),
            (b"access-control-allow-methods", b"GET, POST, DELETE, OPTIONS"),
        ]
    return headers


def _wrap_send_with_cors(send: Callable, origin: str) -> Callable:
    """Attach allowlisted CORS and Vary: Origin headers to inner ASGI HTTP responses."""
    cors = _cors_headers(origin)

    async def _wrapped(message: dict[str, Any]) -> None:
        if message.get("type") == "http.response.start":
            existing: list[tuple[bytes, bytes]] = list(message.get("headers", []))
            existing_names = {k.decode("latin1").lower() for k, _ in existing}
            extra: list[tuple[bytes, bytes]] = []
            for hk, hv in cors:
                hname = hk.decode("latin1").lower()
                if hname == "vary" and "vary" in existing_names:
                    merged: list[tuple[bytes, bytes]] = []
                    for ek, ev in existing:
                        if ek.decode("latin1").lower() == "vary":
                            parts = [p.strip() for p in ev.decode("latin1").split(",") if p.strip()]
                            if not any(p.lower() == "origin" for p in parts):
                                parts.append("Origin")
                            merged.append((ek, ", ".join(parts).encode("latin1")))
                        else:
                            merged.append((ek, ev))
                    existing = merged
                elif hname not in existing_names:
                    extra.append((hk, hv))
            message = {**message, "headers": existing + extra}
        await send(message)

    return _wrapped


async def _send_json(
    send: Callable,
    status: int,
    data: dict[str, Any],
    extra_headers: list[tuple[bytes, bytes]] | None = None,
    origin: str = "",
) -> None:
    raw = json.dumps(data).encode("utf-8")
    headers = [(b"content-type", b"application/json"), *_cors_headers(origin)]
    if extra_headers:
        headers.extend(extra_headers)
    await send({"type": "http.response.start", "status": status, "headers": headers})
    await send({"type": "http.response.body", "body": raw})


async def app(scope: dict[str, Any], receive: Callable, send: Callable) -> None:
    """Production ASGI middleware wrapping `/health`, CORS preflight, Host allowlist, Bearer auth, and `/mcp`."""
    if scope["type"] == "lifespan":
        errors = startup_config_errors()
        if errors:
            message = await receive()
            if message["type"] == "lifespan.startup":
                await send({"type": "lifespan.startup.failed", "message": " ".join(errors)})
            return
        if hasattr(_inner_app, "__call__"):
            try:
                await _inner_app(scope, receive, send)
                return
            except Exception:
                pass
        while True:
            message = await receive()
            if message["type"] == "lifespan.startup":
                await send({"type": "lifespan.startup.complete"})
            elif message["type"] == "lifespan.shutdown":
                await send({"type": "lifespan.shutdown.complete"})
                return

    if scope["type"] != "http":
        await _inner_app(scope, receive, send)
        return

    path: str = scope.get("path", "/")
    method: str = scope.get("method", "GET").upper()
    headers_dict = {k.decode("latin1").lower(): v.decode("latin1") for k, v in scope.get("headers", [])}
    origin = headers_dict.get("origin", "")

    if path not in _HEALTH_PATHS and not host_allowed(headers_dict.get("host", "")):
        await _send_json(
            send,
            421,
            {"error": "Misdirected Request", "hint": "Host is not in REALITY_LENS_ALLOWED_HOSTS"},
            origin=origin,
        )
        return

    if method == "OPTIONS":
        await _send_json(send, 204, {}, origin=origin)
        return

    if path in _HEALTH_PATHS:
        await _send_json(
            send,
            200,
            {
                "status": "ok",
                "service": "reality_lens",
                "version": "3.0.1",
                "transport": "streamable-http",
                "mcp_endpoint": "/mcp",
                "tools_registered": len(srv.TOOL_CATALOG),
                "notebooks_synthesized": 39,
                "auth_required": True,
                "auth_configured": bool(bearer_token()),
            },
            origin=origin,
        )
        return

    expected_token = bearer_token()
    if not expected_token:
        await _send_json(
            send,
            503,
            {"error": "Service Unavailable", "hint": "Server has no REALITY_LENS_BEARER_TOKEN; /mcp stays closed"},
            origin=origin,
        )
        return

    auth_header = headers_dict.get("authorization", "")
    provided = auth_header[7:].strip() if auth_header.lower().startswith("bearer ") else ""
    if not provided or not hmac.compare_digest(provided.encode("utf-8"), expected_token.encode("utf-8")):
        await _send_json(
            send,
            401,
            {"error": "Unauthorized", "hint": "Pass Authorization: Bearer <REALITY_LENS_BEARER_TOKEN>"},
            extra_headers=[(b"www-authenticate", b'Bearer realm="reality_lens_mcp"')],
            origin=origin,
        )
        return

    if path == "/mcp":
        routes = getattr(getattr(_inner_app, "router", None), "routes", [])
        if any(type(r).__name__ == "Mount" and getattr(r, "path", "") == "/mcp" for r in routes):
            scope = {**scope, "path": "/mcp/", "raw_path": b"/mcp/"}

    client_host = (scope.get("client") or ("unknown", 0))[0]
    caller_digest = hashlib.sha256(f"{provided}:{client_host}".encode("utf-8")).hexdigest()[:16]
    caller_tok = srv.CURRENT_CALLER_ID.set(f"http:{caller_digest}")
    try:
        await _inner_app(scope, receive, _wrap_send_with_cors(send, origin))
    finally:
        srv.CURRENT_CALLER_ID.reset(caller_tok)


if __name__ == "__main__":
    import uvicorn

    _errors = startup_config_errors()
    if _errors:
        sys.exit("reality_lens_http_app: " + " ".join(_errors))

    port = resolve_port()
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=port,
        proxy_headers=True,
        forwarded_allow_ips=forwarded_allow_ips(),
    )
