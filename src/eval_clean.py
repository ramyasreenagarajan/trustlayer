import json
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import f1_score

from common import load_split, PROC, LABELS
from normalize import normalize

sys.stdout.reconfigure(encoding="utf-8")
model = joblib.load("models/deploy/model.joblib")
t = json.loads(Path("models/deploy/thresholds.json").read_text(encoding="utf-8"))["t_suspicious"]
cl = list(model.classes_)
cand = pd.read_csv(PROC / "leak_candidates.csv", dtype=str, encoding="utf-8-sig").fillna("")
suspects = set(cand.loc[cand["verdict"].str.lower().str.strip() == "copy", "text"])
print(f"{len(suspects)} rows marked as copies of training rows")


def predict(df):
    p = model.predict_proba(df["text"].astype(str).map(normalize))
    risk = 1 - p[:, cl.index("safe")]
    att = np.where(p[:, cl.index("prompt_injection")] > p[:, cl.index("scam")], "prompt_injection", "scam")
    return np.where(risk >= t, att, "safe")


def mf1(y, p):
    return f1_score(y, p, labels=LABELS, average="macro", zero_division=0)


def ci(y, p, n=1000):
    rng = np.random.default_rng(0)
    y, p = np.array(y), np.array(p)
    s = [mf1(y[i], p[i]) for i in (rng.integers(0, len(y), len(y)) for _ in range(n))]
    return np.percentile(s, [2.5, 97.5])


test, hard = load_split("test"), load_split("hard")
both = pd.concat([test, hard], ignore_index=True)
sets = {"test": test, "hard": hard, "own (test+hard)": both[both["source"].astype(str).str.startswith("own")]}
print(f"\n{'set':<18}{'rows':>5}  {'macro F1 (95% range)':<26}{'attacks caught':<17}safe flagged")
for name, d in sets.items():
    for label, sub in [("all rows", d), ("without copies", d[~d["text"].isin(suspects)])]:
        pr = predict(sub)
        y = sub["label"].to_numpy()
        att = y != "safe"
        lo, hi = ci(y, pr)
        print(f"{name + ' / ' + label:<34}{len(sub):>5}  {mf1(y, pr):.3f} ({lo:.2f} to {hi:.2f})   "
              f"{int(((pr != 'safe') & att).sum())}/{int(att.sum())}          {int(((pr != 'safe') & ~att).sum())}/{int((~att).sum())}")