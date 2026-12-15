# Reality Lens in a graphical interface (GUI)

Open skills/navigating-ai-reality/SKILL.md. Use the relevant checklist with a redacted claim. For remote tools, verify connector support and approved authentication with the server owner. Without a connection, mark external checks as pending.

## Claude.ai and Claude Duet (ZIP upload, no terminal)

Claude Duet inherits custom skills uploaded to your Claude account. To install Reality Lens without `install.sh`, hooks, or local Python:

1. Build (or download from Releases) the standalone skill ZIP via `python3 scripts/build_web_zip.py` (outputs `dist/navigating-ai-reality-web.zip` with a <=200 character description and plain-English trigger phrases).
2. In Claude on the web, open **Settings > Capabilities** and turn on **Create and edit files** (Code execution).
3. Open **Customize > Skills**, click **+ Add > Upload skill**, and upload `navigating-ai-reality-web.zip`.
4. Toggle the skill on. Ask in plain English for a **"reality check"**, **"scam check"**, **"brain fry guard"**, **"career shield"**, or **"safety scan"**.

## Web browser

Use the open chat or workspace. A browser on a phone is still the web interface. If import is unavailable, use text. Keep private data out of shared chats.

## Desktop app

Check the selected workspace and any visible import or connector controls. Use only explicitly selected files. Confirm the runtime and permissions before relying on local integrations.

## Mobile app or tablet

Choose one task and give a short, redacted example. Ask for tap-by-tap guidance. If a required control is absent, continue in text or hand off the task and remaining checks to a supported environment. Do not assume anything synced.

## IDE or editor panel

Check which project is open and whether the editor is attached to a local folder, WSL, a container or a remote workspace. Use the [CLI guide](CLI.md) only when you have a terminal in the intended environment.

## Where work runs

A configured remote HTTP MCP service runs on its server. A local stdio process runs where the host launches it. Neither transport installs the Claude Code mod or money approval hook in another client.

These are manual usage paths. Native app availability, file imports and account permissions require a check in the specific client.
