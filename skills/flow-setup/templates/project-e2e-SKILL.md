---
name: e2e
description: Drive <PROJECT> end to end through browser-harness (the user's real Chrome) to reproduce a bug, verify a change, or capture narrated PR evidence. Use whenever a change is UI-visible, a ticket says "check it works", or a PR needs before/after evidence.
---

# e2e: drive <PROJECT> with browser-harness

Mechanics (machine setup, narration, rendering, PR uploads) live in the user's global `flow-setup` skill. This file holds
only what is specific to <PROJECT>. Run browser-harness and `gh` with `dangerouslyDisableSandbox: true`.

## 1. Bring the stack up
<the exact commands, ports and the health check to wait for>

## 2. Sign in as a test user
<how to get a session WITHOUT typing a real password: seed users, an impersonation/magic link minted through an
admin API, or a dev-only login. Where test credentials live (example env / seed files).>

## 3. Seed data
<the API calls that create the state a scenario needs; never hand-edit the database to fake a state>

## 4. Evidence
Follow `flow-setup` §3–4: narrated recording per side (`node e2e/narrate.mjs`, `node e2e/render.mjs`), BEFORE on
<base branch> and AFTER on the feature branch with the same user, stills of each claim in `e2e/evidence/<ticket>/`,
attached to the PR through the user's signed-in Chrome.
