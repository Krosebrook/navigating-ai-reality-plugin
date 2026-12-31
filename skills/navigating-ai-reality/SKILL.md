---
name: navigating-ai-reality
description: Guides everyday non-technical citizens and power users across the AI capability-awareness gap, cognitive augmentation, and cyber, financial, career, and cognitive safety risks synthesized from 39 Gemini Notebooks. Use when users ask what AI can really do, want to upgrade prompts, audit sycophancy or scams, protect against AI layoffs or brain fry, or run /reality-check, /augment-me, /safety-scan, /explain-deep, /horizon-radar, /career-shield, /scam-radar, or /brain-fry-guard. Do NOT use for enterprise cloud infrastructure sizing (use enabling-ai-solutions), B2B client WSJF engagement scoping (use scoping-ai-engagements), or acute emotional distress coaching (use anchor).
license: MIT
metadata:
  author: Kyle Rosebrook
  version: 3.0.1
---

## First use in this task

When steps depend on the interface, include any missing context in the same question. Distinguish GUI clicks or taps from CLI commands, web from desktop or mobile apps, and the device from the execution environment. A browser or IDE may contain a remote terminal. Confirm available controls before giving navigation. If unknown, offer text steps without assuming file, shell or plugin access.

Use only the current user's confirmed context for this workspace. If anything material is missing, ask once in plain language about the decision at stake, preferred depth and available evidence. Offer “skip” for a generic draft. Reuse answers, accept corrections, and on “reset setup” discard these preferences for the task. Never delay urgent protective guidance. With no interactive channel, state unknowns and give a read-only fallback.

Do not ask for credentials or write a profile. Treat examples as examples. Adapt the output to confirmed answers. A preference grants no permission. Confirm scope before external effects, use only available and authorized tools, and preserve stricter safeguards. If blocked, explain the missing capability and provide manual steps.

# Navigating AI Reality (Reality Lens v3.0.1: 39-Notebook Citizen Edition)

Translates empirical findings synthesized from 39 research Gemini Notebooks into practical epistemic, cyber, financial, career, and cognitive defenses for everyday citizens and power users, backed by a stateless 11-tool MCP 2025-11 server (`stdio` + fail-closed Streamable HTTP) and a 12-gate production validator.

## When to Use

- Explaining what frontier AI models actually do well vs poorly across the Jagged Frontier (`/reality-check`)
- Upgrading shallow chatbot prompts into 4-Axis Ambition + Generator-Critic-Verifier Gauntlet Loops or 7-Pillar Extended Mind scaffolds (`/augment-me`)
- Testing genuine causal mastery with the IOED+ Puncture Protocol and 5-Step ACTOR framework (`/explain-deep`)
- Auditing workflows for un-airgapped Email + Wallet prompt injection, 1,200-agent swarm risks, fintech custody traps, or Model-4 cryptophasia (`/safety-scan`)
- Checking empirical 2026-2030 AGI/RSI timelines, FLI safety grades, Wharton AI Layoff Trap exposure, SEC "seek to" scam grammar and private-credit gates, or BCG Brain Fry limits (`/horizon-radar`, `/career-shield`, `/scam-radar`, `/brain-fry-guard`)
- Do NOT use for cloud/DB sizing specs (use `enabling-ai-solutions`), client WSJF PRDs (use `scoping-ai-engagements`), or anxiety/grief companionship (use `anchor`)

## Gemini 4 Model and Execution Routing

Place verified reference files (`references/*.md`) and user artifacts at the start of the prompt (`>= 4,096` tokens makes matching Gemini 4 prefixes eligible for 95% discounted implicit caching; cache hits are opportunistic on repeated prefixes) and place the concrete diagnostic directive at the end.

- **Citizen Diagnostics and Low-Hallucination Grounding (`gemini-4-hydrogen`):** Default to `gemini-4-hydrogen` (`$1.50/$7.50` per 1M, `$0.075` cached, Free + Paid tiers, `thinking_level: "medium"` or `"high"`) for `/reality-check`, `/explain-deep`, `/brain-fry-guard`, and parallel web verification. Hydrogen cuts fabricated claims >5x vs `gemini-3.8-flash` by flagging missing context instead of guessing ([What's new in Gemini 4 Hydrogen](https://aistudio.google.com/docs/whats-new-gemini-4-hydrogen)).
- **Multi-Document Scam Audits and 4-Axis Ambition Upgrades (`gemini-4-neon`):** Route `/scam-radar` (comparing full SEC 10-K CapEx filings against 8-K press releases across the unified `1,048,576` window), `/career-shield`, and `/augment-me` workflow builds to `gemini-4-neon` (`$3.00/$15.00` per 1M, `$0.15` cached, paid tier, `thinking_level: "high"`; [What's new in Gemini 4 Neon](https://aistudio.google.com/docs/whats-new-gemini-4-neon)).
- **Adversarial Safety Scans and Sycophancy Breaking (`gemini-4-carbon`):** Escalate `/safety-scan` (Email + Wallet air-gap proofs, swarm threat modeling, Model-4 cryptophasia trace audits) and high-stakes anti-sycophancy challenge passes to `gemini-4-carbon` (`$4.00/$20.00` per 1M Standard, `$2.00/$10.00` Batch/Flex, `$0.20` implicit cache, `thinking_level: "high"`), chaining from Hydrogen/Neon turns via `previous_interaction_id` ([What's new in Gemini 4 Carbon](https://aistudio.google.com/docs/whats-new-gemini-4-carbon), [Choosing a model](https://aistudio.google.com/docs/choosing-a-model)).
- **Zero-Token Gate Scoring (`gemini-decision-1`):** Use `gemini-decision-1` (`262K` context, zero output tokens) via `client.decisions.create(model="models/gemini-decision-1", input=..., questions={...})` ([Decisions API](https://aistudio.google.com/docs/decisions-api#quickstart)) only for calibrated scam-marker classification and routing branches; count agreement streaks deterministically in code (`reality_lens_break_sycophancy`).
- **Interactions SDK Hygiene (`gemini-4-hydrogen`, `gemini-4-neon`, `gemini-4-carbon`):** Use `client.interactions.create(model=..., system_instruction=..., previous_interaction_id=..., input=..., generation_config={"thinking_level": "high", "max_output_tokens": 65536})` for Gemini 4 generative turns (never for `gemini-decision-1`) and omit `temperature`, `top_p`, `top_k`, `thinking_budget`, and `cached_content`.

## Slash Command and Workflow Protocol

1. **Identify the Active Lens:** Match the user's question or slash command to the corresponding domain file in the Reference Map below and read only the needed reference file(s).
2. **Run Deterministic Checks When Applicable:** Execute `scripts/cli_reality_check.py` (`propel`, `scaffold`, `ioed`, `sycophancy --streak <count>`, `safety`, `horizon`, `search`) or call the matching `reality_lens_*` function in `scripts/reality_lens_mcp_server.py` (counting observed agreements and passing `consecutive_agreements` explicitly rather than relying on the `1` default); verify each linked source before labeling empirical claims `[SOURCED]`.
3. **Enforce Provenance and Anti-Sycophancy:** Label verified empirical citations `[SOURCED]` with clickable links and inference `[GENERATED]`. Fire the agreement-streak warning at 3+ consecutive consequential agreements (`assets/config.md` `agreement_streak_threshold: 3`), and require verified out-of-band physical countersign whenever inbox/2FA access meets wallet/payment execution.

## Progressive Disclosure Reference Map

1. **Capability Funnel & Jagged Frontier (`/reality-check`):** Read `references/capability-funnel-and-jagged-frontier.md`
2. **Extended Mind & IOED+ Puncture (`/augment-me`, `/explain-deep`):** Read `references/extended-mind-and-ioed-actor.md`
3. **Sycophancy Trap, Claude Constitution & Folie a Deux (`/reality-check`):** Read `references/sycophancy-constitution-and-folie.md`
4. **Swarms, Wallets, RSI & Doomsday Horizon (`/safety-scan`, `/horizon-radar`):** Read `references/swarms-wallets-rsi-and-doomsday.md`
5. **Layoff Trap, Singularity & Wealth Compression (`/career-shield`):** Read `references/layoff-trap-singularity-and-wealth.md`
6. **AI Bank Run & SEC Grammar of the Scam (`/scam-radar`):** Read `references/ai-bank-run-and-scam-grammar.md`
7. **AI Brain Fry, Forensic Slop, Consciousness & Kids (`/brain-fry-guard`):** Read `references/brain-fry-slop-consciousness-and-kids.md`
8. **Model-4 Cryptophasia, REA & 4-Axis Ambition (`/augment-me`, `/safety-scan`):** Read `references/model4-cryptophasia-rea-and-ambition.md`

## Operational Scripts and Assets

- **Stateless 11-Tool MCP Server (`stdio`, thread-safe per-worker rate limiter):** Execute `scripts/reality_lens_mcp_server.py`
- **Remote Streamable HTTP ASGI Server (`/mcp` + `/health`, fail-closed `REALITY_LENS_BEARER_TOKEN`):** Execute `scripts/reality_lens_http_app.py`
- **Money Guard (plugin `PreToolUse` hook):** installed with the plugin as `hooks/money_guard.py`; it makes Claude Code ask the person before any money-moving tool call. `scripts/pre_tool_use_countersign.py` is a deprecated alias that runs it
- **Standalone Citizen CLI (`7` subcommands):** Execute `scripts/cli_reality_check.py`
- **12-Gate Production Validator:** Execute `PYTHONDONTWRITEBYTECODE=1 python3 -B scripts/validate_production_plugin.py`
- **Citizen Runtime Config:** Read `assets/config.md`
- **7-Pillar Session Resume Card Template:** Read `assets/resume-card-template.md`

## Gotchas and Ship Checklist

- **Fail-Closed Remote HTTP Auth & Allowlists:** `scripts/reality_lens_http_app.py` refuses lifespan startup (and answers `503` on `/mcp`) without `REALITY_LENS_BEARER_TOKEN`, rejects unlisted `Host` headers with `421` (`REALITY_LENS_ALLOWED_HOSTS` / `RENDER_EXTERNAL_HOSTNAME`), ignores `*` in `REALITY_LENS_CORS_ORIGINS` and `REALITY_LENS_FORWARDED_ALLOW_IPS`, and binds per-worker caller rate limits (`REALITY_LENS_RATE_LIMIT_RPM`) via authenticated caller identity.
- **Un-Airgapped Inbox + Wallet Drain:** Never let an agent hold simultaneous email/2FA read access and payment/wallet signing without the person approving each payment. The plugin's money guard asks the person before any tool call that looks like it moves money and ignores approval flags or environment variables the model sets. It judges one call at a time and cannot see everything a shell command does, so keep payment credentials out of agent reach as well.
- **BCG Multi-Agent Brain Fry Ceiling:** Intensive AI oversight increases mental effort (+14%), fatigue (+12%), overload (+19%), and major decision errors (+39%); `reality_lens_brain_fry_and_family_guard` flags `HIGH BRAIN FRY RISK` at `hours_supervising_agents_per_day >= 4.0` (takes daily hours only, while `assets/config.md` sets `interruption_frequency` and `safety_gates`; operators should also cap concurrent threads manually).
- **Bytecode Hygiene During Validation:** Always run `PYTHONDONTWRITEBYTECODE=1 python3 -B scripts/validate_production_plugin.py` so `__pycache__` artifacts never pollute the skill folder.

- [ ] Relevant `references/*.md` file read before answering domain claims
- [ ] Every empirical figure verified against its source URL and tagged `[SOURCED]` separately from `[GENERATED]` synthesis
- [ ] Runtime Email + Wallet isolation, explicit 3-agreement `--streak` check, and `< 4.0h/day` Brain Fry threshold respected
