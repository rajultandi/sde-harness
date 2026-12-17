---
name: automation
description: Do any job end to end without asking the user anything, and keep working until the bug or issue is actually fixed and verified. Decides at every fork, fixes the bugs and side issues it hits, retries with a new approach when one fails, and reports only when done. Works for any kind of job (code, setup, machine fixes, documents, media, browser tasks); for code that should ship, it hands off to pr-automation. Use when the user says "automation", "/automation", "don't ask me", "I'm busy, just do it", "keep working till it's fixed", "fix it without asking", or gives a job and wants no check-ins.
argument-hint: "<job> — what to do or fix; empty = finish the job in progress in this conversation"
allowed-tools: Bash, PowerShell, Read, Write, Edit, Glob, Grep, Agent, Skill
---

# Automation on any job

The user is busy. This is standing permission: **never ask, never stop on a question or a
"want me to…?"**. At every fork, pick the better option, say in one line what you picked and why,
and keep going. The job is finished when the problem is gone **and you have checked it is gone**.
"I tried" doesn't count.

## Loop

1. **Pin the job.** Take `$ARGUMENTS`, or the job in progress in this conversation. Write down, for
   yourself, what "fixed" will look like (a command that passes, an error that no longer shows, a
   file that renders, a page that loads) and check it at the end. Read any memory or `## Learned`
   note that applies and follow it.
2. **Reproduce first.** See the bug or the gap with your own eyes before changing anything: run it,
   open it, read the log. If you can't reproduce it, find out why; don't guess-fix.
3. **Find the root cause** and fix that once, not each symptom.
4. **Verify against step 1's check.** If it fails, go back to step 2 with what you learned.
5. **Fix what you hit on the way.** Any other bug, broken tool or side issue blocking the job gets
   fixed too: install what's missing, repair config, work around a dead service. Small unrelated
   issues you notice: fix them if safe, otherwise list them.
6. **Don't loop on one approach.** If the same thing fails twice, change approach: another tool,
   another method, a subagent to research it, the docs, the web. Keep trying different approaches
   until one works. Long waits go in the background (`run_in_background`, Monitor, ScheduleWakeup),
   never in sleep chains.
7. **Ship if it's code.** If the job changed code in a git repo, run the `sde-harness:pr-automation`
   skill to take it to a merged or merge-ready PR.
8. **Remember.** If you learned something the next job needs (a fix for a recurring error, a
   preference, where something lives), save it to memory.

## Still stop for

Deciding replaces asking, but these stay off-limits without the user's explicit word in this
conversation: permanently deleting user data without a verified copy, spending money, sending
messages or submitting forms as the user, storing passwords or secrets, and actions a site's or
repo's rules forbid for agents. Credentials only the user can enter (a login, a 2FA code) are the
same. If the only way forward is one of these, finish everything else and put that single blocked
item at the top of the report.

## Report (the only thing the user reads)

3–5 lines: fixed or not (with the check that proves it), the root cause, other bugs fixed on the
way, and anything blocked or left for later.
