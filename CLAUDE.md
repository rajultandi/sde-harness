# sde-harness

A Claude Code plugin (and its own one-plugin marketplace) holding these skills:

- `oss-contribute`: scouts popular repos that merge outside PRs and raises evidenced PRs. The playbook is in its `references/`.
- `flow-setup`: scaffolds a per-project `/flow` (analyse → reproduce → implement → review → evidence → draft PR)
  with browser-harness e2e and narrated before/after videos. Use it in a project by saying "set up flow here".
- `github-file-upload`: uploads videos and screenshots to a PR or issue so they render inline.
- `apply-jobs`: shortlists fitting jobs and fills applications in the user's Chrome from their own `job-apply/profile.json` and resumes, asking before each submit. Per-site form playbooks are in its `references/playbooks/`.
- `github-profile`: makes the user's GitHub profile recruiter-ready (bio, links, hire flag, profile README, pins, repo tidy-up) from their own profile and resume, in Chrome.
- `linkedin-profile`: rewrites the user's LinkedIn headline, About, top skills, skills, projects and services for their target roles from their own profile and resume, in Chrome; backs up replaced text and leaves Experience alone.
- `linkedin-scheduling`: writes a fact-checked, one-month learning-in-public LinkedIn series from the user's commits and PRs, builds narrated captioned videos (`scripts/build_video.py`), and schedules it in LinkedIn's own scheduler in Chrome.
- `learn`: digests every Claude Code transcript since its last run and merges the lessons (corrections, repeated asks, recurring tool errors) into `~/.claude/CLAUDE.md` `## Learned` and per-project auto-memory, so later tasks improve.
- `pr-automation`: runs a task (or, with `oss`, the oss-contribute loop) end to end without asking: decides, fixes what it finds, verifies, opens the PR and drives CI and review to merge.
- `automation`: does any job (code, setup, machine, docs, media, browser) without asking and keeps going until the bug or issue is verified fixed; code changes go on to pr-automation.

Layout: `.claude-plugin/plugin.json` + `marketplace.json`, skills in `skills/<name>/SKILL.md`.
Check machine deps with `sh skills/flow-setup/scripts/bootstrap.sh --check`.

## Maintaining

- Edit skills here, then bump `version` in `.claude-plugin/plugin.json`, run `claude plugin validate .`, commit and push.
- Consumers mount this repo as a git submodule and enable it through a project-scoped directory marketplace;
  see README "Install". They pick up changes with `git submodule update --remote sde-harness`.
- Generic skills only: no personal data, machine paths or secrets. Per-user values (git identity, `$OSS`) are asked for at run time.
