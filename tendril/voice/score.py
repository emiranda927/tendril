#!/usr/bin/env python3
"""Score a draft text against your own texting register (model trained on your sent texts).

Usage: score.py [--to partner|family|friends|group] "message one" ["message two" ...]
       echo "msg1\nmsg2" | score.py --to friends -
Each argument (or stdin line) is one text message in the burst.

Prints a 0-100 score (probability the draft reads like your real replies, from model.json),
hard FAILs, and the features pulling the score down, with your own rate for that audience.
Exit 0 = score >= 50 and no FAIL, 1 = FAIL, 2 = score below 50.
"""
import json, math, os, re, sys

HERE = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
import common as C  # noqa: E402

CHANNEL, _argv = C.channel_arg(sys.argv[1:])
if CHANNEL == "email":
    from email_features import features  # noqa: E402
else:
    from features import features  # noqa: E402

FIX = {
    "msgs": "match how many texts you usually send per reply",
    "words": "match your usual words per text",
    "chars": "match your usual text length",
    "upper_start": "match how often you start with a capital letter",
    "end_period": "match how often you end with a period",
    "end_none": "match how often you end with no punctuation",
    "excl": "match your ! rate for this audience",
    "multi_excl": "fewer stacked !!",
    "question": "match how often you ask questions",
    "emoji": "match your emoji rate",
    "emoticon": "match your :) rate",
    "laugh": "lol/haha only as often as you use them",
    "stretch": "match how often you stretch words (sooo)",
    "caps": "match how often you use ALL CAPS words",
    "lower_i": "match how you type 'i' vs 'I'",
    "noapos": "match whether you skip apostrophes (dont, im)",
    "apos": "match how often you use contractions",
    "abbr": "match your use of texting abbreviations",
    "dash": "no dashes; use a period or a new text",
    "semicolon": "no semicolons",
    "ellipsis": "match your use of ellipses",
    "comma": "fewer commas; split into shorter texts",
    "assistant": "assistant phrasing (sounds great, feel free, absolutely, happy to, let me know if)",
    "opener": "open the way you usually do",
    "you": "less 'you'-centred phrasing",
    "we": "fewer we/us/our",
    "straight_apos": "use the curly apostrophe ’ (iPhone types it)",
    # email
    "paragraphs": "match how many paragraphs you usually write", "sent_len": "match your usual sentence length",
    "greeting": "open the way you usually do (Hi Name, or no greeting)", "greet_hi": "match your greeting word",
    "greet_hey": "match your greeting word", "signoff": "sign off the way you usually do",
    "signoff_best": "match your sign-off word", "signoff_thanks": "match your sign-off word",
    "contraction": "match how often you use contractions", "bullets": "use lists only when you usually would",
    "i_start": "match how often sentences start with I", "parens": "match your use of parentheses",
    "short_para": "match how short your paragraphs usually are",
}
FAILS = [
    (re.compile(r"[—–]"), "em/en dash: phones rarely type one"),
    (re.compile(r"\b(?:feel free|happy to help|hope this helps|let me know if you need anything|absolutely!?$|no worries at all|I hope (?:this|you're doing) well)\b", re.I),
     "assistant phrase, not texting"),
    (re.compile(r"[A-Za-z]'[A-Za-z]"), "straight apostrophe: type ’ like your phone does"),
]


def main(argv):
    to = "all"
    if argv[:1] == ["--to"]:
        to, argv = argv[1], argv[2:]
    if CHANNEL == "email":   # one email body: argv joined, or stdin as-is
        msgs = [sys.stdin.read()] if argv in ([], ["-"]) else ["\n".join(argv)]
    else:
        msgs = [l for l in sys.stdin.read().splitlines() if l.strip()] if argv in ([], ["-"]) else argv
    if not msgs:
        sys.exit(__doc__)
    m = json.load(open(C.channel_data(CHANNEL, "model.json")))
    prof = json.load(open(C.channel_data(CHANNEL, "profile.json")))
    ref = prof.get(to) if prof.get(to, {}).get("n") else prof["all"]   # an empty audience falls back to all texts
    r = features(msgs)
    contrib = {f: m["w"][f] * (r[f] - m["mu"][f]) / m["sd"][f] for f in m["features"]}
    score = 100 / (1 + math.exp(-(m["b"] + sum(contrib.values()))))

    rules = FAILS if CHANNEL == "text" else FAILS[:2]   # email clients type straight apostrophes; don't fail on them
    fails = [why for rx, why in rules if any(rx.search(x) for x in msgs)]
    print(f"SCORE {score:.0f}/100  (audience: {to}; your real replies median {m['median_real']}, default drafts {m['median_draft']})")
    for why in dict.fromkeys(fails):
        print(f"  FAIL {why}")
    for f, c in sorted(contrib.items(), key=lambda kv: kv[1])[:3]:
        if c < -0.3:
            print(f"  TELL {f}: draft {r[f]:.2f}, your {to if CHANNEL == 'text' else 'usual'} {'texts' if CHANNEL == 'text' else 'emails'} {ref[f]:.2f}. {FIX.get(f, '')}")
    sys.exit(1 if fails else 2 if score < 50 else 0)


if __name__ == "__main__":
    main(_argv)
