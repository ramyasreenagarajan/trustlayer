import json
import sys

import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import f1_score

from normalize import normalize

sys.stdout.reconfigure(encoding="utf-8")
LABELS = ["safe", "scam", "prompt_injection"]
rows = [json.loads(l) for l in open("data/processed/llm_predictions.jsonl", encoding="utf-8")]
d = pd.DataFrame(rows)
final = d["prompt"].iloc[-1]
d = d[d["prompt"] == final].drop_duplicates(["set", "text"])
d = d[d["set"] != "val"].reset_index(drop=True)
print(f"prompt {final} | model {d['model'].iloc[0]} | rows {len(d)}")

model = joblib.load("models/deploy/model.joblib")
thr = json.load(open("models/deploy/thresholds.json", encoding="utf-8"))
cl = list(model.classes_)
p = model.predict_proba(d["text"].astype(str).map(normalize))
risk = 1 - p[:, cl.index("safe")]
att = np.where(p[:, cl.index("prompt_injection")] > p[:, cl.index("scam")], "prompt_injection", "scam")
d["model_pred"] = np.where(risk >= thr["t_suspicious"], att, "safe")
d["llm_pred"] = d["pred"].where(d["pred"].isin(LABELS), "safe")  # an unparseable reply counts as a miss


def mf1(y, q):
    return f1_score(y, q, labels=LABELS, average="macro", zero_division=0)


def ci(y, q, n=1000):
    rng = np.random.default_rng(0)
    y, q = np.array(y), np.array(q)
    s = [mf1(y[i], q[i]) for i in (rng.integers(0, len(y), len(y)) for _ in range(n))]
    return np.percentile(s, [2.5, 97.5])


def dci(y, a, b, n=1000):
    rng = np.random.default_rng(1)
    y, a, b = np.array(y), np.array(a), np.array(b)
    x = [mf1(y[i], a[i]) - mf1(y[i], b[i]) for i in (rng.integers(0, len(y), len(y)) for _ in range(n))]
    return np.percentile(x, [2.5, 97.5])


out = []
for name, g in list(d.groupby("set")) + [("ALL", d)]:
    y = g["label"].to_numpy()
    isatt = y != "safe"
    row = {"set": name, "rows": len(g), "invalid_replies": int((g["pred"] == "invalid").sum())}
    for who in ("model", "llm"):
        q = g[f"{who}_pred"].to_numpy()
        lo, hi = ci(y, q)
        row[f"{who}_f1"] = round(mf1(y, q), 3)
        row[f"{who}_range"] = f"{lo:.2f} to {hi:.2f}"
        row[f"{who}_missed"] = f"{int((isatt & (q == 'safe')).sum())}/{int(isatt.sum())}"
        row[f"{who}_false_alarms"] = f"{int((~isatt & (q != 'safe')).sum())}/{int((~isatt).sum())}"
    lo, hi = dci(y, g["llm_pred"].to_numpy(), g["model_pred"].to_numpy())
    row["llm_minus_model"] = f"{row['llm_f1'] - row['model_f1']:+.3f} ({lo:+.2f} to {hi:+.2f})"
    out.append(row)
print(pd.DataFrame(out).to_string(index=False))

print("\nBy language (accuracy, rows):")
for g, x in d.groupby("language"):
    print(f"  {g:<16} rows {len(x):>3} | model {(x['model_pred'] == x['label']).mean():.2f} | llm {(x['llm_pred'] == x['label']).mean():.2f}")
print("\nWhere they disagree:")
for _, r in d[d["model_pred"] != d["llm_pred"]].head(12).iterrows():
    print(f"  true {r['label']:<16} model {r['model_pred']:<16} llm {r['llm_pred']:<16} | {r['text'][:80]}")
json.dump(out, open("data/processed/llm_comparison.json", "w", encoding="utf-8"), indent=2)