# Changelog

## 1.8.3 (2026-12-10)

- A follow-up card now shows the message that told you about it, such as "My interview is tomorrow", with who said it and when. Claude picks the message and Tendril shows it word for word. If no message makes sense on its own, the card leaves it out.

Update steps: publish the app (UPDATE.md step 5).

## 1.8.2 (2026-12-10)

Follow-ups (the check-ins that ask how an interview or a trip went) are now reliable:

- Fixed: Scan now looked only at the first three follow-ups due, so others could be missed.
- Fixed: each chapter got one follow-up. Now each date gets its own, such as the next round of an interview.
- Fixed: chapters marked sensitive got a follow-up draft. They now stay out unless you tap Allow on that person's page.
- Before drafting, Tendril rereads the chat. It skips the follow-up when the event is yours or shared, was cancelled or moved, or you two already talked about it.
- Tendril drafts a follow-up within 5 days of its date. A card you leave for 7 days closes by itself, and so does one whose chapter is over.
- Fixed: a scheduled run could close a follow-up you hadn't sent yet.
- If Claude can't draft a follow-up, the card still shows, so you can try again. The list no longer shows "undefined wk".

Update steps: publish the app (UPDATE.md step 5).

## 1.8.1 (2026-12-08)

- Fixed: dictation recorded nothing in the Mac app. The window can't reach the microphone, so Tendril recorded with ffmpeg, which it started itself. macOS checks a program Tendril starts against Tendril's own microphone permission, which Tendril can't hold, so ffmpeg got no sound and the file stayed empty. Then Whisper read the empty file and Tendril said it "didn't hear any words".
  - ffmpeg now runs as its own background job (launchd), so macOS checks ffmpeg's own microphone permission. The first time, macOS may ask whether ffmpeg can use the microphone.
  - The level bars now move with ffmpeg too. They pulse grey until the first sound arrives, about half a second.
  - If no sound arrives, Tendril says so and names the setting to turn on (Privacy & Security, Microphone, ffmpeg). It no longer says "didn't hear any words" for an empty recording.

Update steps: publish the app (UPDATE.md step 5).

## 1.8.0 (2026-12-08)

- Dictation rebuilt on the pipeline of [Handy](https://github.com/cjpais/Handy). Before, Tendril recorded with ffmpeg as a separate program, which macOS can deny the microphone, and Whisper turned silence or room noise into made-up words such as "You" or "Bad music".
  - The app records in its own window at 16 kHz mono. ffmpeg is only used if the window can't reach the microphone.
  - Nine level bars move while you speak, as in Handy, so you can see that the microphone hears you. Esc cancels.
  - If the microphone sends only silence, Tendril says so and doesn't run Whisper.
  - With the Silero voice detector installed, Whisper only reads the parts where someone speaks.
  - Handy's clean-up: filler words (um, uh) and a word repeated three times are removed, and sound tags such as [BLANK_AUDIO] are dropped.
  - Errors say what went wrong: no microphone, no permission, or no words heard.

Update steps: publish the app (UPDATE.md step 5). Run `python3 ~/.tendril/repo/tendril/dictate.py check`. If `vad` is empty, offer to download `ggml-silero-v5.1.2.bin` (under 1 MB) from huggingface.co/ggml-org/whisper-vad into `~/.cache/whisper-models/`, only with their yes.

## 1.7.4 (2026-12-08)

- Fixed: typing in the Ask Claude box could lose focus mid-word. Each new card, scan update or version check redrew the cards, and only the draft editor was protected. Your next key then went to the app, so S skipped the card. Updates now wait while you type in any box, and a redraw keeps your cursor where it was.
- Shortcut keys (Enter, E, S, L) do nothing for 3 seconds after you type in a box, so a stray key can't send or skip a card.
- Fixed (#1): when Tendril couldn't read Messages, the scan stopped before it checked email. Texts and email are now separate: email still scans, and the scan names the real problem.
- When the Mac app can't read Messages, the scan says so and tells you to give Tendril and Claude Full Disk Access. Before, it said "Unexpected end of JSON input". The Settings hint now names both apps.

Update steps: publish the app (UPDATE.md step 5).

## 1.7.3 (2026-12-04)

- Fixed: email addresses lost their dots. Gmail search returns addresses without dots, and Tendril saved them that way, so a new email to someone at a company address could go to the wrong mailbox. Tendril now saves only the real address from the email thread, and a new email can only use an address Tendril has checked or one you typed. Cards saved before this update get their real address about a minute after the Mac app starts.
- Paid consulting requests from expert networks (a call, a screener, availability, a rate) now get a draft, even from a sender you haven't emailed before.

Update steps: publish the app (UPDATE.md step 5).

## 1.7.2 (2026-12-04)

- Fixed: email scans said "Drafting email" and then showed nothing. Most of those emails were skipped as "no reply needed" and hidden. Skipped emails now show under Handled, in "Emails Tendril didn’t draft", with the reason and a Draft it button.
- Fixed: Tendril thought you had never emailed people whose address has a dot in it, so it skipped their emails. Gmail search returns addresses without dots, and the check didn't allow for that. Tendril now reads your sent mail from the last year once per scan and compares addresses without dots.
- Fixed: a thread where you sent the last email could still be drafted. Tendril now checks the whole thread first and skips it without asking Claude.
- When someone sends a second email in a thread, the newer email replaces the card. Before, the old card was marked as answered.
- The scan result now counts skipped emails and emails Gmail didn't open. A draft Claude didn't finish says so on the card.

Update steps: publish the app (UPDATE.md step 5).

## 1.7.1 (2026-12-02)

- Fixed: email scans found nothing since 1.4.1. The Gmail search asked for the Primary tab only, and that search returns nothing when Gmail's inbox tabs are turned off. It now skips the Promotions, Social, Updates and Forums tabs instead, which works with tabs on or off.
- More automated senders are skipped before Claude reads them: addresses that start with service@, orders@, help@ or shipment-tracking@.
- Fixed: an email reply interrupted by closing the window showed "Sending" forever. After 10 minutes it now shows as not sent, with a note to check your Sent folder first.

Update steps: publish the app (UPDATE.md step 5).

## 1.7.0 (2026-12-02)

- New: drafts can share your own life. When someone asks how you’re doing, or tells you a lot, the draft gives back one real thing from your life before it asks a question. Before, drafts only reacted and asked.
- Tendril reads your own sent texts from the last 2 weeks (then every 6 hours) and your personal calendar for the next 2 weeks, and keeps short items about your life with who already heard each one. Light things can go to anyone. Work goes only to close people, as a headline. Anything else goes only to the chats where you said it. Health, money, recovery, legal matters and patient details are never kept.
- **Your turn**: when someone asks about something Tendril doesn’t know, the card asks you one short question, which you can type or dictate. Your answer goes into the reply and is kept for next time.
- **Settings → About you → Review**: everything drafts can share about you, grouped into Lately, Coming up, What you’re into and Stories. For each item, choose who may hear it (Anyone, Close people, Only who you told, Never), or mark it Wrong.

Update steps: publish the app with the new capabilities, which add Google Calendar `list_events` (UPDATE.md step 5). In the Mac app, click Allow for Google Calendar once.

## 1.6.4 (2026-11-30)

- Fixed: in What Tendril knows, Allow, Keep out, It’s over and Wrong closed the sheet. It now stays open where you were and updates the item in place.

Update steps: publish the app (UPDATE.md step 5).

## 1.6.3 (2026-11-30)

- Fixed: the check-in time picker on a starred person closed before you could choose. Tendril refreshed the People list while the menu was open; it now waits until you've picked.

Update steps: publish the app (UPDATE.md step 5).

## 1.6.2 (2026-11-30)

- New: group news. When family, a starred person, or anyone in a small group (6 or fewer) shares news in a group (sick, surgery, a loss, engaged, a new job, a birthday), Tendril drafts a short personal reply to them even though the message wasn't aimed at you. Claude skips it if it isn't real news. Your partner's messages and large groups never count.

Update steps: publish the app (UPDATE.md step 5).

## 1.6.1 (2026-11-30)

- Fixed: group chats showed up as waiting on you when they weren't. A group now waits on you only when someone says your name, or someone other than your partner asked a question that nobody has answered yet. Before, any question in the last three messages counted, including your partner's questions to the group, her chats with friends, questions someone else already answered, and pasted lists that happened to include your name.

## 1.6.0 (2026-11-30)

- New: **relationship memory** for starred people. Tendril reads your whole history with each of them on your Mac (one-on-one, plus their messages in groups you share) and keeps a file where every item points to a real message: their open chapters, their life, what you share, what they love and have thanked you for, and how you two text.
- Drafts for starred people use it, and every draft answers what the person offered first (good news: celebrate and ask; hard news: acknowledge and offer something). A **Why this reply** line under the draft shows the move and the pieces used; tap a piece to mark it Wrong or Out of date.
- **People → What Tendril knows**: everything in the file, a few numbers (who starts, your reply time, bids answered, drafts sent unchanged), and Wrong, It’s over, and Allow or Keep out for sensitive items. Health, grief, money and conflict stay out of drafts unless the message is about them.
- Open chapters with a follow-up day (an interview, a surgery, a trip) become check-in cards the day after.
- The file updates after each scan and every 6 hours; only new messages are read. Unstarring someone deletes their file.

Update steps: publish the app (UPDATE.md step 5). The first time the Mac app opens, it reads the history of each starred person in the background; a long history (tens of thousands of messages) takes an hour or two and uses your Claude Code plan.

## 1.5.0 (2026-11-28)

- New: **New message**. Tap the pencil (top right; ⌘N on the Mac) or Message on anyone in People. Pick who, say what you want in a line, and Claude drafts it in your voice from your chats with them, your memory and the web. It lands first in Waiting tagged New message, with Shorter, Warmer and "Tell Claude what to change", and the same Send with 5 seconds to undo. Email works too: pick someone who emailed you or type an address.
- On your phone, New message asks your Mac to draft (Claude Code, full chat history). If the Mac app isn't open, the phone drafts with plain Claude after about 25 seconds.
- New: dictation in New message, on the Mac. Tap the mic, talk, tap again; whisper.cpp turns it into text on your Mac. Needs `brew install ffmpeg whisper-cpp` and a model (see README). `install.py check` now reports it.
- All small buttons and the check-in picker are now 44 points tall.

Update steps: publish the app with the new capabilities (UPDATE.md step 5; Gmail adds `send_message`). Optional: `python3 ~/.tendril/repo/tendril/dictate.py check` to see whether dictation is ready.

## 1.4.2 (2026-11-27)

- Fixed: Ask Claude on the Mac couldn't find Claude Code when it was installed in `~/.local/bin` (the usual place), so it fell back to Claude without web search or memory and didn't say so. Tendril now checks the usual install folders, and if Claude Code still can't run, the card says why.
- New setting `claude_bin`: the full path to Claude Code, for an unusual install.

Update steps: publish the app (UPDATE.md step 5).

## 1.4.1 (2026-11-27)

- Less low-value email. Tendril now reads only Gmail's Primary tab, checks whether you've ever emailed the sender, and skips mail where a reply would only be "thanks, noted": updates, closing notes, notifications, mass mail, cold outreach. A sender you've never emailed needs to ask you something specific.
- New: **Mute sender** in an email card's ⋯ menu. Their mail stops showing up; unmute under People.
- Fixed: in the Mac app the selected filter chip (All, Texts, Email) and the undo toast showed as a black shape with no text.

Update steps: publish the app (UPDATE.md step 5).

## 1.4.0 (2026-11-27)

- Ask Claude on your Mac now runs Claude Code. It can search the web and open pages, it knows what your CLAUDE.md and Claude memory say about your people, and it reads up to 200 messages of the chat or the whole email thread. This run of Claude Code has only web tools, so it can read but never send. On your phone, Ask Claude works as before.
- New setting `claude_cwd`: the folder Ask Claude runs Claude Code in, which picks the memory it uses. Empty means your home folder.

Update steps: publish the app (UPDATE.md step 5). Optional: `python3 ~/.tendril/repo/install.py set claude_cwd <folder>` if your Claude Code memory lives in a project folder.

## 1.3.4 (2026-11-27)

- Fixed: a scan cut off by an app reload stayed "running" forever, showing "Drafting email 1 of 8" with Scan now greyed out. The Mac app now clears it, and the phone stops showing it after 5 minutes.
- Fixed: one slow Gmail or Claude call could hold up a whole scan. Each call now has a time limit (Gmail 90 seconds, Claude 2 minutes, Ask Claude 3 minutes), and an email that times out is skipped until the next scan.

Update steps: publish the app (UPDATE.md step 5).

## 1.3.3 (2026-11-27)

- New: **Ask Claude for a new draft** in a card's ⋯ menu, for any draft you don't like. Tell it what to change ("shorter", "say we leave at 9"). Your current draft stays on screen until the new one replaces it.
- Fixed: the Ask Claude box stayed open after the draft arrived.

Update steps: publish the app (UPDATE.md step 5).

## 1.3.2 (2026-11-27)

- Ask Claude thinks before it drafts. It finds what the other person asked, treats your note as private context (never text to send), works out the answer from the thread, your note and general knowledge (like a drive time between two cities), then writes the reply in your voice. The card shows what it worked out. It uses Claude's strongest tier, so it takes a few seconds longer.

Update steps: publish the app (UPDATE.md step 5).

## 1.3.1 (2026-11-27)

- Fixed: your email voice rules could list an empty greeting.
- Fixed: training files the app writes are now readable by your account only.

## 1.3.0 (2026-11-27)

- Promises and Handled are one tab now: open promises first, what you handled in the last two days below.
- New Settings tab: your texting and email voice, sending, menu bar count, morning notification and keyboard shortcuts. These moved out of People.
- New: **Learn my texting voice** (Settings, in the Mac app) relearns how you text from the last six months of Messages, about 5 minutes. It used to need Claude Code.
- New: **Ask Claude** on any card without a draft. Claude reads the last 60 messages with that person (on the Mac) plus anything you tell it, then drafts the reply onto the card. On your phone it uses the messages already on the card.
- Fixed: drafting from a phone could fail because the Mac's settings weren't loaded there.

Update steps: publish the app (UPDATE.md step 5).

## 1.2.1 (2026-11-27)

- When learning your email voice or checking Gmail fails, the reason now stays on the Email voice row under People, instead of a notice that disappears.

Update steps: publish the app (UPDATE.md step 5).

## 1.2.0 (2026-11-27)

Email, through the Gmail connector in Claude. Optional: texts work as before without it.

- Email cards sit in the same Waiting queue as texts. A green bubble on the photo marks a text, a red envelope an email. Filter chips (All, Texts, Email) show up once you have an email waiting.
- An email card shows the subject, who else is on it, the thread without quoted history, and a drafted reply. Reply sends it from your Gmail, replying to everyone on the thread, after the same 5 seconds to undo. "Open in Gmail" opens the thread.
- Your email voice is learned separately from how you text: Mac app, People, This Mac, **Learn my email voice**. It reads up to 120 emails you sent, about 3 minutes. Your edits to email drafts teach it, the same as texts.
- Scan now checks Gmail too: emails from the last 3 weeks addressed to you where the last message isn't yours, skipping newsletters and automated mail.

Update steps: publish the app (UPDATE.md step 5; the new capabilities add Gmail). Then, to use email: connect Gmail in Claude, open the Tendril Mac app, People, and click Learn my email voice.

## 1.1.0 (2026-11-27)

Polish, from the Claude Design proposal. Same app, rough edges sanded down.

- Header: one status capsule (Mac on or off, with Scan now inside it) instead of three separate pills.
- Progress: "3 of 8 waiting" with its bar; list, previous and next joined into one control.
- Cards: a soft color per person, the More menu beside the name, day headers in the conversation like Messages, a "Draft" tag with a 5-step voice meter, and even Send, Edit and Skip buttons.
- Phone tab bar: icons with labels and small count badges.
- Undo toast: two lines and a countdown ring, so names are never cut off.
- Mac window: tabs in the title bar, keyboard keys shown on the buttons, and a Later button on the card.

Update steps: publish the app (UPDATE.md step 5).

## 1.0.6 (2026-11-27)

- Fixed: new chats you hadn't written in yet (a new group with family, a first text from a contact) were skipped as if from strangers. Now only chats where nobody is in your Contacts and you've never written are skipped.
- Fixed: Scan now started with the oldest threads and could cut the newest. Newest come first now, up to 12 per scan.
- Fixed: threads reviewed as "no reply needed" kept coming back on every scan. That decision is now remembered until a new message arrives.

Update steps: publish the app (UPDATE.md step 5).

## 1.0.5 (2026-11-27)

- New: **Scan now** at the top of the app. On the Mac it scans Messages right away, closes cards you already answered, and drafts new replies in your voice. On the phone it asks your Mac to run the scan. Promises and check-ins still come from the 7:00 and 18:00 runs.
- The app now uses Claude for these drafts, so the first Scan now asks you to allow it.

Update steps: publish the app with the capabilities in UPDATE.md step 5 (they now include "sample"). Then quit Tendril, open it again, and click Allow sending once.

## 1.0.4 (2026-11-27)

- Promises: catches far more ways of committing to something. Plans you proposed ("let's grab coffee Friday"), follow-ups ("I can call you after"), obligations ("I need to call the bank"), and a yes to something someone asked you for. Looks back 30 days instead of 14, and checks the next few messages to see whether it's already done.
- Fixed: Keyboard shortcuts showed "[object HTMLElement]" instead of the list.

Update steps: none beyond UPDATE.md.

## 1.0.3 (2026-11-27)

- Fixed: "Allow sending" could loop when the Claude app answered "not known yet" (still loading, or another organization selected). Tendril now waits for a real answer and says exactly what to do.
- New: right after you allow sending, Tendril asks macOS for permission to control Messages, instead of failing at your first send.
- New: Check sending (People, This Mac) tests each permission on this Mac and names the fix, with a button to the right System Settings page.

Update steps: after updating, quit Tendril, open it again and click Allow sending once.

## 1.0.2 (2026-11-27)

- Fixed: a fresh install failed at the voice step because `voice/pairs.py` was missing from the repo.
- Fixed: the voice model crashed for anyone without a partner.
- New: `voice/rules.py` writes your texting rules page from your own numbers.
- The self-test now checks every file is present and readable.
- Clearer install and update steps; updates skip refreshing the app when it didn't change.
- Files Tendril writes are readable by you only.

Update steps: none beyond UPDATE.md.

## 1.0.1 (2026-11-27)

- Phones: Send, Edit, Skip and More stay on one line on most iPhones.

Update steps: none beyond UPDATE.md.

## 1.0.0 (2026-11-27)

First shared release.

- Reply cards one at a time, with the list beside them on wide windows, an outbox and a finish screen.
- Drafts in your own voice, scored by a model trained on your sent texts; learns from your edits and the replies you write yourself.
- Promises, check-ins for starred people, People search, snooze, mute, undo on every action.
- Mac app: sends through Messages after your tap, keyboard shortcuts, menu bar count, morning notification, update notice.
- Green theme; layout tested down to 320px wide.

Update steps: none (first release).
