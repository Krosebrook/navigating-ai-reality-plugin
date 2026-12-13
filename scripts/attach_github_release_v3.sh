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

ASSETS=(
  "${ZIP_NAME}"
  companion-deliverables/claude_reality_lens_plugin.html
  companion-deliverables/reality_lens_citizen_field_guide.md
  companion-deliverables/reality_lens_companion_workbook.csv
  companion-deliverables/reality_lens_prompt_and_template_pack.md
)

# Human release gate: this script only ever builds and updates a DRAFT release.
# Publishing happens when a person sets PUBLISH=1 after reviewing the draft,
# or presses Publish in GitHub. A retry never publishes on its own.
release_is_draft() {
  gh release view "${TAG}" --repo "${REPO}" --json isDraft --jq '.isDraft' 2>/dev/null
}

IS_DRAFT="$(release_is_draft || true)"
if [[ -z "${IS_DRAFT}" ]]; then
  if ! gh release create "${TAG}" --verify-tag --draft --generate-notes --repo "${REPO}"; then
    # Another run may have created it between the check and the create.
    IS_DRAFT="$(release_is_draft || true)"
    if [[ -z "${IS_DRAFT}" ]]; then
      printf 'Error: could not create draft release %s.\n' "${TAG}" >&2
      exit 1
    fi
  else
    IS_DRAFT="true"
  fi
fi

if [[ "${IS_DRAFT}" != "true" && "${ALLOW_PUBLISHED_UPDATE:-0}" != "1" ]]; then
  printf 'Error: release %s is already public. Refusing to replace its files. Set ALLOW_PUBLISHED_UPDATE=1 only if a person has approved changing a public release.\n' "${TAG}" >&2
  exit 1
fi

# Re-check right before uploading, in case someone published the draft meanwhile.
if [[ "$(release_is_draft || true)" != "true" && "${ALLOW_PUBLISHED_UPDATE:-0}" != "1" ]]; then
  printf 'Error: release %s became public while this script ran. Not replacing its files.\n' "${TAG}" >&2
  exit 1
fi

gh release upload "${TAG}" "${ASSETS[@]}" --repo "${REPO}" --clobber

if [[ "${IS_DRAFT}" != "true" ]]; then
  printf 'Replaced the files on public release %s because ALLOW_PUBLISHED_UPDATE=1 was set.\n' "${TAG}"
  exit 0
fi

if [[ "${PUBLISH:-0}" != "1" ]]; then
  printf 'Draft release %s is ready for review. Nothing was published. To publish, review the draft and press Publish in GitHub, or rerun with PUBLISH=1.\n' "${TAG}"
  exit 0
fi

EXPECTED_NAMES="$(for a in "${ASSETS[@]}"; do basename "${a}"; done | sort)"
ACTUAL_NAMES="$(gh release view "${TAG}" --repo "${REPO}" --json assets --jq '.assets[].name' | sort)"
if [[ "${EXPECTED_NAMES}" != "${ACTUAL_NAMES}" ]]; then
  printf 'Error: draft %s holds files other than the expected ones; not publishing.\nExpected:\n%s\nFound:\n%s\n' "${TAG}" "${EXPECTED_NAMES}" "${ACTUAL_NAMES}" >&2
  exit 1
fi

gh release edit "${TAG}" --draft=false --repo "${REPO}"
printf 'Published %s after a person set PUBLISH=1.\n' "${TAG}"
