---
description: Deliver one issue in <PROJECT> end to end — analyse → reproduce → implement → review → evidence → draft PR.
argument-hint: "<issue number, URL, or a file describing it>"
---

# /flow $ARGUMENTS

Deliver ONE issue, proving it on the running app. Steps run in order; each ends with the check that lets you leave it.
Ask the user only for a genuine decision (scope, a design fork, something irreversible), once, at the end of step 2.

1. **Analyse.** Read the issue (<WHERE ISSUES LIVE: GitHub issues / Linear / Notion / a file>). Find the code with
   <the project's code search, e.g. graphify query / rg>. Write down the acceptance criteria as checks you can see on
   screen. Leave when: every criterion is something you can drive and observe.
2. **Reproduce (BEFORE).** On `<BASE BRANCH>`, bring the stack up and drive the app with the `e2e` skill. Record the
   narrated BEFORE video and the stills that show the problem. Leave when: you have looked at the stills and they show it.
3. **Implement.** Branch `<fix|feat>/<short-slug>` off the latest `<BASE BRANCH>`. Fix the root cause where every
   caller routes through, smallest diff that does it. Run <LINT / TYPECHECK / TESTS commands>. Leave when: they pass
   (or you can show a failure is pre-existing on `<BASE BRANCH>`).
4. **Review.** Re-read the diff for correctness, then for over-engineering (`/ponytail-review` if installed). Fix what
   you find. Leave when: nothing left you would flag on someone else's PR.
5. **Evidence (AFTER).** Same user, same data, on the branch: narrated AFTER video + one still per criterion. Look at
   every still. Leave when: each criterion has a frame that shows it, and nothing is hidden by a caption or modal.
6. **PR.** Commit (<COMMIT CONVENTIONS, e.g. no AI attribution>), push, open a DRAFT PR whose body lists the
   criteria; attach the BEFORE/AFTER videos and stills as a comment through the user's signed-in Chrome (`e2e` skill,
   attach section). Leave when: the comment renders every file. Never merge or release unless the user says so.
