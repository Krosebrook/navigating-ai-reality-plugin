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
  .claude-plugin .claude access commands skills agents hooks output-styles companion-deliverables \
  reality_lens_http_app.py Dockerfile .dockerignore render.yaml scripts \
  .mcp.json .env.example install.sh requirements.txt LICENSE README.md CHANGELOG.md
unzip -t "${ZIP_NAME}"

SHOULD_PUBLISH=0
EXISTING_IS_DRAFT=""
if EXISTING_IS_DRAFT="$(gh release view "${TAG}" --repo "${REPO}" --json isDraft --jq '.isDraft' 2>/dev/null)"; then
  if [[ "${EXISTING_IS_DRAFT}" == "true" && "${KEEP_DRAFT:-0}" != "1" ]]; then
    SHOULD_PUBLISH=1
  fi
else
  gh release create "${TAG}" --verify-tag --draft --generate-notes --repo "${REPO}"
  if [[ "${KEEP_DRAFT:-0}" != "1" ]]; then
    SHOULD_PUBLISH=1
  fi
fi

gh release upload "${TAG}" "${ASSETS[@]}" --repo "${REPO}" --clobber

if [[ "${IS_DRAFT}" != "true" ]]; then
  printf 'Replaced the files on public release %s because ALLOW_PUBLISHED_UPDATE=1 was set.\n' "${TAG}"
  exit 0
fi

if [[ "${SHOULD_PUBLISH}" -eq 1 ]]; then
  gh release edit "${TAG}" --draft=false --repo "${REPO}"
fi

EXPECTED_NAMES="$(for a in "${ASSETS[@]}"; do basename "${a}"; done | sort)"
ACTUAL_NAMES="$(gh release view "${TAG}" --repo "${REPO}" --json assets --jq '.assets[].name' | sort)"
if [[ "${EXPECTED_NAMES}" != "${ACTUAL_NAMES}" ]]; then
  printf 'Error: draft %s holds files other than the expected ones; not publishing.\nExpected:\n%s\nFound:\n%s\n' "${TAG}" "${EXPECTED_NAMES}" "${ACTUAL_NAMES}" >&2
  exit 1
fi

gh release edit "${TAG}" --draft=false --repo "${REPO}"
printf 'Published %s after a person set PUBLISH=1.\n' "${TAG}"
