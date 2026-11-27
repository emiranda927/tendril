"""Texting-register features for one reply (a list of 1+ text messages). Stdlib only.

Each feature is a share of messages (0-1) or a per-message mean, so a one-line draft and a
three-message burst are comparable.
"""
import re

EMOJI = re.compile("[\U0001F300-\U0001FAFF☀-➿\U0001F1E6-\U0001F1FF]")
EMOTICON = re.compile(r"(?<!\w)[:;]-?[)(DPp](?!\w)")
LAUGH = re.compile(r"\b(?:lol+|haha\w*|hah|lmao|lmfao|hehe\w*)\b", re.I)
STRETCH = re.compile(r"([a-z])\1{2,}", re.I)
CAPS = re.compile(r"\b[A-Z]{3,}\b")
NOAPOS = re.compile(r"\b(?:dont|im|cant|thats|youre|didnt|wont|ive|isnt|doesnt|wasnt|shouldnt|lets|whats|theres|ill)\b")
APOS = re.compile(r"\b\w+['’](?:t|m|s|re|ve|ll|d)\b", re.I)
ABBR = re.compile(r"\b(?:u|ur|rn|tbh|idk|omg|btw|ngl|imo|bc|cuz|pls|plz|thx|ty|np|nvm|ya|yea|k|kk)\b", re.I)
DASH = re.compile(r"[—–]| - ")
WORD = re.compile(r"[A-Za-zÀ-ÿ'’]+")
ASSISTANT = re.compile(
    r"\b(?:let me know if|feel free|absolutely|happy to|no worries at all|hope (?:you're|you are|all is)|"
    r"sounds (?:great|good|perfect|wonderful)|i'?d love to|totally understand|just wanted to|glad to hear|"
    r"thanks so much|thank you so much|i appreciate|that sounds|looking forward|wonderful|fantastic|"
    r"definitely|of course|certainly|great question|keep me posted|no problem at all)\b", re.I)
OPENER = re.compile(r"^(?:yeah|ya|yea|yes|yep|nah|no|ok|okay|cool|haha|lol|oh|ah|hmm|hey|hi|sure|nice|wow|omg)\b", re.I)
URL = re.compile(r"https?://\S+")

NAMES = ["msgs", "words", "chars", "upper_start", "end_period", "end_none", "excl", "multi_excl", "question",
         "emoji", "emoticon", "laugh", "stretch", "caps", "lower_i", "noapos", "apos", "abbr", "dash", "semicolon",
         "ellipsis", "comma", "assistant", "opener", "you", "we", "straight_apos"]


def features(msgs):
    msgs = [URL.sub("", m).strip() for m in msgs]
    msgs = [m for m in msgs if m] or [""]
    n = len(msgs)
    words = [WORD.findall(m) for m in msgs]
    nw = max(sum(len(w) for w in words), 1)
    share = lambda f: sum(1 for m in msgs if f(m)) / n
    count = lambda rx: sum(len(rx.findall(m)) for m in msgs) / n
    lw = [w.lower() for ws in words for w in ws]
    return {
        "msgs": n,
        "words": nw / n,
        "chars": sum(len(m) for m in msgs) / n,
        "upper_start": share(lambda m: m[:1].isupper()),
        "end_period": share(lambda m: m.endswith(".") and not m.endswith("..")),
        "end_none": share(lambda m: m[-1:].isalnum()),
        "excl": share(lambda m: "!" in m),
        "multi_excl": share(lambda m: "!!" in m),
        "question": share(lambda m: "?" in m),
        "emoji": count(EMOJI),
        "emoticon": count(EMOTICON),
        "laugh": share(lambda m: LAUGH.search(m)),
        "stretch": share(lambda m: STRETCH.search(m)),
        "caps": share(lambda m: CAPS.search(m)),
        "lower_i": share(lambda m: re.search(r"(?:^|\s)i(?:\s|'|’|$)", m)),
        "noapos": share(lambda m: NOAPOS.search(m)),
        "apos": share(lambda m: APOS.search(m)),
        "abbr": share(lambda m: ABBR.search(m)),
        "dash": share(lambda m: DASH.search(m)),
        "semicolon": share(lambda m: ";" in m and not EMOTICON.search(m)),
        "ellipsis": share(lambda m: "..." in m or "…" in m),
        "comma": sum(m.count(",") for m in msgs) / nw,
        "assistant": share(lambda m: ASSISTANT.search(m)),
        "opener": share(lambda m: OPENER.search(m)),
        "you": lw.count("you") / nw,
        "we": (lw.count("we") + lw.count("us") + lw.count("our")) / nw,
        # iPhone smart punctuation types ’; a straight ' means the text was not typed on his phone
        "straight_apos": share(lambda m: re.search(r"[A-Za-z]'[A-Za-z]", m)),
    }
