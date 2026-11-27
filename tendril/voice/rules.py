#!/usr/bin/env python3
"""Write data/voice.md, the person's texting rules, from their trained profile (data/profile.json) and a few
of their own short replies (data/pairs.jsonl). Claude reads it before drafting. Run after model.py.

Usage: rules.py [--print]     writes ~/.tendril/data/voice.md (0600); --print shows it instead
"""
import json, os, random, re, sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import common as C  # noqa: E402

AUDIENCES = [("partner", "partner"), ("family", "family"), ("friends", "friends, 1:1"), ("group", "group chats")]


def pct(x):
    return f"{round(100 * x)}%"


def examples(pairs, bucket, k=3):
    pool = [p["reply"] for p in pairs if p["bucket"] == bucket and len(p["reply"]) <= 2
            and all(3 <= len(t.split()) <= 10 and not re.search(r"https?://|\d{3,}|@", t) for t in p["reply"])]
    random.Random(11).shuffle(pool)
    return [" / ".join(r) for r in pool[:k]]


def build():
    cfg = C.config()
    prof = json.load(open(C.data("profile.json")))
    model = json.load(open(C.data("model.json")))
    pairs = [json.loads(l) for l in open(C.data("pairs.jsonl"))]
    a = prof["all"]
    openers = Counter(re.sub(r"[^\w’']", "", p["reply"][0].split()[0]).capitalize() for p in pairs if p["reply"][0].split())
    top_openers = ", ".join(w for w, _ in openers.most_common(8) if w)
    who = {"partner": ", ".join(cfg["partner"]) or "none", "family": ", ".join(cfg["family"]) or "none",
           "friends": "everyone else, 1:1", "group": "group chats"}

    lines = [f"# How {cfg['name'] or 'they'} text{'s' if cfg['name'] else ''}", "",
             f"Measured from {a['n']} replies they sent. Voice model accuracy (AUC): {model.get('cv_auc')}. "
             "Kept current by their edits (learn.py). Their own words below are examples, never templates.", "",
             "## Audiences", "", "| Audience | Who | Habits there |", "|---|---|---|"]
    for key, _ in AUDIENCES:
        p = prof.get(key, {})
        if not p.get("n"):
            lines.append(f"| {key} | {who[key]} | no texts yet |")
            continue
        ex = "; ".join(f'"{e}"' for e in examples(pairs, key))
        lines.append(f"| {key} | {who[key]} | ~{p['words']:.0f} words a text, {p['msgs']:.1f} texts a reply, "
                     f"! in {pct(p['excl'])}, emoji {pct(p['emoji'])}, :) {pct(p['emoticon'])}. {('Examples: ' + ex) if ex else ''} |")

    apos = ("skips apostrophes (dont, im)" if a["noapos"] > a["apos"] else
            "straight ' apostrophes" if a["straight_apos"] > 0.5 * max(a["apos"], 0.01) else "curly ’ apostrophes (the iPhone default)")
    lines += ["", "## Register", "",
              f"1. **Start and end.** {pct(a['upper_start'])} start with a capital. {pct(a['end_none'])} end with no punctuation; a final period in {pct(a['end_period'])}.",
              f"2. **Length.** About {a['words']:.0f} words a text and {a['msgs']:.1f} texts a reply.",
              f"3. **Questions.** {pct(a['question'])} of texts ask something.",
              f"4. **Apostrophes.** {apos}; contractions in {pct(a['apos'])} of texts.",
              f"5. **Commas.** {pct(a['comma'])} of texts have one.",
              f"6. **Emoji {pct(a['emoji'])}, emoticons like :) {pct(a['emoticon'])}.**",
              f"7. **Laughing** (lol, haha): {pct(a['laugh'])}.",
              f"8. **Exclamation marks:** {pct(a['excl'])} overall; see each audience above.",
              f"9. **Openers they use:** {top_openers}.",
              "", "## Things they rarely or never do", ""]
    rare = [("em or en dashes", a["dash"]), ("semicolons", a["semicolon"]), ("ellipses", a["ellipsis"]),
            ("abbreviations like u, ur, rn", a["abbr"]), ("ALL CAPS words", a["caps"]), ("stretched words (sooo)", a["stretch"])]
    lines += [f"- {name} ({pct(v)})" for name, v in rare if v < 0.03]
    lines += ["- Assistant phrasing: feel free, happy to help, sounds great!, let me know if.", ""]
    return "\n".join(lines)


if __name__ == "__main__":
    text = build()
    if "--print" in sys.argv:
        print(text)
    else:
        path = C.data("voice.md")
        with open(path, "w") as f:
            f.write(text)
        print(json.dumps({"file": path, "lines": text.count("\n") + 1}))
