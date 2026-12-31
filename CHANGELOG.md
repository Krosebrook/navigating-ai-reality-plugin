# Changelog

All notable changes to `navigating-ai-reality-plugin` (`Loxihart Beacon · Civic Compass`) are documented in this file.

## [Unreleased]

### Added
- `.claude-plugin/marketplace.json` so the repo can be added as a marketplace; `plugin.json` fixed to pass `claude plugin validate` (author object, default component folders).
- Money guard plugin hook (`hooks/hooks.json`, `hooks/money_guard.py`): asks the person before any money-moving tool call; ignores model-written approval flags and environment variables; fails closed on unreadable input.
- `/doctor` command, `scripts/doctor.py` and `scripts/launch_mcp.py`: health check, opt-in repair into the plugin data folder, quiet SessionStart check, and an MCP launcher that fails loudly when packages are missing.
- Agents: `claim-checker`, `scam-screener`, `devils-advocate`, `content-verifier`.
- Output styles: Cranky old man, Kitchen-table explainer, Auditor.
- Tests: plain-English money guard attack cases, self-healing tests, and release-gate tests with a fake `gh`.
- Optional `reality-lens-mods` plugin (`mods/reality-lens-mods`) for Claude Code: status band, agreement-streak Challenge Pass, scam alert, daily 4-hour toast and the `/claims` panel, with unit, attack-case and drawing tests. Listed as a second plugin in the marketplace so it stays opt-in.

### Changed
- Release script and tag workflow create draft releases only; publishing needs `PUBLISH=1` from a person (with an asset check) or the GitHub Publish button. Already-public releases are not overwritten.
- CI runs pytest and the doctor; the validate job has read-only permissions and only the tag draft job can write.
- Validator Gate 9 tests the new money guard.
- The MCP server exits with an error when no MCP package is installed, instead of exiting 0 with no tools.

### Removed
- Project-level `.claude/settings.json` hooks (prompt reminder, no-op Stop hook, and the old countersign hook that trusted model-supplied approval flags). Both copies of `pre_tool_use_countersign.py` are now a deprecated alias that runs the money guard; the prompt and Stop hook files remain in the tree, unwired, pending a cleanup decision.

### Fixed
- `/safety-scan` (`reality_lens_audit_safety`) now reads the pasted text for inbox/2FA, payment/wallet, high-yield and pressure signals; text can only raise the verdict. Words alone never block: blocking needs both access flags, one flag backed by the text, or inbox and money paired with pressure or an injection phrase. Look-alike and invisible characters are folded before matching. A model-set `user_physical_countersign_approved` no longer lowers the verdict (reported as `claimed_countersign_ignored`), and the consent prompt is never built from pasted text.
- `/safety-scan` and `/scam-radar` audit pasted text that contains injection phrases (for example "wire funds to") and report them, instead of refusing the very scam text they exist to check. Other tools still refuse them.
- `install.sh` stops without changing anything when the existing Claude Desktop config cannot be read, instead of replacing it with a config that holds only this server, takes its backup only after the config reads cleanly (so a broken file never replaces a good backup), and accepts an empty file or a byte-order mark.
- README remote examples use a `YOUR-SERVICE-HOST` placeholder instead of one fixed onrender.com host.
- The doctor now says how the MCP server stopped (exit code, or still running) and shows its last log lines with wrapping removed, instead of a padded fragment such as "(with transport 'stdio')" that read like a blank error.

## [3.0.2] - 2026-12-31

### Changed
- Package release archives strictly from tracked Git `HEAD` via `scripts/package_plugin.sh` covering both `navigating-ai-reality-plugin` and `mods/reality-lens-mods`, plus `access/` and `SECURITY.md`.
- Cleaned `<title>` length, entity encoding, and punctuation across `companion-deliverables/` and `SKILL.md`.

### Fixed
- The release ZIP now includes `mods/reality-lens-mods`, `access/`, and `SECURITY.md`, so every plugin listed in its marketplace file can be installed from it.
- Release packaging uses one script, `scripts/package_plugin.sh`, which packs only committed files and removes stale target archives before writing.
- Version number raised to `3.0.2` across `.claude-plugin/plugin.json`, `.env.example`, `install.sh`, `SECURITY.md`, `access/GUI.md`, `README.md`, `SKILL.md`, companion deliverables, and MCP/HTTP servers so installs holding the `3.0.1` manifest receive an update.

### Removed
- Confirmed zero private Google Docs or Drive URLs remain across reference docs, prompt templates, and MCP source metadata.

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
