---
name: apply-jobs
description: Find jobs that fit the user and fill in their applications in the user's real Chrome, using the user's own profile and resumes, stopping for approval before anything is submitted. Works for any person or career: target roles, locations and answers all come from their profile file and resume, never from this skill. Use when the user says "apply for jobs", "apply to relevant roles", "find and apply", "apply to <job URL>", "continue my applications", or "job hunt".
argument-hint: "[job URL | role keywords] (optional): one job to apply to, or a search to run instead of the profile's targets"
---

# Apply for jobs

Find roles that fit, then fill each application from one profile file, one site playbook at a time.
This skill holds **no personal data**. Everything about the person is read when the skill runs.

## 0. Find the user's data (every run, before anything else)

1. **Profile**: look for `**/job-apply/profile.json` in the workspace. The format is in
   `references/profile-schema.md`. If none exists, create it with the user: copy the schema, fill it from
   their resume or LinkedIn profile (Claude in Chrome: `linkedin.com/in/me/` and its `/details/experience/`,
   `/details/education/`, `/details/skills/` pages), and ask only for what's still missing. Save it inside
   their documents repo next to their resumes.
2. **Resumes**: look for a resume project in the same repo (for example a RenderCV `resumes/` folder with
   `base/cv.yaml`, `versions/<name>/` and rendered `output/<name>/*.pdf`). Read its README/CLAUDE.md for how
   to build versions. Any PDF or DOCX the user points to also works. Never edit resume content to claim
   skills or experience the profile/master CV doesn't contain.
3. **Log**: `job-apply/applications.md` (create it if missing). Never apply twice to the same job URL.
4. **Never ask again** for a value already in profile.json. When the user gives a new answer (salary,
   notice period, a screening question), write it back into profile.json so the next run has it.

## 1. Work out what to look for

Derive the search from the data, not from assumptions:
- `targets.roles`, `targets.locations`, `targets.remote`, `targets.experience_level` from profile.json.
  If missing, propose them from the master resume (headline, education, experience, skills), confirm once,
  and save them.
- Know the person's real gaps (missing skills, years of experience) from the resume so you can judge fit.

## 2. Search and shortlist

- LinkedIn Jobs (signed in, Claude in Chrome): `linkedin.com/jobs/search-results/?keywords=<natural-language query>`.
  The search is AI-based: put level, role and place in the query text (e.g. "entry level full stack AI engineer
  jobs in India"); the location chip may default to the user's city, so name the country/region in the query.
  Read the result list with `get_page_text`. Open a listing by clicking its card. The details pane only
  renders after a short wait. `linkedin.com/jobs/view/<id>/` gives a clean page.
- Also check job URLs the user pastes, and company career pages they name.
- For each candidate, read the description and sort it into: **fit** (meets hard requirements),
  **stretch** (meets most, mentions you'd need X), **skip** (hard gate failed: years, degree, location,
  work permit, unpaid when the profile says no unpaid). Prefer recent postings.
- Show the shortlist (role, company, place, posted, why it fits, gaps, link) and let the user choose which
  to apply to. Save the chosen ones to the log as `shortlisted`.

## 3. Pick the resume for each job

Pick the resume version whose focus matches the job (from `versions/` names and their headlines). If none
fits, create a version with the resume project's own tooling (headline and summary aimed at the role,
sections/tags reordered). Use only facts already in the master. Render it to PDF. If rendering isn't possible
(e.g. Docker missing), ask the user for a PDF path. Upload with `file_upload` (never click a file input).

## 4. Fill the application

1. Open the job and follow its apply link. If it opens a new tab outside your tab group, `navigate` your own
   tab to that URL instead.
2. Identify the ATS from the URL host and open `references/playbooks/<ats>.md`. No playbook? Explore the form
   once with `read_page` (filter all, on the form's ref), fill it, then **write a new playbook** in the same
   format (fields, required, profile key, quirks) and commit it to this skill's repo.
3. Fill fields from profile.json in page order. Batch actions with `browser_batch`; click then type into text
   fields (React forms ignore programmatic values); comboboxes need the option clicked; verify with a zoomed
   screenshot of each section.
4. Free-text screening questions: answer from the profile and resume, truthfully, short. Store reusable
   answers in profile.json `answers`.

## 5. Submit only with an explicit yes

Stop at the final Submit/Apply button. Show the user what will be sent (resume file, answers to every
question, salary figures) and ask: "Submit the application to <company> for <role>?" Click it only after a
clear yes for **that** application. Approval for one job never carries over to the next. If the user
prefers, leave the tab open for them to click it themselves.

Afterwards update `applications.md` (date, company, role, URL, resume version, status: `submitted` /
`filled, awaiting user` / `skipped: reason`) and commit the documents repo.

## Rules

- **LinkedIn automation:** LinkedIn's User Agreement forbids bots and scripted bulk applying. Use Easy Apply only
  one job at a time, with the user present. Never loop through many jobs unattended.
- Never type passwords, create accounts on job sites, or pass CAPTCHAs. Hand those steps to the user.
- Never invent experience, skills, degrees or salary history. A missing answer is asked for, not guessed.
- Keep personal data out of this skill's repo. Playbooks describe sites, not people.
- Save tokens: prefer `find`/`read_page` on a ref over full-page text, `scale` screenshots, and the playbook
  over re-exploring.
