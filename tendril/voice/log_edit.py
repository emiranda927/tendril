#!/usr/bin/env python3
"""Record what you changed in a drafted text, for the voice model (data/edits.jsonl).

Usage: log_edit.py <audience> "<draft, messages joined by ' | '>" "<what you sent, same format>"
"""
import json, os, sys, time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.realpath(__file__))))
import common as C  # noqa: E402

if len(sys.argv) != 4:
    sys.exit(__doc__)
fd = os.open(C.data("edits.jsonl"), os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
with os.fdopen(fd, "a") as f:
    f.write(json.dumps({"at": time.strftime("%Y-%m-%d %H:%M"), "audience": sys.argv[1], "source": "edited",
                        "draft": sys.argv[2].split(" | "), "sent": sys.argv[3].split(" | ")}, ensure_ascii=False) + "\n")
print("logged")
