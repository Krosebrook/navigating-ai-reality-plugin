#!/usr/bin/env bash
set -euo pipefail

# Both CI and manual releases package only committed files at the validated HEAD.
archive="${1:?expected output ZIP path}"
rm -f "$archive"
git archive --format=zip --output="$archive" HEAD -- \
  .claude-plugin .claude access commands skills agents hooks output-styles companion-deliverables \
  mods/reality-lens-mods reality_lens_http_app.py Dockerfile .dockerignore render.yaml scripts \
  .mcp.json .env.example install.sh requirements.txt LICENSE README.md CHANGELOG.md SECURITY.md
unzip -t "$archive"
