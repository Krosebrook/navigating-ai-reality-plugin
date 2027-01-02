# AGENTS.md

Operating instructions for coding agents and PR reviewers working in `Krosebrook/navigating-ai-reality-plugin`.

## Repository Overview

- Plain-English AI reality-check plugin (`v3.0.2`), 8 citizen slash commands, 11 stateless MCP tools, optional `reality-lens-mods` plugin (`mods/reality-lens-mods`), and Streamable HTTP server (`reality_lens_http_app.py`).
- Python dependencies: `requirements.txt` (`mcp`, `fastmcp`, `pydantic`, `uvicorn[standard]`) and `requirements-dev.txt` (`pytest`).
- Key paths: `skills/navigating-ai-reality/`, `agents/`, `commands/`, `hooks/`, `mods/reality-lens-mods/`, `scripts/` (`doctor.py`, `package_plugin.sh`, `launch_mcp.py`), `tests/`, `companion-deliverables/`, `reality_lens_http_app.py`, `Dockerfile`, `render.yaml`, `.mcp.json`.

## Build and Validation Commands

Match `.github/workflows/build-and-release.yml` (Python 3.11):

```bash
python3 -m pip install -r requirements.txt -r requirements-dev.txt
PYTHONDONTWRITEBYTECODE=1 python3 -B skills/navigating-ai-reality/scripts/validate_production_plugin.py
PYTHONDONTWRITEBYTECODE=1 python3 -B -m pytest -v
python3 scripts/doctor.py
bash scripts/package_plugin.sh navigating-ai-reality-plugin-dev.zip
```

For optional mod changes (when Claude Code CLI is installed):

```bash
(cd mods/reality-lens-mods && claude plugin test)
```

## Separation of Duties

- **Coding agents**: Work on a feature/chore branch and open **draft PRs only**. Never push directly to `main` and never publish releases directly (`draft-release` in CI intentionally produces draft releases for human sign-off).
- **PR reviewers**: Read-only / comment-only. Verify security checks, fail-closed auth defaults, and test results without pushing commits.

## Do-Not-Touch Boundaries

- Do **not** overwrite `.github/workflows/build-and-release.yml` or `.mcp.json` without explicit instruction.
- Two files have two copies that must stay byte-identical (validator gate 12). Change both: `reality_lens_http_app.py` with `skills/navigating-ai-reality/scripts/reality_lens_http_app.py`, and `.claude/hooks/pre_tool_use_countersign.py` with `skills/navigating-ai-reality/scripts/pre_tool_use_countersign.py`.
- Preserve fail-closed Bearer auth, explicit CORS/`Host` allowlists in `reality_lens_http_app.py`, and the money-guard approval hook behavior in `hooks/`.
- Do **not** commit real secrets (keep `.env.example` placeholder-only).
- Committed files in `.claude/`, `agents/`, `commands/`, `hooks/`, `skills/` and `scripts/` all ship to users in the release ZIP (`scripts/package_plugin.sh` has the full list). Keep maintainer-only agents, notes and session files out of them.

## Security and Cost Baseline

- No real secrets or tokens in the repo. `REALITY_LENS_BEARER_TOKEN` comes from the environment only. The tool-signing key is read from `REALITY_LENS_HMAC_KEY`, `TOOL_SIGNING_KEY` or `REALITY_LENS_SIGNING_KEY`. With none set, the server falls back to a public default in `reality_lens_mcp_server.py`, so set one on any hosted server.
- Zero unrequested paid API keys; maintain a $0/month baseline for local testing and CI.
