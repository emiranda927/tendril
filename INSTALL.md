# Installing Tendril (instructions for Claude Code)

The person asked to install Tendril. Walk them through it in plain words; they may not be technical. Keep each message short, tell them what you're doing, and ask only what's listed below. Expect about 20 minutes, mostly the voice setup.

Set up the task list with these steps. Run every script with its full path, as written below (for example `python3 ~/.tendril/repo/tendril/voice/extract.py 183`).

## 0. Requirements

- A Mac with Messages signed in to their Apple ID, and Contacts synced.
- This session runs in the Claude desktop app (Code tab). Tendril needs the Artifact and ArtifactData tools and scheduled tasks, which exist there. If `ArtifactData` or the scheduled-task tool can't be found (ToolSearch), stop and tell them to open the Claude desktop app, Code tab, and ask again there.
- If `~/.tendril/repo` already exists, this is an update: follow `UPDATE.md` instead.

## 1. Get the code

```bash
git clone https://github.com/emiranda927/tendril ~/.tendril/repo
```

If git asks to install the developer tools, tell them to click Install, wait for it to finish, and run it again.

## 2. Check access to Messages

```bash
python3 ~/.tendril/repo/install.py check
```

If `full_disk_access` is false, tell them, in these words or close:
> Tendril needs to read your Messages on this Mac. Open System Settings, go to Privacy & Security, then Full Disk Access, and turn on Claude. If Claude isn't listed, click +, choose Claude from Applications, and turn it on. Then quit Claude completely and reopen it, come back to this chat, and say "continue".

Run the check again after they return. Continue only when `ok` is true. If `messages_sent_last_6_months` is under 200, tell them the voice model will be rough at first and improves as they edit drafts.

## 3. Set up the folder

```bash
python3 ~/.tendril/repo/install.py setup
```

Every self-test must say ok. This creates `~/.tendril/data` (private, 0700) and installs the `tendril` skill.

## 4. Three quick questions

Get the names they text most: `python3 ~/.tendril/repo/install.py people`. Then ask with AskUserQuestion. A question holds at most 4 options, so offer the top 3 names that fit plus the built-in Other, where they can type any names (separated by commas):

1. "What's your first name?" (used only in notes to you and to spot when a group mentions them)
2. "Who's your partner, if any?" (single choice, include "No partner")
3. "Which of these are family?" (multiSelect; group chats count too)

Save the answers (lists are separated by `|`, names exactly as Contacts shows them):

```bash
python3 ~/.tendril/repo/install.py set name "Sam"
python3 ~/.tendril/repo/install.py set partner "Alex Rivera"      # "" if none
python3 ~/.tendril/repo/install.py set family "Mom|Jordan Lee|Family group"
```

Optional, only if they bring it up: names to hide from Tendril entirely go in `deny`; a work lane (`lanes`, for example `{"Work": ["company name in Contacts"]}`) plus `corpus_skip_lanes: ["Work"]` keeps work texts out of the voice model.

## 5. Learn their texting voice

Tell them: "Now I'll learn how you text, from your sent messages. Nothing leaves this Mac."

1. `python3 ~/.tendril/repo/tendril/voice/extract.py 183` (six months of messages into `~/.tendril/data/corpus.jsonl`; under a minute)
2. `python3 ~/.tendril/repo/tendril/voice/pairs.py` (their real replies, and a sample of conversations in `gen-input.json`)
3. **Comparison drafts.** Start one subagent (Agent tool, general-purpose). Give it only this job: read `~/.tendril/data/gen-input.json`; for every item write the reply a helpful assistant would draft for that text conversation (1 to 3 short texts, as a list of strings); write `~/.tendril/data/drafts.json` as `[{"pid": ..., "reply": [...]}, ...]` covering every pid; write no other files, and report only the count. Do not show it `voice.md`, the skill, or any of the person's real replies. These are the "default" drafts the model learns to tell apart from the person's own texts. If you have no subagent tool, write `drafts.json` yourself the same way, without opening `pairs.jsonl` or `corpus.jsonl` while you do it, and write no other files. Takes about a minute.
4. `python3 ~/.tendril/repo/tendril/voice/model.py` (prints a cross-validated AUC; above 0.8 is good, under 0.7 means too few texts)
5. **Write their voice rules:** `python3 ~/.tendril/repo/tendril/voice/rules.py`. It writes `~/.tendril/data/voice.md` from their numbers and a few of their own short replies. Read it once; if a line reads oddly, fix the wording (keep the numbers).
6. Check the score gate: `python3 ~/.tendril/repo/tendril/voice/score.py --to friends "Sounds good"`. It prints `SCORE n/100`. Exit code 2 (a score under 50) is fine here; only a Python error is a problem.

## 6. Create their Tendril app

1. Copy `~/.tendril/repo/app/page.html` into your scratchpad (the Artifact tool publishes files from the working directory or the scratchpad).
2. Publish it with the Artifact tool (a new artifact, so no `url`): `icon` "leaf", and
   `capabilities` = `{"db": {"rules": [{"path": "", "read": "admin", "write": "admin"}]}, "desktop": {}, "sample": {}, "mcp": {"servers": [{"server": "Gmail", "tools": ["search_threads", "get_thread", "reply", "send_message"]}, {"server": "Google Calendar", "tools": ["list_events"]}]}}`.
3. Save the link: `python3 ~/.tendril/repo/install.py set artifact_url "<the link>"`.
4. Seed it with ArtifactData `set` (each takes the artifact `url`, a `collection` and a `doc_id`):
   - collection `settings`, doc_id `main`: `{"starred": [], "muted": []}`
   - collection `directory`, doc_id `people`: the output of `python3 ~/.tendril/repo/tendril/scan.py people`, saved first to `~/.tendril/data/tmp/people.json` and passed as `file_path` (delete the file after)
   - collection `meta`, doc_id `version`: `{"installed": "<VERSION file>", "latest": "<VERSION file>", "behind": false}`
5. Verify: ArtifactData `list` collection `cards` (empty is fine), then the same `list` with `as_level: "interact"`, which must return nothing.

## 7. Schedule the drafting run

Create a scheduled task (load the scheduled-task tool with ToolSearch if needed): `taskId` "tendril", `title` "Tendril: draft texts", `description` "Drafts replies for texts waiting on you. Never sends.", `cronExpression` "0 7,18 * * *", `notifyOnCompletion` false, `prompt` = the full text of `~/.tendril/repo/runbook/task-prompt.md`. If "tendril" is taken, the tool suggests another ID; use it. Save the ID it confirms: `python3 ~/.tendril/repo/install.py set task_id <that id>`. Tell them it runs at 7:00 and 18:00 while the Claude app is open, and catches up when the app reopens.

## 8. First run

Run `runbook/DRAFTING.md` now, yourself, so they have cards today. Report how many people are waiting (counts only).

## 9. Hand it over

Tell them, as numbered steps:

1. **On this Mac:** open the Tendril link in the Claude desktop app's **Chat** view, open the **⋯** menu and choose **Install as app**. Open **Tendril** from the Dock or Applications.
2. Click **Allow sending**. When macOS asks whether Claude may control Messages, click **OK**. (Without this, Send taps can't go out.)
3. **On the phone:** open the same link in the Claude iPhone app. Taps on Send there go out through the Mac whenever the Tendril window is open.
4. **Try it:** pick a card, tap **Send**, and watch it move to the outbox and then "Sent".
5. **Star** the people they want to stay close to under **People**.
6. **Scan now** (top of the app) looks for new texts any time. The first time, it asks to let Tendril use Claude for drafting; click Allow.
7. **Email (optional).** If they use Gmail: connect Gmail in Claude (Settings, Connectors). Then in the Tendril Mac app open **Settings** and click **Learn my email voice**, and allow Gmail when asked. It reads up to 120 emails they sent and takes about 3 minutes. After that, Scan now also drafts replies to emails waiting on them, marked with a red envelope; texts keep the green bubble.
8. **Dictation (optional).** Run `python3 ~/.tendril/repo/tendril/dictate.py check`. If `ok` is false, tell them what's missing: `brew install whisper-cpp`, and a model in `~/.cache/whisper-models/` (base.en is 150 MB and quick; large-v3-turbo is 1.6 GB and best). If `vad` is empty, offer the Silero voice detector `ggml-silero-v5.1.2.bin` (under 1 MB, from huggingface.co/ggml-org/whisper-vad) in the same folder: without it, Whisper turns room noise into made-up words. Never download a model without their yes. In the Mac app, `ffmpeg` records the audio (`brew install ffmpeg`), because the app window can't reach the microphone. The first time they tap the mic, macOS asks whether ffmpeg can use the microphone.

Then tell them how updates work: when a new version is ready, Tendril shows "Tendril x.y is ready". They open Claude Code and say "update Tendril".

## Privacy, stated plainly

- Their messages are read on their Mac only. Cards (names, the last few messages of a waiting thread, drafts) are stored in their own private Tendril app on claude.ai, readable by them only.
- Nothing personal goes into the repo or back to whoever shared Tendril.
- Drafting uses Claude, like any chat.
