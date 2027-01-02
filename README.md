# sde-harness

**A Claude Code plugin that turns an AI coding agent into a careful open-source contributor.**
It finds issues worth fixing in popular repos, fixes them with a regression test, records a narrated
before/after video in the real running app, and prepares the pull request in each repo's own format.
A human approves every step that goes out under their name.

## Why

AI agents can write a patch fast, but maintainers close most AI-generated PRs: the fix is unproven, the
issue was already claimed, or the PR ignores the repo's rules. sde-harness makes the agent work the way a
good contributor does:

- **Pick well.** Only repos that actually merge outside PRs, only unclaimed issues.
- **Prove it.** Reproduce the bug on `main`, fix it, add a test, and show it working on video.
- **Respect the repo.** Follow its CONTRIBUTING file, CLA/DCO, PR template, and AI-disclosure policy.
- **Keep a human in the loop.** Nothing is pushed, posted, or submitted without the user's yes.

## How it works

```mermaid
flowchart LR
    A[scout.py<br/>rank repos & issues<br/>via GitHub API] --> B[Reproduce bug<br/>on main]
    B --> C[Fix +<br/>regression test]
    C --> D[Drive real app<br/>in Chrome via CDP]
    D --> E[Narrated, captioned<br/>before/after video]
    E --> F[Upload inline<br/>to GitHub]
    F --> G[Draft PR in<br/>repo's format]
    G --> H[Watch reviews<br/>& CI]
```

## Skills

| Skill | What it does |
|---|---|
| [`oss-contribute`](skills/oss-contribute/SKILL.md) | The full loop above. `scripts/scout.py` ranks repos by recent outside-PR merges, stars, and issue freshness (read-only GitHub queries). `scripts/prcheck.sh` reports new reviews and failing checks on your open PRs. Rules in `references/BRIEF.md`; a real worked example in `examples/`. |
| [`flow-setup`](skills/flow-setup/SKILL.md) | Adds a per-project `/flow` command: analyse → reproduce → implement → review → evidence → draft PR. Drives the app in your signed-in Chrome with browser-harness; `scripts/narrate.mjs` and `scripts/render.mjs` build the narrated video. |
| [`github-file-upload`](skills/github-file-upload/SKILL.md) | Uploads screenshots and videos so they render inline in PRs and issues. GitHub's `user-attachments` endpoint isn't reachable from the REST API, so this goes through your signed-in browser. |
| [`apply-jobs`](skills/apply-jobs/SKILL.md) | Shortlists jobs that fit your profile and fills applications in Chrome from your own `profile.json` and resumes, stopping for approval before each submit. Per-site playbooks in `references/playbooks/` grow as it meets new sites. |
| [`github-profile`](skills/github-profile/SKILL.md) | Makes your GitHub profile recruiter-ready from your own `profile.json` and resume: name, bio, links, "Available for hire", a profile README, pinned showcase repos, and tidy repo visibility (secret scan first, asks before any change). |
| [`linkedin-profile`](skills/linkedin-profile/SKILL.md) | Rewrites your LinkedIn for the roles you're targeting from your own `profile.json` and resume: headline, About, top skills, skills, projects and services, in Chrome. Backs up the text it replaces, asks once before changing anything, and leaves Experience alone unless told otherwise. |
| [`linkedin-scheduling`](skills/linkedin-scheduling/SKILL.md) | Turns your real work into a learning-in-public LinkedIn series: reviews LinkedIn and GitHub, builds a storyline from verified dates, writes one month of daily posts, fact-checks every line, makes narrated and captioned videos for key days, and schedules them in LinkedIn's own scheduler, then checks the scheduled list. |

The skills hold no personal data: names, git identity, and paths are read from your files or asked for at run time.

Three more run with fewer or no check-ins, so read them before use: [`automation`](skills/automation/SKILL.md) (any job, never
asks), [`pr-automation`](skills/pr-automation/SKILL.md) (opens PRs, and merges them in repos you own) and
[`learn`](skills/learn/SKILL.md) (reads your past Claude Code transcripts and edits your global `CLAUDE.md` and memory).

## Tech

Claude Code plugin & skills · Python (`scout.py`, GitHub data via `gh`) · Node.js (video rendering & narration)
· Chrome DevTools Protocol via browser-harness · ffmpeg · GitHub CLI · Bash

## Install

Requirements: [Claude Code](https://claude.com/claude-code), `gh` (signed in with `gh auth login`), `ffmpeg`, `uv`, Node 20+.

User-wide:

```sh
claude plugin marketplace add rajultandi/sde-harness
claude plugin install sde-harness@sde-harness
```

Or per project, as a submodule:

```sh
git submodule add https://github.com/rajultandi/sde-harness.git sde-harness
claude plugin marketplace add ./sde-harness --scope project
claude plugin install sde-harness@sde-harness --scope project
```

Then set up machine dependencies. This installs what it can, including browser-harness and the third-party
[ponytail](https://github.com/DietrichGebert/ponytail) plugin, whose hooks run in every Claude Code session, and
reports the rest. Add `--check` to only report:

```sh
sh skills/flow-setup/scripts/bootstrap.sh
```

The skills appear as `sde-harness:oss-contribute`, `sde-harness:flow-setup`, `sde-harness:github-file-upload`
and `sde-harness:apply-jobs`. To update a submodule install: `git submodule update --remote sde-harness`.

## Usage

In Claude Code, just ask:

- *"Scout good repos to contribute to"*: ranked shortlist, writes nothing.
- *"Raise an evidenced PR to sveltejs/svelte"*: one issue, end to end, stopping before the PR opens.
- *"Check my open PRs"*: new review comments and failing CI.
- *"Set up flow here"*: adds `/flow` to the current project.
- *"Apply for jobs"*: shortlist and fill applications from your profile.

You review the video and PR body, then open the PR yourself.

## Rules that keep PRs welcome

- Work only on existing, unclaimed issues; never spam new ones. Claim first where the repo asks.
- Follow each repo's CONTRIBUTING / AGENTS.md exactly.
- Disclose AI assistance honestly; don't claim you personally tested what the agent tested.
- Keep fixes small and only a few PRs open per repo at a time.
- The video shows the product working, not test runs or git commands.

## Limitations

- Narration uses macOS `say`, or the built-in voice on Windows; on Linux, swap in another text-to-speech tool.
- Browser driving needs a running Chrome with remote debugging enabled.

## Maintaining

Edit skills in `skills/<name>/SKILL.md`, bump `version` in `.claude-plugin/plugin.json`, run
`claude plugin validate .`, then commit and push.
