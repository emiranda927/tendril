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


def build_email():
    cfg = C.config()
    D = lambda n: C.channel_data("email", n)
    prof = json.load(open(D("profile.json")))["all"]
    model = json.load(open(D("model.json")))
    pairs = [json.loads(l) for l in open(D("pairs.jsonl"))]
    bodies = [p["reply"][0] for p in pairs if p.get("reply")]
    greet = Counter(re.sub(r"[^\w]", "", b.strip().split(None, 1)[0]).capitalize() for b in bodies if b.strip())
    closes = Counter()
    for b in bodies:
        lines = [l.strip() for l in b.strip().splitlines() if l.strip()]
        if len(lines) >= 2 and len(lines[-2].split()) <= 3:
            closes[lines[-2].rstrip(",")] += 1
    short = [b for b in bodies if 15 <= len(b.split()) <= 70 and not re.search(r"https?://|\d{4,}", b)]
    random.Random(5).shuffle(short)
    ex = "\n\n".join("> " + b.strip().replace("\n", "\n> ") for b in short[:2])
    lines = [f"# How {cfg['name'] or 'they'} write{'s' if cfg['name'] else ''} email", "",
             f"Measured from {prof['n']} emails they sent. Email voice model accuracy (AUC): {model.get('cv_auc')}. "
             "Separate from their texting voice. Their own words below are examples, never templates.", "",
             "## Register", "",
             f"1. **Greeting.** {pct(prof['greeting'])} open with one; most often: {', '.join(w for w, _ in greet.most_common(4) if w)}.",
             f"2. **Sign-off.** {pct(prof['signoff'])} close with one; most often: {', '.join(w for w, _ in closes.most_common(3)) or 'none'}, then their first name.",
             f"3. **Length.** About {prof['words'] * 100:.0f} words, {prof['paragraphs'] * 3:.1f} paragraphs, {prof['sent_len'] * 20:.0f} words a sentence. {pct(prof['short_para'])} of paragraphs are short (25 words or fewer).",
             f"4. **Contractions:** about {prof['contraction']:.1f} per 10 words. **Questions:** {prof['question']:.2f} per sentence. **Exclamation marks:** {prof['excl']:.2f} per sentence.",
             f"5. **Lists:** {pct(prof['bullets'])} of emails use a numbered or bulleted list.",
             f"6. **Parentheses:** {pct(prof['parens'])}. **Emoji:** {pct(prof['emoji'])}.",
             "", "## Things they rarely or never do", ""]
    rare = [("em or en dashes", prof["dash"]), ("semicolons", prof["semicolon"]), ("assistant phrasing (I hope this finds you well, don't hesitate to reach out)", prof["assistant"])]
    lines += [f"- {n} ({pct(v)})" for n, v in rare if v < 0.1]
    if ex:
        lines += ["", "## Two of their emails", "", ex]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    ch, rest = C.channel_arg(sys.argv[1:])
    if ch == "email":
        text = build_email()
        if "--print" in rest:
            print(text)
        else:
            path = C.channel_data("email", "voice.md")
            with open(path, "w") as f:
                f.write(text)
            print(json.dumps({"file": path, "lines": text.count("\n") + 1}))
        sys.exit()
    text = build()
    if "--print" in sys.argv:
        print(text)
    else:
        path = C.data("voice.md")
        with open(path, "w") as f:
            f.write(text)
        print(json.dumps({"file": path, "lines": text.count("\n") + 1}))
