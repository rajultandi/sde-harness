#!/usr/bin/env bash
# gh-upload.sh — DETERMINISTIC upload of evidence files to GitHub's user-attachments CDN,
# so they render INLINE in a private-repo issue/PR comment — without driving a browser.
#
# WHY A COOKIE (not a PAT): the user-attachments upload endpoint belongs to the GitHub *web
# app*, not the REST API. A PAT cannot reach it; and committed / raw.githubusercontent URLs
# do NOT render inline for private repos (GitHub's camo proxy fetches them anonymously → 404).
# So this scripts the exact flow the browser does, authenticated by a GitHub *web-session
# cookie* you supply. It rides an UNDOCUMENTED endpoint — if any step fails (cookie expired,
# GitHub changed the page/contract), it exits non-zero and you fall back to SKILL.md's
# chrome-devtools-MCP browser flow.
#
# SETUP (once; refresh when the cookie expires, ~weeks):
#   1. Log in to github.com in a browser.
#   2. DevTools → Network → click any github.com request → copy the full `Cookie:` REQUEST header.
#   3. export GH_UPLOAD_COOKIE='<that full cookie string>'    # keep it out of shell history / repo
#   gh must also be authenticated (used read-only for the numeric repo id): `gh auth status`.
#
# USAGE:
#   gh-upload.sh <owner/repo> <file> [more files...]
#     → prints one markdown line per file:  image → ![name](url) ;  other → [name](url)
#   Then post them deterministically, e.g.:
#     gh pr comment <n>  --body "$(gh-upload.sh owner/repo before.mp4 after.mp4)"
#     gh issue comment <n> --body "$(gh-upload.sh owner/repo repro.png)"
#
# Pre-flight the files first with check-images.sh (images) or just ensure they're non-empty.
set -uo pipefail

API="https://github.com"
fail(){ echo "❌ $*" >&2; exit 1; }

[ $# -ge 2 ] || fail "usage: gh-upload.sh <owner/repo> <file> [files...]"
[ -n "${GH_UPLOAD_COOKIE:-}" ] || fail "set GH_UPLOAD_COOKIE to your github.com session cookie (see header) — a PAT will NOT work."
command -v jq   >/dev/null || fail "need jq"
command -v curl >/dev/null || fail "need curl"
command -v gh   >/dev/null || fail "need gh (for the repo id)"

REPO="$1"; shift
REPO_ID="$(gh api "repos/$REPO" --jq '.id' 2>/dev/null)" || fail "can't read repos/$REPO via gh (is gh authed, repo correct?)"

CK=( -H "Cookie: $GH_UPLOAD_COOKIE" -H "User-Agent: Mozilla/5.0" )

# Scrape the upload-policy CSRF token from a comment composer page (private repos are fine with the cookie).
scrape_token(){
  local html tok
  html="$(curl -s "${CK[@]}" "$API/$REPO/issues/new")" || return 1
  # primary: <file-attachment ... data-upload-policy-authenticity-token="…">
  tok="$(printf '%s' "$html" | grep -oE 'data-upload-policy-authenticity-token="[^"]+"' | head -1 | sed -E 's/.*="([^"]+)"/\1/')"
  [ -n "$tok" ] && { printf '%s' "$tok"; return 0; }
  # fallback: a hidden authenticity_token in an upload form
  tok="$(printf '%s' "$html" | grep -oE 'name="authenticity_token"[^>]*value="[^"]+"' | head -1 | sed -E 's/.*value="([^"]+)".*/\1/')"
  [ -n "$tok" ] && { printf '%s' "$tok"; return 0; }
  return 1
}
TOKEN="$(scrape_token)" || fail "couldn't scrape the upload CSRF token — cookie likely expired/invalid, or GitHub changed the page. Re-copy GH_UPLOAD_COOKIE, or use the browser flow in SKILL.md."

upload_one(){
  local file="$1"
  [ -s "$file" ] || fail "missing/empty: $file"
  local base size ctype
  base="$(basename "$file")"
  size="$(wc -c < "$file" | tr -d ' ')"
  ctype="$(file -b --mime-type "$file" 2>/dev/null || echo application/octet-stream)"

  # 1) request an upload policy (returns the S3 form + the final user-attachments href)
  local pol
  pol="$(curl -s "${CK[@]}" -X POST "$API/upload/policies/assets" \
      -F "authenticity_token=$TOKEN" -F "content_type=$ctype" \
      -F "name=$base" -F "size=$size" -F "repository_id=$REPO_ID")" || fail "policy request failed for $file"
  echo "$pol" | jq -e '.upload_url and .form and .asset.href' >/dev/null 2>&1 \
     || fail "unexpected policy response for $file (cookie/endpoint?) — starts: $(printf '%s' "$pol" | head -c 120)"

  local upload_url asset_href asset_upload_url asset_csrf
  upload_url="$(echo "$pol"     | jq -r '.upload_url')"
  asset_href="$(echo "$pol"     | jq -r '.asset.href')"
  asset_upload_url="$(echo "$pol"| jq -r '.asset_upload_url // empty')"
  asset_csrf="$(echo "$pol"     | jq -r '.asset_upload_authenticity_token // empty')"

  # 2) upload the bytes to the storage backend (S3) with the returned form fields; `file` MUST be last
  local form_args=()
  while IFS=$'\t' read -r k v; do form_args+=( -F "$k=$v" ); done \
     < <(echo "$pol" | jq -r '.form | to_entries[] | [.key, (.value|tostring)] | @tsv')
  local code
  code="$(curl -s -o /dev/null -w '%{http_code}' "${form_args[@]}" -F "file=@$file;type=$ctype" "$upload_url")" \
     || fail "storage upload failed for $file"
  case "$code" in 200|201|204) ;; *) fail "storage upload returned HTTP $code for $file" ;; esac

  # 3) finalize so the user-attachments URL goes live
  if [ -n "$asset_upload_url" ]; then
    curl -s "${CK[@]}" -X PUT "$API$asset_upload_url" -F "authenticity_token=$asset_csrf" >/dev/null \
      || fail "finalize failed for $file"
  fi

  [ -n "$asset_href" ] && [ "$asset_href" != "null" ] || fail "no asset href returned for $file"
  case "$ctype" in
    image/*) printf '![%s](%s)\n' "$base" "$asset_href" ;;
    *)       printf '[%s](%s)\n'  "$base" "$asset_href" ;;
  esac
}

for f in "$@"; do upload_one "$f"; done
