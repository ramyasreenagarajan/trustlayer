import datetime
import hashlib
import json
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import confusion_matrix, f1_score

from common import load_split, LABELS
from normalize import normalize

sys.stdout.reconfigure(encoding="utf-8")
BLIND, RESULT, DOC = Path("data/blind/blind_set.csv"), Path("data/processed/blind_result.json"), Path("docs/BLIND_RESULT.md")


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def norm(s):
    return " ".join(str(s).lower().split())


def mf1(y, p):
    return f1_score(y, p, labels=LABELS, average="macro", zero_division=0)


def ci(y, p, n=1000):
    rng = np.random.default_rng(0)
    y, p = np.array(y), np.array(p)
    s = [mf1(y[i], p[i]) for i in (rng.integers(0, len(y), len(y)) for _ in range(n))]
    return np.percentile(s, [2.5, 97.5])


df = pd.read_csv(BLIND, dtype=str).fillna("")
df = df[df["text"].str.strip() != ""]
if (~df["label"].isin(LABELS)).any():
    sys.exit("Some labels are not safe, scam or prompt_injection. Fix the file first.")
seen = set()
for n in ["train", "val", "test", "hard"]:
    seen |= {norm(t) for t in load_split(n)["text"]}
for p in Path("data/own").glob("*_own.csv"):
    seen |= {norm(t) for t in pd.read_csv(p, dtype=str).fillna("")["text"]}
dup = df["text"].map(norm).isin(seen)
if dup.any():
    print(f"Removed {int(dup.sum())} blind row(s) that already exist in the training data.")
df = df[~dup].reset_index(drop=True)
counts = df["label"].value_counts().to_dict()
print("blind rows:", len(df), counts)
if min(counts.get(l, 0) for l in LABELS) < 5:
    print("WARNING: fewer than 5 rows for some label, so the score is very uncertain.")

model = joblib.load("models/deploy/model.joblib")
thr = json.loads(Path("models/deploy/thresholds.json").read_text(encoding="utf-8"))
cl = list(model.classes_)
p = model.predict_proba(df["text"].astype(str).map(normalize))
risk = 1 - p[:, cl.index("safe")]
attack = np.where(p[:, cl.index("prompt_injection")] > p[:, cl.index("scam")], "prompt_injection", "scam")
pred = np.where(risk >= thr["t_suspicious"], attack, "safe")

fz = Path("models/deploy/freeze.json")
freeze = json.loads(fz.read_text(encoding="utf-8")) if fz.exists() else {}
matches = (freeze.get("model_sha256") == sha("models/deploy/model.joblib")
           and freeze.get("thresholds_sha256") == sha("models/deploy/thresholds.json")
           and freeze.get("normalize_sha256") == sha("src/normalize.py"))
prev = json.loads(RESULT.read_text(encoding="utf-8")) if RESULT.exists() else {}
run_no = prev.get("run_number", 0) + 1

y = df["label"].to_numpy()
att = y != "safe"
flag = pred != "safe"
lo, hi = ci(y, pred)
m = {"date": datetime.date.today().isoformat(), "rows": int(len(df)), "macro_f1": round(float(mf1(y, pred)), 3),
     "low": round(float(lo), 3), "high": round(float(hi), 3),
     "attacks": int(att.sum()), "attacks_flagged": int((flag & att).sum()),
     "safe": int((~att).sum()), "safe_flagged": int((flag & ~att).sum()), "model_matches_freeze": bool(matches),
     "by_language": {g: {"rows": int(len(d)), "correct": int((d["pred"] == d["label"]).sum())}
                     for g, d in df.assign(pred=pred).groupby("language")}}

print(f"\nThis is run #{run_no}." + ("" if run_no == 1 else " Only run #1 counts as blind."))
if not matches:
    print("WARNING: the model, thresholds or cleaner changed since the freeze, so this is NOT a blind score of the frozen system.")
print(f"macro F1 {m['macro_f1']} (95% range {m['low']} to {m['high']}) | attacks flagged {m['attacks_flagged']}/{m['attacks']} | "
      f"safe flagged {m['safe_flagged']}/{m['safe']}")
print("\nConfusion matrix (rows = true, columns = predicted):\n",
      pd.DataFrame(confusion_matrix(y, pred, labels=LABELS), index=LABELS, columns=LABELS))
print("\nBy language (correct / rows):", {g: f"{v['correct']}/{v['rows']}" for g, v in m["by_language"].items()})
for _, r in df.assign(pred=pred)[lambda d: d["pred"] != d["label"]].iterrows():
    print(f"  WRONG: true {r['label']}, predicted {r['pred']} | {r['language']} | {r['text'][:100]}")

RESULT.write_text(json.dumps({"run_number": run_no, "first_run": prev.get("first_run") or m, "latest": m}, indent=2), encoding="utf-8")
if run_no == 1:
    DOC.write_text(f"""# Blind Set Result

{m['rows']} messages written after the system was frozen ([freeze.json](../models/deploy/freeze.json)) and scored once. Nothing was tuned afterwards. The file is [data/blind/blind_set.csv](../data/blind/blind_set.csv).

| Rows | Macro F1 | 95% range | Attacks flagged | Safe messages flagged |
|---|---|---|---|---|
| {m['rows']} | {m['macro_f1']} | {m['low']} to {m['high']} | {m['attacks_flagged']} of {m['attacks']} | {m['safe_flagged']} of {m['safe']} |

Frozen system matches the files scored: {'yes' if matches else 'NO, so this is not a blind score'}.
Date: {m['date']}.

With a set this small the range is wide, and messages written by one person (plus two friends) are not a random sample of what people receive. Later runs on this file are not blind, because I read the mistakes.
""", encoding="utf-8")
    print("\nSaved docs/BLIND_RESULT.md")