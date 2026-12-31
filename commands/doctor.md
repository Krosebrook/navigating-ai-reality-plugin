---
description: Check that Reality Lens is installed and working, and offer to repair missing Python packages.
---

This command needs the Claude Code runtime. In a GUI without that runtime, give manual checks and mark diagnostics unrun. Use the current host only. Ask before installing dependencies or changing configuration. Report missing tools without assuming permission to repair.

# /doctor: Reality Lens health check

1. Run the check and show the person the result in plain words:

   `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/doctor.py" --data-dir "${CLAUDE_PLUGIN_DATA}"`

2. If every line says OK, say so in one sentence and stop.

3. If a PROBLEM line says the server packages are missing, explain that the repair builds a private Python environment inside the plugin's own data folder and installs the packages listed in the plugin's requirements file. It changes nothing else on the computer. Ask the person whether to run it. Only after they say yes, run:

   `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/doctor.py" --fix --data-dir "${CLAUDE_PLUGIN_DATA}"`

   Then tell them to restart Claude Code, or open `/mcp` and reconnect `reality_lens`, and run `/doctor` again to confirm.

4. For any other PROBLEM line, explain what it means and what the person can do. Do not edit the plugin's files yourself.

5. NOTE lines are informational. Mention them briefly.
