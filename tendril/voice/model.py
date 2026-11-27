#!/usr/bin/env python3
"""Train and validate the texting-register model. Stdlib only.

E = your real replies, G = default agent drafts for the same contexts (drafts.json).
Reports per-feature AUC and 5-fold cross-validated AUC (folds by context, so a context's real
reply and draft never sit on different sides), then fits on everything and writes model.json
plus profile.json (his per-audience means) for score.py.
"""
import json, math, os, random, statistics as st, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import common as C  # noqa: E402

CHANNEL, _rest = C.channel_arg(sys.argv[1:])
if CHANNEL == "email":
    from email_features import NAMES, features  # noqa: E402
else:
    from features import NAMES, features  # noqa: E402
D = lambda name: C.channel_data(CHANNEL, name)
for _f in ("pairs.jsonl", "gen-input.json", "drafts.json"):   # the app writes these 0644; keep them private
    if os.path.exists(D(_f)):
        os.chmod(D(_f), 0o600)
pairs = {json.loads(l)["pid"]: json.loads(l) for l in open(D("pairs.jsonl"))}
drafts = {d["pid"]: d["reply"] for d in json.load(open(D("drafts.json")))}
pids = sorted(p for p in drafts if p in pairs)
data = [(pid, features(pairs[pid]["reply"]), 1) for pid in pids] + [(pid, features(drafts[pid]), 0) for pid in pids]

# Your edits are the closest contrast there is: our draft and what you sent instead, same conversation.
# Each counts EDIT_WEIGHT times so a few dozen edits can move a model trained on 240 contexts.
EDIT_WEIGHT = 3
edits_path = D("edits.jsonl")
edits = [json.loads(l) for l in open(edits_path)] if os.path.exists(edits_path) else []
used_edits = 0
for i, e in enumerate(edits):
    if [t.strip() for t in e["draft"]] == [t.strip() for t in e["sent"]] or not e["sent"]:
        continue
    used_edits += 1
    pid = f"edit-{i}"
    pids.append(pid)
    data += [(pid, features(e["sent"]), 1), (pid, features(e["draft"]), 0)] * EDIT_WEIGHT


def auc(pos, neg):
    wins = sum((p > n) + 0.5 * (p == n) for p in pos for n in neg)
    return wins / (len(pos) * len(neg))


def fit(rows, l2=0.05, epochs=600, lr=0.3):
    mu = {f: st.mean(r[f] for r, _ in rows) for f in NAMES}
    sd = {f: (st.pstdev(r[f] for r, _ in rows) or 1.0) for f in NAMES}
    X = [[(r[f] - mu[f]) / sd[f] for f in NAMES] for r, _ in rows]
    y = [lab for _, lab in rows]
    w, b = [0.0] * len(NAMES), 0.0
    for _ in range(epochs):
        gw, gb = [l2 * wi for wi in w], 0.0
        for xi, yi in zip(X, y):
            p = 1 / (1 + math.exp(-(b + sum(a * c for a, c in zip(w, xi)))))
            for k, v in enumerate(xi):
                gw[k] += (p - yi) * v / len(X)
            gb += (p - yi) / len(X)
        w = [wi - lr * g for wi, g in zip(w, gw)]
        b -= lr * gb
    return {"features": NAMES, "mu": mu, "sd": sd, "w": dict(zip(NAMES, w)), "b": b}


def prob(m, r):
    z = m["b"] + sum(m["w"][f] * (r[f] - m["mu"][f]) / m["sd"][f] for f in m["features"])
    return 1 / (1 + math.exp(-z))


if __name__ == "__main__":
    print(f"{len(pids) - used_edits} contexts + {used_edits} of your edits (x{EDIT_WEIGHT}): real replies vs agent drafts\n")
    print(f"{'feature':14s} {'AUC':>5s} {'real':>7s} {'draft':>7s}")
    per = []
    for f in NAMES:
        e = [r[f] for _, r, lab in data if lab]; g = [r[f] for _, r, lab in data if not lab]
        per.append((abs(auc(e, g) - 0.5), f, auc(e, g), st.mean(e), st.mean(g)))
    for _, f, a, me, mg in sorted(per, reverse=True):
        print(f"{f:14s} {a:5.2f} {me:7.2f} {mg:7.2f}")

    random.seed(11)
    order = pids[:]; random.shuffle(order)
    folds = [set(order[i::5]) for i in range(5)]
    scores_e, scores_g = [], []
    for k in range(5):
        m = fit([(r, lab) for pid, r, lab in data if pid not in folds[k]])
        for pid, r, lab in data:
            if pid in folds[k]:
                (scores_e if lab else scores_g).append(prob(m, r))
    cv = auc(scores_e, scores_g)
    print(f"\n5-fold CV AUC {cv:.3f} | median score real {100 * st.median(scores_e):.0f}, drafts {100 * st.median(scores_g):.0f}")

    model = fit([(r, lab) for _, r, lab in data])
    model["cv_auc"] = round(cv, 3)
    model["median_real"] = round(100 * st.median(scores_e))
    model["median_draft"] = round(100 * st.median(scores_g))
    model["n_edits"] = len(edits)
    model["trained_at"] = __import__("time").strftime("%Y-%m-%d %H:%M")
    json.dump(model, open(D("model.json"), "w"), indent=1)

    allp = [json.loads(l) for l in open(D("pairs.jsonl"))]
    prof = {}
    for bk in ("partner", "family", "friends", "group", "all"):
        rows = [features(p["reply"]) for p in allp if bk == "all" or p["bucket"] == bk]
        prof[bk] = {"n": len(rows), **{f: round(st.mean(r[f] for r in rows), 3) for f in NAMES}} if rows else {"n": 0}   # no partner is a normal answer
    json.dump(prof, open(D("profile.json"), "w"), indent=1)
    print("wrote model.json, profile.json")
