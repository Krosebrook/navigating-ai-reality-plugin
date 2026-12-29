# Changelog

All notable changes to `navigating-ai-reality-plugin` (`Loxihart Beacon · Civic Compass`) are documented in this file.

## [3.0.2] - 2026-12-29

### Removed
- Links to private Google Docs and Drive files in five files (two reference files, the resume card template, the MCP server's source lists and the companion prompt pack). Each link is now the document's title marked as a private source, not linked. One link carried a Google account ID.

## [3.0.1] - 2026-12-10

### Added
- Remote Streamable HTTP ASGI entrypoint (`reality_lens_http_app.py` and `skills/navigating-ai-reality/scripts/reality_lens_http_app.py`) serving all 11 stateless MCP tools at `/mcp` with `/health` readiness probing, multi-stage non-root `Dockerfile`, and declarative `render.yaml` Blueprint ([#11](https://github.com/Krosebrook/navigating-ai-reality-plugin/pull/11)).
- 44-test `pytest` HTTP and MCP security regression suite (`tests/test_http_security.py`) and Gates 11-12 in `validate_production_plugin.py` verifying ASGI lifespan/auth/CORS/Host/proxy behavior and dual-copy SHA-256 parity ([#17](https://github.com/Krosebrook/navigating-ai-reality-plugin/pull/17)).
- Expanded 68-line `skills/navigating-ai-reality/SKILL.md` documenting Gemini 4 (`gemini-4-hydrogen`, `gemini-4-neon`, `gemini-4-carbon`) Interactions API routing, `gemini-decision-1` Decisions API (`client.decisions.create`) gate scoring, `>= 4,096`-token implicit cache eligibility, explicit `--streak` / `consecutive_agreements` invocation, single-payload scope of `pre_tool_use_countersign.py`, and `< 4.0h/day` Brain Fry threshold ([#18](https://github.com/Krosebrook/navigating-ai-reality-plugin/pull/18)).

### Security
- Enforced fail-closed ASGI startup and `503` fallback when `REALITY_LENS_BEARER_TOKEN` is unset, strict `Host` header allowlist (`421 Misdirected Request`), wildcard (`*`) rejection across `REALITY_LENS_CORS_ORIGINS` and `REALITY_LENS_FORWARDED_ALLOW_IPS`, allowlisted CORS header propagation onto `/mcp` `200` responses, and thread-safe per-worker caller-bound rate limiting ([#17](https://github.com/Krosebrook/navigating-ai-reality-plugin/pull/17)).

### Fixed
- Enabled `sys.dont_write_bytecode = True` and automatic `__pycache__` cleanup in `validate_production_plugin.py` so validation never leaves `.pyc` artifacts inside `skills/navigating-ai-reality/` ([#17](https://github.com/Krosebrook/navigating-ai-reality-plugin/pull/17)).

## [3.0.0] - 2026-11-09

### Added
- Initial 39-Notebook Full-Spectrum Citizen Edition with 11 stateless MCP 2025-11 tools, 8 slash commands (`/reality-check`, `/augment-me`, `/safety-scan`, `/explain-deep`, `/horizon-radar`, `/career-shield`, `/scam-radar`, `/brain-fry-guard`), 8 progressive-disclosure reference guides, `PreToolUse` Countersign hook (`Exit Code 2`), and 4 citizen companion deliverables.
