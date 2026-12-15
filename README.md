# sde-harness

A Claude Code plugin, formerly the "Evidenced PR kit".

A Claude Code setup for raising pull requests to any project with **proof attached**: the bug reproduced on `main`, the fix, and edge cases, as a short narrated, captioned video recorded in the real running app (or a terminal demo for CLIs and libraries).

## What's inside

| Path | What it is |
|---|---|
| `skills/oss-contribute/` | Claude Code skill. Scouts popular, outside-contributor-friendly repos (`scripts/scout.py`), vets an unclaimed issue or self-found bug, and runs the whole evidenced-PR loop; playbook in `references/`, examples in `examples/`, review watcher `scripts/prcheck.sh`. |
| `skills/flow-setup/` | Claude Code skill. Sets up a `/flow` loop in any repo (analyse, reproduce, implement, review, evidence, draft PR), drives your real Chrome with browser-harness, and records narrated before/after videos (`scripts/render.mjs`, `scripts/narrate.mjs`, `scripts/bootstrap.sh`). |
| `skills/github-file-upload/` | Claude Code skill. Uploads videos/screenshots to a GitHub PR or issue so they render inline (`user-attachments` URLs), through your signed-in browser. |
| `skills/apply-jobs/` | Claude Code skill. Finds jobs that fit you and fills their applications in your signed-in Chrome, from your own `job-apply/profile.json` and resumes (format in `references/profile-schema.md`), stopping for your yes before each submit. Per-site playbooks (`references/playbooks/`) grow as it meets new job sites. |
| `playbook/BRIEF.md` | The full rules an agent follows per PR: picking an issue, repo etiquette (CLA, DCO, AI-disclosure, claim-first repos), the 3-part evidence format, skip lists, resource limits. |
| `playbook/PICK_AND_SHIP.md` | Short step-by-step: pick an unclaimed issue, fork, fix, record, write the body, open the PR. |
| `playbook/prcheck.sh` | Lists new review threads, comments and failing checks on all your open PRs since the last run. Run it every 10 minutes (e.g. with Claude Code's `/loop 10m`). |
| `examples/` | A real example: `drive_ui.py` (browser-harness script that drives the app and grabs frames), `build_video.py` (frames + macOS `say` narration + Pillow captions → `evidence.mp4`), and the PR body that shipped with it. |

## Setup

1. Install [Claude Code](https://claude.com/claude-code), `gh` (signed in with `gh auth login`), `ffmpeg`, `uv`, Node 20+, Docker.
2. Install the plugin (see "Use in a project" below), or user-wide: `claude plugin marketplace add rajultandi/sde-harness && claude plugin install sde-harness@sde-harness`.
3. Run `bash skills/flow-setup/scripts/bootstrap.sh` from this repo (installs browser-harness and checks the tools).
4. Pick a working folder for clones and evidence and set it once: `export OSS=~/oss` (the playbook refers to `$OSS` and `$OSS/_evidence`).
5. In `playbook/prcheck.sh`, replace `<your-org>|<your-github-user>` with the orgs to exclude from "outside" PRs (your own).
6. In the playbook, replace `<Your Name>` / `<you@example.com>` with your git identity (used for DCO sign-off).

## How to use

In Claude Code, inside `$OSS`:

> Read playbook/BRIEF.md and playbook/PICK_AND_SHIP.md. Find one unclaimed bug issue in <org/repo>, fix it, record the 3-part evidence video and prepare the PR. Don't open it; report back.

Then review the video and body yourself, upload the video with the `github-file-upload` skill, and open the PR with the `gh pr create` command the agent gives you.

Rules that keep PRs welcome:
- Work only on existing issues nobody has claimed; never spam new issues. If a repo asks you to claim or wait for a maintainer, do that first.
- Follow each repo's CONTRIBUTING / AGENTS.md exactly (CLA, DCO, commit format, PR template).
- Disclose AI assistance honestly, and don't claim you personally tested what the agent tested.
- Keep fixes small, and keep only a handful of PRs open per repo at a time.
- The video shows the product working, not test runs or git commands.

## Use in a project

Mount it as a submodule and enable the plugin at project scope:

```sh
git submodule add https://github.com/rajultandi/sde-harness.git sde-harness
claude plugin marketplace add ./sde-harness --scope project
claude plugin install sde-harness@sde-harness --scope project
```

The skills then appear as `sde-harness:oss-contribute`, `sde-harness:flow-setup`, `sde-harness:github-file-upload` and `sde-harness:apply-jobs`.
To update: `git submodule update --remote sde-harness`, then commit the new pointer.
