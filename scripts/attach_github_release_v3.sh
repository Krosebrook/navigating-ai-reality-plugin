#!/usr/bin/env bash
set -euo pipefail

REPO="${REPO:-Krosebrook/navigating-ai-reality-plugin}"
PLUGIN_VERSION="$(python3 -c 'import json; print(json.load(open(".claude-plugin/plugin.json", encoding="utf-8"))["version"])')"
EXPECTED_TAG="v${PLUGIN_VERSION}"
TAG="${1:-${EXPECTED_TAG}}"

if [[ ! "${TAG}" =~ ^v[0-9]+\.[0-9]+\.[0-9]+$ ]]; then
  printf 'Error: TAG (%s) must be a valid SemVer tag (vMAJOR.MINOR.PATCH).\n' "${TAG}" >&2
  exit 2
fi

if [[ "${TAG}" != "${EXPECTED_TAG}" ]]; then
  printf 'Error: TAG (%s) does not match .claude-plugin/plugin.json version (%s).\n' "${TAG}" "${EXPECTED_TAG}" >&2
  exit 1
fi

if ! git diff --quiet || ! git diff --cached --quiet; then
  printf 'Error: working tree has uncommitted changes; commit or stash before packaging %s.\n' "${TAG}" >&2
  exit 1
fi

HEAD_SHA="$(git rev-parse HEAD)"
TAG_SHA="$(git rev-parse -q --verify "refs/tags/${TAG}^{commit}" || true)"
if [[ -z "${TAG_SHA}" || "${TAG_SHA}" != "${HEAD_SHA}" ]]; then
  printf 'Error: local tag %s (%s) must exist and point to HEAD (%s). Push the tag before running.\n' "${TAG}" "${TAG_SHA:-missing}" "${HEAD_SHA}" >&2
  exit 1
fi

ZIP_NAME="navigating-ai-reality-plugin-${TAG}.zip"
PYTHONDONTWRITEBYTECODE=1 python3 -B skills/navigating-ai-reality/scripts/validate_production_plugin.py
rm -f "${ZIP_NAME}"
zip -r "${ZIP_NAME}" \
  .claude-plugin .claude commands skills companion-deliverables \
  reality_lens_http_app.py Dockerfile .dockerignore render.yaml scripts \
  .mcp.json .env.example install.sh requirements.txt LICENSE README.md CHANGELOG.md
unzip -t "${ZIP_NAME}"

CREATED_DRAFT=0
if ! gh release view "${TAG}" --repo "${REPO}" >/dev/null 2>&1; then
  gh release create "${TAG}" --verify-tag --draft --generate-notes --repo "${REPO}"
  CREATED_DRAFT=1
fi

gh release upload "${TAG}" \
  "${ZIP_NAME}" \
  companion-deliverables/claude_reality_lens_plugin.html \
  companion-deliverables/reality_lens_citizen_field_guide.md \
  companion-deliverables/reality_lens_companion_workbook.csv \
  companion-deliverables/reality_lens_prompt_and_template_pack.md \
  --repo "${REPO}" \
  --clobber

if [[ "${CREATED_DRAFT}" -eq 1 ]]; then
  gh release edit "${TAG}" --draft=false --repo "${REPO}"
fi
