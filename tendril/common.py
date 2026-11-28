"""Shared plumbing for Tendril: paths, config, and read-only access to Messages and Contacts. Stdlib only.

Everything personal lives in ~/.tendril/data and ~/.tendril/config.json, never in the repo.
"""
import glob, json, os, re, sqlite3

os.umask(0o077)   # everything Tendril writes is readable by this user only

HOME = os.path.expanduser("~")
ROOT = os.environ.get("TENDRIL_HOME", os.path.join(HOME, ".tendril"))
DATA = os.path.join(ROOT, "data")
CONFIG = os.path.join(ROOT, "config.json")
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHAT_DB = os.environ.get("TENDRIL_CHAT_DB", os.path.join(HOME, "Library/Messages/chat.db"))
AB_GLOB = os.path.join(HOME, "Library/Application Support/AddressBook/**/AddressBook-v22.abcddb")
APPLE_EPOCH = 978307200
OTP = re.compile(r"(code|verification|passcode|otp|one-time)\D{0,40}\d{4,8}", re.I)

DEFAULTS = {
    "name": "",                # the user's first name, for prompts and notes
    "whisper_model": "",       # whisper.cpp model for dictation; empty = look in ~/.cache/whisper-models and similar
    "language": "en",          # dictation language
    "claude_bin": "",          # full path to Claude Code if it isn't in ~/.local/bin, /opt/homebrew/bin or /usr/local/bin
    "claude_cwd": "",          # folder Ask Claude runs Claude Code in (its memory is per folder); empty = home
    "partner": [],             # contact names that count as "partner" for the voice model
    "family": [],              # contact or group names that count as "family"
    "deny": [],                # names or numbers Tendril must never read or show
    "lanes": {},               # lane label -> organisation keywords from Contacts, e.g. {"Work": ["acme"]}
    "corpus_skip_lanes": [],   # lanes kept out of the voice model (work threads, for example)
    "max_group_size": 20,      # groups this big or bigger are ignored
    "python": "/usr/bin/python3",
    "artifact_url": "",
}


def load_json(path, default):
    try:
        with open(path) as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return default


def config():
    return {**DEFAULTS, **load_json(CONFIG, {})}


def save_config(cfg):
    os.makedirs(ROOT, exist_ok=True)
    fd = os.open(CONFIG + ".tmp", os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as f:
        json.dump(cfg, f, indent=1, ensure_ascii=False)
    os.replace(CONFIG + ".tmp", CONFIG)


def data(name):
    os.makedirs(DATA, mode=0o700, exist_ok=True)
    return os.path.join(DATA, name)


def channel_data(channel, name):
    """Texting data sits in data/; email data in data/email/, so the two voices never mix."""
    if channel == "email":
        os.makedirs(os.path.join(DATA, "email"), mode=0o700, exist_ok=True)
        return os.path.join(DATA, "email", name)
    return data(name)


def channel_arg(argv):
    """Pull --channel email|text out of argv; returns (channel, remaining argv)."""
    if "--channel" in argv:
        i = argv.index("--channel")
        ch = argv[i + 1] if i + 1 < len(argv) else "text"
        return ch, argv[:i] + argv[i + 2:]
    return "text", argv


def chat_db():
    return sqlite3.connect(f"file:{CHAT_DB}?mode=ro", uri=True)


def norm(handle):
    h = (handle or "").strip().lower()
    if "@" in h:
        return h
    return re.sub(r"\D", "", h)[-10:]


def plain_name(name):
    """'Robert (Bobby) Lee' -> 'robert lee', for matching config lists."""
    return re.sub(r"\s+", " ", re.sub(r"\([^)]*\)", "", name or "")).strip().lower()


def load_contacts():
    """norm(handle) -> (display name, organisation)."""
    people = {}
    for path in glob.glob(AB_GLOB, recursive=True):
        try:
            db = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
            names = {pk: (" ".join(p for p in (first, last) if p) or org or "", org or "")
                     for pk, first, last, org in db.execute("select Z_PK, ZFIRSTNAME, ZLASTNAME, ZORGANIZATION from ZABCDRECORD")}
            for owner, value in db.execute("select ZOWNER, ZFULLNUMBER from ZABCDPHONENUMBER union all "
                                           "select ZOWNER, ZADDRESS from ZABCDEMAILADDRESS"):
                if value and owner in names and names[owner][0]:
                    people[norm(value)] = names[owner]
            db.close()
        except sqlite3.Error:
            continue
    return people


def decode_body(blob):
    """Pull the plain string out of an NSAttributedString typedstream (message.attributedBody)."""
    if not blob:
        return None
    i = blob.find(b"NSString")
    if i < 0:
        return None
    j = blob.find(b"+", i) + 1
    n = blob[j]; j += 1
    if n == 0x81:
        n = int.from_bytes(blob[j:j + 2], "little"); j += 2
    elif n == 0x82:
        n = int.from_bytes(blob[j:j + 4], "little"); j += 4
    return blob[j:j + n].decode("utf-8", "ignore")


def lane_for(names, handles, orgs, is_group, size, cfg):
    """'deny', a configured lane label, or 'personal'."""
    deny = {plain_name(x) for x in cfg["deny"]} | {norm(x) for x in cfg["deny"] if re.search(r"\d{7}|@", x)}
    if any(plain_name(n) in deny for n in names) or any(norm(h) in deny for h in handles):
        return "deny"
    if is_group and size >= cfg["max_group_size"]:
        return "deny"
    org_text = " ".join(orgs).lower()
    for label, keys in cfg["lanes"].items():
        if any(k.lower() in org_text for k in keys):
            return label
    return "personal"


def is_business(handles):
    return bool(handles) and (any(h.startswith("urn:biz") for h in handles) or all(re.fullmatch(r"\d{3,6}", h) for h in handles))


def selftest():
    blob = b"\x04\x0bstreamtyped\x81\xe8\x03\x84\x01@\x84\x84\x84\x12NSAttributedString\x00\x84\x84\x08NSObject\x00\x85\x92\x84\x84\x84\x08NSString\x01\x94\x84\x01+\x05hello\x86"
    assert decode_body(blob) == "hello"
    long = b"NSString\x01\x94\x84\x01+\x81" + (300).to_bytes(2, "little") + b"a" * 300
    assert decode_body(long) == "a" * 300
    assert norm("+1 (201) 555-0100") == "2015550100" and norm("A@B.com") == "a@b.com"
    assert plain_name("Robert (Bobby)  Lee") == "robert lee"
    cfg = {**DEFAULTS, "deny": ["Sam Doe", "+12015550111"], "lanes": {"Work": ["acme"]}}
    assert lane_for(["Sam Doe"], [], [], False, 1, cfg) == "deny"
    assert lane_for(["Ann"], ["+1 201 555 0111"], [], False, 1, cfg) == "deny"
    assert lane_for(["Ann"], [], ["ACME Corp"], False, 1, cfg) == "Work"
    assert lane_for(["Ann"], [], [], True, 25, cfg) == "deny"
    assert lane_for(["Ann"], [], [], False, 1, cfg) == "personal"
    assert is_business(["urn:biz:1"]) and is_business(["12345"]) and not is_business(["+15085551234"])
    assert OTP.search("Your verification code is 482913")
    return "common ok"


if __name__ == "__main__":
    print(selftest())
