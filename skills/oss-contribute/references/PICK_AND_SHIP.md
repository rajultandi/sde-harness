# One evidenced UI bug-fix PR to a career-relevant repo

Goal: raise ONE evidenced bug-fix pull request, for a bug visible in the web UI, to the first repo in
your candidate list that allows it. The companies are plausible future clients or employers for a
freelance AI-agent engineer based in Europe. Move to the next candidate only if the previous yields
no suitable bug or its rules block outside PRs.

Read first, in full; they are the rules and override this sheet where they differ:
- `$OSS/_evidence/BRIEF.md` including the ADDENDUM (selection and claim
  rules, prepare-not-open cases, three-part narrated and captioned video, real running app for UI
  changes, zero focus changes, no Co-Authored-By, machine limits and ports, final report format).
- The chosen repo's CONTRIBUTING, PR template and any AI-contribution policy. If it forbids or
  restricts AI-assisted PRs, disables outside PRs, or requires assignment/approval/a vouch before a
  PR, respect that: pick another repo, or prepare without opening and say so.
- Worked example of the expected output: `examples/` in this skill (PR body, build_video.py, drive_ui.py).

Steps:
1. Fork if needed (`gh repo fork <repo> --clone` into `$OSS/`; `gh`
   needs the sandbox disabled; shallow clone for large repos). Branch off the default branch.
2. Find a real bug with a visible UI symptom and a small fix (ideally under ~40 changed lines): an
   open, unassigned, unclaimed bug issue with clear repro and no open PR; or, where the repo accepts
   PRs without an issue, a clear defect you find yourself in the running app. Prefer a functional
   defect (wrong state, wrong data shown, an action that fails or is wrongly enabled/disabled, a
   search or filter that misses, a layout that breaks) over label/pluralisation polish. Check no
   existing PR or recent commit covers it.
   Work on EXISTING open issues only. Never file a new issue yourself (account owner, 2026-11-16):
   if no existing issue fits, stop and report the bug you would file; the owner decides.
3. Reproduce it in the genuine running app BEFORE writing code. Use the lightest documented way to
   run the app; avoid stacks needing more than about 4 GB. If it cannot run locally within that,
   move to the next candidate.
4. Fix minimally in repo style; add a regression test where the repo has tests for that area; run
   the single relevant test file and lint/format on changed files only.
5. Record the evidence video per BRIEF.md ADDENDUM section D: before, after, then at least two edge
   cases and two unchanged behaviours (for a terminal demo those are narration only, and
   `scripts/terminal_video.py` builds the whole video); `say` narration plus burned-in captions via Pillow PNG
   overlays (this ffmpeg has no libass/drawtext); 90 seconds maximum. Look at a frame from each of
   the three parts with a caption on screen before uploading. Store everything in
   `oss/_evidence/<repo>-<issue-or-slug>/`. Upload with the github-file-upload method in BRIEF.md.
   Reuse an already-approved browser-harness daemon name if one is alive; a new name makes Chrome
   show an "Allow remote debugging?" prompt. If it appears, do the skill's `mac-approve` step once;
   never leave it sitting.
6. Open the PR with the repo's template, linking the issue with a closing keyword if one exists, the
   video, a simple top-down mermaid before/after diagram (short labels; no HTML, colons or
   parentheses), the list of checks the video shows, and a one-line disclosure that AI tools
   assisted. Say who checked what: never write that the user tested or verified something unless they did.
7. CLA: accepting one is a legal act by the user. Accept only if this user has said so for these contributions; then
   post exactly the sentence the bot asks for, once. Otherwise, or if signing needs a web page or OAuth click, give
   the user the link in your report.
8. Check `gh pr checks` after ~10 minutes, then send the final report whether or not CI has
   finished (do not go idle waiting). Fix what your change broke with new commits only (never amend
   or force-push). If a review bot leaves a valid finding, fix it in a new commit and resolve the
   thread; do not reply in threads.

Hard rules:
- No `Co-Authored-By` or AI trailer in commits.
- Where DCO sign-off is required, ask the user which real name and email to sign with (it is a legal statement and
  becomes public), then `git -c user.name="<real name>" -c user.email="<email>" commit -s`. Never guess it.
- Never activate, raise or focus a browser window or run `open`; background tabs with focus
  emulation only; close only tab ids you created.
- Post no comments other than the PR itself, at most one claim comment where the repo's rules
  require it, and a CLA signing sentence if asked.
- Stop every server and container you start and say so.
- Stay inside your clone and evidence directory; touch nothing else under
  `$WORKSPACE` and no Docker container that belongs to your own projects.
- Keep personal details of the account owner out of any search query or external request.
- Other heavy agents share this machine and swap is nearly full: check `uptime` before each heavy
  step and wait only if the 1-minute load is above 25 (macOS indexing alone holds it at 15-20) or a
  command is killed for memory. Never park in a wait loop and go idle; if you must wait, say so and
  retry within a few minutes.

Final report: repo chosen and why the others were skipped; issue URL if any; PR URL (or "prepared,
not opened" and why); bug and fix in two sentences; test command and result; video URL and the
checks it shows; CLA and CI status; anything unverified or left running; candidates considered and
rejected with a few words each; whether the company's careers page lists contract, freelance or
remote-Europe engineering roles (URL only, no application).
