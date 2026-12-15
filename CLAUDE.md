# sde-harness — /flow dev loop

Source copies of the `oss-contribute`, `flow-setup` and `github-file-upload` skills (installed to ~/.claude/skills).
`oss-contribute` scouts popular repos that merge outside PRs and raises evidenced PRs (playbook in its `references/`).
`flow-setup` scaffolds a per-project `/flow` (analyse → reproduce → implement → review → evidence → draft PR)
with browser-harness e2e and narrated before/after videos. To use in a project: open it and say "set up flow here".
Check machine deps: `sh skills/flow-setup/scripts/bootstrap.sh --check`.
The pinned plugin marketplace `burrows99/claude-harness` is private/unreachable from this gh account;
`ponytail` was installed from its upstream `DietrichGebert/ponytail` instead (unpinned).

Copies of these skills also live in `../.claude/skills/` so Claude Code loads them as project skills in this workspace.
Edit them here, then sync: `cp -R sde-harness/skills/* .claude/skills/` (from the repo root).
