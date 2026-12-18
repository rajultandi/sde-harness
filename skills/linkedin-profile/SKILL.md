---
name: linkedin-profile
description: Rewrite the user's LinkedIn profile for the roles they are targeting, in their real Chrome. Drafts and applies headline, About, top skills, skills, projects and services from the user's own profile file and resume, backs up the text it replaces, and leaves Experience alone unless asked. Can also judge and replace the profile photo from a file the user names. Use when the user says "work on my LinkedIn", "optimize my LinkedIn profile", "update my LinkedIn headline/About", "add skills/projects/services to LinkedIn", "is my LinkedIn photo good enough", "change my LinkedIn photo", or "make my LinkedIn recruiter-ready". Also writes and schedules evidence-based posts in LinkedIn's own scheduler when asked ("schedule my LinkedIn posts", "daily posting", "learning in public series").
argument-hint: "[focus] (optional): e.g. 'headline only', 'skills only', 'services', 'photo', or a target role to aim the copy at"
---

# LinkedIn profile for job hunting

Make `linkedin.com/in/<slug>` say the same thing as the roles the person is applying for.
This skill holds **no personal data**. Everything about the person is read when the skill runs.

## 0. Gather the facts (every run)

1. Who they are: `**/job-apply/profile.json` (format in `../apply-jobs/references/profile-schema.md`) for
   `linkedin_url` (the slug), `targets.roles`, location and availability; the master CV or rendered resume
   in the same repo for projects, skills and numbers.
2. Memory/CLAUDE.md rules about self-description (e.g. "don't use employer X in headline/About", "keep
   Experience as is"). They win over anything this skill suggests.
3. The live profile, once Chrome is connected (step 2): `/in/<slug>/`, `/details/skills/`,
   `/details/projects/`, and the Services section. Note what already exists so nothing is added twice.
4. Never invent skills, numbers or projects the sources don't show. Say what's missing instead (private
   repos, no frontend stack listed) so the user can fix the source.

## 1. Draft, back up, ask once

Draft and show the whole set, then get one yes before changing anything:
- **Headline** (max 220 chars): target title | what they build | 2-3 core technologies | degree + year.
- **About** (max 2,600 chars): one line on what they build, the main project in 3-4 sentences, a second
  project in one, then degree, roles sought, location stance, availability, contact line.
- **Top skills**: 3-5 to pin under About. **Skills**: technical ones the sources show and the profile lacks.
- **Projects**: name, tech line, 2-4 bullets, start month/year, "currently working" if true.
- **Services** (only if the section exists or the user asks): see the cap in step 3.
- Default: don't touch Experience, Education, banner or posts. The photo only changes when the user asks (step 4).

Before overwriting, save the current headline and About to `job-apply/linkedin-backup-<YYYY-MM-DD>.md`
next to profile.json. Anything that removes or replaces content outside the approved set (a service, a
skill, a description) gets its own question naming exactly what goes.

## 2. Connect Chrome

Load the chrome-browser skill, then `tabs_context_mcp` with `createIfEmpty`.

- **"Browser extension is not connected" while Chrome is running**: the extension is installed per Chrome
  profile. Find the profile that has it (a folder named `fcoeoabgfenejglbffodgkkbkcdhcgfn` under
  `<Chrome User Data>/<profile>/Extensions/`; profile names and `last_used` are in `Local State`) and open
  a window there: `chrome --profile-directory="<dir>" https://www.linkedin.com/in/<slug>/`. Retry.
- Check the page is the user's own profile with edit controls (their name, "Edit intro"). Signed out or a
  different account: the user signs in; never type a password.
- A screenshot that comes back blank grey means the window is in the background; `find`/`read_page` refs
  still work.

## 3. Apply (Claude in Chrome)

Batch steps with `browser_batch`, but screenshot before every click on a typeahead result and after
every save. Premium upsell dialogs after a save can be ignored; just navigate on.

| Section | Open | How |
|---|---|---|
| Headline | `/in/<slug>/edit/intro/` | `find` the "Headline" textbox, click, `ctrl+a`, type, **Save** ("Your intro is saved"). |
| About | `/in/<slug>/edit/forms/summary/new/` | Rich editor, not a textarea: click the "About" textbox, `ctrl+a`, type with `\n\n` between paragraphs, read the screenshot to check every line, **Save**. |
| Top skills | same About dialog, below the text | **Add skill**, type, pick the match under "Currently in your Skills section"; repeat; **Save**. Add the skills to the profile first. |
| Skills | `/in/<slug>/details/skills/` then the **Add a skill** link | Type the name, wait 2 s, screenshot, click the exact match, **Save**, then **Add more skills** for the next. |
| Projects | `/in/<slug>/edit/forms/project/new/` | Name: click and type. Description: `form_input` on the textarea, then click it, `End`, type a space, `Backspace`. Dates: `form_input` on the Month/Year comboboxes. Click the "I am currently working on this project" label. **Save**. |
| Services | `/in/<slug>/opportunities/services/edit/` | Remove chips with their "Remove …" buttons, **+ Add Services**, search the exact name, click the result, picker **Save**, then scroll to the dialog's own **Save**. |

Gotchas, all seen in practice:
- **Long text typed with `type` loses characters** in plain textareas (project description). Use
  `form_input` for anything over a line or two, then the space/Backspace nudge so the form registers it.
- **Typeahead order is not exact-match-first**: "Docker" listed "Docker Products" above "Docker". Always
  read the list before clicking.
- `/in/<slug>/edit/forms/skill/new/` is a 404 and `/in/services/page/<slug>/edit/` errors when opened
  directly. Reach both through the pages in the table.
- "This skill is already on your profile" means skip it, not retry.
- **Services cap is 10** and the picker says "You can add 0 more services" when full, so adding means
  replacing: ask which go. The catalogue is fixed (no generic "Software Development", nothing for AI or
  automation); search to see what exists before promising a name.
- **Services save twice**: the picker's "Service list updated successfully" only updates the form. The
  profile changes after the outer dialog's **Save** ("Service page updated").
- If a tool call's connection drops mid-save, check the page state before repeating the action.

## 4. Profile photo (only when asked)

**Judge it first**, at the size recruiters see it (open the **Profile photo** link for a larger view):
face filling most of the circle, even natural light, looking at the camera, simple background, nothing
covering the face. Say plainly when a photo can't be rescued: a low-resolution video frame, a wide stage
or group shot, coloured lighting, a microphone or hand over the face. The built-in editor (**Edit** →
Crop / Filter / Adjust) only helps a photo that is already sharp; zooming a soft one makes it worse, so
close the editor without saving rather than publish a worse crop.

**Get a source file from the user.** Ask for a path; don't browse their personal folders unasked. Prefer
the camera original over a copy pulled from another site (a GitHub avatar is at most 460 px wide). The
Desktop may not be under the user profile: `[Environment]::GetFolderPath('Desktop')` gives the real one.
Keep the photo on this machine; no outside editing or AI services unless the user asks for one.

**Prepare a copy, never the original.** Look at the photo (Read), pick a square that holds head and
shoulders with a little headroom, and write the result to the scratchpad:
```
ffmpeg -y -loglevel error -i "<original>" -vf "crop=<side>:<side>:<x>:<y>" -q:v 2 "<scratchpad>/linkedin-photo.jpg"
```
Add a mild colour fix only if the cast is obvious (warm indoor light:
`,colorchannelmixer=rr=0.95:bb=1.05,eq=saturation=0.9`). Read the output and check it looks natural
before uploading. LinkedIn wants at least 400x400; keep the crop as large as the source allows.

**Upload.** Profile photo link → **Update**. The dialog's **Upload photo** button has no
`input[type=file]` in the page; it creates one on click and opens a native file picker that can't be
driven. Before clicking it, run this once with `javascript_tool`:
```js
(()=>{const orig=HTMLInputElement.prototype.click;HTMLInputElement.prototype.click=function(){
if(this.type==='file'){this.setAttribute('aria-label','captured photo file input');
this.style.cssText='position:fixed;top:0;left:0;z-index:999999;display:block;';
if(!this.isConnected)document.body.appendChild(this);return;}return orig.apply(this,arguments);};})()
```
Then click **Upload photo**, `find` "captured photo file input", and `file_upload` the prepared file to
that ref. The **Edit image** dialog opens with the photo: check the circle frames the face, **Save
changes**, wait for the "Saving" toast to clear, reload the profile and confirm the new photo shows. The
patch is gone after the reload. Tell the user the old photo was replaced and where the prepared copy is.

## 5. Posts and scheduling (only when asked)

Write posts only from evidence (commits, PRs, repos), and re-check each line before it goes out. Follow
any memory rule about what must not be made public. Schedule at most one month ahead unless the user
asks for more, so later posts reflect what they actually learn by then.

LinkedIn's own scheduler (Start a post → clock icon) works when a scheduling service has no LinkedIn
connection. What works, in this order:
1. Open the composer, wait ~3 s, open the clock dialog **before typing**. Text typed while the editor is
   still loading, or before the dialog, is lost.
2. Date: triple-click the Date field, type `MM/DD/YYYY`. Time: triple-click, type `9:00 AM`, then click the
   time-picker button (typing alone doesn't apply; the "Posting at …" line must change), click the dialog
   heading to close the list (Escape closes the whole dialog). **Confirm**.
3. Focus the editor, `ctrl+a Delete` (clears leftovers from an aborted batch), type the text. Check it with
   `javascript_tool` on `[contenteditable=true]` plus the "Posting at" line, then **Schedule**.
4. Edit or verify later via the clock icon → **Scheduled (N)** → **Edit post**; scroll to lazy-load the list.

Editor gotchas:
- `__init__` turns into bold "init": type `init__`, move the cursor back, then type the opening `__`.
- Words ending in a country domain become links (`file.py`, `script.py`): reword them.
- Markdown fences and backticks show literally: write code as plain lines.
- A URL in the text hides the **Media** button. Attach media first: Media → `find` the hidden file-input →
  `file_upload` → **Next**, then type the text with the link.

## 6. Verify and report

Reload `/in/<slug>/` and scroll, since sections load lazily. Read back `/details/projects/` and
`/details/skills/` with `get_page_text`, and reopen the About dialog to compare the text line by line.
Save one screenshot as proof. Close the tab.

Report: what changed per section, what was left alone, the backup file, anything planned but not added,
and what copy can't fix (private repos behind the projects, no merged PRs, a stale Services description).
