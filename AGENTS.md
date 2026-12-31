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

- Do **not** overwrite `.github/workflows/build-and-release.yml` or `.mcp.json`.
- Preserve fail-closed Bearer auth, explicit CORS/`Host` allowlists in `reality_lens_http_app.py`, and the money-guard approval hook behavior in `hooks/`.
- Do **not** commit real secrets (keep `.env.example` placeholder-only).

## Security and Cost Baseline

- Zero hardcoded secrets, tokens, or signing keys (`REALITY_LENS_SIGNING_KEY`, `REALITY_LENS_BEARER_TOKEN` come from environment only).
- Zero unrequested paid API keys; maintain a $0/month baseline for local testing and CI.
