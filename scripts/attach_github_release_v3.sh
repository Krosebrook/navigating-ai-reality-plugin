#!/usr/bin/env bash
set -euo pipefail

REPO="${REPO:-Krosebrook/navigating-ai-reality-plugin}"
TAG="${1:-v3.0.1}"
ZIP_NAME="navigating-ai-reality-plugin-${TAG}.zip"

PYTHONDONTWRITEBYTECODE=1 python3 -B skills/navigating-ai-reality/scripts/validate_production_plugin.py
rm -f "${ZIP_NAME}"
zip -r "${ZIP_NAME}" \
  .claude-plugin .claude commands skills companion-deliverables \
  reality_lens_http_app.py Dockerfile .dockerignore render.yaml scripts \
  .mcp.json .env.example install.sh requirements.txt LICENSE README.md
unzip -t "${ZIP_NAME}"

gh release view "${TAG}" --repo "${REPO}" >/dev/null 2>&1 || \
  gh release create "${TAG}" --generate-notes --repo "${REPO}"

gh release upload "${TAG}" \
  "${ZIP_NAME}" \
  companion-deliverables/claude_reality_lens_plugin.html \
  companion-deliverables/reality_lens_citizen_field_guide.md \
  companion-deliverables/reality_lens_companion_workbook.csv \
  companion-deliverables/reality_lens_prompt_and_template_pack.md \
  --repo "${REPO}" \
  --clobber
