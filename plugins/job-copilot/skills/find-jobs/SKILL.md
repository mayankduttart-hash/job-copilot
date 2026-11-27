---
name: find-jobs
description: Daily job search. Fetch new postings from watched companies and LinkedIn job-alert emails, score each against the master profile, and write a ranked shortlist. Use when the user says "find jobs", "today's jobs", "run the job search", or when the daily scheduled task fires.
---

# Find jobs

## Locating files
- **ENGINE**: this plugin's `engine` folder, at `<this skill's base directory>/../../engine`. Resolve it to an absolute path.
- **WORKSPACE**: the folder named by the caller. Otherwise read `~/.job-copilot/config.json` (`{"workspace": "<path>"}`). If
  neither exists, use the current folder if it has `tracker.csv`. Otherwise run the `setup` skill first.
- Every relative path below is relative to WORKSPACE. Always quote paths, because they may contain spaces.

Goal: a short, honest, ranked list of roles worth applying to today.

## 1. Collect

1. Run `python3 "<ENGINE>/fetch_jobs.py" --workspace "<WORKSPACE>"`. It writes new matches to `jobs/inbox/<today>.json`.
2. If a Gmail connector is available, search mail from the last 2 days with
   `from:(jobalerts-noreply@linkedin.com OR jobs-noreply@linkedin.com)`, plus any extra
   alert senders listed under "Alert sources" in `profile/preferences.md`.
   For each job in those emails, record title, company, location and the
   `linkedin.com/jobs/view/<id>` link. Read the full posting with the built-in browser
   only if the user is already signed in there. Otherwise score from the email snippet
   and mark `description: "snippet only"`. Never sign in for the user, and never
   scrape LinkedIn search results pages.
3. Drop anything already in `tracker.csv` (match on URL or company+title).

## 2. Score

Read `profile/master_profile.md` and `profile/preferences.md`. For each job give:

- **Fit score 0–100**:
  - must-have requirements met by real evidence in the profile: 50
  - nice-to-haves: 15
  - seniority match: 15
  - preference match (location, remote, salary, industry): 20
- **Dealbreakers**: anything in preferences.md marked as a dealbreaker sets the score to 0.
  In particular, a salary below the floor in `config/search.json` (`min_salary_month`, in `currency`), stated or clearly estimated,
  and roles with no people, team or function management.
- **Salary**: record it per month in the user's currency, stated or "est.".
- **Freshness**: +5 if posted < 72h ago, and flag it "apply today". −10 if older than 3 weeks.
- **Gaps**: requirements the profile does not show. Be blunt, because these are what an
  interviewer will probe.
- **Angle**: one line on the strongest true story the user has for this role.

Never count a requirement as met because it "could be" true. If the profile
doesn't show it, it's a gap.

## 3. Report

Write `jobs/shortlist/<today>.md`, sorted by score, keeping only jobs scoring ≥ the
`min_score` in `config/search.json`:

```
## 1. <Title> | <Company> (<score>) [apply today]
<location> · <salary/mo> · <source> · <url>
**Angle:** …
**Gaps:** …
**Next:** ask Claude to tailor a CV for it
```

Append every scored job to `tracker.csv` (fill `source`: Company site, LinkedIn, Job board or Other) with status `shortlisted` (or `skipped`
when below threshold), so it isn't scored again tomorrow.

End with a 3-line summary in chat: how many new jobs, how many shortlisted, and the
top pick with its score.
