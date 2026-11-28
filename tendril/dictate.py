#!/usr/bin/env python3
"""Local dictation for Tendril: speech to text on this Mac with whisper.cpp. Nothing leaves the Mac.

Needs (optional; Tendril works without them):
  brew install ffmpeg whisper-cpp
  a whisper.cpp model, for example ggml-large-v3-turbo.bin (1.6 GB) or ggml-base.en.bin (150 MB),
  in ~/.cache/whisper-models/, or set its path: install.py set whisper_model <path>

Usage: dictate.py check              -> {"ok", "ffmpeg", "whisper", "model", "missing": [...]}
       dictate.py transcribe <wav>   -> the text, on stdout
"""
import glob, json, os, shutil, subprocess, sys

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


def check():
    t = {"ffmpeg": find_bin("ffmpeg"), "whisper": find_bin("whisper-cli", "whisper-cpp"), "model": find_model()}
    missing = [k for k, v in t.items() if not v]
    return {"ok": not missing, **t, "missing": missing}


def transcribe(wav):
    t = check()
    if not t["ok"]:
        sys.exit("missing: " + ", ".join(t["missing"]))
    r = subprocess.run([t["whisper"], "-m", t["model"], "-f", wav, "-nt", "-np", "-l", C.config().get("language") or "en"],
                       capture_output=True, text=True, timeout=180)
    if r.returncode != 0:
        sys.exit(r.stderr[-300:])
    return " ".join(r.stdout.split())


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["selftest"]:
        assert set(check()) == {"ok", "ffmpeg", "whisper", "model", "missing"}
        print("dictate ok")
    elif a[:1] == ["check"]:
        print(json.dumps(check()))
    elif a[:1] == ["transcribe"] and len(a) == 2:
        print(transcribe(a[1]))
    else:
        sys.exit(__doc__)
