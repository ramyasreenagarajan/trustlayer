import json
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import f1_score

from common import load_split, LABELS
from normalize import normalize

sys.stdout.reconfigure(encoding="utf-8")
model = joblib.load("models/deploy/model.joblib")
thr = json.loads(Path("models/deploy/thresholds.json").read_text(encoding="utf-8"))
ts = thr["t_suspicious"]
cl = list(model.classes_)


def predict(df):
    p = model.predict_proba(df["text"].astype(str).map(normalize))
    risk = 1 - p[:, cl.index("safe")]
    attack = np.where(p[:, cl.index("prompt_injection")] > p[:, cl.index("scam")], "prompt_injection", "scam")
    return np.where(risk >= ts, attack, "safe")  # flagged at the suspicious level or above


def mf1(y, p):
    return f1_score(y, p, labels=LABELS, average="macro", zero_division=0)


def ci(y, p, n=1000):
    rng = np.random.default_rng(0)
    y, p = np.array(y), np.array(p)
    s = [mf1(y[i], p[i]) for i in (rng.integers(0, len(y), len(y)) for _ in range(n))]
    return np.percentile(s, [2.5, 97.5])


test, hard = load_split("test"), load_split("hard")
both = pd.concat([test, hard], ignore_index=True)
results = {}
for name, d in [("test", test), ("hard", hard), ("own (test+hard)", both[both["source"].astype(str).str.startswith("own")])]:
    pr = predict(d)
    lo, hi = ci(d["label"], pr)
    att = (d["label"] != "safe").to_numpy()
    flagged = pr != "safe"
    results[name] = {"rows": int(len(d)), "macro_f1": round(float(mf1(d["label"], pr)), 3), "low": round(float(lo), 3),
                     "high": round(float(hi), 3), "attacks": int(att.sum()), "caught": int((flagged & att).sum()),
                     "safe": int((~att).sum()), "safe_flagged": int((flagged & ~att).sum())}
    x = results[name]
    print(f"{name:<16} rows {x['rows']:>4} | macro F1 {x['macro_f1']:.3f} (95% range {x['low']:.2f} to {x['high']:.2f}) | "
          f"attacks caught {x['caught']}/{x['attacks']} | safe flagged {x['safe_flagged']}/{x['safe']}")
Path("data/processed/deployed_eval.json").write_text(json.dumps(results, indent=2), encoding="utf-8")