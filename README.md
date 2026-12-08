# Tendril

Keep your people close. Tendril finds the texts you haven't answered, drafts each reply in your own texting voice, and lets you **Send, Edit, Skip or save it for later** from your Mac or your phone. It closes the gap between "I should text them back" and actually doing it.

- **Waiting:** one person at a time, oldest and closest first, with the conversation and a drafted reply.
- **Promises:** things you said you'd do ("I'll call you tomorrow") until you mark them done, with what you handled in the last two days below.
- **Check-ins:** a nudge and a drafted hello when you go quiet with someone you starred.
- **Email too (optional):** connect Gmail in Claude and Tendril drafts replies to emails waiting on you, in your email voice, learned separately from how you text. A green bubble marks a text, a red envelope an email.
- **Learns from you:** every edit you make teaches it your voice. Settings has buttons to learn your texting and email voice again from scratch.
- **New message:** the pencil button (⌘N on the Mac) or Message in People. Pick who, say what in a line or by voice, and Claude drafts it in your voice from your chats with them. It lands first in Waiting with the same Send and undo.
- **Relationship memory:** for starred people, Tendril reads your whole history with them on your Mac and keeps a sourced file: their open chapters, their life, what you share, how you two talk. Drafts use it and say why (“Why this reply”). People, What Tendril knows, shows everything, and Wrong removes it. Unstarring deletes it.
- **Ask Claude:** on any card (⋯ menu, or the button when there's no draft). Tell it what you know ("we're leaving from Greensboro") and it works out the reply. On your Mac it runs Claude Code, so it can search the web and knows what your Claude memory knows, and it reads up to 200 messages of the chat. It can only read; nothing sends without your tap.
- **Nothing sends without your tap,** and every send has 5 seconds to undo.

## What you need

- A Mac with Messages signed in to your Apple ID.
- The [Claude desktop app](https://claude.ai/download) with a paid plan, which includes Claude Code.
- About 20 minutes once.
- Optional, for dictation: `brew install whisper-cpp`, a whisper.cpp model such as `ggml-large-v3-turbo.bin` and the Silero voice detector `ggml-silero-v5.1.2.bin`, both in `~/.cache/whisper-models/`. The pipeline follows [Handy](https://github.com/cjpais/Handy). Speech is turned into text on your Mac; nothing is uploaded.

## Install

1. Open the Claude desktop app and switch to the **Code** tab.
2. Start a new session and paste:

   > Install Tendril from https://github.com/emiranda927/tendril

Claude does the rest and asks you three quick questions. It will ask you to give Claude **Full Disk Access** (so it can read Messages) and later to allow **sending through Messages**.

## Update

When a new version is out, Tendril shows **"Tendril x.y is ready"**. Open Claude Code and say:

> update Tendril

## Privacy

- Your messages are read on your Mac only. Your voice model, edits and settings live in `~/.tendril` on your Mac.
- Your cards (names, the last few messages of a waiting thread, the drafts) live in your own private Tendril app on claude.ai. Only you can open it.
- Nothing personal ever goes to this repository or to the person who shared Tendril with you.
- Drafting uses Claude, the same as asking Claude in a chat.

## Remove it

Ask Claude Code: "uninstall Tendril". It deletes the scheduled task, `~/.tendril`, and the `tendril` skill, and you can delete the Tendril app from your Claude artifacts.
