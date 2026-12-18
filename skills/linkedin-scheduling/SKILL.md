---
name: linkedin-scheduling
description: Turn the user's real work into a "learning in public" LinkedIn series and schedule it, in their real Chrome. Reviews their LinkedIn and GitHub, builds a storyline from verified dates (commits, PRs, repos), writes one month of daily posts, fact-checks every line, makes short narrated and captioned videos for the key days, schedules everything in LinkedIn's own scheduler, then checks the scheduled list. Use when the user says "linkedin scheduling", "schedule my LinkedIn posts", "daily posting on LinkedIn", "learning in public series", "post day 1, day 2…", "write next month's posts", or "make LinkedIn videos about my work".
argument-hint: "[month N | storyline | videos | verify] (optional): e.g. 'month 2', or a start date"
---

# LinkedIn scheduling: from evidence to scheduled posts

This skill holds **no personal data**. Everything about the person is read when it runs.
Output lives next to their job-apply data: `<docs repo>/linkedin-posts/` (`README.md` = storyline and
rules, `month-NN.md` = posts, `video/` = video specs; `video/out/` is git-ignored).

## 0. Rules that win over everything below

- **Only real facts.** Every claim (dates, PR state, numbers, "I did X") must be backed by a commit, a PR, a
  repo or a file. No invented anecdotes ("it took me an evening"), no guessed numbers ("half my bugs"), no
  "people ask me". If unsure, reword it or leave it out.
- **Read memory and CLAUDE.md for what must stay private** (tools or methods the user doesn't want copied,
  employers kept out of self-description). Those never appear in posts, videos or hashtags.
- **One month at a time** unless the user explicitly asks for more. Later months are written from what the
  user has actually learned by then, so the series never runs ahead of reality.
- Publishing is outward: the user's request to schedule is the go-ahead for that month only.

## 1. Review and gather evidence

1. `**/job-apply/profile.json` for name, `linkedin_url`, `github_url`, target roles; the master CV for
   projects and education.
2. LinkedIn (Chrome, see step 5 for connecting): `get_page_text` on `/in/<slug>/` for headline, followers,
   and the last original post (vs. reposts).
3. GitHub with `gh` from Bash: `gh api users/<u>`, `gh search prs --author <u> --json repository,title,state,url,createdAt`,
   `gh repo list <u> --json name,visibility,createdAt`, and the commit dates of the earliest repos
   (`gh api repos/<u>/<repo>/commits?per_page=50`). These dates are the timeline.
4. Read each PR body you'll mention (`gh pr view N -R owner/repo --json title,body,state,mergedAt,files`)
   so the wording matches what was actually done.

Report the review in a few lines: what's strong, what's missing (no recent own posts, cluttered forks).

## 2. Storyline and plan (`README.md`)

- **Hook** from the real timeline: "In <month> I pushed my first <X>. In <month> <real milestone>."
- **Verified timeline** list with dates and sources.
- **Weekly rhythm** for later months: Mon lesson, Tue code snippet, Wed bug story, Thu tool tip, Fri build
  update (real commits/PRs only), Sat visual (carousel or video), Sun reflection question.
- **Monthly arcs** as themes only, no claims about future work.
- Copy the privacy rules from step 0 into the README so later months follow them.

## 3. Write the month (`month-NN.md`)

One `## Day N (YYYY-MM-DD)` heading per post. Each post: a first line that hooks, 80-200 words, short
paragraphs, one question or takeaway, `Day N of 365.`, 2-5 hashtags. Day 1 is the hook; the last day of
the month is an honest recap.

Then **fact-check pass**: reread every post against the evidence and fix:
- events described as "this week" that will be weeks old on the post date;
- PR states that may change before the post date (prefer "opened", "merged" only if already merged);
- anything that hints at private methods or tools.

LinkedIn formatting (it is not Markdown):
- No code fences or backticks: they show literally. Write code as plain indented lines.
- `__name__` turns bold: see step 5 for how to type it.
- Words ending in a country domain become links (`file.py`, `script.py`, `notes.md`): reword them.
- `@` starts a mention, so avoid decorators like `@dataclass` in posts.

## 4. Videos for key days (optional, 45-70 s)

`scripts/build_video.py` makes a 1080x1350 slide video: one slide per beat, a narration voice, and the
spoken sentence shown as a caption while it plays. Needs Python with Pillow (`uv run --with pillow`) and
ffmpeg; narration uses the built-in Windows voice (System.Speech), so it runs on Windows.

1. Write a spec JSON (see `scripts/example-spec.json`): `footer`, and `slides` with `title`, `body`,
   optional `code`, `say` (spoken, spell out symbols: "s h lex dot join") and optional `caption` (shown).
   Typical beats: title → the bug → why → the fix → proof → lesson. Facts only from the PR page.
2. `uv run --with pillow python scripts/build_video.py <spec.json> <out-dir>`; set `FFMPEG` if ffmpeg is
   not on PATH.
3. Check: `ffprobe` audio and video durations match; pull 2-3 frames and Read them.

## 5. Schedule in LinkedIn's own scheduler (Claude in Chrome)

Use a scheduling service (e.g. Metricool `createScheduledPost`) only if it already has LinkedIn
connected; otherwise use LinkedIn's scheduler. Load the chrome-browser skill; if the extension isn't
connected, open Chrome in the profile that has it (see linkedin-profile step 2).

Per post, in this order (text typed before the dialog, or while the editor loads, is lost):
1. Feed → **Start a post**, wait ~3 s, click the **clock** icon.
2. Date: triple-click the Date field, type `MM/DD/YYYY`. Time: triple-click, type e.g. `9:00 AM`, then
   click the time-picker button (typing alone doesn't apply it; the "Posting at …" line must change),
   then click the dialog heading to close the list. **Escape closes the whole dialog.** **Confirm**.
3. With media: click **Media** (toolbar), `find` the hidden file-input, `file_upload` the mp4, **Next**.
   Do this before typing: a URL in the text hides the Media button.
4. Focus the editor (`[contenteditable=true]`; with media, `scrollIntoView()` + `focus()` via
   `javascript_tool`), `ctrl+a Delete`, type the text.
5. Verify with `javascript_tool`: editor `innerText` matches, and the page shows "Posting at <date>, <time>".
   Then **Schedule**.

Batch 1-2 posts per `browser_batch`, each ending with the verification. After an aborted batch, read the
state first (composer text, "Posting at", the clock icon's count) before redoing anything.

Typing `__init__`: type `init__(...)`, press Left back to before `init`, type `__`, press End.

## 6. Verify the scheduled list

Clock icon → **Scheduled (N)**: N must equal the posts you meant to schedule. Scroll to lazy-load, then
read every "Posting <date>" line (`javascript_tool` over leaf elements) and check one per day, no
duplicates, right time. Fix any post via **Edit post** → retype → **Schedule** ("Post schedule updated").
Close your tab.

## 7. Save and report

Commit `linkedin-posts/` (not `video/out/`) to the user's docs repo, staging only these files.
Report: the review, the storyline hook, dates covered, which days have videos, posts edited during the
fact-check, and anything time-sensitive (a PR state a post depends on). Say when the next month should be
written (a few days before the last scheduled post).
