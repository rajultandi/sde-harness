---
name: github-file-upload
description: Upload/attach files (screenshots, demo videos, other evidence) to a GitHub issue or PR so they actually render inline. Use whenever evidence files must appear inline in an issue comment, PR body, or PR comment. Triggers: upload screenshot/video, attach image, attach demo.mp4, render image/video on GitHub, evidence screenshots, user-attachments, broken image on PR/issue.
argument-hint: "[issue#|PR# or URL] — the target issue/PR to attach files to"
allowed-tools: Bash, Read, Glob, AskUserQuestion, mcp__chrome-devtools__list_pages, mcp__chrome-devtools__new_page, mcp__chrome-devtools__select_page, mcp__chrome-devtools__navigate_page, mcp__chrome-devtools__evaluate_script, mcp__chrome-devtools__take_snapshot, mcp__chrome-devtools__upload_file, mcp__chrome-devtools__click, mcp__claude-in-chrome__list_connected_browsers, mcp__claude-in-chrome__select_browser, mcp__claude-in-chrome__tabs_context_mcp, mcp__claude-in-chrome__tabs_create_mcp, mcp__claude-in-chrome__navigate, mcp__claude-in-chrome__javascript_tool, mcp__claude-in-chrome__find, mcp__claude-in-chrome__read_page, mcp__claude-in-chrome__file_upload
---

# Upload files to GitHub (so they render inline)

Attach screenshots, demo videos (`demo.mp4`), and other evidence files to a GitHub **issue**
or **PR** such that they render inline — not as dead links. This is the canonical procedure;
`/analyze` and `/implement` delegate here for all attached evidence.

## Why this is needed (do not skip)

Inline rendering in an issue/PR comment works **only** through GitHub's **`user-attachments`** CDN — GitHub
authenticates the viewer when serving those assets. A comment that references a local `.claude/debug/<issue#>/`
path, a `file://` URL, or (for a **private** repo — e.g. private repos) a `raw.githubusercontent.com` /
committed-blob URL renders **nothing**: GitHub's camo image proxy fetches those anonymously → 404 → broken
image. So evidence must land on `user-attachments`.

**Your own repos (push access): use `gh`.** From 2.102, `gh pr edit <n> --attach evidence.mp4` (also on `gh pr create` and
`gh issue comment`) uploads images and videos; a local path in the body that names the attached file is replaced by
its URL. GitHub requires push access for this, so it does not work for a PR to someone else's repo.

Everywhere else the upload endpoint belongs to the GitHub **web app**, which a PAT cannot reach.
It needs a browser that is already **logged into the user's GitHub**. Use, in order of preference:

- **Path 0 — `scripts/upload.py` (first choice, does everything):**
  `uv run --no-project scripts/upload.py OWNER/REPO evidence.mp4` prints the `user-attachments` URL. It drives the
  user's running Chrome through `browser-harness` in a background tab (run it with `dangerouslyDisableSandbox: true`),
  checks the sign-in, never submits, leaves existing drafts alone, clears the box and closes its tab. Once the PR
  uses the URL, `upload.py --check URL evidence.mp4` confirms that the public gets the same file. **Upload the MP4, not a GIF:** its URL alone on a line plays inline, with sound.
  Exit 3 means Chrome's remote debugging is off or not allowed: use the `claude-in-chrome` alternative rather than
  asking the user to change a browser security setting. Exit 4 means signed out: ask the user to sign in to GitHub,
  then run it again; do not switch to another format or host.

- **Path A — the `chrome-devtools` MCP:** it drives a Chrome with a **persistent profile**
  (`~/.cache/chrome-devtools-mcp/chrome-profile`) that **stays signed into the user's GitHub across sessions**, so
  it can reach the `user-attachments` uploader on private-repo PRs. Drive it with `navigate_page` →
  `evaluate_script` (un-hide the file input) → `take_snapshot` → `upload_file`.
- **Alternative — the `claude-in-chrome` MCP (extension):** controls the user's *actual* Chrome window. Use it
  when the extension is connected (`list_connected_browsers` returns a browser) or when `chrome-devtools` isn't
  available this session.
- **Path B — session cookie + script (headless fallback):** `gh-upload.sh` scripts the web flow with a GitHub
  session cookie supplied via env. Use for headless / cron / no-interactive-browser runs.

> ✅ **Always confirm the browser is logged in first** (whichever MCP): read
> `document.querySelector('meta[name="user-login"]')?.content`. If it's **null** / the private-repo PR shows a 404
> ("Page not found" + a "Sign in to GitHub" form), the browser is logged out — **stop and ask the user to sign
> into GitHub in that window** (one time; the chrome-devtools profile then remembers it). **Never type their
> GitHub password yourself** — entering credentials is prohibited. This session check is the #1 failure point.

Either way, the files are the local evidence in `.claude/debug/<issue#>/` (gitignored) — pre-flight them first:
```bash
bash <this skill's base directory>/scripts/check-images.sh .claude/debug/<issue#>/   # exits non-zero on missing/empty/non-image
```

## Path A — the `chrome-devtools` MCP

Drives its own Chrome (persistent profile, signed into the user's GitHub). Tools may be deferred — load them with
one ToolSearch call (see [the tool-loading note](#tool-loading)). `upload_file` here accepts **any local path**
(including `.claude/debug/…`) — no "shared with this session" restriction.

1. **Open the target.** `list_pages` (or `new_page`) → `navigate_page` the tab to the issue/PR URL.
2. **Confirm the GitHub session — the step that bit us.** `evaluate_script`:
   `document.querySelector('meta[name="user-login"]')?.content`. If **null** / title is "Page not found"
   (private-repo 404 → logged out), **stop and ask the user to sign into GitHub in that window**, then retry.
   **Never type their GitHub password yourself.**
3. **Open a comment editor** where the media should go: `evaluate_script` `window.scrollTo(0, document.body.scrollHeight)`
   to mount the bottom "Add a comment" box (or **Edit** an existing comment to consolidate — no duplication).
4. **Un-hide the hidden file input, then upload.** The comment textarea is `#new_comment_field`; its attach control
   is the hidden `input#fc-new_comment_field`. Un-hide it via `evaluate_script` (see Gotchas), `take_snapshot` to
   get its `uid`, then **`upload_file`** `{ uid, filePath }` with the evidence path. GitHub inserts a
   `user-attachments/assets/…` reference into the textarea.
5. **Grab the URL or submit.** Read `#new_comment_field`'s value (`evaluate_script`) to capture each
   `https://github.com/user-attachments/assets/…` URL. Then **submit** (click the "Comment" button via
   `take_snapshot` → `click`), or reuse the captured URL in a `gh` body edit (`gh` can edit comment text once the
   URL exists — it just can't create it).
6. **Verify each file rendered** (contract below).

For ONE comment with multiple files + text: set the first heading into the textarea, `upload_file` (markdown is
inserted at the cursor), append the next heading via `evaluate_script`
(`ta.value += "…"; ta.dispatchEvent(new Event('input',{bubbles:true})); ta.setSelectionRange(ta.value.length, ta.value.length)`),
`upload_file` again, then submit. Poll `ta.value` until it contains `user-attachments/assets/` and no `Uploading`.

## Alternative — the `claude-in-chrome` MCP (extension)

Drive the user's **actual** Chrome window. Tools are deferred — load them with one ToolSearch call (see
[tool-loading](#tool-loading)).

1. **Pick the browser.** `list_connected_browsers` → if any are connected you **MUST** `AskUserQuestion` listing
   every browser (label = display name + deviceId) plus the literal final option
   *"Open a confirmation screen in every connected Chrome extension and let me select the right one there."* →
   then `select_browser` with the chosen deviceId (or `switch_browser` for the last option). If **none** are
   connected, use Path A (chrome-devtools) or Path B.
2. **Open the target in your own tab.** `tabs_create_mcp` → `navigate` to the issue/PR, and pass that `tabId` in every
   call: the user and other agents of the session share the existing tabs. Re-read refs after any page change.
   If the evidence is for a **public** PR or issue, upload through a public repo's comment box, never a private
   repo's: an attachment uploaded there may not be viewable by the public.
3. **Confirm the session** (`meta[name="user-login"]` via `javascript_tool`) — same as Path A step 2.
4. **Un-hide the file input + upload** via `find`/`read_page` → **`file_upload`** its `ref` with the path.
   ⚠️ `file_upload` may only accept files the **user has shared with this session** (attachments / the session
   outputs/uploads folders / connected folders). If a `.claude/debug/…` path is rejected, copy it into an allowed
   folder first, then upload that copy. (In Claude Code on Windows it accepted a plain local path; limit 10 MB per call.)
   If the comment box's file input is missing, reload once or try another public PR page (the URL works anywhere).
   **The new React issue/PR editor has no file input at all.** What works there: add a temporary one
   (`const i=document.createElement('input'); i.type='file'; i.id='tmp-up'; i.setAttribute('aria-label','temporary upload'); document.body.appendChild(i)`),
   `find` it, `file_upload` onto it, then paste its File into the comment textarea:
   `const dt=new DataTransfer(); dt.items.add(i.files[0]); ta.focus(); ta.dispatchEvent(new ClipboardEvent('paste',{clipboardData:dt,bubbles:true,cancelable:true}))`.
   Poll `ta.value` for `user-attachments/assets/` without `Uploading`, then `i.remove()`.
   To clear a React textarea, use the native setter (`Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype,'value').set.call(ta,'')`)
   plus an `input` event, reload, and check it is empty.
5. **Submit / capture the URL**, then **verify** (contract below).

## Path B — session cookie + `gh-upload.sh` (fallback: headless / cron)

One-time: `export GH_UPLOAD_COOKIE='<full github.com Cookie: header>'` (browser DevTools → Network → copy the
`Cookie:` request header; refresh ~weekly; a PAT will **not** work). Then upload → post in one step:
```bash
# prints inline markdown per file: ![name](user-attachments-url) for images, [name](url) otherwise
U="<this skill's base directory>/scripts/gh-upload.sh"
gh pr comment   <PR#>    --body "$(bash $U <owner/repo> .claude/debug/<issue#>/before.mp4 .claude/debug/<issue#>/after.mp4)"
gh issue comment <ISSUE#> --body "$(bash $U <owner/repo> <files…>)"
```
`gh-upload.sh` exits non-zero (and says why) on any failure. **Always still verify it rendered** (below).

## Verification contract

- ✅ Image src is a `user-attachments/assets/…` URL that resolved to
  `private-user-images.githubusercontent.com` with `naturalWidth > 0`; a video's src resolves the same with
  `videoWidth > 0`.
- ❌ Any local `.claude/debug/…` path, `file://` URL, or `raw.githubusercontent.com` link
  for an attachment — these will not render; redo the upload through the editor.

## Quick reference (TL;DR)

**Path 0 (default): `uv run --no-project scripts/upload.py OWNER/REPO <files…>`** → put the printed URLs in the body.
If Chrome cannot be reached: pre-flight (`check-images.sh`) → **Path A: `chrome-devtools` MCP** → `navigate_page` to the issue/PR →
**confirm `meta[name=user-login]` is set** (else ask the user to sign in — never their password) → scroll to the
comment box → un-hide `#fc-new_comment_field` → `take_snapshot` → `upload_file {uid, filePath}` → read the inserted
`user-attachments/assets/…` URL → submit.
**Alternative:** `claude-in-chrome` (extension) — pick browser (AskUserQuestion) → same flow with `file_upload`.
**Path B (headless):** `gh-upload.sh <owner/repo> <files…>` (needs `GH_UPLOAD_COOKIE`) → `gh pr/issue comment`.
Either way, confirm each `<img>`/`<video>` resolves to a `user-attachments` asset.

## Gotchas (driving GitHub's classic comment editor)

- **The file input is hidden, so it won't appear in a snapshot** (no `uid`/`ref` to target). The comment textarea
  is `#new_comment_field`; its attach control is the hidden `input#fc-new_comment_field`. **Un-hide it first**:
  `el.hidden=false; el.style.cssText='position:fixed;left:8px;top:8px;width:160px;height:30px;opacity:1;z-index:99999'`
  → then `take_snapshot` (chrome-devtools) / `find`+`read_page` (claude-in-chrome) for it → `upload_file` /
  `file_upload`.
- **Don't overwrite the textarea after an upload.** Setting `.value` wholesale wipes inserted attachment markdown;
  append with `ta.value += …` + dispatch an `input` event (see Path A multi-file note).
- **Wait for each upload to finish** before submitting: poll `ta.value` until it contains
  `user-attachments/assets/` and no `Uploading`.
- **Logged-out browser** = the #1 failure: a private-repo PR shows a 404 + a "Sign in to GitHub" form and
  `meta[name=user-login]` is null. Don't proceed — ask the user to sign in (never enter the password yourself).
  For chrome-devtools this is a **one-time** sign-in: its persistent profile remembers the session afterwards.

<a name="tool-loading"></a>
## Tool loading

Tools are deferred — load the set you need in **one** ToolSearch call.
- **chrome-devtools (Path A):**
  `select:mcp__chrome-devtools__list_pages,mcp__chrome-devtools__new_page,mcp__chrome-devtools__navigate_page,mcp__chrome-devtools__evaluate_script,mcp__chrome-devtools__take_snapshot,mcp__chrome-devtools__upload_file,mcp__chrome-devtools__click`
- **claude-in-chrome (alternative):**
  `select:mcp__claude-in-chrome__list_connected_browsers,mcp__claude-in-chrome__select_browser,mcp__claude-in-chrome__tabs_context_mcp,mcp__claude-in-chrome__tabs_create_mcp,mcp__claude-in-chrome__navigate,mcp__claude-in-chrome__javascript_tool,mcp__claude-in-chrome__find,mcp__claude-in-chrome__read_page,mcp__claude-in-chrome__file_upload`
</content>
