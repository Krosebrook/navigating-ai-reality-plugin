# AI Reality Check

[![Build and Release](https://github.com/Krosebrook/navigating-ai-reality-plugin/actions/workflows/build-and-release.yml/badge.svg)](https://github.com/Krosebrook/navigating-ai-reality-plugin/actions/workflows/build-and-release.yml) [![Release](https://img.shields.io/github/v/release/Krosebrook/navigating-ai-reality-plugin?color=026BD2)](https://github.com/Krosebrook/navigating-ai-reality-plugin/releases) [![License: MIT](https://img.shields.io/badge/license-MIT-026BD2)](LICENSE)

A calm, grounded reality check for everyday AI use. It helps you separate what AI actually does well from hype, with zero fear-mongering, and gives you practical tools to protect your money, career, and focus.

## What this helps you do

Most AI advice swings between breathless hype and panic. This toolkit gives you eight plain-English checks you can run anytime you want a straight answer:

- Reality check (`/reality-check`): tell whether an AI answer is solid or just telling you what you want to hear (yes-man sycophancy).
- Scam check (`/scam-radar`): paste a suspicious email, text, or investment pitch to spot common manipulation patterns before you click or pay.
- Money and privacy check (`/safety-scan`): catch risky setups where an AI tool can reach both your inbox and your payment accounts.
- Career planning (`/career-shield`): sort out which parts of your job AI actually changes and where human judgment stays irreplaceable.
- Focus and burnout check (`/brain-fry-guard`): catch "AI brain fry" from spending too many hours bouncing between prompts, and trim generic filler from your writing.
- Understand a topic deeply (`/explain-deep`): test whether you truly understand an explanation or just feel like you do because it sounded smooth.
- Better prompts and workflows (`/augment-me`): turn vague requests into clear steps where you stay in control of the result.
- Timeline reality check (`/horizon-radar`): grounded look at what AI benchmarks and safety reports actually say today, minus the press-release spin.

## Is this safe and up to date?

- No tracking or hidden accounts: when you use the browser starter file, it is just plain-text instructions you upload into Claude. Nothing phones home, and no extra software is installed.
- Extra pause before money moves (optional developer plugin): if you use the full Claude Code plugin, a built-in safety check pauses and asks for your explicit approval before any connected tool can touch payments, transfers, or invoices.
- Current as of December 2026 (`v3.0.1`): built from 39 reviewed research notebooks and checked automatically on every update. You can also run a built-in claim checker to verify any statistic against its primary source.

## How to start (no coding required)

If you use Claude in your web browser or desktop app, you do not need terminal commands or servers:

1. Download the single starter file: [Download the browser starter ZIP](https://krosebrook.github.io/downloads/navigating-ai-reality-web.zip).
2. Follow the plain-English steps in the [GUI guide](access/GUI.md) or the [7-Day Claude Duet Quick-Start](https://krosebrook.github.io/duet.html).
3. Start a chat with a real question (like pasting a suspicious message or asking for a reality check on a plan).

## Under the hood (for developers)

For engineers using Claude Code, local `stdio`, or remote Streamable HTTP MCP clients (`2025-11`), full setup instructions, hooks, agents, and test commands are below. Release notes and security disclosure rules live in [CHANGELOG.md](CHANGELOG.md) and [SECURITY.md](SECURITY.md).

| Interface | Where you work | First step |
| --- | --- | --- |
| [GUI guide](access/GUI.md) | Web browser, desktop app, mobile app or IDE panel | Upload the 1-click `.zip` skill or review a claim using the written checklist. |
| [CLI guide](access/CLI.md) | Local terminal, IDE terminal or remote shell | Use Claude Code for the plugin, hooks, and optional mod. |

A configured remote HTTP MCP service runs on its server. A local stdio process runs where the host launches it. Neither transport installs the Claude Code mod or money approval hook in another client.

## 1. Connect as a Remote Streamable HTTP MCP Server (Web & IDE Clients)

This repository includes `reality_lens_http_app.py` (fail-closed Bearer auth, explicit CORS allowlist, `Host` allowlist, and proxy IP lockdown), a multi-stage non-root `Dockerfile`, and a declarative `render.yaml` Blueprint:

1. Deploy on Render: Open Render Dashboard -> New -> Blueprint, select `Krosebrook/navigating-ai-reality-plugin`, and enter a secret value for `REALITY_LENS_BEARER_TOKEN` (`RENDER_EXTERNAL_HOSTNAME` is allowlisted automatically).
2. Deploy on Cloud Run (Alternative):
   ```bash
   gcloud run deploy reality-lens-mcp --source . --port 8000 --allow-unauthenticated \
     --set-env-vars REALITY_LENS_BEARER_TOKEN=YOUR_SECRET
   gcloud run services update reality-lens-mcp \
     --update-env-vars REALITY_LENS_ALLOWED_HOSTS="$(gcloud run services describe reality-lens-mcp --format='value(status.url)')"
   ```
3. Verify Health Endpoint:
   ```bash
   curl -s https://YOUR-SERVICE-HOST/health
   ```
   Replace `YOUR-SERVICE-HOST` with the host of the service you deployed in step 1 or 2 (for example `my-reality-lens.onrender.com`). Never point this at a server you do not run: it receives your token and everything you paste.
4. Register in Any Streamable HTTP MCP Client (same `YOUR-SERVICE-HOST`):
   ```json
   {
     "mcpServers": {
       "reality_lens_remote": {
         "type": "http",
         "url": "https://YOUR-SERVICE-HOST/mcp",
         "headers": {
           "Authorization": "Bearer YOUR_REALITY_LENS_BEARER_TOKEN"
         }
       }
     }
   }
   ```


## 2. Local Claude Code CLI plugin installation (`stdio`)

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


## 3. All 8 Citizen Slash Commands & 11 Stateless MCP Tools (`v3.0.1`, plus `/doctor`)

| Slash Command | MCP Tool | Purpose |
| :--- | :--- | :--- |
| `/reality-check` | `reality_lens_propel_goal` / `reality_lens_break_sycophancy` | Jagged Frontier (+40% vs -19pp), RLVR verification loop, and 3-agreement sycophancy guard |
| `/augment-me` | `reality_lens_ambition_and_gauntlet_builder` / `reality_lens_build_scaffold` | Felix Rieseberg's 4 Ambition axes, 3-line Generator-Critic-Verifier Gauntlet Loop, and Extended Mind Resume Card |
| `/safety-scan` | `reality_lens_audit_safety` | Flags un-airgapped Email/Inbox + Payment/Wallet workflows, fintech custody traps, and 1,200-agent Swarm exposure. The plugin's money guard hook (below) makes Claude Code ask you before any tool call that looks like it moves money |
| `/explain-deep` | `reality_lens_puncture_ioed` | 4-step IOED+ Puncture Protocol (Rozenblit & Keil 2002; Vitriol & Marsh 2018) |
| `/horizon-radar` | `reality_lens_horizon_radar` | 2026-2030 AGI timelines, FLI Safety Grades (best `C+`), METR ~7-month doubling, and MIT's 12 Paths |
| `/career-shield` | `reality_lens_career_and_layoff_shield` | Wharton AI Layoff Trap defense (Tsoukalas 2026) and 85% labor-to-compute compression playbook |
| `/scam-radar` | `reality_lens_scam_and_bank_run_radar` | SEC Form 8-K vs 10-K Grammar of the Scam detector and AI Bank Run liquidity air-gap |
| `/brain-fry-guard` | `reality_lens_brain_fry_and_family_guard` | BCG/HBR AI Brain Fry guard (`>= 4.0h/day` high-risk threshold, +39% major error rate), workslop phrase check, and Vivienne Ming's Nemesis Prompt |


## 3a. Safety, Self-Check, Agents and Voices

These parts load automatically when the plugin is installed in Claude Code (terminal, Desktop Code tab).

Money guard (hook): Before any tool call that looks like it moves money (payment, transfer, wallet, checkout, invoice, refund, a write to a payment service, a workflow or browser action whose details mention payment, or a shell command that reaches a payment API), Claude Code stops and asks you. Only you can approve it: a flag the model writes into the call, or an environment variable, is ignored. If the hook cannot read a call, or Python is missing, it asks rather than letting it through. It judges one call at a time and a shell command can always hide what it does, so treat it as a second check, not a vault: keep payment keys out of an agent's reach too. Code: `hooks/money_guard.py`.

`/navigating-ai-reality-plugin:doctor` (self-check and repair): Checks Python, the manifests and files, the server packages, and that the MCP server answers with all 11 tools. If the packages are missing it offers, after you say yes, to build a private Python environment inside the plugin's own data folder and install them there. It changes nothing else. A quiet version runs at session start and speaks up only when something is broken. The MCP server now starts through `scripts/launch_mcp.py`, which uses that private environment when present and stops with a clear message, instead of serving no tools, when packages are missing.

Agents: Invoke with `@agent-navigating-ai-reality-plugin:<name>` or let Claude pick them:

| Agent | What it does |
| :--- | :--- |
| `claim-checker` | Checks one headline or statistic against its primary source; answers true, misleading or unsupported, with source and date |
| `scam-screener` | Reads a pasted message or offer, quotes the scam patterns it finds, looks the company up, gives a plain verdict. Never contacts anyone |
| `devils-advocate` | Independent critic that sees only the plan it is handed and makes the strongest honest case against it |
| `content-verifier` | Maintainer tool: re-checks the claims in `references/` against primary sources and returns a dated corrections report for review. Never edits the files |

Voices (output styles): Pick one with `/output-style`: *Cranky old man* (blunt, skeptical, allergic to hype), *Kitchen-table explainer* (patient and simple, for people new to AI), *Auditor* (terse, every claim tagged sourced or generated). Voices change attitude and wording only; facts, sources and safety warnings stay the same.

Releases need a person: `scripts/attach_github_release_v3.sh` and the tag workflow only create or update a *draft* release. Publishing happens when a person reviews the draft and presses Publish in GitHub, or reruns the script with `PUBLISH=1`, which also refuses to publish a draft holding unexpected files.


## 3b. Optional Mods (Claude Code only)

`reality-lens-mods` is a separate, opt-in plugin in this same marketplace. Mods run only in Claude Code in the terminal, the Desktop Code tab and Cowork; claude.ai chat ignores them. Install it after the main plugin:

```
/plugin install reality-lens-mods@navigating-ai-reality
```

- Status band above the prompt: agreements in a row (out of 3), AI time today against the 4-hour Brain Fry line, and how many sourced and generated claims Claude has made this session.
- Agreement alert and Challenge Pass: on the third reply in a row that is only an agreement ("yes", "ok", "sounds good", a thumbs-up), with no question or pushback, a toast appears and Claude is asked to give the strongest honest case against the current direction before it carries on.
- Scam alert: when you paste a message with classic scam signs (gift cards, wire or crypto payment, a recovery phrase, remote access apps, "verify your account", pressure to act fast, guaranteed returns), a toast names the signs and points you to `/scam-radar`.
- 4-hour toast: once a day, when your active AI time passes 4 hours. Gaps over 5 minutes count as breaks, except while Claude is still answering. Two sessions open at the same time each add their own time, so the total can run high.
- `/claims` panel: every line Claude tagged `[SOURCED]` or `[GENERATED]` this session, newest first, with https source links. Clear and Close buttons.

Nothing leaves your computer and no model is called. Claim text stays in the session only; the one thing saved to disk is today's time total. Tests: `cd mods/reality-lens-mods && claude plugin test`.


## 4. Run the 12-Gate Deterministic Validator & Security Test Suite

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -B skills/navigating-ai-reality/scripts/validate_production_plugin.py
pip install -r requirements-dev.txt
PYTHONDONTWRITEBYTECODE=1 python3 -B -m pytest -v
```

## License

MIT - Copyright (c) 2026 Kyle (`@Krosebrook`)
