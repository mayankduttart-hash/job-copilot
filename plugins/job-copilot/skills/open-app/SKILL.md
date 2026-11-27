---
name: open-app
description: Open the Job Copilot app, a local browser dashboard with a status board, progress, funnel, coaching and profile strength. Use when the user says "open the app", "show my dashboard", "how's my job search going", or "show my applications".
---

# Open the app

## Locating files
- **ENGINE**: this plugin's `engine` folder, at `<this skill's base directory>/../../engine`.
- **WORKSPACE**: read `~/.job-copilot/config.json` (`{"workspace": "<path>"}`), or use the current folder if it has `tracker.csv`.

## Steps
1. Start the server in the background (it keeps running after this turn):
   `python3 "<ENGINE>/server.py" --workspace "<WORKSPACE>"`.
   If the port is taken, it just opens the running app.
2. Tell the user the app is at http://127.0.0.1:8765, and that they can also double-click
   `Open Job Copilot.command` in their job folder.
3. If they asked how it's going, also give a 3-line answer from `tracker.csv`: applied this week against
   `weekly_goal`, reply rate, and the most urgent next step.
