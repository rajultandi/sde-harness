# profile.json schema

One file per person, kept in their documents repo at `job-apply/profile.json`. Every field is optional except
the contact block. Unknown keys are fine. Add whatever a form asks that will be asked again.

```json
{
  "first_name": "", "last_name": "",
  "email": "", "phone_country": "+91", "phone": "",
  "linkedin_url": "", "github_url": "", "portfolio_url": "",
  "current_location": "City, State, Country",
  "nationality": "",
  "open_to_relocation": true,
  "needs_relocation_assistance": "No",
  "work_authorization": "Citizen of <country>",
  "current_salary": "", "expected_salary": "", "notice_period": "",
  "accept_unpaid": false,

  "targets": {
    "roles": ["e.g. Full Stack Engineer", "GenAI Engineer"],
    "experience_level": "entry | junior | mid | senior",
    "locations": ["Country or cities"],
    "remote": "remote | hybrid | onsite | any"
  },

  "resume_version": "default version name from the resume project",
  "resume_versions_by_role": { "role keyword": "version name" },

  "education": [
    { "institution": "", "discipline": "", "degree": "", "location": "", "start": "YYYY-MM", "end": "YYYY-MM" }
  ],
  "experience": [
    { "title": "", "company": "", "industry": "", "location": "", "start": "YYYY-MM", "end": "present", "summary": "" }
  ],

  "answers": {
    "why_this_company": "template, tailor per job",
    "<question text seen on a form>": "<answer>"
  }
}
```
