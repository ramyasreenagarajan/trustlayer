import json
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer

from common import load_split
from normalize import normalize

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parent.parent
ref = pd.concat([load_split("train"), load_split("val")], ignore_index=True)
ref_text = ref["text"].astype(str).map(normalize)
vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), sublinear_tf=True).fit(ref_text)
R = vec.transform(ref_text)

if "--text" in sys.argv:
    q = sys.argv[sys.argv.index("--text") + 1]
    sims = (vec.transform([normalize(q)]) @ R.T).toarray()[0]
    print("Closest rows in the training data (similarity 1.00 = identical):")
    for i in np.argsort(sims)[::-1][:8]:
        print(f"  {sims[i]:.2f} | {ref['label'][i]:<16} | {ref['text'][i][:90]}")
    sys.exit()

model = joblib.load(ROOT / "models/deploy/model.joblib")
t = json.loads((ROOT / "models/deploy/thresholds.json").read_text(encoding="utf-8"))["t_suspicious"]
cl = list(model.classes_)
parts = []
for name in ("test", "hard"):
    d = load_split(name).reset_index(drop=True)
    norm_text = d["text"].astype(str).map(normalize)
    S = (vec.transform(norm_text) @ R.T).toarray()
    d["max_sim"] = S.max(axis=1)
    d["nearest"] = [ref["text"][j] for j in S.argmax(axis=1)]
    d["nearest_label"] = [ref["label"][j] for j in S.argmax(axis=1)]
    d["flagged"] = (1 - model.predict_proba(norm_text)[:, cl.index("safe")]) >= t
    d["set"] = name
    parts.append(d)
D = pd.concat(parts, ignore_index=True)

D["band"] = pd.cut(D["max_sim"], [0, 0.5, 0.6, 0.7, 0.8, 0.9, 1.01], right=False)
print("How similar is each test or hard row to its closest training row?")
print(pd.crosstab(D["band"], D["set"]).to_string())
for similar, sub in D.groupby(D["max_sim"] >= 0.7):
    att = sub["label"] != "safe"
    print(f"\n{'SIMILAR to training (0.70 or more)' if similar else 'NOVEL (below 0.70)'}: {len(sub)} rows | "
          f"attacks caught {int((sub['flagged'] & att).sum())}/{int(att.sum())} | "
          f"safe flagged {int((sub['flagged'] & ~att).sum())}/{int((~att).sum())}")
print("\nMost similar pairs:")
for _, r in D.sort_values("max_sim", ascending=False).head(12).iterrows():
    print(f"  {r['max_sim']:.2f} [{r['set']}] {r['label']:<16} {r['text'][:55]}  ||  train {r['nearest_label']:<16} {r['nearest'][:55]}")
print("\nThis check sees near-copies in the same language. A translation (English to Hinglish to Tanglish) shares little text, so it will NOT show up here.")