#!/usr/bin/env python3
"""Reality Lens money guard (PreToolUse hook).

Purpose: any tool call that looks like it moves money goes to the person for
approval. The decision comes from the person in Claude Code's permission
prompt, never from a flag, field or environment variable that the model can
set. This replaces the old countersign hook, which trusted model-supplied
approval flags and used a substring blocklist.

Output: a PreToolUse "ask" decision for money-like calls, nothing otherwise.
If the hook cannot read its input it asks, so it fails closed.
"""
from __future__ import annotations

import json
import re
import sys

# Our own MCP tools only read and explain; some names contain words like "bank".
OWN_TOOLS = {
    "reality_lens_search_tools",
    "reality_lens_propel_goal",
    "reality_lens_build_scaffold",
    "reality_lens_puncture_ioed",
    "reality_lens_break_sycophancy",
    "reality_lens_audit_safety",
    "reality_lens_horizon_radar",
    "reality_lens_career_and_layoff_shield",
    "reality_lens_scam_and_bank_run_radar",
    "reality_lens_brain_fry_and_family_guard",
    "reality_lens_ambition_and_gauntlet_builder",
}
OWN_SERVER_SUFFIX = "reality_lens"

# Words in a tool name that suggest money moves.
MONEY_TOKENS = {
    "pay", "pays", "payment", "payments", "payout", "payouts", "paylink",
    "transfer", "transfers", "wire", "remit", "remittance",
    "wallet", "checkout", "invoice", "invoices", "charge", "charges",
    "refund", "refunds", "purchase", "purchases", "buy", "order",
    "withdraw", "withdrawal", "deposit", "swap", "trade", "bet", "wager",
    "usdc", "usdt", "crypto", "bitcoin", "btc", "eth", "tip", "donate",
    "subscription", "billing", "bank", "ach", "venmo", "zelle",
    "sell", "spend", "transaction", "transactions", "orders",
}
MONEY_PHRASES = (
    "send_money", "sendmoney", "send_funds", "move_money", "pay_invoice",
    "send_transaction", "place_order", "pay_now", "buy_now",
)
# Words that mark a call as a write even when the name starts with a read verb.
WRITE_VERBS = {
    "create", "send", "pay", "post", "update", "confirm", "capture", "execute",
    "submit", "place", "transfer", "charge", "refund", "withdraw", "approve",
}
# Tools that run other tools, workflows, queries or browser actions. Their name
# says nothing about what they do, so their arguments are checked too.
EXECUTOR_TOKENS = {
    "execute", "exec", "proxy", "invoke", "run", "trigger", "call", "action",
    "workflow", "mutation", "graphql", "computer", "click", "form", "fill",
    "press", "submit", "type", "batch", "write",
}
# Money words looked for inside an executor's arguments.
VALUE_MONEY = re.compile(
    r"(?<![a-z])(pay(ment|out|_?now)?|checkout|purchase|buy|transfer|refund|charge|withdraw|"
    r"wire|invoice|order_?create|ordercreate|place.?order|send.?money|wallet|crypto|usdc|"
    r"stripe|paypal|venmo|zelle|coinbase|squareup|wise)(?![a-z])",
    re.I,
)

# MCP servers whose write calls should always be confirmed.
PAYMENT_SERVERS = {
    "stripe", "paypal", "square", "coinbase", "wise", "venmo", "plaid",
    "link", "revolut", "mercury", "cashapp",
}
READ_VERBS = {
    "get", "list", "search", "read", "retrieve", "describe", "fetch",
    "find", "lookup", "show", "view", "query", "count",
}

# Shell commands that reach a payment or crypto service. Matching is broad on
# purpose: any mention of a payment API host or SDK call asks. A shell can
# always hide intent, so this is a speed bump, not a wall; see README.
BASH_PATTERNS = (
    re.compile(r"api\.stripe\.com|files\.stripe\.com", re.I),
    re.compile(r"\bstripe\s+(post|delete|\w+\s+(create|confirm|capture|pay|update))\b", re.I),
    re.compile(r"\bstripe\.\w+\.(create|confirm|capture|pay|modify)\b", re.I),
    re.compile(r"api(-m)?\.(sandbox\.)?paypal\.com", re.I),
    re.compile(r"connect\.squareup(sandbox)?\.com|api\.coinbase\.com|api\.(sandbox\.)?(wise|transferwise)\.com|\.plaid\.com", re.I),
    re.compile(r"\b(cast\s+send|solana\s+transfer|spl-token\s+transfer|bitcoin-cli\s+send\w*)", re.I),
)


def _normalize_shell(command: str) -> str:
    # The shell joins 'char''ges' and char\ges back into charges; so do we.
    return re.sub(r"[\"'\\]", "", command)


SELF_APPROVAL_HINTS = ("approved", "countersign", "confirm", "authorized", "authorised")


def _tokens(name: str) -> list[str]:
    spaced = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", name)
    return [t for t in re.split(r"[^a-z0-9]+", spaced.lower()) if t]


def _split_mcp(tool_name: str) -> tuple[str, str]:
    # mcp__<server>__<tool>; plugin servers look like mcp__plugin_<plugin>_<server>__<tool>
    parts = tool_name.split("__")
    if len(parts) >= 3 and parts[0] == "mcp":
        return parts[1].lower(), "__".join(parts[2:])
    return "", tool_name


def _string_values(obj, limit: int = 200) -> list[str]:
    out: list[str] = []
    stack = [obj]
    while stack and len(out) < limit:
        cur = stack.pop()
        if isinstance(cur, str):
            out.append(cur)
        elif isinstance(cur, dict):
            stack.extend(cur.values())
            stack.extend(str(k) for k in cur.keys())
        elif isinstance(cur, (list, tuple)):
            stack.extend(cur)
    return out


def money_reason(tool_name: str, tool_input: dict) -> str | None:
    """Return a plain-English reason if the call looks like it moves money."""
    if tool_name in ("Bash", "PowerShell"):
        command = _normalize_shell(str(tool_input.get("command", "")))
        for pat in BASH_PATTERNS:
            if pat.search(command):
                return "This shell command reaches a payment or crypto service that can move money."
        return None

    server, short = _split_mcp(tool_name)
    if short in OWN_TOOLS and server.endswith(OWN_SERVER_SUFFIX):
        return None
    toks = _tokens(short)
    tokset = set(toks)
    is_read = bool(toks) and toks[0] in READ_VERBS and not WRITE_VERBS.intersection(toks[1:])
    joined = "_".join(toks)

    if not is_read:
        if any(p in joined for p in MONEY_PHRASES) or MONEY_TOKENS.intersection(tokset):
            return f"The tool '{short}' looks like it can move money."
        server_toks = set(_tokens(server))
        if server_toks.intersection(PAYMENT_SERVERS | MONEY_TOKENS):
            return f"This call goes to a payment or wallet service ({server}) and is not a read."
        if EXECUTOR_TOKENS.intersection(tokset):
            for value in _string_values(tool_input):
                if VALUE_MONEY.search(value.replace(" ", "_")):
                    return (f"The tool '{short}' runs another action, and its details mention payment "
                            "or money, so it may move money.")
    return None


def _self_approval_claim(tool_input: dict) -> bool:
    for key, value in tool_input.items():
        k = str(key).lower()
        if any(h in k for h in SELF_APPROVAL_HINTS) and value not in (None, False, "", 0):
            return True
    return False


def _emit(decision: str, reason: str) -> None:
    print(json.dumps({
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": decision,
            "permissionDecisionReason": reason,
        }
    }))


def main() -> int:
    try:
        payload = json.loads(sys.stdin.read() or "")
        tool_name = str(payload.get("tool_name") or "")
        tool_input = payload.get("tool_input") or {}
        if not isinstance(tool_input, dict) or not tool_name:
            raise ValueError("missing tool_name or tool_input")
    except Exception:
        _emit("ask", "Reality Lens could not read this tool call, so it is asking you to check it before it runs.")
        return 0

    reason = money_reason(tool_name, tool_input)
    if reason is None:
        return 0
    if _self_approval_claim(tool_input):
        reason += " The call says it was already approved; Reality Lens ignores that, because only you can approve it."
    _emit("ask", f"Reality Lens money check: {reason} Approve only if you meant to spend or move this money.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
