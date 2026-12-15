---
name: flow-setup
description: Set up the whole /flow development loop in ANY project — a project-level /flow command (analyse → reproduce → implement → review → evidence → draft PR) plus browser e2e driving with browser-harness in the user's real Chrome, narrated before/after videos (captions + macOS voice) and PR attachments through their own GitHub session. Use when the user says "set up flow / the flow / e2e / evidence here", "make /flow work in this project", "record narrated before/after evidence", or a project has no /flow yet. Also the reference for driving and recording once set up.
---

# flow-setup: /flow + narrated browser evidence for any project

`/flow` is PER PROJECT (`<project>/.claude/commands/flow.md`): each project's loop knows its own stack, sign-in,
checks and conventions. This global skill only SETS IT UP and holds the shared mechanics.

Claude drives the app itself with **browser-harness** (`browser-harness <<'PY' … PY`, Python helpers such as
`new_tab`, `goto_url`, `js`, `click_at_xy`, `fill_input`, `capture_screenshot`, `upload_file`, `start_recording`;
its own skill `browser-harness` lists them). It attaches to the user's RUNNING Chrome over CDP, so their logins
(GitHub included) are there. There is no spec framework: the scenario lives in the PR or ticket. Our own tooling is
JavaScript only: `scripts/narrate.mjs` and `scripts/render.mjs` next to this file.

## 1. Machine setup (once; check each, fix only what is missing)

`sh scripts/bootstrap.sh` checks and installs what it can (node, git, ffmpeg, gh + auth, browser-harness, the
ponytail plugin) and prints what only the user can do. The rows below are the browser parts.

| Need | Check | Fix (the USER does anything marked user) |
|---|---|---|
| browser-harness | `browser-harness --version` | `uv tool install --python 3.12 --upgrade browser-harness`, then `browser-harness skill > ~/.claude/skills/browser-harness/SKILL.md` |
| ffmpeg, macOS `say` | `ffmpeg -version`, `say -v '?'` | `brew install ffmpeg` |
| Chrome remote debugging | `browser-harness --doctor` | user: open `chrome://inspect/#remote-debugging`, tick "Allow remote debugging for this browser instance" |
| App data access | doctor reads Chrome's `DevToolsActivePort` without "Operation not permitted" | user: System Settings → Privacy & Security → App Data (or Full Disk Access) → enable the terminal/IDE running `claude`, then restart it |
| Per-connection Allow | first call prints "Chrome is asking Allow remote debugging?" | user clicks Allow, or `browser-harness mac-approve` |

Inside Claude Code's sandbox, run every `browser-harness` call (and `gh`, which needs the network) with
`dangerouslyDisableSandbox: true`; the sandbox blocks Chrome's files and browser-harness's own `~/.config` dir.

## 2. Scaffold it into a project

1. Copy `scripts/narrate.mjs` and `scripts/render.mjs` (next to this file) into `<project>/e2e/`.
2. `.gitignore`: evidence is attached to PRs, never committed:
   ```
   /e2e/*
   !/e2e/*.md
   !/e2e/*.mjs
   ```
3. Write the project's own skill from `templates/project-e2e-SKILL.md` into `<project>/.claude/skills/e2e/SKILL.md`,
   filling in what you find in the repo (README, compose files, package scripts, auth code): how to start the stack,
   the URL(s), how to sign in as a test user WITHOUT typing a real password (seed/impersonation/dev login), and how
   to seed data through the app's API. Ask the user only for what the repo cannot tell you.
4. Write the project's `/flow` from `templates/project-flow.md` into `<project>/.claude/commands/flow.md`, filling
   in where issues live, the base branch, the lint/typecheck/test commands and commit conventions (read the repo's
   CLAUDE.md, CI config and package scripts). If the project already has a `/flow`, update it rather than replace it.
5. Point the project's CLAUDE.md at the `e2e` skill and `/flow` in one short paragraph.
6. Prove it: run `/flow` on a small, harmless issue (or one the user picks) as a DRAFT PR, and check the evidence
   comment renders. Close that PR if it was only a test.

## 3. Drive and record

```bash
browser-harness <<'PY'
tid = cdp("Target.createTarget", url="http://localhost:3000/", newWindow=True, background=True)["targetId"]
switch_tab(tid); assert current_tab()["targetId"] == tid; wait_for_load()   # your own window, before recording
start_recording("<ticket>-before")                      # survives across browser-harness calls
PY
node e2e/narrate.mjs "Before: the menu reads Profile."  # caption on the page + spoken line, at this moment
browser-harness <<'PY'
...drive...
capture_screenshot("/abs/path/e2e/evidence/<ticket>/before-menu.png")
print(stop_recording())
PY
node e2e/render.mjs "<printed recording dir>" e2e/evidence/<ticket>/before.mp4
```

- Work in the user's own Chrome profile (their logins) but in YOUR OWN WINDOW: open pages with
  `tid = cdp("Target.createTarget", url=..., newWindow=True, background=True)["targetId"]`, then `switch_tab(tid)` and
  `assert current_tab()["targetId"] == tid` before EVERY step (and before each `narrate.mjs`, which captions the
  current tab). Close only ids you created: `cdp("Target.closeTarget", targetId=tid)`. Never `new_tab()`,
  `ensure_real_tab()` or a bare `close_tab()`: a silently failed switch once drove and closed the user's own tabs.
- Show third-party UIs (CRMs, EHRs, payment dashboards) for real, signed in through the user's profile; never mock one.
- BEFORE on the base branch, AFTER on the feature branch, the SAME user/data on both sides.
- Narrate what the next screen proves, in plain words. `render.mjs` holds each screen until its line is spoken.
- Read every still (and a few frames of each video) before citing it: it must show the claim, with no caption,
  modal or fold hiding it. One frame per helper call, so a `wait(1)` after a change gives the viewer time to see it.

## 4. Attach to the PR (renders inline)

GitHub only renders `user-attachments` URLs, which `gh` cannot create. Upload through the user's signed-in Chrome:

```bash
browser-harness <<'PY'
tid = cdp("Target.createTarget", url="https://github.com/<owner>/<repo>/pull/<n>", newWindow=True, background=True)["targetId"]
switch_tab(tid); assert current_tab()["targetId"] == tid; wait_for_load()
print(js("document.querySelector('meta[name=\"user-login\"]')?.content"))   # None → ask the user to sign in; never type a password
js("window.scrollTo(0, document.body.scrollHeight)"); wait(2)
upload_file("#fc-new_comment_field", ["/abs/before.mp4", "/abs/after.mp4", "/abs/after-menu.png"])
for i in range(60):
    v = js("document.getElementById('new_comment_field').value")
    if v.count("user-attachments") >= 3 and "Uploading" not in v: break
    wait(2)
print(v)                                    # files land in upload order
js("(() => { const t = document.getElementById('new_comment_field'); t.value=''; t.dispatchEvent(new Event('input',{bubbles:true})); })()")
cdp("Target.closeTarget", targetId=tid)
PY
gh pr comment <n> --body-file <captioned body using those URLs>
```

Check the posted comment renders (GitHub labels each video player with its file name: confirms before/after).
