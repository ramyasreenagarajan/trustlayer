import json
import sys

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import f1_score
from sklearn.pipeline import make_pipeline, make_union
from sklearn.svm import LinearSVC

from common import PROC

sys.stdout.reconfigure(encoding="utf-8")
LABELS = ["safe", "scam", "prompt_injection"]
MODELS = ["tfidf_svm", "distilbert", "muril"]
train = pd.read_csv(PROC / "colab" / "train.csv")
P = pd.read_csv(PROC / "predictions_transformers.csv")
P["text"] = P["text"].astype(str)

w = lambda: TfidfVectorizer(ngram_range=(1, 2), min_df=2, sublinear_tf=True)
c = lambda: TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5), min_df=2, sublinear_tf=True)
svm = make_pipeline(make_union(w(), c()), LinearSVC(C=0.3, class_weight="balanced"))
svm.fit(train["text"].astype(str), train["label"])
P["tfidf_svm"] = svm.predict(P["text"])

own = P["source"].astype(str).str.startswith("own")
subsets = {"val": P[P["set"] == "val"], "test": P[P["set"] == "test"], "hard": P[P["set"] == "hard"],
           "own (test+hard)": P[own & P["set"].isin(["test", "hard"])]}


def mf1(y, p):
    return f1_score(y, p, labels=LABELS, average="macro", zero_division=0)


def ci(y, p, n=1000):
    rng = np.random.default_rng(0)
    y, p = np.array(y), np.array(p)
    s = [mf1(y[i], p[i]) for i in (rng.integers(0, len(y), len(y)) for _ in range(n))]
    return np.percentile(s, [2.5, 97.5])


def diff_ci(y, p1, p2, n=1000):
    rng = np.random.default_rng(1)
    y, p1, p2 = np.array(y), np.array(p1), np.array(p2)
    d = []
    for _ in range(n):
        i = rng.integers(0, len(y), len(y))
        d.append(mf1(y[i], p1[i]) - mf1(y[i], p2[i]))
    return np.percentile(d, [2.5, 97.5])


rows, diffs = [], []
for sname, d in subsets.items():
    y = d["label"].to_numpy()
    att = y != "safe"
    for m in MODELS:
        p = d[m].to_numpy()
        lo, hi = ci(y, p)
        rows.append({"set": sname, "model": m, "rows": len(d), "macro_f1": round(mf1(y, p), 3),
                     "low": round(lo, 3), "high": round(hi, 3),
                     "missed_attacks": int((att & (p == "safe")).sum()), "attacks": int(att.sum()),
                     "false_alarms": int((~att & (p != "safe")).sum()), "safe": int((~att).sum())})
    for m in MODELS[1:]:
        lo, hi = diff_ci(y, d[m].to_numpy(), d["tfidf_svm"].to_numpy())
        diffs.append({"set": sname, "model": m, "diff": round(mf1(y, d[m].to_numpy()) - mf1(y, d["tfidf_svm"].to_numpy()), 3),
                      "low": round(lo, 3), "high": round(hi, 3), "clearly_better": bool(lo > 0), "clearly_worse": bool(hi < 0)})

print("SCORES (argmax predictions, no threshold, same cleaned training text)")
print(pd.DataFrame(rows).to_string(index=False))
print("\nPAIRED DIFFERENCE vs tfidf_svm (a range that excludes 0 means a real difference on these rows)")
print(pd.DataFrame(diffs).to_string(index=False))
for m in MODELS[1:]:
    g = {x["set"]: x for x in diffs if x["model"] == m}
    better = (g["hard"]["clearly_better"] or g["own (test+hard)"]["clearly_better"]) and not g["test"]["clearly_worse"]
    print(f"\n{m}: passes the accuracy part of the decision rule: {better}")
print("The memory part is checked by hand: the DistilBERT multilingual file is about 542 MB and the free host has 512 MB.")
json.dump({"rows": rows, "diffs": diffs}, open(PROC / "model_comparison.json", "w", encoding="utf-8"), indent=2)