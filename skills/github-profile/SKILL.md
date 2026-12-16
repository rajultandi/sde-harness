---
name: github-profile
description: Optimize the user's GitHub profile for job hunting, in their real Chrome. Fills name, bio, location, links and public email, writes and publishes a profile README, turns on "Available for hire", pins the strongest repos, and tidies repos that look bad to recruiters, all from the user's own profile file and resume. Use when the user says "optimize my GitHub profile", "make my GitHub recruiter-ready", "update my GitHub bio/README", or "set up my GitHub for jobs".
argument-hint: "[focus] (optional): e.g. 'README only', 'pins only', or a target role to aim the copy at"
---

# GitHub profile for job hunting

Make `github.com/<login>` read like a strong candidate in the 10 seconds a recruiter spends on it.
This skill holds **no personal data**. Everything about the person is read when the skill runs.

## 0. Gather the facts (every run)

1. Login and current state: `gh api user` (name, bio, location, blog, email, hireable) and
   `gh repo list <login> --limit 100 --json name,description,isPrivate,isFork,stargazerCount,primaryLanguage,repositoryTopics`.
2. Who they are: `**/job-apply/profile.json` (format in `../apply-jobs/references/profile-schema.md`), the
   rendered resume (`**/resumes/output/<version>/*.md`, the version named in profile.json) and any project
   READMEs. Target roles come from `targets.roles`.
3. Memory/CLAUDE.md rules about self-description (e.g. "don't mention employer X in bio/About"). Follow them
   in every bit of copy this skill writes. Never invent skills, numbers or projects not in those sources.
4. Never publish phone number, home address, salary, or anything not meant for strangers.

## 1. Decide, then ask once

Plan these, then ask the user **in one question set** (AskUserQuestion) before changing anything:
- **Make private repos public** that are the strongest showcase (real code, good README). Before proposing
  one, scan its full history for secrets and personal data:
  `git log --all -p | grep -inE '(api[_-]?key|secret|password|token|ghp_|sk-[a-z0-9]{10}|AKIA)'` and for the
  user's phone/email; also `git log --all --name-only` for `.env`, credentials, `settings.local`.
- **Make public repos private** that hurt: empty, joke/personal, embarrassing descriptions. Never delete.
- **Show a public email** or not.

Do the approved visibility changes with `gh repo edit <owner>/<repo> --visibility <v> --accept-visibility-change-consequences`.
Add 4-6 relevant topics to showcase repos with `gh repo edit --add-topic`.

## 2. Profile README (`<login>/<login>` repo)

If it doesn't exist, create it in a scratch dir, commit, and `gh repo create <login> --public --source . --push`;
otherwise edit and push. Content, short and scannable:
- `# Hi, I'm <Name>`, one line: target title · degree/school/year · city · relocation/remote stance.
- One or two sentences on what they build (from projects, not job duties).
- **Featured projects**: 2-3, each a link plus 2-3 bullets with the tech and a concrete result.
- **Tech**: shields.io badges only for skills the sources actually show
  (`https://img.shields.io/badge/<Name>-<hex>?logo=<simpleicons-slug>&logoColor=white`).
- **Reach me**: LinkedIn and (if approved) email badges; one line "Open to <roles>, <availability>".

## 3. Profile settings in Chrome (Claude in Chrome)

Load the chrome-browser skill first. Open `github.com/settings/profile` in a new tab.

- **Not signed in?** The user signs in; never type a password. If GitHub says the account "does not support
  password sign-in", it was created through Google/Apple: use **Continue with Google/Apple**, and wait for
  the redirect to finish (navigating away mid-flow gives "could not validate the response from your social
  login provider"; start a fresh attempt from `github.com/login`). Suggest they set a password via
  **Forgot password?** and enable 2FA.
- Fill with `find` + `form_input`: Name, Public email (select), Bio (≤160 chars: title · degree · what they
  build · open to roles), URL (portfolio, else LinkedIn), Social link 1 (LinkedIn), Location (city, country).
  Leave Company empty unless the user wants it. Click **Update profile**.
- On the same page: tick **Available for hire**, click **Save jobs profile**; tick **Include private
  contributions on my profile**, click the **Update preferences** button of that form. Confirm checkbox
  state with `javascript_tool` reading `#user_profile_hireable` / `#user_show_private_contribution_count`.
- Pins: on `github.com/<login>` click **Customize your pins**, tick the showcase repos (best first), **Save pins**.
- Close the tab when done.

No Chrome? `gh auth refresh -s user` then `gh api -X PATCH user -f name=… -f bio=… -f location=… -f blog=… -F hireable=true`
covers the fields; pins and private-contribution count still need the web UI.

## 4. Verify and report

Run in Bash (PowerShell mangles the GraphQL quotes):
```
gh api users/<login> --jq '{name,bio,location,blog,email,hireable}'
gh api graphql -f query='{user(login:"<login>"){pinnedItems(first:6){nodes{... on Repository{name}}}}}' --jq '.data.user.pinnedItems.nodes[].name'
```
Report what changed, the profile URL, and next steps: missing avatar, thin pinned repos (no README or
description), pin order, account security (password/2FA).
