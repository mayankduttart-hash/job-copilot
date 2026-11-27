---
name: tailor-cv
description: Write a CV and cover letter tailored to one job posting, using only true facts from the master profile, and render both to PDF. Use when the user says "tailor my CV for…", "/tailor-cv <job>", or picks a job from the shortlist.
---

# Tailor CV

## Locating files
- **ENGINE**: this plugin's `engine` folder, at `<this skill's base directory>/../../engine`. Resolve it to an absolute path.
- **WORKSPACE**: the folder named by the caller. Otherwise read `~/.job-copilot/config.json` (`{"workspace": "<path>"}`). If
  neither exists, use the current folder if it has `tracker.csv`. Otherwise run the `setup` skill first.
- Every relative path below is relative to WORKSPACE. Always quote paths, because they may contain spaces.

Input: a job id from `jobs/inbox/*.json`, a job URL, or pasted posting text.

## Rules that never bend

- **Use only facts in `profile/master_profile.md`.** Never invent employers, titles,
  dates, degrees, certifications, tools, or numbers. Don't inflate a metric or round
  it up.
- You may: choose which roles and bullets to include, reorder them, reword a true
  bullet in the posting's vocabulary (e.g. "built dashboards" → "built Looker
  dashboards" only if the profile says Looker), sharpen the headline and summary, and
  group skills to mirror the posting.
- If a must-have isn't backed by the profile, leave it out of the CV and list it
  under "Gaps" for the user. Ask whether they have unrecorded experience; if they say
  yes, add it to master_profile.md first, then use it.

## Steps

1. Load the posting. Extract: must-haves, nice-to-haves, the keywords that repeat,
   seniority signals, and what the team actually does.
2. Map each requirement to profile evidence (or "none").
3. Make `applications/<company>-<role-slug>/` and write:
   - `cv.html`: copy `templates/cv.html` and fill it. Lead with the most relevant
     role and bullets. Keep it to 1 page (2 if 10+ years). Use plain text the way an
     ATS reads it: no tables, images or columns for layout.
   - `cover_letter.html`: same styles as the CV, about 250 words. Open with why this
     company and role, give 2 proof points with numbers from the profile, and close
     plainly. No clichés ("I am writing to express…").
   - `notes.md`: the requirement→evidence map, keyword coverage %, gaps, likely
     interview questions, answers to common form questions (why this company,
     salary expectation from preferences.md, notice period, work authorisation),
     and a LinkedIn message of under 300 characters for the hiring manager or
     recruiter, for the user to send themselves.
   Follow the callback strategy in `profile/preferences.md`: management scope (team
   size, budget, P&L) goes in the top bullets, the headline mirrors the target title,
   and the CV should cover ≥ 80% of must-have keywords truthfully.
4. Render both with `"<ENGINE>/render_pdf.sh" <in>.html <out>.pdf` (absolute paths) and check the CV PDF is
   1 page (`mdls -name kMDItemNumberOfPages`, or read it back).
5. Update the job's row in `tracker.csv` to `tailored` with the folder path, and set `updated` to today. Name the PDFs `<First>_<Last>_CV_<Company>.pdf` and `<First>_<Last>_Cover_Letter_<Company>.pdf`.
6. In chat: the keyword coverage (X of Y must-haves backed), the gaps, and the PDF
   paths. Ask whether to run `apply-prep`.
