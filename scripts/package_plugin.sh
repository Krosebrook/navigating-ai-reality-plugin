#!/usr/bin/env bash
set -euo pipefail

# Both CI and manual releases package only committed files at the validated HEAD.
archive="${1:?expected output ZIP path}"
case "$archive" in
  /* | ./* | ../*) archive_path="$archive" ;;
  *) archive_path="./$archive" ;;
esac
if [[ -d "$archive_path" ]]; then
  printf 'Error: archive output path is a directory: %s\n' "$archive_path" >&2
  exit 1
fi
archive_dir="$(dirname -- "$archive_path")"
mkdir -p -- "$archive_dir"
tmp_archive="$(mktemp "${archive_dir}/.package-plugin.XXXXXX")"
trap 'rm -f -- "$tmp_archive"' EXIT

git archive --format=zip --output="$tmp_archive" HEAD -- \
  .claude-plugin .claude access commands skills agents hooks output-styles companion-deliverables \
  mods/reality-lens-mods reality_lens_http_app.py Dockerfile .dockerignore render.yaml scripts \
  .mcp.json .env.example install.sh requirements.txt LICENSE README.md CHANGELOG.md SECURITY.md
unzip -t "$tmp_archive"
umask_octal="$(umask)"
chmod "$(printf '%04o' "$(( 0666 & ~8#${umask_octal} ))")" "$tmp_archive"
if [[ -d "$archive_path" ]]; then
  printf 'Error: archive output path is a directory: %s\n' "$archive_path" >&2
  exit 1
fi
mv -f -- "$tmp_archive" "$archive_path"
trap - EXIT
