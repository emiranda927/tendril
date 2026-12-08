#!/usr/bin/env python3
"""Local dictation for Tendril: speech to text on this Mac with whisper.cpp. Nothing leaves the Mac.

Needs (optional; Tendril works without them):
  brew install whisper-cpp   (ffmpeg only as a fallback recorder)
  a whisper.cpp model, for example ggml-large-v3-turbo.bin (1.6 GB) or ggml-base.en.bin (150 MB),
  in ~/.cache/whisper-models/, or set its path: install.py set whisper_model <path>
  recommended: the Silero voice detector ggml-silero-v5.1.2.bin (under 1 MB) in the same folder.
  Without it, Whisper can turn room noise into made-up words.

The pipeline follows Handy (github.com/cjpais/Handy): 16 kHz mono audio, Silero voice detection
before Whisper, then Handy's text clean-up (filler words, repeated words, empty results).

Usage: dictate.py check              -> {"ok", "ffmpeg", "whisper", "model", "missing": [...]}
       dictate.py transcribe <wav>   -> the text, on stdout
"""
import glob, json, os, re, shutil, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402

BIN_DIRS = ["/opt/homebrew/bin", "/usr/local/bin", os.path.expanduser("~/.local/bin")]
MODEL_DIRS = ["~/.cache/whisper-models", "~/.cache/whisper", "~/Library/Application Support/com.pais.handy/models",
              "~/.local/share/whisper", "~/models"]
PREFER = ["large-v3-turbo", "large-v3", "medium.en", "medium", "small.en", "small", "base.en", "base"]


def find_bin(*names):
    for n in names:
        for d in BIN_DIRS:
            p = os.path.join(d, n)
            if os.access(p, os.X_OK):
                return p
        p = shutil.which(n)
        if p:
            return p
    return ""


def find_model():
    cfg = C.config().get("whisper_model") or ""
    if cfg and os.path.exists(os.path.expanduser(cfg)):
        return os.path.expanduser(cfg)
    found = [f for d in MODEL_DIRS for f in glob.glob(os.path.join(os.path.expanduser(d), "ggml-*.bin"))]
    rank = lambda f: next((i for i, k in enumerate(PREFER) if f"ggml-{k}." in os.path.basename(f)), len(PREFER))
    return sorted(found, key=rank)[0] if found else ""


def find_vad():
    found = [f for d in MODEL_DIRS for f in glob.glob(os.path.join(os.path.expanduser(d), "ggml-silero*.bin"))]
    return sorted(found)[-1] if found else ""


def check():
    t = {"whisper": find_bin("whisper-cli", "whisper-cpp"), "model": find_model()}
    missing = [k for k, v in t.items() if not v]
    return {"ok": not missing, **t, "ffmpeg": find_bin("ffmpeg"), "vad": find_vad(), "missing": missing}


# Handy's clean-up (src-tauri/src/audio_toolkit/text.rs), English fillers
FILLERS = ["uh", "uhm", "umm", "uhh", "uhhh", "ehh", "ehm", "ahm", "hmm", "hm", "mmm", "um", "ah", "eh"]
NOISE = re.compile(r"\[[^\]]*\]|\([^)]*\)|\*[^*]*\*|♪+")   # Whisper's sound tags: [BLANK_AUDIO], (music), *Bad music*


def clean(text):
    t = NOISE.sub(" ", text)
    for w in FILLERS:
        t = re.sub(rf"(?i)\b{w}\b[,.]?", "", t)
    t = re.sub(r"(?i)\b(\w+)(?:\s+\1\b){2,}", r"\1", t)   # a word said 3 or more times in a row
    t = re.sub(r"\s+([,.!?])", r"\1", " ".join(t.split())).strip(" ,")
    t = t[:1].upper() + t[1:] if t else t
    return t if re.search(r"[^\W_]", t) else ""


def transcribe(wav):
    t = check()
    if not t["ok"]:
        sys.exit("missing: " + ", ".join(t["missing"]))
    args = [t["whisper"], "-m", t["model"], "-f", wav, "-nt", "-np", "-sns", "-l", C.config().get("language") or "en"]
    if t["vad"]:
        args += ["--vad", "-vm", t["vad"]]
    r = subprocess.run(args, capture_output=True, text=True, timeout=180)
    if r.returncode != 0:
        sys.exit(r.stderr[-300:])
    return clean(r.stdout)


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["selftest"]:
        assert set(check()) == {"ok", "ffmpeg", "whisper", "model", "vad", "missing"}
        assert clean("[BLANK_AUDIO]") == "" and clean(" *Bad music* ") == "" and clean(".") == ""
        assert clean("Um, I made chili chili chili on Sunday.") == "I made chili on Sunday."
        assert clean("so uh we leave at nine") == "So we leave at nine"
        print("dictate ok")
    elif a[:1] == ["check"]:
        print(json.dumps(check()))
    elif a[:1] == ["transcribe"] and len(a) == 2:
        print(transcribe(a[1]))
    else:
        sys.exit(__doc__)
