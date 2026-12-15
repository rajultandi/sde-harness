#!/usr/bin/env bash
# check-images.sh — PRE-FLIGHT guard for the github-file-upload skill.
#
# This is the PRE-FLIGHT only. gh / a PAT cannot reach GitHub's user-attachments CDN, so the
# actual upload is either gh-upload.sh (scripts the web flow with a GH_UPLOAD_COOKIE session
# cookie — the deterministic primary) or the chrome-devtools-MCP browser flow (fallback); see
# SKILL.md. This script verifies every evidence image you intend to upload exists and is a
# real, non-empty image file. Exits non-zero if anything is missing/empty/not-an-image.
#
# Usage: bash check-images.sh <dir-or-image> [more dirs/images...]
set -uo pipefail
[ $# -eq 0 ] && { echo "usage: check-images.sh <dir|image> [...]   (e.g. .claude/debug/<issue#>/)"; exit 2; }

list=""
for arg in "$@"; do
  if [ -d "$arg" ]; then
    list="$list$(find "$arg" -type f \( -iname '*.png' -o -iname '*.jpg' -o -iname '*.jpeg' -o -iname '*.gif' -o -iname '*.webp' \) 2>/dev/null)
"
  elif [ -e "$arg" ]; then
    list="$list$arg
"
  else
    echo "❌ path not found: $arg"; exit 1
  fi
done

n=0; bad=0
while IFS= read -r img; do
  [ -z "$img" ] && continue
  n=$((n+1))
  if [ ! -s "$img" ]; then echo "❌ empty or missing: $img"; bad=1; continue; fi
  kind="$(file -b --mime-type "$img" 2>/dev/null || echo unknown)"
  bytes="$(wc -c < "$img" | tr -d ' ')"
  case "$kind" in
    image/*) echo "✅ $img  ($kind, ${bytes}B)" ;;
    *)       echo "❌ not an image ($kind): $img"; bad=1 ;;
  esac
done <<EOF
$list
EOF

echo
if [ "$n" -eq 0 ]; then echo "❌ no images found to upload"; exit 1; fi
if [ "$bad" -ne 0 ]; then echo "fix the above BEFORE driving the browser upload (SKILL.md step 2+)"; exit 1; fi
echo "✅ $n image(s) ready. Upload with gh-upload.sh (deterministic, needs GH_UPLOAD_COOKIE) or the browser fallback — see SKILL.md."
