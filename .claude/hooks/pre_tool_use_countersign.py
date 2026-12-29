#!/usr/bin/env python3
"""Deprecated countersign hook, kept only so old paths keep working.

The old version trusted approval flags that the model itself could write, so it
has been replaced by hooks/money_guard.py, which asks the person instead. This
file finds that guard and runs it. If the guard cannot be found (for example in
a standalone copy of the skill), it asks the person to check the call, so it
never lets a call through on its own.
"""
import json
import runpy
import sys
from pathlib import Path

for parent in Path(__file__).resolve().parents:
    guard = parent / "hooks" / "money_guard.py"
    if guard.is_file():
        sys.argv = [str(guard)]
        runpy.run_path(str(guard), run_name="__main__")
        sys.exit(0)

print(json.dumps({"hookSpecificOutput": {
    "hookEventName": "PreToolUse",
    "permissionDecision": "ask",
    "permissionDecisionReason": "Reality Lens money guard is not installed here, so it is asking you to check this call.",
}}))
