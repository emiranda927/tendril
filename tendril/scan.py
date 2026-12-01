#!/usr/bin/env python3
"""Tendril scanner. Read-only on Messages; prints JSON for the drafting run. No LLM, no network.

  scan.py [--days 60] [--settings settings.json]   waiting threads, drifting people, promise candidates
  scan.py people                                   everyone you text (names and dates only), for the People tab
  scan.py selftest

settings.json is the app's settings/main document: {"starred": [{"guid", "name", "weeks"}], "muted": ["<chat guid>"]}
"""
import json, os, re, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402

E = C.APPLE_EPOCH
CONTEXT = 8

# A last message like these closes the loop; nobody is waiting on a reply.
ACK = re.compile(r"^(ok(ay)?|k|kk|cool|nice|great|perfect|awesome|sweet|got it|sounds good|will do|yep|yup|yes|yeah|ya|"
                 r"no worries|np|lol|lmao|haha+|hah|ha|thanks?( you)?( so much)?|thx|ty|love (it|you)|love u|you too|"
                 r"same|bet|word|gn|good ?night|night|see (you|ya)|👍.*|❤️|😂+|🙏.*|😊|:\)|;\))[\s!.]*$", re.I)
# Promise candidates are a wide net on purpose: the drafting run (Claude) keeps only real, still-open commitments.
A = "[’']"
PROMISE = re.compile(
    rf"\b(i{A}?ll|i will|i shall|(?:i{A}?m|we{A}?re) (?:going to|gonna)|lemme|let me(?! know)"
    rf"|i (?:can|could) (?:send|do|get|grab|bring|pick|call|check|ask|look|help|text|drop|cover|pay|venmo|make|find|set)"
    rf"|will (?:do|send|call|text|check|get|bring|let you know|circle back|follow up)"
    rf"|i (?:owe you|promise|need to|have to|gotta)|remind me"
    rf"|we{A}?ll (?!see\b)|we should|let{A}?s (?:get|grab|do|plan|meet|catch up|hang|talk|call|set|go|try|book|find|schedule)"
    rf"|i{A}?ll be there|consider it done|i got you|count me in)\b", re.I)
# A short yes right after they asked for something is a promise too ("can you send it?" -> "Yes").
REQUEST = re.compile(rf"\b(can you|could you|would you|will you|can u|could u|please|pls|plz|send me|lmk|let me know"
                     rf"|don{A}?t forget|remember to|make sure|are you able|any chance you)\b", re.I)
YES = re.compile(r"^(yes|yeah|yep|yup|ya|sure|sure thing|of course|ofc|for sure|definitely|def|absolutely|ok(ay)?|k|will do|on it"
                 r"|can do|you got it|i got you|bet|deal|no problem|np|done|count me in|i[’']?m in|totally|100|👍\S*)\b[\s!.]*.{0,40}$", re.I)


def promise_candidates(texts, guid, name, group, days=30):
    """Your messages that commit you to something, plus a few messages after each so the run can tell if it's done."""
    out, cutoff = [], time.time() - days * 86400
    for i, (rowid, ts, me, _, text, handle, _) in enumerate(texts):
        if not me or ts < cutoff or text.rstrip().endswith("?"):
            continue
        prev = texts[i - 1] if i else None
        accepted = bool(prev and not prev[2] and REQUEST.search(prev[4]) and YES.match(text.strip()))
        if not (accepted or PROMISE.search(text)):
            continue
        out.append({"id": f"p-{rowid}", "chat_guid": guid, "name": name, "is_group": group, "said": text[:300], "at": stamp(ts),
                    "how": "said yes to a request" if accepted else "said it",
                    **({"asked": prev[4][:300]} if accepted else {}),
                    "after": [{"me": bool(m[2]), "text": m[4][:200]} for m in texts[i + 1:i + 5]]})
    return out
URL = re.compile(r"https?://\S+")
MEDIA_ONLY = re.compile(r"(\[(Photo|Video|Voice memo|Attachment)\]\s*)+")


def asks(text):
    return "?" in URL.sub("", text)


def no_reply_needed(text):
    t = text.strip()
    if asks(t):
        return False
    words = t.split()
    return (bool(ACK.match(t)) or (len(words) <= 2 and not re.search(r"\w{4,}", t))
            or (len(words) <= 5 and re.match(r"(thanks?|thank you|ty|thx)\b", t, re.I) is not None))


def name_list(text):
    """A pasted list of names (teams, a roster) names you but asks you nothing."""
    lines = [l for l in text.splitlines() if l.strip()]
    return len(lines) >= 2 and all(len(l.split()) <= 2 for l in lines)


NEWS = re.compile(r"\b(sick|ill|hospital|surgery|fever|migraine|vomit\w*|covid|flu|hurt|injur\w*|broke (?:my|her|his)|accident|"
                  r"passed away|died|funeral|lost (?:my|our|her|his)|diagnos\w*|cancer|chemo|stressed|rough (?:day|week)|bad news|heartbroken|"
                  r"pregnant|engaged|got married|baby|born|got the job|new job|promot\w*|graduat\w*|accepted|birthday|anniversary|"
                  r"bought a house|closed on|good news|so happy|so proud)\b", re.I)


def group_news(theirs, close):
    """News someone close shared in a group, worth a personal reply even when it isn't aimed at me.
    theirs: [(sender, text)] since my last message; close(sender) says who counts. Returns the message or None."""
    for sender, t in reversed(theirs[-4:]):
        if close(sender) and len(t.split()) >= 3 and NEWS.search(t):
            return sender, t
    return None


def group_waits_on_me(theirs, me, partner):
    """theirs: [(sender, text)] since my last message, oldest first. True when the group is waiting on me:
    someone says my name, or someone other than my partner asked a question nobody has answered yet."""
    recent = theirs[-3:]
    if any(mentions(t, me) and not name_list(t) for _, t in recent):
        return True
    asked = [k for k in range(len(theirs) - len(recent), len(theirs)) if asks(theirs[k][1])]
    if not asked:
        return False
    sender = theirs[asked[-1]][0]
    if C.plain_name(sender) in partner:
        return False   # my partner asking the group, or chatting with a friend
    return all(w == sender for w, _ in theirs[asked[-1] + 1:])   # nobody else answered it yet


def mentions(text, name):
    if not name:
        return False
    first = re.escape(name.split()[0])
    return bool(re.search(rf"\b{first}\b", text, re.I))


def media_label(mime):
    return {"image": "[Photo]", "video": "[Video]", "audio": "[Voice memo]"}.get(mime.split("/")[0], "[Attachment]")


def with_media(text, files):
    """Messages puts U+FFFC where a photo or file sits in the text. Name it so the thread reads right."""
    labels = [media_label(m) for m, _ in files]
    n = text.count("￼")
    for lab in labels[:n]:
        text = text.replace("￼", lab, 1)
    text = text.replace("￼", "[Attachment]").strip()
    extra = " ".join(labels[n:])
    return (text + " " + extra).strip() if extra else text


def stamp(ts):
    return time.strftime("%Y-%m-%d %H:%M", time.localtime(ts))


def load(days):
    people = C.load_contacts()
    db = C.chat_db()
    since = (int(time.time()) - days * 86400 - E) * 1_000_000_000
    members = {}
    for cid, hid in db.execute("select chj.chat_id, h.id from chat_handle_join chj join handle h on h.ROWID = chj.handle_id"):
        members.setdefault(cid, []).append(hid)
    chats = {cid: (guid, display, style) for cid, guid, display, style in db.execute("select ROWID, guid, display_name, style from chat")}
    ever_mine = {cid for (cid,) in db.execute(
        "select distinct j.chat_id from message m join chat_message_join j on j.message_id = m.ROWID where m.is_from_me = 1")}
    rows = db.execute("""
        select j.chat_id, m.ROWID, m.date/1000000000 + ?, m.is_from_me, m.associated_message_type, m.text, m.attributedBody, h.id
        from message m join chat_message_join j on j.message_id = m.ROWID left join handle h on h.ROWID = m.handle_id
        where m.date > ? order by m.date""", [E, since]).fetchall()
    last_any = dict(db.execute("""select j.chat_id, max(m.date)/1000000000 + ? from message m
        join chat_message_join j on j.message_id = m.ROWID group by j.chat_id""", [E]).fetchall())
    atts = {}
    for mid, mime, fn in db.execute("""select maj.message_id, a.mime_type, a.filename from attachment a
            join message_attachment_join maj on maj.attachment_id = a.ROWID join message m on m.ROWID = maj.message_id
            where m.date > ? order by a.ROWID""", [since]):
        atts.setdefault(mid, []).append((mime or "", fn or ""))
    db.close()
    return people, members, chats, ever_mine, rows, last_any, atts


def who(people, handle):
    return people.get(C.norm(handle or ""), (handle or "unknown", ""))[0]


def build(days, settings):
    cfg = C.config()
    starred, muted = settings.get("starred", []), set(settings.get("muted", []))
    people, members, chats, ever_mine, rows, last_any, atts = load(days)
    threads = {}
    for cid, rowid, ts, me, kind, text, body, handle in rows:
        files = atts.get(rowid, [])
        photos = [os.path.expanduser(f) for m, f in files if m.startswith("image/") and f]
        threads.setdefault(cid, []).append((rowid, ts, me, kind, with_media(text or C.decode_body(body) or "", files), handle, photos))

    waiting, promises = [], []
    for cid, msgs in threads.items():
        guid, display, style = chats[cid]
        hs = members.get(cid, [])
        names = [who(people, h) for h in hs]
        orgs = [people.get(C.norm(h), ("", ""))[1] for h in hs]
        group = style == 43
        lane = C.lane_for(names, hs, orgs, group, len(hs), cfg)
        known = any(C.norm(h) in people for h in hs)
        if guid in muted or lane == "deny" or C.is_business(hs) or (cid not in ever_mine and not known):
            continue  # denied, big groups, businesses, short codes, and strangers (nobody in Contacts, never written to)
        texts = [m for m in msgs if m[3] == 0 and m[4].strip() and not C.OTP.search(m[4])]
        name = display or ", ".join(names) or "unknown"
        promises += promise_candidates(texts, guid, name, group)
        if not texts:
            continue
        last = msgs[-1]  # newest item of any kind, tapbacks included
        if last[2] or last[3] != 0:
            continue  # I spoke last (text or tapback), or they only reacted
        theirs = []
        for m in reversed(texts):
            if m[2]:
                break
            theirs.append(m)
        if not theirs:
            continue
        theirs.reverse()
        newest = theirs[-1][4]
        if not MEDIA_ONLY.fullmatch(newest) and no_reply_needed(newest):  # a photo on its own still deserves a reply
            continue
        news = None
        if group:
            said = [(who(people, m[5]), m[4]) for m in theirs]
            partner = {C.plain_name(x) for x in cfg["partner"]}
            if not group_waits_on_me(said, cfg["name"], partner):
                close_names = {C.plain_name(x) for x in cfg["family"]} | {C.plain_name(s.get("name", "")) for s in starred}
                close = lambda w: C.plain_name(w) not in partner and (C.plain_name(w) in close_names or len(hs) <= 6)
                news = group_news(said, close)
                if not news:
                    continue  # chatter, my partner's thread, or a question someone else already answered
        waiting.append({
            "id": f"r-{cid}-{theirs[-1][0]}", "chat_guid": guid, "name": name, "is_group": group,
            "participants": names, "lane": lane, "waiting_since": stamp(theirs[0][1]),
            **({"news": {"from": news[0], "text": news[1][:300]}} if news else {}),
            "hours_waiting": round((time.time() - theirs[0][1]) / 3600),
            "messages": [{"from": "You" if m[2] else who(people, m[5]), "me": bool(m[2]), "at": stamp(m[1]), "text": m[4][:500],
                          **({"photos": m[6]} if m[6] and not m[2] else {})}
                         for m in texts[-CONTEXT:]]})

    guid_to_cid = {g: cid for cid, (g, _, _) in chats.items()}
    drift = []
    for s in starred:
        cid = guid_to_cid.get(s["guid"])
        last = last_any.get(cid)
        if last and time.time() - last > s.get("weeks", 4) * 7 * 86400:
            drift.append({"id": f"d-{cid}-{time.strftime('%G%V')}", "chat_guid": s["guid"], "name": s.get("name", ""),
                          "last_contact": stamp(last), "weeks_quiet": int((time.time() - last) / 604800)})
    waiting.sort(key=lambda t: t["hours_waiting"])   # newest first, so a capped run never drops what just came in
    return {"generated_at": stamp(time.time()), "waiting": waiting, "drift": drift, "promises": promises}


def directory(limit=250):
    """Everyone you actually text (1:1 chats you have written in), most recent first. Names and dates only, no text."""
    cfg = C.config()
    people = C.load_contacts()
    db = C.chat_db()
    year = (int(time.time()) - 365 * 86400 - E) * 1_000_000_000
    rows = db.execute("""select c.guid, h.id, max(m.date)/1000000000 + ?, sum(m.date > ?), sum(m.is_from_me)
        from chat c join chat_handle_join chj on chj.chat_id = c.ROWID join handle h on h.ROWID = chj.handle_id
        join chat_message_join j on j.chat_id = c.ROWID join message m on m.ROWID = j.message_id
        where c.style = 45 and m.associated_message_type = 0 group by c.ROWID""", [E, year]).fetchall()
    db.close()
    best = {}
    for guid, handle, last, n_year, mine in rows:
        name, org = people.get(C.norm(handle), ("", ""))
        if not mine or not name or C.is_business([handle]) or C.lane_for([name], [handle], [org], False, 1, cfg) == "deny":
            continue
        p = best.get(name)   # one row per person: the chat (phone or email) used most recently
        if not p or last > p["last"] / 1000:
            best[name] = {"guid": guid, "name": name, "last": int(last * 1000), "n": (p["n"] if p else 0) + n_year}
        else:
            p["n"] += n_year
    return {"updated_at": int(time.time() * 1000), "people": sorted(best.values(), key=lambda p: -p["last"])[:limit]}


def selftest():
    for t in ["Ok", "lol", "Thanks!", "Sounds good", "👍", "haha", "Love you", "k"]:
        assert no_reply_needed(t), t
    assert no_reply_needed("Thank you got it") and not asks("https://x.com/a?b=1")
    for t in ["Are you coming tonight?", "Can you send me the address", "I got the job", "Call me when you can"]:
        assert not no_reply_needed(t), t
    assert with_media("￼", [("image/heic", "x")]) == "[Photo]" and MEDIA_ONLY.fullmatch("[Photo]")
    assert with_media("Look ￼", [("video/mp4", "x")]) == "Look [Video]" and with_media("", [("image/png", "x")]) == "[Photo]"
    assert mentions("Sam what do you think", "Sam Lee") and not mentions("Samuel", "Sam") and not mentions("hi", "")
    for t in ["I’ll send it tonight", "let me check", "Let's grab lunch next week", "I need to call the bank", "Will do, sending tonight",
              "I can pick you up at 6", "We should catch up Friday", "I owe you dinner", "I'll be there by 7", "I got you"]:
        assert PROMISE.search(t), t
    for t in ["We'll see", "It was great", "Thanks for dinner", "Let me know when you land", "It's gonna rain"]:
        assert not PROMISE.search(t), t
    def m(me, text, rowid): return (rowid, time.time(), me, 0, text, "h", [])
    found = promise_candidates([m(False, "Can you send me the address?", 1), m(True, "Yes!", 2), m(False, "Thanks", 3)], "g", "Sam", False)
    assert found and found[0]["how"] == "said yes to a request" and found[0]["asked"].startswith("Can you") and len(found[0]["after"]) == 1
    assert not promise_candidates([m(False, "How was it?", 1), m(True, "Yes", 2)], "g", "Sam", False)   # a yes to a question isn't a promise
    assert not promise_candidates([m(True, "Should I call tomorrow?", 1)], "g", "Sam", False)
    P = {"pat lee"}   # made-up names; the cases mirror real group threads
    G = lambda *t: group_waits_on_me(list(t), "Jamie", P)
    assert G(("Rosa", "How far is it?"))                                              # someone asks, nobody answered
    assert not G(("Pat (Patty) Lee", "You coming Max ?"), ("Max", "no"))               # partner asked someone else
    assert not G(("Dana", "Do I owe you for dinner?"), ("Pat (Patty) Lee", "Our treat"))   # partner answered
    assert not G(("Pat (Patty) Lee", "Everyone matched ?"), ("Kim", "Lee and Max"))
    assert not G(("+15555550100", "Jamie\nPat\nRiley\nMorgan"))                     # a roster, not a question
    assert G(("Pat (Patty) Lee", "Jamie look at this !!!"))                           # partner says my name
    assert G(("Ann", "Will you be here for Christmas?"), ("Ann", "If so come by"))   # same person, still unanswered
    close = lambda w: w in ("Rosa", "Ann")
    assert group_news([("Rosa", "How far is it?"), ("Pat (Patty) Lee", "Worth looking"), ("Rosa", "Talk later, I'm really sick right now")], close)
    assert group_news([("Ann", "Kid just got the job at the hospital!")], close)
    assert not group_news([("Stranger", "I'm really sick")], close)          # not someone close
    assert not group_news([("Rosa", "sick!")], close)                        # too short to be news
    assert not group_news([("Rosa", "What time is dinner?")], close)
    return "scan ok"


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["selftest"]:
        print(selftest()); sys.exit()
    if a[:1] == ["people"]:
        print(json.dumps(directory(), ensure_ascii=False)); sys.exit()
    days = int(a[a.index("--days") + 1]) if "--days" in a else 60
    settings = C.load_json(a[a.index("--settings") + 1], {}) if "--settings" in a else {}
    print(json.dumps(build(days, settings), ensure_ascii=False, indent=1))
