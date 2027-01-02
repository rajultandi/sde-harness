#!/usr/bin/env bash
# Usage: open_pr.sh <evidence-dir> [video-file-or-url] [--draft]
# A video file is uploaded to GitHub first (github-file-upload/scripts/upload.py).
# Reads pr.txt (repo/base/head/title), fills VIDEO_URL_HERE in body.md, refuses if a placeholder remains.
set -euo pipefail
d="$1"; url="${2:-}"; draft="${3:-}"
get() { grep -i "^$1:" "$d/pr.txt" | head -1 | sed -E "s/^[^:]+:[[:space:]]*//" | tr -d '\r'; }
repo=$(get repo); base=$(get base); head=$(get head); title=$(get title)
out="$d/body.final.md"
upload="$(dirname "$0")/../../github-file-upload/scripts/upload.py"; video=""
if [ -f "$url" ]; then video="$url"; url=$(uv run --no-project "$upload" "$repo" "$video"); fi
tr -d '\r' < "$d/body.md" > "$out"
if [ -n "$url" ]; then U="$url" perl -pi -e 's/VIDEO_URL_HERE/$ENV{U}/g' "$out"; fi
if grep -nE 'VIDEO_URL_HERE|TODO|PLACEHOLDER|<PR#>' "$out"; then echo "placeholder left in $out" >&2; exit 1; fi
gh pr create -R "$repo" --base "$base" --head "$head" --title "$title" --body-file "$out" $draft
if [ -n "$video" ]; then uv run --no-project "$upload" --check "$url" "$video"; fi
