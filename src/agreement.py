import json
import sys

import numpy as np
import pandas as pd
from sklearn.metrics import cohen_kappa_score, confusion_matrix

sys.stdout.reconfigure(encoding="utf-8")
LABELS = ["safe", "scam", "prompt_injection"]
a = pd.read_csv("data/agreement/mine.csv", dtype=str).fillna("")
b = pd.read_csv(sys.argv[1] if len(sys.argv) > 1 else "data/agreement/from_friend.csv", dtype=str, encoding="utf-8-sig").fillna("")
m = a.merge(b, on="id")
m["label_friend"] = m["label_friend"].str.strip().str.lower()
unsure = int((m["label_friend"] == "unsure").sum())
m = m[m["label_friend"].isin(LABELS)].reset_index(drop=True)
print(f"{len(m)} labelled by both, {unsure} marked unsure, {len(a) - len(m) - unsure} blank or invalid")
agree = float((m["label"] == m["label_friend"]).mean())
kappa = float(cohen_kappa_score(m["label"], m["label_friend"], labels=LABELS))
y1, y2 = m["label"].to_numpy(), m["label_friend"].to_numpy()
rng = np.random.default_rng(0)
ks = [cohen_kappa_score(y1[i], y2[i], labels=LABELS) for i in (rng.integers(0, len(m), len(m)) for _ in range(1000))]
lo, hi = np.nanpercentile(ks, [2.5, 97.5])
print(f"agreement {agree:.0%} | Cohen's kappa {kappa:.2f} (95% range {lo:.2f} to {hi:.2f})")
print(pd.DataFrame(confusion_matrix(y1, y2, labels=LABELS), index=[f"me:{l}" for l in LABELS],
                   columns=[f"friend:{l}" for l in LABELS]))
print("\nDisagreements:")
for _, r in m[m["label"] != m["label_friend"]].iterrows():
    print(f"  #{r['id']} me={r['label']} friend={r['label_friend']} | {r['language']} | {r['text'][:110]}")
json.dump({"n": int(len(m)), "unsure": unsure, "agreement": round(agree, 3), "kappa": round(kappa, 3),
           "kappa_low": round(float(lo), 3), "kappa_high": round(float(hi), 3)},
          open("data/processed/agreement.json", "w", encoding="utf-8"), indent=2)