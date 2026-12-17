---
name: learn
description: Learn from every Claude Code transcript up to now and write the lessons into the markdown Claude loads each session (auto-memory and ~/.claude/CLAUDE.md), merging with what earlier runs learned so each run makes the next task go better. Use when the user says "learn", "/learn", "learn from our chats/transcripts", "improve yourself from history", "remember what went wrong", or "update your lessons".
argument-hint: "[--all] — re-read every transcript instead of only those since the last run"
allowed-tools: Bash, Read, Write, Edit, Glob, Grep, Agent
---

# Learn from transcripts

Goal: turn past sessions into short, durable rules so the next prompt goes right the first time.
Each run reads only what is new since the last run (a watermark), then **merges** into the existing
notes: add, sharpen, dedupe, delete what turned out wrong. Never just append.

## 1. Digest the transcripts

```bash
node "<this skill's base directory>/scripts/digest.mjs" $ARGUMENTS > "<scratchpad>/digest.txt"
wc -c "<scratchpad>/digest.txt"
```

The digest keeps, per session: `USER:` prompts (the user's own words, deduped), `TOOL-ERROR:` lines
(failed or denied tool calls) and a short `CLAUDE:` line per reply. Injected context is dropped.
Flags: `--all` (ignore the watermark), `--since <ISO>`, `--project <dir-name under ~/.claude/projects>`.

If the digest is over ~150 KB, read it in parts with Read offset/limit, or hand each
`=== project ===` block to a subagent that returns candidate lessons in the format of step 2.

## 2. Find the lessons

Look for signal, not summary. Strongest first:

1. **Corrections**: the user says no, stop, wrong, not that, I said, again, why did you, or redoes the request. What did Claude do and what did they want instead?
2. **Repeated asks**: the same instruction in two or more sessions means it should already be known.
3. **Tool failures that recur**: same error twice (wrong path style, missing tool, denied action, flaky site); record the working fix.
4. **Confirmed approaches**: the user praised or accepted something non-obvious; keep doing it.
5. **Facts about the user/projects** that later tasks need (roles, accounts, where things live, deadlines with absolute dates).

Skip: one-off task details, anything the repo/git/CLAUDE.md already says, secrets, passwords,
tokens, other people's personal data, and anything that only mattered inside one conversation.

## 3. Write them where they get loaded

Read the targets first, then merge.

| Lesson is about | Write to |
|---|---|
| How Claude should behave everywhere (style, workflow, tool habits) | `~/.claude/CLAUDE.md`, section `## Learned` (create the file/section if missing) |
| One project, the user, or an external resource | that project's auto-memory: `~/.claude/projects/<project-dir>/memory/<slug>.md` plus a one-line pointer in its `MEMORY.md`, using the frontmatter format the memory system already uses (`name`, `description`, `metadata.type`: user / feedback / project / reference; feedback and project notes get **Why:** and **How to apply:** lines) |
| A skill in a plugin the user owns (e.g. sde-harness) | do **not** edit it here; list it under "Suggested skill edits" in the report |

Rules for writing:
- One rule per bullet / one fact per memory file, imperative and specific: "On Windows Bash use `/c/...` paths inside heredocs" beats "be careful with paths".
- Update an existing note instead of adding a near-duplicate. If a new lesson contradicts an old one, keep the newer and delete the old.
- Mark strength: append `(seen Nx)` to a `## Learned` bullet and bump N when it recurs; rules seen 3x+ go to the top.
- Keep `## Learned` under ~60 bullets: merge or drop the weakest when it grows past that.
- Dates are absolute (2026-12-18), never "today" or "last week".

## 4. Commit the watermark and report

Only after the notes are written. Pass the digest's own `until=` time, so messages sent while you were working are read next run:

```bash
node "<this skill's base directory>/scripts/digest.mjs" --commit --until <the until= time from the digest header>
```

Report in a few lines: sessions read, lessons added / updated / removed (one line each, with the
file), and any suggested skill edits. If there was nothing new, say so and still commit the watermark.
