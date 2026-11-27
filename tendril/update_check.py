#!/usr/bin/env python3
"""Is a newer Tendril on GitHub? Prints {"installed", "latest", "behind", "notes"} as JSON. Never changes anything.

The Mac app runs this every few hours and shows "Update available" when behind is true.
Updating stays a deliberate step: the user asks Claude to "update Tendril" (see UPDATE.md).
"""
import json, os, subprocess, sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def git(*args):
    return subprocess.run(["git", "-C", REPO, *args], capture_output=True, text=True, timeout=60)


def version_of(ref):
    r = git("show", f"{ref}:VERSION")
    return r.stdout.strip() if r.returncode == 0 else None


def as_tuple(v):
    return tuple(int(x) for x in (v or "0").split(".") if x.isdigit())


def main():
    installed = open(os.path.join(REPO, "VERSION")).read().strip()
    out = {"installed": installed, "latest": installed, "behind": False, "notes": ""}
    if git("fetch", "--quiet", "origin").returncode != 0:
        out["error"] = "offline or no access to GitHub"
        return out
    branch = git("rev-parse", "--abbrev-ref", "origin/HEAD").stdout.strip() or "origin/main"
    latest = version_of(branch)
    if latest:
        out["latest"] = latest
        out["behind"] = as_tuple(latest) > as_tuple(installed)
    if out["behind"]:
        log = git("log", "--format=- %s", f"HEAD..{branch}", "--", ".").stdout.strip().splitlines()
        out["notes"] = "\n".join(log[:5])
    return out


if __name__ == "__main__":
    if sys.argv[1:] == ["selftest"]:
        assert as_tuple("1.10.0") > as_tuple("1.9.3") and not as_tuple("1.0.0") > as_tuple("1.0.0")
        print("update_check ok"); sys.exit()
    print(json.dumps(main()))
