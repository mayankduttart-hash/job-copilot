# Job Copilot

**An AI job-search copilot that runs inside Claude.** Every morning it finds new jobs that match you, scores how well
you fit, and writes a tailored one-page CV and cover letter for the best matches. A local app shows how the search
is going and coaches you on what to do next. You review each application and submit it yourself.

## What you get
- **Daily job feed** from company career pages (Greenhouse, Lever, Ashby) and your LinkedIn and job-site alert emails
- **Fit scoring** from 0 to 100 against the real requirements, with your salary floor and dealbreakers applied
- **Tailored, truthful CVs and cover letters** as PDFs, using only your real experience in the posting's language
- **Interview prep** for each job: gaps, likely questions, form answers, and a message for the recruiter
- **The Job Copilot app** (local, private):
  - **Overview:** weekly goal, applications, reply rate, interviews, and a coach with next actions
  - **Board:** Shortlisted → Ready → Applied → Replied → Interview → Offer, with one-click status changes
  - **Insights:** which sources and fit scores get replies, and recent activity
  - **Profile:** a strength score and what to add to get more calls

## What it won't do
- Make anything up on your CV
- Submit applications or message anyone for you
- Automate your LinkedIn account. That risks a ban, so it reads your alert emails instead.

## Install (about 15 minutes)
Requirements: the Claude desktop app (Code tab) or Claude Code, macOS, Google Chrome and Python 3.

1. Add the marketplace and install the plugin in Claude Code:
   ```
   /plugin marketplace add mayankduttart-hash/job-copilot
   /plugin install job-copilot@job-copilot
   ```
   (Or, from a downloaded folder: `/plugin marketplace add /path/to/job-copilot`.)
2. Type: **"set up job copilot"**. Claude asks for your CV and preferences, schedules the daily run, and opens the app.
3. Recommended: create LinkedIn job alerts for your target titles and connect Gmail in Claude, so LinkedIn jobs
   reach your daily feed.

## Every day
- Open the app by double-clicking **Open Job Copilot.command** in your job folder, or ask Claude to "open the app".
- Check **Ready to apply**, open the CV and notes, and apply on the company site.
- Move the card to **Applied**, or tell Claude "I applied to X". When companies reply, move the card along.
  The coach and insights get sharper the more you track.

## Privacy
Everything stays in your job folder on your computer. The app runs on `127.0.0.1` only.
