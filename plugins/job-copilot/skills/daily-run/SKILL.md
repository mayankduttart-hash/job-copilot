---
name: daily-run
description: The full daily Job Copilot cycle. Find new jobs, score them, tailor CVs for the best matches, and write a coaching note for the app. Use when the scheduled task fires, or when the user says "run my job search", "daily run", or "check for new jobs".
---

# Daily run

## Locating files
- **ENGINE**: this plugin's `engine` folder, at `<this skill's base directory>/../../engine`. Resolve it to an absolute path.
- **WORKSPACE**: the folder the prompt names. Otherwise read `~/.job-copilot/config.json` (`{"workspace": "<path>"}`).
  If neither exists, the current folder if it has `tracker.csv`. Otherwise stop and tell the user to run `setup`.
- Always quote paths, because they may contain spaces.

## Steps
1. **Find and score:** follow the `find-jobs` skill.
2. **Tailor:** for every new job scoring ≥ `min_score` (at most 5 per day, highest first), follow the `tailor-cv` skill.
3. **Coach note:** write `WORKSPACE/jobs/coach.md` in 3–6 short lines, plain text, addressed to the user ("you"). It
   should cover:
   - what's new today (count, best match and why)
   - one pattern from `tracker.csv` and `jobs/events.csv` if there's enough data (for example which role types or
     sources get replies, or that the scores of applied jobs are drifting low)
   - the single most useful next action (apply to X today, follow up with Y, add a missing number to the profile)

   Be specific and honest, with no generic motivation. The app shows this note at the top of the Overview.
4. **Summary:** report new jobs, how many were shortlisted, each tailored job (title, company, score, salary,
   "apply today" if posted < 72h, PDF paths, main gap), and "Open the Job Copilot app to review."

## Hard rules
Never invent or inflate facts about the user, and never state anything marked confidential. Never submit an
application, send a message, sign in anywhere, or use browser automation on LinkedIn. The user reviews and submits.
