#!/usr/bin/env python3
"""Pull the last N days of your Messages threads into data/corpus.jsonl (local only, 0600).

Denied threads, big groups, businesses and the lanes in config "corpus_skip_lanes" never enter it.
Usage: extract.py [days=183]
"""
import json, os, sys, time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import common as C  # noqa: E402

days = int(sys.argv[1]) if len(sys.argv) > 1 else 183
cfg = C.config()
people = C.load_contacts()
db = C.chat_db()
members = {}
for chat_id, hid in db.execute("select chj.chat_id, h.id from chat_handle_join chj join handle h on h.ROWID = chj.handle_id"):
    members.setdefault(chat_id, []).append(hid)
rows = db.execute(f"""
    select m.ROWID, m.date/1000000000 + {C.APPLE_EPOCH}, m.is_from_me, m.text, m.attributedBody, h.id,
           c.ROWID, c.display_name, c.style
    from message m
    join chat_message_join cmj on cmj.message_id = m.ROWID
    join chat c on c.ROWID = cmj.chat_id
    left join handle h on h.ROWID = m.handle_id
    where m.associated_message_type = 0 and m.date/1000000000 + {C.APPLE_EPOCH} > ?
    order by c.ROWID, m.date""", [int(time.time()) - days * 86400]).fetchall()
db.close()

out, skipped, lanes = [], {}, {}
skip = set(cfg["corpus_skip_lanes"])
for rowid, ts, from_me, text, body, handle, chat_id, display, style in rows:
    if chat_id not in lanes:
        hs = members.get(chat_id, [])
        names = [people.get(C.norm(h), (h, ""))[0] for h in hs]
        orgs = [people.get(C.norm(h), ("", ""))[1] for h in hs]
        lane = "biz" if C.is_business(hs) else C.lane_for(names, hs, orgs, style == 43, len(hs), cfg)
        lanes[chat_id] = (lane, display or ", ".join(names), style == 43, len(hs))
    lane, name, is_group, size = lanes[chat_id]
    if lane in ("deny", "biz") or lane in skip:
        skipped[lane] = skipped.get(lane, 0) + 1
        continue
    msg = (text or C.decode_body(body) or "").replace("￼", "").strip()
    if not msg or C.OTP.search(msg):
        continue
    out.append({"id": rowid, "chat": chat_id, "name": name, "group": is_group, "size": size, "lane": lane,
                "ts": int(ts), "me": bool(from_me),
                "from": "me" if from_me else people.get(C.norm(handle or ""), (handle or "?",))[0], "text": msg})

path = C.data("corpus.jsonl")
fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
with os.fdopen(fd, "w") as f:
    for r in out:
        f.write(json.dumps(r, ensure_ascii=False) + "\n")
print(json.dumps({"messages": len(out), "sent": sum(r["me"] for r in out), "skipped": skipped, "file": path}))
