# Tendril: notes for Claude

- "Install Tendril" → follow `INSTALL.md`. "Update Tendril" → follow `UPDATE.md`. "Uninstall Tendril" → delete the scheduled task named in `~/.tendril/config.json` `task_id`, then `~/.tendril` and `~/.claude/skills/tendril` after confirming with the user, and tell them how to delete the Tendril artifact.
- Code lives here; each person's data lives in `~/.tendril/data` and `~/.tendril/config.json`. Never copy messages, names, models, edits or config into this repo. `.gitignore` blocks the usual files; check `git status` before any commit.
- Nothing sends without the user's tap in the Tendril app. Never run `tendril/send.py` or `osascript` from a chat or a scheduled run.
- Scripts are stdlib Python 3.9+ (macOS ships 3.9). Run `python3 install.py selftest` after changes.
- Releasing: bump `VERSION` (semver), add a `CHANGELOG.md` entry with any "Update steps" an existing install needs, commit, push. Installed apps show "update available" within about 6 hours.
- `app/page.html` is the Tendril artifact. Each person publishes their own copy; its database is theirs.
