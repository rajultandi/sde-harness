# sde-harness

A Claude Code plugin (and its own one-plugin marketplace) holding these skills:

- `oss-contribute`: scouts popular repos that merge outside PRs and raises evidenced PRs. The playbook is in its `references/`.
- `flow-setup`: scaffolds a per-project `/flow` (analyse → reproduce → implement → review → evidence → draft PR)
  with browser-harness e2e and narrated before/after videos. Use it in a project by saying "set up flow here".
- `github-file-upload`: uploads videos and screenshots to a PR or issue so they render inline.

Layout: `.claude-plugin/plugin.json` + `marketplace.json`, skills in `skills/<name>/SKILL.md`.
Check machine deps with `sh skills/flow-setup/scripts/bootstrap.sh --check`.

## Maintaining

- Edit skills here, then bump `version` in `.claude-plugin/plugin.json`, run `claude plugin validate .`, commit and push.
- Consumers mount this repo as a git submodule and enable it through a project-scoped directory marketplace;
  see README "Use in a project". They pick up changes with `git submodule update --remote sde-harness`.
- Generic skills only: no personal data, machine paths or secrets. Per-user values (git identity, `$OSS`) are asked for at run time.
