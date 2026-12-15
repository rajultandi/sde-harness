# Kula ATS (careers.kula.ai)

Seen on: Wadhwani AI Global (2026-12). Job page: `careers.kula.ai/<company>/<id>-<slug>`.
LinkedIn shows these jobs as "Apply on company website"; the link opens a NEW tab outside
Claude's tab group, so navigate to the careers.kula.ai URL directly in your own tab instead.

## Steps
1. Open the job URL, click the **Application form** tab (URL becomes `.../apply/`).
2. Optional "Autofill from resume" upload at the top: skip it; fill fields directly (more predictable).
3. Fill in page order. Required = `*`.

| Field | Type | Profile key | Notes |
|---|---|---|---|
| First name * / Last name * | text | first_name / last_name | |
| Email * | email | email | |
| Phone * | country button (defaults India +91) + tel | phone | type digits only |
| LinkedIn URL | url | linkedin_url | |
| Education: Institution * | search combobox | education[0].institution | type, then pick option or "Add and select" |
| Discipline / Degree * / Location | search combobox | education[0].* | pick from dropdown |
| Summary / Start / End date | text, date pickers | | optional |
| Experience: Title * / Company * | text / search combobox | experience[0].* | company uses "Add and select" |
| Industry / Location / Summary / dates | combobox, text, date | experience[0].* | optional |
| Resume * | file input | resume_version -> PDF | .pdf/.docx, 20 MB |
| Cover Letter | file input | | optional |
| Nationality * | text | nationality | |
| Will you require relocation assistance? * | select combobox | needs_relocation_assistance | |
| Current Salary * / Expected Salary * | text | current_salary / expected_salary | |
| Notice Period * | text | notice_period | |
| Current Location * | text | current_location | |

## Combobox quirks
- Search fields filter as you type; click the option (by find ref or coordinates). Typing alone doesn't commit a value.
- Institution: smaller colleges are often missing; type the full official name and click `Add and select "<name>"`.
- Discipline: common names exist (e.g. "Computer Science").
- Degree: a short generic list. "Bachelor of Technology" etc. return nothing; type "Bachelor" or "Master" and pick
  **Bachelor's degree or equivalent** (or the Master's one).
- Company: many fuzzy matches; if the exact company isn't listed, scroll to the bottom option `Add and select "<company>"`.
- "Will you require relocation assistance?" is really about work permits: **No, I am a citizen of the country where
  the job is located** / **Yes, I would need a work permit...**. Map it from `work_authorization`, not `open_to_relocation`.
- Plain text fields: click then type (works with React state).

4. STOP before **Apply for this position**. Submit only after the user's explicit yes for this job (SKILL.md step 5).
