# Updating Tendril (instructions for Claude Code)

The person said "update Tendril" (or Tendril showed "Tendril x.y is ready"). Their cards, voice model, edits and settings stay as they are. Takes about 2 minutes.

1. **Note the current version:** `cat ~/.tendril/repo/VERSION`.
2. **Get the new code:**
   ```bash
   git -C ~/.tendril/repo pull --ff-only
   ```
   If this fails because files were changed locally, don't discard anything: show `git -C ~/.tendril/repo status --short` and ask what to do.
3. **Refresh the install:** `python3 ~/.tendril/repo/install.py setup`. Every self-test must say ok; if one fails, stop and report it.
4. **Read `CHANGELOG.md`** for every version newer than the one in step 1, and do any "Update steps" listed there, in order.
5. **Refresh their app.** Read `artifact_url` from `~/.tendril/config.json`. Read the artifact first (Artifact tool, `action: "read"`) so the publish is allowed, copy `~/.tendril/repo/app/page.html` into your scratchpad, and publish it with `url` = that link and
   `capabilities` = `{"db": {"rules": [{"path": "", "read": "admin", "write": "admin"}]}, "desktop": {}}`.
   Never publish without `url`: that would create a second, empty app.
6. **Refresh the scheduled task:** update the task named in config `task_id` (default "tendril") with `prompt` = the full text of `~/.tendril/repo/runbook/task-prompt.md`.
7. **Record it:** ArtifactData `set` meta/version `{"installed": "<new VERSION>", "latest": "<new VERSION>", "behind": false, "checked_at": <now ms>}`.
8. **Tell them** what's new in two or three plain lines from the changelog, and to quit and reopen the Tendril Mac app so it loads the new version.
