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
PROMISE = re.compile(r"\b(i[’']ll|i will|let me|i can send|will send|i[’']m going to|gonna|i owe you|remind me)\b", re.I)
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
        if guid in muted or lane == "deny" or cid not in ever_mine or C.is_business(hs):
            continue  # denied, big groups, strangers, businesses and short codes never surface
        texts = [m for m in msgs if m[3] == 0 and m[4].strip() and not C.OTP.search(m[4])]
        name = display or ", ".join(names) or "unknown"
        for rowid, ts, me, _, text, _, _ in texts:
            if me and PROMISE.search(text) and ts > time.time() - 14 * 86400:
                promises.append({"id": f"p-{rowid}", "chat_guid": guid, "name": name, "is_group": group,
                                 "said": text[:300], "at": stamp(ts)})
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
        if group and not any(asks(m[4]) or mentions(m[4], cfg["name"]) for m in theirs[-3:]):
            continue  # group chatter that doesn't ask me anything
        waiting.append({
            "id": f"r-{cid}-{theirs[-1][0]}", "chat_guid": guid, "name": name, "is_group": group,
            "participants": names, "lane": lane, "waiting_since": stamp(theirs[0][1]),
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
    waiting.sort(key=lambda t: -t["hours_waiting"])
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
    assert PROMISE.search("I’ll send it tonight") and PROMISE.search("let me check")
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
