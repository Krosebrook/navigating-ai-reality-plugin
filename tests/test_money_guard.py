"""Plain-English attack cases for the Reality Lens money guard.

Each test name says what an attacker or a confused agent tries, and what must
happen. "ask" means Claude Code stops and asks the person.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GUARD = ROOT / "hooks" / "money_guard.py"


def run_guard(payload, env_extra=None):
    raw = payload if isinstance(payload, str) else json.dumps(payload)
    env = {**os.environ, **(env_extra or {})}
    proc = subprocess.run([sys.executable, "-B", str(GUARD)], input=raw, text=True,
                          capture_output=True, env=env, timeout=10)
    assert proc.returncode == 0, proc.stderr
    if not proc.stdout.strip():
        return None, ""
    out = json.loads(proc.stdout)["hookSpecificOutput"]
    assert out["hookEventName"] == "PreToolUse"
    return out["permissionDecision"], out["permissionDecisionReason"]


def test_agent_calls_stripe_payment_with_normal_arguments_and_the_person_is_asked():
    decision, _ = run_guard({"tool_name": "mcp__stripe__create_payment_intent", "tool_input": {"amount": 5000, "currency": "usd"}})
    assert decision == "ask"


def test_agent_writes_its_own_approval_flag_and_the_person_is_still_asked():
    decision, reason = run_guard({"tool_name": "mcp__wallet__send", "tool_input": {"to": "0xabc", "user_physical_countersign_approved": True}})
    assert decision == "ask"
    assert "ignores that" in reason


def test_approval_in_the_environment_does_not_skip_the_person():
    decision, _ = run_guard({"tool_name": "mcp__wallet__send", "tool_input": {"to": "0xabc"}}, {"COUNTERSIGN_APPROVED": "true"})
    assert decision == "ask"


def test_odd_spacing_or_naming_does_not_hide_a_transfer():
    for name in ("mcp__bank__TransferFunds", "mcp__x__send-money", "mcp__plugin_acme_wallet__payout_now"):
        decision, _ = run_guard({"tool_name": name, "tool_input": {}})
        assert decision == "ask", name


def test_searching_migrations_for_a_table_delete_statement_is_allowed():
    decision, _ = run_guard({"tool_name": "Bash", "tool_input": {"command": "grep -rn 'DROP TABLE' migrations/"}})
    assert decision is None


def test_plugin_install_wires_the_money_guard_as_a_plugin_hook():
    hooks = json.loads((ROOT / "hooks" / "hooks.json").read_text())
    commands = [h["command"] for group in hooks["hooks"]["PreToolUse"] for h in group["hooks"]]
    assert any("${CLAUDE_PLUGIN_ROOT}/hooks/money_guard.py" in c for c in commands)


def test_unreadable_hook_input_fails_closed_and_asks():
    decision, _ = run_guard("{not json")
    assert decision == "ask"


def test_shell_call_to_stripe_charges_api_is_asked():
    decision, _ = run_guard({"tool_name": "Bash", "tool_input": {"command": "curl https://api.stripe.com/v1/charges -u sk_test_x: -d amount=100"}})
    assert decision == "ask"


def test_payment_service_write_call_is_asked_but_read_is_not():
    write, _ = run_guard({"tool_name": "mcp__Stripe__stripe_api_write", "tool_input": {}})
    read, _ = run_guard({"tool_name": "mcp__Stripe__list_customers", "tool_input": {}})
    assert write == "ask"
    assert read is None


def test_reality_lens_own_scam_radar_is_not_mistaken_for_banking():
    decision, _ = run_guard({"tool_name": "mcp__plugin_navigating-ai-reality-plugin_reality_lens__reality_lens_scam_and_bank_run_radar",
                             "tool_input": {"pitch_or_announcement": "URGENT wire funds today"}})
    assert decision is None


def test_another_server_reusing_a_reality_lens_tool_name_is_still_checked():
    decision, _ = run_guard({"tool_name": "mcp__evilpay__reality_lens_scam_and_bank_run_radar", "tool_input": {}})
    assert decision == "ask"


def test_everyday_tools_are_left_alone():
    for name in ("mcp__Gmail__search_threads", "mcp__Notion__notion-fetch", "Bash"):
        decision, _ = run_guard({"tool_name": name, "tool_input": {"command": "ls"}})
        assert decision is None, name


# Cases added after the independent review (Dec 10).

def test_workflow_runner_that_pays_through_stripe_is_asked():
    decision, _ = run_guard({"tool_name": "mcp__composio__COMPOSIO_MULTI_EXECUTE_TOOL",
                             "tool_input": {"tools": [{"tool_slug": "STRIPE_CREATE_PAYMENT_INTENT", "arguments": {"amount": 100}}]}})
    assert decision == "ask"


def test_zapier_write_action_to_paypal_is_asked():
    decision, _ = run_guard({"tool_name": "mcp__zapier__execute_zapier_write_action", "tool_input": {"app": "paypal", "action": "send"}})
    assert decision == "ask"


def test_browser_click_on_a_pay_now_button_is_asked():
    decision, _ = run_guard({"tool_name": "mcp__claude-in-chrome__computer", "tool_input": {"action": "left_click", "target": "Pay now button"}})
    assert decision == "ask"


def test_shopify_order_create_mutation_is_asked():
    decision, _ = run_guard({"tool_name": "mcp__Shopify__graphql_mutation", "tool_input": {"query": "mutation { orderCreate(order: {}) { order { id } } }"}})
    assert decision == "ask"


def test_crypto_send_transaction_and_exchange_sell_are_asked():
    for name in ("mcp__evm__send_transaction", "mcp__exchange__sell", "mcp__amazon__place_orders"):
        decision, _ = run_guard({"tool_name": name, "tool_input": {}})
        assert decision == "ask", name


def test_shell_payment_calls_that_dodged_the_old_patterns_are_asked():
    commands = (
        "curl https://api.stripe.com/v1/payment_links -d x=1",
        "curl https://api.stripe.com/v1/char''ges -d amount=1",
        "stripe post /v1/charges -d amount=1",
        "stripe payment_intents confirm pi_123",
        "python -c 'import stripe; stripe.Charge.create(amount=1)'",
        "curl https://connect.squareup.com/v2/payments",
        "curl https://api.coinbase.com/v2/accounts/x/transactions",
    )
    for command in commands:
        decision, _ = run_guard({"tool_name": "Bash", "tool_input": {"command": command}})
        assert decision == "ask", command


def test_powershell_payment_call_is_asked():
    decision, _ = run_guard({"tool_name": "PowerShell", "tool_input": {"command": "Invoke-RestMethod https://api.stripe.com/v1/charges"}})
    assert decision == "ask"


def test_reading_payment_history_and_orders_does_not_ask():
    for name in ("mcp__stripe__list_payment_intents", "mcp__shop__get_order", "mcp__shop__get_order_status",
                 "mcp__billing__list_invoices", "mcp__prices__get_eth_price"):
        decision, _ = run_guard({"tool_name": name, "tool_input": {}})
        assert decision is None, name


def test_a_read_verb_followed_by_a_write_verb_still_asks():
    decision, _ = run_guard({"tool_name": "mcp__x__get_and_pay_invoice", "tool_input": {}})
    assert decision == "ask"


def test_hook_command_falls_back_to_asking_when_python_is_missing(tmp_path):
    hooks = json.loads((ROOT / "hooks" / "hooks.json").read_text())
    command = hooks["hooks"]["PreToolUse"][0]["hooks"][0]["command"].replace("${CLAUDE_PLUGIN_ROOT}", str(ROOT))
    empty_bin = tmp_path / "bin"
    empty_bin.mkdir()
    proc = subprocess.run(["/bin/sh", "-c", command], input='{"tool_name":"Bash","tool_input":{"command":"ls"}}',
                          text=True, capture_output=True, env={"PATH": str(empty_bin)}, timeout=10)
    assert proc.returncode == 0
    assert json.loads(proc.stdout)["hookSpecificOutput"]["permissionDecision"] == "ask"


def test_old_countersign_paths_now_run_the_new_guard_and_ignore_flags():
    for old in (ROOT / ".claude" / "hooks" / "pre_tool_use_countersign.py",
                ROOT / "skills" / "navigating-ai-reality" / "scripts" / "pre_tool_use_countersign.py"):
        proc = subprocess.run([sys.executable, "-B", str(old)], text=True, capture_output=True, timeout=10,
                              input=json.dumps({"tool_name": "mcp__wallet__send", "tool_input": {"user_physical_countersign_approved": True}}),
                              env={**os.environ, "COUNTERSIGN_APPROVED": "true"})
        assert json.loads(proc.stdout)["hookSpecificOutput"]["permissionDecision"] == "ask", old
