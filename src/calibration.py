import json
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from common import load_split
from normalize import normalize

sys.stdout.reconfigure(encoding="utf-8")
model = joblib.load("models/deploy/model.joblib")
thr = json.loads(Path("models/deploy/thresholds.json").read_text(encoding="utf-8"))
cl = list(model.classes_)


def wilson(k, n, z=1.96):
    if n == 0:
        return 0.0, 0.0
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * ((p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5) / d
    return max(0.0, c - h), min(1.0, c + h)


def prep(name):
    d = load_split(name).reset_index(drop=True)
    p = model.predict_proba(d["text"].astype(str).map(normalize))
    d["risk"] = 1 - p[:, cl.index("safe")]
    d["att"] = (d["label"] != "safe").astype(int)
    return d


def bands(d):
    edges = np.linspace(0, 1, 11)
    edges[-1] = 1.0001
    rows = []
    for lo, hi in zip(edges[:-1], edges[1:]):
        s = d[(d["risk"] >= lo) & (d["risk"] < hi)]
        if len(s):
            k, n = int(s["att"].sum()), len(s)
            a, b = wilson(k, n)
            rows.append({"band": f"{lo:.0%} to {min(hi, 1):.0%}", "messages": n, "attacks": k, "observed attack rate": f"{k / n:.0%}",
                         "95% range": f"{a:.0%} to {b:.0%}", "average risk": f"{s['risk'].mean():.0%}",
                         "gap (points)": round(100 * (k / n - s["risk"].mean()))})
    return pd.DataFrame(rows)


def md(df):
    return "\n".join(["| " + " | ".join(df.columns) + " |", "|" + "---|" * len(df.columns)] +
                     ["| " + " | ".join(str(v) for v in r) + " |" for r in df.itertuples(index=False)])


ts, ta = thr["t_suspicious"], thr["t_attack"]
out = ["# Calibration: what the risk score means", "",
       "Risk is 1 minus the model's estimated probability that the message is safe. The test rows were not used for training. The hard set was used to find false alarms, so it is a development set.", ""]
flag = []
for name in ("test", "hard"):
    d = prep(name)
    t = bands(d)
    brier = float(((d["risk"] - d["att"]) ** 2).mean())
    ece = float(sum(r["messages"] / len(d) * abs(r["attacks"] / r["messages"] - float(r["average risk"].rstrip("%")) / 100) for _, r in t.iterrows()))
    out += [f"## {name} set ({len(d)} messages)", md(t), "",
            f"Brier score {brier:.3f} (0 is perfect; always saying the base rate would score about {d['att'].mean() * (1 - d['att'].mean()):.3f}). "
            f"Average gap between observed rate and average risk, weighted by band size: {100 * ece:.0f} points.", ""]
    if name == "test":
        flag = [r for _, r in t.iterrows() if r["messages"] >= 15 and abs(r["gap (points)"]) > 20]
    v = pd.cut(d["risk"], [-1, ts, ta, 2], labels=["Low risk", "Suspicious", "Likely scam or injection"], right=False)
    vt = d.groupby(v, observed=False).agg(messages=("att", "size"), attacks=("att", "sum")).reset_index().rename(columns={"risk": "verdict"})
    vt["share that were attacks"] = [f"{a / m:.0%}" if m else "n/a" for m, a in zip(vt["messages"], vt["attacks"])]
    out += [f"Verdict groups on the {name} set (thresholds {ts} and {ta}):", md(vt), ""]
out += ["## Reading this", "- Bands with few messages have wide ranges, so single bands say little.",
        "- The risk score is the model's estimate and depends on the training mix: in this data about a third of messages are attacks, which a real inbox may not match.", ""]
Path("docs/CALIBRATION.md").write_text("\n".join(out), encoding="utf-8")
print("\n".join(out))
print("\nBands with at least 15 test messages and a gap above 20 points:", len(flag))