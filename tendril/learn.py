#!/usr/bin/env python3
"""The learning loop for Tendril. Stdlib only; reads chat.db read-only.

  learn.py examples [--n 12]            your recent edits (draft -> what you sent), for the drafting run to imitate
  learn.py retrain                      retrain model.json if edits.jsonl has grown since the last training
  learn.py answered <card id> <audience> "<draft text one | text two>"
                                        you replied in Messages yourself: log your real reply against our draft
  learn.py selftest

Add --channel email to work on the email voice (data/email/) instead of texting.

Three signals feed it: edits made in the app before Send (log_edit.py, called by the Mac app),
replies you wrote yourself instead of using the card (answered), and the corpus refresh in SKILL.md.
"""
import json, os, subprocess, sys, time

HERE = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, HERE)
import common as C  # noqa: E402

CHANNEL, ARGV = C.channel_arg(sys.argv[1:])
EDITS = C.channel_data(CHANNEL, "edits.jsonl")
MODEL = C.channel_data(CHANNEL, "model.json")


def load_edits():
    return [json.loads(l) for l in open(EDITS)] if os.path.exists(EDITS) else []


def log(audience, draft, sent, source):
    fd = os.open(EDITS, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
    with os.fdopen(fd, "a") as f:
        f.write(json.dumps({"at": time.strftime("%Y-%m-%d %H:%M"), "audience": audience, "draft": draft,
                            "sent": sent, "source": source}, ensure_ascii=False) + "\n")


def examples(n):
    rows = [e for e in load_edits() if e["draft"] != e["sent"]][-n:]
    if not rows:
        print("No edits yet."); return
    print(f"The last {len(rows)} changes to drafted texts. Match what the person did, not what the draft did:\n")
    for e in rows:
        src = "wrote their own reply" if e.get("source") == "answered" else "edited before sending"
        print(f"[{e['audience']}, {src}]\n  draft: {' | '.join(e['draft'])}\n  sent:  {' | '.join(e['sent'])}\n")


def retrain():
    if not os.path.exists(os.path.join(os.path.dirname(MODEL), "pairs.jsonl")):
        print(f"No {CHANNEL} voice yet."); return
    n = len(load_edits())
    trained = json.load(open(MODEL)).get("n_edits", 0) if os.path.exists(MODEL) else 0
    if n <= trained:
        print(f"Model is current ({n} edits)."); return
    r = subprocess.run([sys.executable, os.path.join(HERE, "voice", "model.py"), "--channel", CHANNEL], capture_output=True, text=True)
    line = [l for l in r.stdout.splitlines() if "CV AUC" in l]
    print(f"Retrained on {n} edits. {line[0].strip() if line else r.stderr[-300:]}")


def my_reply_after(cid, rowid):
    """Your texts in chat <cid> after message <rowid>, up to the next message from them."""
    db = C.chat_db()
    rows = db.execute("""select m.is_from_me, m.text, m.attributedBody from message m join chat_message_join j on j.message_id = m.ROWID
        where j.chat_id = ? and m.ROWID > ? and m.associated_message_type = 0 order by m.ROWID limit 20""", [cid, rowid]).fetchall()
    db.close()
    out = []
    for me, text, body in rows:
        if not me:
            break
        t = (text or C.decode_body(body) or "").replace("￼", "").strip()
        if t:
            out.append(t)
    return out


def answered(card_id, audience, draft):
    parts = card_id.split("-")   # r-<chat rowid>-<their last message rowid>
    if len(parts) != 3 or parts[0] != "r" or not draft.strip():
        print("skip: not a reply card with a draft"); return
    sent = my_reply_after(int(parts[1]), int(parts[2]))
    d = [t.strip() for t in draft.split(" | ") if t.strip()]
    if not sent:
        print("skip: no reply found"); return
    if sent == d:
        print("same as the draft"); return
    log(audience, d, sent, "answered")
    print(f"logged your own reply ({len(sent)} texts)")


def selftest():
    global EDITS
    tmp = os.path.join(os.environ.get("TMPDIR", "/tmp"), f"learn-selftest-{os.getpid()}.jsonl")
    keep, EDITS = EDITS, tmp
    log("friends", ["Draft one"], ["Mine"], "answered")
    assert load_edits()[0]["source"] == "answered"
    os.remove(tmp); EDITS = keep
    return "learn ok"


if __name__ == "__main__":
    a = ARGV
    if a[:1] == ["examples"]:
        examples(int(a[a.index("--n") + 1]) if "--n" in a else 12)
    elif a[:1] == ["retrain"]:
        retrain()
    elif a[:1] == ["answered"] and len(a) == 4:
        answered(a[1], a[2], a[3])
    elif a[:1] == ["selftest"]:
        print(selftest())
    else:
        sys.exit(__doc__)
