#!/usr/bin/env python3
"""Tendril installer helper. Claude Code runs this while following INSTALL.md or UPDATE.md.

  install.py check      can this Mac run Tendril? (macOS, git, Full Disk Access to Messages, Contacts)
  install.py setup      create ~/.tendril, keep any existing config and data, install the skill, run self-tests
  install.py people     the people you text most (names only), to pick partner and family during setup
  install.py set <key> <value>   save a setting (name, partner, family, deny, artifact_url, task_id ...); lists split on |
  install.py selftest   run every self-test

Prints JSON. Safe to run again: setup never overwrites your config, data or trained voice model.
"""
import json, os, platform, shutil, subprocess, sys

REPO = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(REPO, "tendril"))
import common as C  # noqa: E402

SKILL_SRC = os.path.join(REPO, "skills", "tendril")
SKILL_DST = os.path.join(C.HOME, ".claude", "skills", "tendril")


def check():
    out = {"macos": platform.system() == "Darwin", "python": sys.version.split()[0], "repo": REPO,
           "repo_is_standard": os.path.realpath(REPO) == os.path.realpath(os.path.join(C.ROOT, "repo"))}
    out["git"] = shutil.which("git") is not None
    import dictate  # optional: local dictation
    out["dictation"] = dictate.check()
    try:
        db = C.chat_db()
        out["messages_chats"] = db.execute("select count(*) from chat").fetchone()[0]
        out["messages_sent_last_6_months"] = db.execute(
            "select count(*) from message where is_from_me = 1 and date/1000000000 + ? > strftime('%s','now') - 183*86400",
            [C.APPLE_EPOCH]).fetchone()[0]
        db.close()
        out["full_disk_access"] = True
    except Exception as e:  # sqlite says "unable to open database file" without Full Disk Access
        out["full_disk_access"] = False
        out["fix"] = ("Give the Claude app Full Disk Access: System Settings > Privacy & Security > Full Disk Access, "
                      "turn on Claude (add it with + if missing), then quit and reopen Claude.")
        out["error"] = str(e)[:200]
    out["contacts"] = len(C.load_contacts())
    if out["contacts"] == 0:
        out["contacts_note"] = "No contacts found. Names will show as phone numbers until Contacts syncs to this Mac."
    out["ok"] = bool(out["macos"] and out["git"] and out["full_disk_access"])
    return out


def setup():
    os.makedirs(C.DATA, mode=0o700, exist_ok=True)
    os.chmod(C.ROOT, 0o700)
    cfg = C.config()                      # existing values win; new keys get defaults
    if not os.path.exists(C.CONFIG) or cfg.get("python") != sys.executable and not os.path.exists(cfg.get("python", "")):
        cfg["python"] = "/usr/bin/python3" if os.path.exists("/usr/bin/python3") else sys.executable
    cfg["repo"] = REPO
    cfg["installed_version"] = open(os.path.join(REPO, "VERSION")).read().strip()
    C.save_config(cfg)
    if os.path.islink(SKILL_DST):
        os.remove(SKILL_DST)
    os.makedirs(SKILL_DST, exist_ok=True)
    for f in os.listdir(SKILL_SRC):
        shutil.copy2(os.path.join(SKILL_SRC, f), os.path.join(SKILL_DST, f))
    voice = os.path.join(C.DATA, "voice.md")
    return {"root": C.ROOT, "config": C.CONFIG, "version": cfg["installed_version"], "skill": SKILL_DST,
            "voice_rules": os.path.exists(voice), "voice_model": os.path.exists(os.path.join(C.DATA, "model.json")),
            "needs": [k for k in ("name",) if not cfg.get(k)] + ([] if cfg.get("artifact_url") else ["artifact_url"]),
            "selftest": selftest()}


def people(limit=40):
    sys.path.insert(0, os.path.join(REPO, "tendril"))
    import scan
    d = scan.directory(400)["people"]
    return [p["name"] for p in sorted(d, key=lambda p: -p["n"])[:limit]]


LIST_KEYS = {"partner", "family", "deny", "corpus_skip_lanes"}


def set_value(key, value):
    """install.py set family "Mom|Jordan Lee"  (lists split on |; lanes take JSON; "" clears)"""
    if key not in C.DEFAULTS and key not in ("task_id",):
        raise SystemExit(f"unknown setting {key!r}; known: {', '.join(sorted(C.DEFAULTS))}, task_id")
    cfg = C.config()
    if key in LIST_KEYS:
        cfg[key] = [v.strip() for v in value.split("|") if v.strip()]
    elif key == "lanes":
        cfg[key] = json.loads(value or "{}")
    elif key == "max_group_size":
        cfg[key] = int(value)
    else:
        cfg[key] = value
    C.save_config(cfg)
    return {key: cfg[key]}


REQUIRED = ["VERSION", "INSTALL.md", "UPDATE.md", "CHANGELOG.md", "app/page.html", "runbook/DRAFTING.md", "runbook/task-prompt.md",
            "skills/tendril/SKILL.md", "skills/tendril/voice-template.md",
            "tendril/common.py", "tendril/scan.py", "tendril/send.py", "tendril/find_chat.py", "tendril/dictate.py", "tendril/memory.py", "tendril/me.py", "tendril/learn.py", "tendril/update_check.py",
            "tendril/voice/extract.py", "tendril/voice/pairs.py", "tendril/voice/features.py", "tendril/voice/email_features.py", "tendril/voice/model.py",
            "tendril/voice/score.py", "tendril/voice/log_edit.py", "tendril/voice/rules.py"]


def selftest():
    results = {}
    missing = [f for f in REQUIRED if not os.path.exists(os.path.join(REPO, f))]
    results["files"] = "ok" if not missing else "missing: " + ", ".join(missing)
    broken = []
    for f in REQUIRED:
        if f.endswith(".py") and f not in missing:
            try:
                compile(open(os.path.join(REPO, f)).read(), f, "exec")
            except SyntaxError as e:
                broken.append(f"{f}: line {e.lineno} {e.msg}")
    results["compile"] = "ok" if not broken else "; ".join(broken)
    for script in ("common.py", "scan.py", "learn.py", "update_check.py", "dictate.py", "memory.py", "me.py"):
        r = subprocess.run([sys.executable, os.path.join(REPO, "tendril", script), "selftest"], capture_output=True, text=True)
        results[script] = "ok" if r.returncode == 0 else (r.stderr or r.stdout)[-300:]
    r = subprocess.run([sys.executable, os.path.join(REPO, "tendril", "voice", "email_features.py")], capture_output=True, text=True)
    results["email_features.py"] = "ok" if r.returncode == 0 else (r.stderr or r.stdout)[-300:]
    r = subprocess.run([sys.executable, os.path.join(REPO, "tendril", "send.py")], capture_output=True, text=True)
    results["send.py"] = "ok" if "Usage" in (r.stdout + r.stderr) or "send.py" in (r.stdout + r.stderr) else (r.stderr or r.stdout)[-200:]
    return results


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "set" and len(sys.argv) == 4:
        print(json.dumps(set_value(sys.argv[2], sys.argv[3]), ensure_ascii=False)); sys.exit()
    fn = {"check": check, "setup": setup, "people": people, "selftest": selftest}.get(cmd)
    if not fn:
        sys.exit(__doc__)
    print(json.dumps(fn(), indent=1, ensure_ascii=False))
