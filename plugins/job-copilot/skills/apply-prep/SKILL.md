---
name: apply-prep
description: Open a job's application form in the built-in browser and pre-fill it from the tailored application folder, stopping before submit so the user reviews and submits. Use when the user says "apply to…", "/apply-prep <job>", or "prefill the form".
---

# Apply prep (review queue)

## Locating files
- **ENGINE**: this plugin's `engine` folder, at `<this skill's base directory>/../../engine`. Resolve it to an absolute path.
- **WORKSPACE**: the folder named by the caller. Otherwise read `~/.job-copilot/config.json` (`{"workspace": "<path>"}`). If
  neither exists, use the current folder if it has `tracker.csv`. Otherwise run the `setup` skill first.
- Every relative path below is relative to WORKSPACE. Always quote paths, because they may contain spaces.

The user always clicks submit. This skill never submits, and never accepts terms or
consent checkboxes for them.

1. Find the job's folder in `applications/` (run `tailor-cv` first if there isn't one).
2. Confirm in chat which job and which files you're about to use, and get a yes. That
   yes covers filling this one form, nothing more.
3. Open the posting URL in the built-in browser. Company job pages on Greenhouse, Lever
   and Ashby can be filled. For LinkedIn Easy Apply, don't automate it: give the user
   the PDF paths and `notes.md` answers to paste themselves.
4. Fill name, email, phone, location, LinkedIn URL, and the free-text answers from
   `notes.md`. Do not type passwords, government IDs or bank details. Leave
   demographic/EEO questions to the user. File upload fields: tell the user which
   PDF goes where (`applications/.../cv.pdf`) for them to attach.
5. Screenshot the filled form, list anything left blank and why, then stop. Say:
   "Ready for you to review and submit."
6. When the user says they submitted, follow the `update-status` skill to mark it `applied`.
