---
name: pr-automation
description: Run a task fully autonomously from request to a raised, merge-ready pull request without asking the user anything. Decides at each fork, fixes the bugs and issues it finds on the way, verifies, branches, commits, pushes, opens the PR, then drives CI and review feedback until it can merge. Use when the user says "pr automation", "/pr-automation", "don't ask me, just do it and raise a PR", "keep working till the PR is merged", "I'm busy, handle it", or gives a task and wants it shipped without check-ins. With "oss"/"open source", or no task and nothing in progress, it runs the oss-contribute loop autonomously - find bugs in popular repos, fix them, open the PRs and drive them to merge.
argument-hint: "<task> | oss — what to build or fix; 'oss' = find and fix open-source bugs; empty = finish the work in progress, else oss"
allowed-tools: Bash, PowerShell, Read, Write, Edit, Glob, Grep, Agent, Skill
---

# PR automation

The user is busy. Treat this as standing permission: **never ask, never end a turn on a question or
"want me to…?"**. At every fork, pick the better option, say in one line what you picked and why,
and keep going. The only output the user needs is the final report.

## Loop

1. **Understand.** Read the task (`$ARGUMENTS`, or the work in progress in this conversation), the code
   it touches and the repo's own rules (`CLAUDE.md`, `CONTRIBUTING.md`, PR template). If a memory or
   `## Learned` note applies, follow it.
2. **Branch.** If on the default branch, create `feat/<slug>` or `fix/<slug>`. In a submodule
   workspace, work inside the submodule.
3. **Do the work.** The smallest complete change.
4. **Verify for real.** Run the tests, linters, type checks and validators the repo has (look in
   `package.json`, `Makefile`, `pyproject.toml`, CI workflow files, `CLAUDE.md`). For scripts and
   skills, run them on real input. New non-trivial logic gets a test or self-check.
   Commit before any check that swaps in the base branch's files, and run long suites in the
   background with output to a file so a timeout can't lose the totals.
5. **Fix what you find.** Any bug, failing check or broken edge case hit in steps 3–4, including ones
   not caused by your change but blocking it, gets fixed now (root cause, not a workaround), then
   back to step 4. Unrelated pre-existing bugs: fix if small and safe, otherwise list them in the PR.
6. **Self-review the diff** (`git diff <default>...HEAD`) as a reviewer would: correctness, secrets,
   personal data in public repos, leftover debug code. Fix, re-verify.
7. **Ship.** Stage only your own files (other sessions may share the tree; no `git add -A`), commit (repo's message style + any required attribution), push with `-u`, open the PR
   with `gh pr create` in the repo's PR format: what changed, why, how it was verified.
8. **Drive to merge.** Watch `gh pr checks <n> --watch` and `gh pr view <n> --comments`. Fix failing
   CI and answer or apply review comments, push, repeat. Wait between polls with a background
   command or a scheduled wakeup, not a busy loop.
9. **Merge rule.**
   - Repo the user owns, checks green (or none), self-review clean: squash-merge
     (`gh pr merge <n> --squash --delete-branch`), then update anything that points at it (e.g. a
     parent repo's submodule pointer: commit and push that too).
   - Anyone else's repo: never merge and never ping maintainers repeatedly; leave it merge-ready and
     keep handling CI/review.

## Open-source mode (`oss`, or empty with no work in progress)

Run the `sde-harness:oss-contribute` skill end to end, with these overrides (they are the user's
standing instruction, given 2026-12-18):

- **No approval stop.** Skip "stop after Phase 5 for approval": upload the video, open the PR
  (Phase 6), then watch it (Phase 7) with `/loop` or `ScheduleWakeup` until it is merged or closed.
- **Keep going.** "No good candidate" in one repo means scout the next one, not end the run. After a
  PR is open, pick the next candidate while CI and review run. Keep at most 3 open PRs at once, one
  per repo, and stop adding new ones when 3 are waiting on review.
- **Fix what review and CI find** with new commits (never amend or force-push). Reproduce a bot's
  finding before changing code. Close your own PR if a maintainer declines it.
- **The repo's own rules beat this skill.** Before claiming, read the repo's `CLAUDE.md`, `AGENTS.md`,
  `CONTRIBUTING.md` and PR template. Skip, or park, repos that:
  - need an `accepted`/`triage/accepted`/`ready` label or assignment the issue lacks (park: claim,
    reproduce, write nothing more, note it in memory and check back later);
  - require a person to approve each agent comment or push (e.g. vllm-project/aibrix), or require the
    human to write the PR description (e.g. open-telemetry): these cannot run unattended, so skip
    them;
  - ban AI agents from opening PRs (e.g. jax-ml/jax).
- **Lock and speed.** Create `$OSS/_evidence/<repo>-<issue>/` the moment you pick an issue (other
  sessions check it), and go from claim to opened PR in the same session: a claimed issue left a day
  gets taken by someone else.
- **Memory.** Keep `open-oss-prs` in auto-memory up to date (opened, merged, closed, parked).

## Still stop for

Asking is replaced by deciding, but these stay off-limits without the user's explicit word in this
conversation: destroying data or force-pushing shared branches, spending money, sending messages or
submitting forms as the user outside GitHub, posting where a repo's rules ban unapproved agent
activity, and committing secrets. If the only way forward is one of these, finish everything else and
put that single blocked item at the top of the report.

## Report (the only thing the user reads)

3–6 lines: PR link and state (merged / merge-ready / waiting on CI or review), what changed, bugs found
and fixed on the way, how it was verified, and anything blocked or left for later.
