#!/usr/bin/env python3
"""Send texts the user approved on a Tendril card, then confirm delivery in Messages.

  send.py <chat guid> "text one" ["text two" ...]     exit 0 delivered, 3 sent but not confirmed, 1 failed
  send.py --dry-run <chat guid> "text one" ...        resolve the chat, send nothing

Only the Tendril Mac app calls this, after the user taps Send. Texts go as written.
"""
import json, os, sqlite3, subprocess, sys, time

CHAT_DB = os.path.expanduser("~/Library/Messages/chat.db")
SCRIPT = 'on run argv\ntell application "Messages" to send (item 1 of argv) to chat id (item 2 of argv)\nend run'


def chat_exists(guid):
    try:
        db = sqlite3.connect(f"file:{CHAT_DB}?mode=ro", uri=True)
        db.execute("select 1 from chat limit 1")
    except sqlite3.Error:
        return -1  # no Full Disk Access for this process: send anyway, skip the delivery check
    db = sqlite3.connect(f"file:{CHAT_DB}?mode=ro", uri=True)
    row = db.execute("select ROWID from chat where guid = ?", [guid]).fetchone()
    db.close()
    return row[0] if row else None


def newest_mine(cid):
    if cid == -1:
        return (0, 0, 0)
    db = sqlite3.connect(f"file:{CHAT_DB}?mode=ro", uri=True)
    row = db.execute("""select m.ROWID, m.is_delivered, m.error from message m join chat_message_join j on j.message_id = m.ROWID
        where j.chat_id = ? and m.is_from_me = 1 and m.associated_message_type = 0 order by m.ROWID desc limit 1""", [cid]).fetchone()
    db.close()
    return row or (0, 0, 0)


def main(argv):
    dry = argv[:1] == ["--dry-run"]
    argv = argv[1:] if dry else argv
    if len(argv) < 2 or not all(t.strip() for t in argv[1:]):
        sys.exit(__doc__)
    guid, texts = argv[0], argv[1:]
    cid = chat_exists(guid)
    if not cid:
        print(json.dumps({"ok": False, "error": "chat not found in Messages"})); return 1
    if dry:
        print(json.dumps({"ok": True, "dry_run": True, "chat_id": cid, "texts": len(texts)})); return 0
    before = newest_mine(cid)[0]
    for t in texts:
        # argv passing: the text never becomes AppleScript source, so quotes and newlines are safe
        r = subprocess.run(["osascript", "-e", SCRIPT, t, guid], capture_output=True, text=True, timeout=30)
        if r.returncode:
            print(json.dumps({"ok": False, "error": r.stderr.strip()[:300]})); return 1
        time.sleep(0.8)
    if cid == -1:
        print(json.dumps({"ok": True, "delivered": False, "note": "sent; chat.db unreadable here, delivery not checked"})); return 3
    for _ in range(20):
        rowid, delivered, err = newest_mine(cid)
        if rowid > before and err:
            print(json.dumps({"ok": False, "error": f"Messages error {err}"})); return 1
        if rowid > before and delivered:
            print(json.dumps({"ok": True, "delivered": True})); return 0
        time.sleep(1.5)
    print(json.dumps({"ok": True, "delivered": False, "note": "sent, delivery not confirmed in 30 s"})); return 3


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
