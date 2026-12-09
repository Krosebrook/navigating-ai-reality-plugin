# Loxihart Beacon · Civic Compass

> **Loxihart Suite:** `Loxihart Beacon` (`loxihart-beacon`) · **Architectural Role:** Civic Compass · **Lexicon:** *Beacon*
> **Purpose:** Production Claude plugin, stateless MCP 2025.11 server, deterministic hooks, and citizen safety suite.

Production-grade **Claude Code Plugin**, **AgentSkill**, and **11-Tool Stateless MCP Server** (supporting both **Local `stdio`** and **Remote `Streamable HTTP`**) synthesized from 39 research notebooks to close the public AI capability-awareness gap while defending against cognitive, financial, career, and cyber threats.

---

## 1. Connect as a Remote Streamable HTTP MCP Server (Web & IDE Clients)

This repository includes `reality_lens_http_app.py` (fail-closed Bearer auth, explicit CORS allowlist, `Host` allowlist, and proxy IP lockdown), a multi-stage non-root `Dockerfile`, and a declarative `render.yaml` Blueprint:

1. **Deploy on Render**: Open **Render Dashboard -> New -> Blueprint**, select `Krosebrook/navigating-ai-reality-plugin`, and enter a secret value for `REALITY_LENS_BEARER_TOKEN` (`RENDER_EXTERNAL_HOSTNAME` is allowlisted automatically).
2. **Deploy on Cloud Run (Alternative)**:
   ```bash
   gcloud run deploy reality-lens-mcp --source . --port 8000 --allow-unauthenticated \
     --set-env-vars REALITY_LENS_BEARER_TOKEN=YOUR_SECRET
   gcloud run services update reality-lens-mcp \
     --update-env-vars REALITY_LENS_ALLOWED_HOSTS="$(gcloud run services describe reality-lens-mcp --format='value(status.url)')"
   ```
3. **Verify Health Endpoint**:
   ```bash
   curl -s https://reality-lens-mcp.onrender.com/health
   ```
4. **Register in Any Streamable HTTP MCP Client**:
   ```json
   {
     "mcpServers": {
       "reality_lens_remote": {
         "type": "http",
         "url": "https://reality-lens-mcp.onrender.com/mcp",
         "headers": {
           "Authorization": "Bearer YOUR_REALITY_LENS_BEARER_TOKEN"
         }
       }
     }
   }
   ```

---

## 2. Local Claude Code Plugin Installation (`stdio`)

Install from this repo's own marketplace (Claude Code 2.1.275 or later):

```
/plugin marketplace add Krosebrook/navigating-ai-reality-plugin
/plugin install navigating-ai-reality-plugin@navigating-ai-reality
```

Or clone and run the installer:

```bash
git clone https://github.com/Krosebrook/navigating-ai-reality-plugin.git
cd navigating-ai-reality-plugin
./install.sh
```

---

## 3. All 8 Citizen Slash Commands & 11 Stateless MCP Tools (`v3.0.1`)

| Slash Command | MCP Tool | Purpose |
| :--- | :--- | :--- |
| `/reality-check` | `reality_lens_propel_goal` / `reality_lens_break_sycophancy` | Jagged Frontier (+40% vs -19pp), RLVR verification loop, and 3-agreement sycophancy guard |
| `/augment-me` | `reality_lens_ambition_and_gauntlet_builder` / `reality_lens_build_scaffold` | Felix Rieseberg's 4 Ambition axes, 3-line Generator-Critic-Verifier Gauntlet Loop, and Extended Mind Resume Card |
| `/safety-scan` | `reality_lens_audit_safety` | Flags un-airgapped Email/Inbox + Payment/Wallet workflows (single-payload `Exit Code 2` hook + caller-supplied Countersign approval flag, unverified in-hook; enforce out-of-band approval and runtime capability isolation separately), fintech custody traps, and 1,200-agent Swarm exposure |
| `/explain-deep` | `reality_lens_puncture_ioed` | 4-step IOED+ Puncture Protocol (Rozenblit & Keil 2002; Vitriol & Marsh 2018) |
| `/horizon-radar` | `reality_lens_horizon_radar` | 2026-2030 AGI timelines, FLI Safety Grades (best `C+`), METR ~7-month doubling, and MIT's 12 Paths |
| `/career-shield` | `reality_lens_career_and_layoff_shield` | Wharton AI Layoff Trap defense (Tsoukalas 2026) and 85% labor-to-compute compression playbook |
| `/scam-radar` | `reality_lens_scam_and_bank_run_radar` | SEC Form 8-K vs 10-K Grammar of the Scam detector and AI Bank Run liquidity air-gap |
| `/brain-fry-guard` | `reality_lens_brain_fry_and_family_guard` | BCG/HBR AI Brain Fry guard (`>= 4.0h/day` high-risk threshold, +39% major error rate), workslop phrase check, and Vivienne Ming's Nemesis Prompt |

---

## 4. Run the 12-Gate Deterministic Validator & Security Test Suite

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -B skills/navigating-ai-reality/scripts/validate_production_plugin.py
pip install -r requirements-dev.txt
PYTHONDONTWRITEBYTECODE=1 python3 -B -m pytest -v
```

## License

MIT - Copyright (c) 2026 Kyle Rosebrook (`Krosebrook`)
