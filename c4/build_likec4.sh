#!/usr/bin/env bash
# Build the static, vendor-free HAT Architecture Atlas from the LikeC4 model.
#
#   LIKEC4_BIN=<path to a likec4 1.59.0 executable> bash c4/build_likec4.sh
#
# 1. empties docs/assets/likec4 so a failed build can never leave stale output behind
# 2. `likec4 validate` the DSL (syntax, semantics, layout drift)
# 3. `likec4 export json` the layouted model into a temporary folder
# 4. compile_viewer.py turns that model into index.html, likec4-viewer.css,
#    likec4-viewer.js and likec4-views.json, and fails on any gate violation
#
# The default `likec4 build` single-page bundle is not used on purpose: it embeds a
# nil UUID, a CDN host and data URLs that the publication checks reject.
set -euo pipefail

: "${LIKEC4_BIN:?Set LIKEC4_BIN to a likec4 1.59.0 executable}"

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
OUT_DIR="$REPO_ROOT/docs/assets/likec4"

TMP_DIR="$(mktemp -d)"
trap 'rm -rf "$TMP_DIR"' EXIT

rm -rf "$REPO_ROOT/docs/assets/likec4" && mkdir -p "$REPO_ROOT/docs/assets/likec4"

LIKEC4_VERSION="$("$LIKEC4_BIN" --version | tail -n 1)"
echo "build_likec4: likec4 ${LIKEC4_VERSION}"

"$LIKEC4_BIN" validate "$SCRIPT_DIR"
"$LIKEC4_BIN" export json "$SCRIPT_DIR" -o "$TMP_DIR/likec4.json"

PYTHONDONTWRITEBYTECODE=1 python3 -B "$SCRIPT_DIR/compile_viewer.py" \
  --export "$TMP_DIR/likec4.json" \
  --out "$OUT_DIR" \
  --likec4-version "$LIKEC4_VERSION"

echo "build_likec4: wrote $(find "$OUT_DIR" -type f | wc -l | tr -d ' ') files to docs/assets/likec4"
