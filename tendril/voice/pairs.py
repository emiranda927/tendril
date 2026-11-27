#!/usr/bin/env python3
"""Build reply pairs: the incoming context and your real reply burst.

A reply = your consecutive sent messages (gap <= 3 min) that follow an incoming message within 6 h.
Audiences come from config: "partner" and "family" name lists; everything else is friends or group.
Writes data/pairs.jsonl (all) and data/gen-input.json (a stratified sample, context only, for the
comparison drafts that train the model).
"""
import json, os, random, sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import common as C  # noqa: E402

cfg = C.config()
PARTNER = {C.plain_name(n) for n in cfg["partner"]}
FAMILY = {C.plain_name(n) for n in cfg["family"]}


def bucket(r):
    names = {C.plain_name(n) for n in r["name"].split(",")}
    if PARTNER and names <= PARTNER and not r["group"]:
        return "partner"
    if names & FAMILY or C.plain_name(r["name"]) in FAMILY:
        return "family"
    return "group" if r["group"] else "friends"


def build():
    rows = [json.loads(l) for l in open(C.data("corpus.jsonl"))]
    by_chat = {}
    for r in rows:
        by_chat.setdefault(r["chat"], []).append(r)
    pairs = []
    for chat, msgs in by_chat.items():
        msgs.sort(key=lambda r: r["ts"])
        i = 1
        while i < len(msgs):
            prev, cur = msgs[i - 1], msgs[i]
            if cur["me"] and not prev["me"] and cur["ts"] - prev["ts"] <= 6 * 3600:
                burst = [cur]
                j = i + 1
                while j < len(msgs) and msgs[j]["me"] and msgs[j]["ts"] - burst[-1]["ts"] <= 180:
                    burst.append(msgs[j]); j += 1
                ctx = [{"from": "You" if m["me"] else m["from"], "text": m["text"][:400]} for m in msgs[max(0, i - 6):i]]
                pairs.append({"pid": cur["id"], "chat": chat, "bucket": bucket(cur), "group": cur["group"],
                              "ts": cur["ts"], "context": ctx, "reply": [m["text"] for m in burst]})
                i = j
            else:
                i += 1
    return pairs


if __name__ == "__main__":
    pairs = build()
    with open(C.data("pairs.jsonl"), "w") as f:
        for p in pairs:
            f.write(json.dumps(p, ensure_ascii=False) + "\n")
    random.seed(7)
    sample = []
    for b in ("partner", "family", "friends", "group"):
        pool = [p for p in pairs if p["bucket"] == b and not all(t.startswith("http") for t in p["reply"])]
        sample += random.sample(pool, min(len(pool), 60))
    with open(C.data("gen-input.json"), "w") as f:
        json.dump([{"pid": p["pid"], "audience": p["bucket"], "context": p["context"]} for p in sample], f, ensure_ascii=False, indent=1)
    os.chmod(C.data("pairs.jsonl"), 0o600); os.chmod(C.data("gen-input.json"), 0o600)
    print(json.dumps({"pairs": len(pairs), "by_audience": dict(Counter(p["bucket"] for p in pairs)), "sample": len(sample)}))
