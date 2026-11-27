---
name: update-status
description: Record what happened with an application, such as applied, got a reply, interview, offer, rejected or withdrawn, so the tracker, funnel and coaching stay accurate. Use when the user says things like "I applied to X", "Y called me", "interview with Z on Monday", or "got rejected by W".
---

# Update status

## Locating files
- **WORKSPACE**: read `~/.job-copilot/config.json` (`{"workspace": "<path>"}`), or use the current folder if it has `tracker.csv`.

## Statuses
`shortlisted`, `tailored` (ready to apply), `applied`, `replied`, `interview`, `offer`, `rejected`, `withdrawn`, `skipped`.

## Steps
1. Find the job in `tracker.csv` by company and/or role. If it's ambiguous, ask which one. If it isn't
   there (applied outside Copilot), add a row with source `Other` and score empty.
2. Update the row: set `status`, set `updated` to today, and if it's now `applied` with an empty `applied_date`,
   set that to today too. Add the columns `source`, `applied_date` and `updated` if they're missing.
3. Append `date,job_id,from,to` to `jobs/events.csv`, creating it with that header if needed.
4. Reply with the change and one useful next step:
   - applied: when to follow up
   - interview: the prep questions in notes.md
   - rejected: what to take from it, if anything
