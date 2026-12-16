# Reality Lens in a graphical interface (GUI)

New to Claude or redeeming a Claude Duet pass? Start with the plain-English [Claude Duet 7-Day Starter Runbook](https://krosebrook.github.io/duet.html).

## Claude.ai and Claude Duet (1-click ZIP upload, no terminal)

Claude Duet automatically inherits custom skills uploaded to your Claude account. To install Reality Lens without a terminal or local software:

1. Download the ready-to-upload web skill archive: [navigating-ai-reality-web.zip](https://krosebrook.github.io/downloads/navigating-ai-reality-web.zip) (do not unzip it).
   - **Important:** Do **not** upload `navigating-ai-reality-plugin-v3.0.1.zip` from GitHub Releases into Claude.ai. That archive is the full developer Claude Code plugin bundle and will fail web skill upload validation.
2. In Claude on the web, open **Settings > Capabilities** and turn on **Create and edit files** (Code execution).
3. Open **Customize > Skills**, click **+ Add > Upload skill**, and upload `navigating-ai-reality-web.zip`.
4. Toggle the skill on. Ask in plain English for a **"reality check"**, **"scam check"**, **"brain fry guard"**, **"career shield"**, or **"safety scan"**.

## Manual copy-paste (any AI chat)

If you prefer not to upload a file, open `skills/navigating-ai-reality/SKILL.md` and use the checklist with a redacted example. Keep private financial or personal data out of shared chats.

## Developers and maintainers

To rebuild the standalone web ZIP locally, run `python3 scripts/build_web_zip.py` (outputs `dist/navigating-ai-reality-web.zip`). Remote HTTP or local stdio MCP servers are developer setups; see [CLI.md](CLI.md).
