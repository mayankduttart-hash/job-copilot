---
name: setup
description: First-time Job Copilot setup. Creates the user's job-search folder, reads their CV into a master profile, asks for the numbers and preferences that matter, configures job sources, schedules the daily run, and opens the app. Use when the user says "/setup", "set up job copilot", or when no workspace exists yet.
---

# Job Copilot setup

Goal: in one conversation, get a new user from zero to a working daily search and the app open.

## Locating files
- **ENGINE**: this plugin's `engine` folder, at `<this skill's base directory>/../../engine`. Resolve it to an absolute path.
- **TEMPLATE**: `<this skill's base directory>/../../workspace-template`.
- Always quote paths, because they may contain spaces.

## Steps
1. **Workspace.** Ask where to keep their job search (default `~/Documents/Job Copilot`). Create it and
   copy everything from TEMPLATE into it without overwriting existing files. Write
   `~/.job-copilot/config.json` as `{"workspace": "<absolute path>"}`.
   Create `<workspace>/Open Job Copilot.command` with this content, then `chmod +x` it:
   ```
   #!/bin/bash
   python3 "<ENGINE>/server.py" --workspace "$(cd "$(dirname "$0")" && pwd)"
   ```
2. **CV.** Ask for their CV (attach a file, give a path, or paste the text) and read it.
3. **Master profile.** Fill `profile/master_profile.md` from the CV, kept truthful and expanded into scope,
   achievements and tools per role, with 3–5 headline options.
4. **Fill the gaps.** Ask in one message: team size, budget/P&L (offer "confidential" as an answer), 2–3
   results with numbers, work authorisation, notice period, expected salary, languages. Record only what they
   confirm. Confidential items go under "Confidential" and are never used.
5. **Preferences.** Ask for target country/cities, minimum monthly salary and currency, role level, and the
   functions they want. Propose target functions in priority order from the profile, with an honest seniority
   note. Fill `profile/preferences.md` and `config/search.json` (title_include, title_exclude, locations,
   currency, min_salary_month, min_score, weekly_goal).
6. **Sources.** Suggest companies in their market and test each board, keeping only those that return 200:
   `curl -s -o /dev/null -w "%{http_code}"` against
   `https://boards-api.greenhouse.io/v1/boards/<slug>/jobs`, `https://api.lever.co/v0/postings/<slug>?mode=json`,
   `https://api.ashbyhq.com/posting-api/job-board/<slug>`. Write them to `config/companies.csv`.
   Then tell them to set up LinkedIn (and local job site) alerts for their target titles and to connect Gmail
   in Claude, so the daily run can read the alerts. Never automate their LinkedIn account.
7. **First run.** Run the `daily-run` skill once now.
8. **Schedule.** Offer a daily scheduled task (for example 08:00 local) with this prompt, filled in:
   "Use the job-copilot plugin's daily-run skill for the workspace <absolute path>." Tell them it runs while the
   Claude app is open.
9. **Open the app.** Run the `open-app` skill. Point out that they can double-click `Open Job Copilot.command` in
   their folder any time.
