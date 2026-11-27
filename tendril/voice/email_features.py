"""Email-register features for one reply body (a list holding one string). Stdlib only.

Email voice is measured separately from texting: greeting, sign-off, paragraphs, sentence length,
formality. Each feature is a share (0-1) or a per-email mean, so short and long emails compare.
"""
import re

GREETING = re.compile(r"^\s*(hi|hey|hello|dear|good (?:morning|afternoon|evening)|greetings)\b[^\n]{0,40}\n", re.I)
SIGNOFF = re.compile(r"\n\s*(best|thanks|thank you|cheers|regards|best regards|kind regards|warmly|talk soon|all the best|sincerely|thx)\b[^\n]{0,20}\n?[^\n]{0,40}\s*$", re.I)
SIGNOFF_BEST = re.compile(r"\n\s*best\b", re.I)
SIGNOFF_THANKS = re.compile(r"\n\s*(thanks|thank you)\b", re.I)
ASSISTANT = re.compile(
    r"\b(?:i hope (?:this|you)|hope this (?:email|message) finds|please (?:don't|do not) hesitate|feel free to|"
    r"i(?:'d| would) be happy to|happy to help|let me know if you have any (?:other )?questions|"
    r"looking forward to hearing|thank you for reaching out|i wanted to (?:reach out|follow up)|"
    r"just wanted to|absolutely|certainly|great question|circle back|touch base)\b", re.I)
CONTRACTION = re.compile(r"\b\w+['’](?:t|m|s|re|ve|ll|d)\b", re.I)
BULLET = re.compile(r"^\s*(?:[-*•]|\d+[.)])\s+", re.M)
EMOJI = re.compile("[\U0001F300-\U0001FAFF☀-➿]")
SENT_SPLIT = re.compile(r"(?<=[.!?])\s+")
WORD = re.compile(r"[A-Za-zÀ-ÿ'’]+")

NAMES = ["words", "paragraphs", "sent_len", "greeting", "greet_hi", "greet_hey", "signoff", "signoff_best",
         "signoff_thanks", "excl", "question", "contraction", "bullets", "emoji", "dash", "semicolon",
         "assistant", "i_start", "we", "you", "parens", "short_para"]


def features(reply):
    body = "\n".join(reply).strip() + "\n"
    paras = [p for p in re.split(r"\n\s*\n", body.strip()) if p.strip()]
    text = " ".join(paras)
    words = WORD.findall(text)
    sents = [s for s in SENT_SPLIT.split(text) if s.strip()]
    n_w = max(len(words), 1)
    first = body.lstrip().split(None, 1)[0].lower() if body.strip() else ""
    return {
        "words": min(len(words), 400) / 100,
        "paragraphs": min(len(paras), 10) / 3,
        "sent_len": (n_w / max(len(sents), 1)) / 20,
        "greeting": float(bool(GREETING.search(body))),
        "greet_hi": float(first.startswith("hi")),
        "greet_hey": float(first.startswith("hey")),
        "signoff": float(bool(SIGNOFF.search(body))),
        "signoff_best": float(bool(SIGNOFF_BEST.search(body))),
        "signoff_thanks": float(bool(SIGNOFF_THANKS.search(body))),
        "excl": text.count("!") / max(len(sents), 1),
        "question": text.count("?") / max(len(sents), 1),
        "contraction": len(CONTRACTION.findall(text)) / n_w * 10,
        "bullets": float(bool(BULLET.search(body))),
        "emoji": float(bool(EMOJI.search(text))),
        "dash": float(bool(re.search(r"[—–]", text))),
        "semicolon": float(";" in text),
        "assistant": float(bool(ASSISTANT.search(text))),
        "i_start": sum(1 for s in sents if s.strip().lower().startswith(("i ", "i’", "i'"))) / max(len(sents), 1),
        "we": len(re.findall(r"\b(?:we|us|our)\b", text, re.I)) / n_w * 10,
        "you": len(re.findall(r"\byou\b", text, re.I)) / n_w * 10,
        "parens": float("(" in text),
        "short_para": sum(1 for p in paras if len(WORD.findall(p)) <= 25) / max(len(paras), 1),
    }


if __name__ == "__main__":
    f = features(["Hi John,\n\nThanks for the time on Tuesday. It meant a lot.\n\nTwo questions:\n\n1. What do you mean by partner?\n\nThanks again,\nEliseo"])
    assert f["greeting"] == 1 and f["greet_hi"] == 1 and f["signoff"] == 1 and f["signoff_thanks"] == 1 and f["bullets"] == 1
    g = features(["I hope this email finds you well! Please don't hesitate to reach out."])
    assert g["assistant"] == 1 and g["greeting"] == 0
    assert set(f) == set(NAMES)
    print("email features ok")
