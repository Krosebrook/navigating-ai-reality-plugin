# CLAUDE.md

See [AGENTS.md](AGENTS.md) for full repository rules, layout, and separation of duties.

## Quick Verification

Run before opening a draft PR (matching `.github/workflows/build-and-release.yml` and `README.md`):

```bash
python3 -m pip install -r requirements.txt -r requirements-dev.txt
PYTHONDONTWRITEBYTECODE=1 python3 -B skills/navigating-ai-reality/scripts/validate_production_plugin.py
PYTHONDONTWRITEBYTECODE=1 python3 -B -m pytest -v
python3 scripts/doctor.py
```

## Working Rules

- Work on a branch and open **draft PRs only**; never push directly to `main`.
- PR reviewers are read/comment-only.
- Do not modify `.github/workflows/build-and-release.yml` or `.mcp.json` without explicit instruction.
- No hardcoded secrets, no unrequested paid API keys, $0/month baseline.
