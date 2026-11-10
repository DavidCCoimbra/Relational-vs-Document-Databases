#!/usr/bin/env bash
# The code version: a hash of every file that can change a result, independent of git,
# so the same tree gives the same version on any machine, from a clone or from the delivered ZIP.
#
#   scripts/code_version.sh                 # prints the version, 12 hex characters
#   scripts/code_version.sh --archive DIR   # also saves the tree as DIR/<time>_<version>.tar.gz, once
#
# Tests, the report and the README cannot change a measurement, so they stay out. The .env stays
# out too: it holds secrets, and the machine settings in it are saved with each run.
set -euo pipefail
cd "$(dirname "$0")/.."

PATHS=(src docker scripts compose.yaml Makefile make pyproject.toml uv.lock .python-version)

files() {
  find "${PATHS[@]}" -type f ! -path '*/__pycache__/*' ! -name '*.pyc' ! -name '.DS_Store' |
    LC_ALL=C sort
}

sha256() {
  if command -v sha256sum >/dev/null; then sha256sum "$@"; else shasum -a 256 "$@"; fi
}

# Each file's path and content, in a fixed order: renaming a file changes the version too.
version="$(files | while IFS= read -r file; do sha256 "$file"; done | sha256 | cut -c1-12)"
echo "$version"

if [[ "${1:-}" == "--archive" ]]; then
  directory="${2:?usage: code_version.sh --archive DIR}"
  # Once per version, named with the time first like every other record.
  if ! compgen -G "$directory/*_$version.tar.gz" >/dev/null; then
    archive="$directory/$(date -u +%Y_%m_%d_%H%M%S)_$version.tar.gz"
    mkdir -p "$(dirname "$archive")"
    files | tar -czf "$archive.tmp" -T -
    mv "$archive.tmp" "$archive"
  fi
fi
