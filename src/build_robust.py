import datetime
import json
import platform
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.calibration import CalibratedClassifierCV
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import f1_score
from sklearn.pipeline import make_pipeline, make_union
from sklearn.svm import LinearSVC

from common import load_split, PROC, LABELS
from normalize import normalize

sys.stdout.reconfigure(encoding="utf-8")
C = 0.3
USE_AUG = "--no-augment" not in sys.argv


def make():
    w = TfidfVectorizer(ngram_range=(1, 2), min_df=2, sublinear_tf=True)
    c = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5), min_df=2, sublinear_tf=True)
    return make_pipeline(make_union(w, c), CalibratedClassifierCV(
        LinearSVC(C=C, class_weight="balanced", random_state=0), method="sigmoid", cv=5))

def prep(df):
    return df["text"].astype(str).map(normalize)


train, val, test, hard = (load_split(n) for n in ["train", "val", "test", "hard"])
aug_path = PROC / "train_augmented.csv"
aug = pd.read_csv(aug_path) if USE_AUG and aug_path.exists() else train.iloc[0:0]
print(f"train {len(train)} | augmented {len(aug)} | val {len(val)}")

# 1. a model that never saw validation, used to tune thresholds
base = pd.concat([train, aug], ignore_index=True)
m1 = make().fit(prep(base), base["label"])
parts = []
for name, d in [("val", val), ("test", test), ("hard", hard)]:
    p = m1.predict_proba(prep(d))
    s = d[["text", "label", "language", "source"]].copy()
    s["set"] = name
    for i, cl in enumerate(m1.classes_):
        s[f"p_{cl}"] = p[:, i].round(4)
    parts.append(s)
pd.concat(parts).to_csv(PROC / "scores_trainonly.csv", index=False)
print("saved scores_trainonly.csv")

# 2. the deployed model: train + validation + augmented
fit = pd.concat([train, val, aug], ignore_index=True)
m2 = make().fit(prep(fit), fit["label"])
f1 = f1_score(test["label"], m2.predict(prep(test)), labels=LABELS, average="macro", zero_division=0)
print("sanity check only (do not tune on it): macro F1 on test =", round(f1, 3))

out = Path("models/deploy")
out.mkdir(parents=True, exist_ok=True)
joblib.dump(m2, out / "model.joblib", compress=3)
size = (out / "model.joblib").stat().st_size / 1e6
card = {"name": "trustlayer-tfidf-svm", "date": datetime.date.today().isoformat(),
        "trained_on_rows": int(len(fit)), "augmented_rows": int(len(aug)), "text_cleaned_before_training": True,
        "classes": list(m2.classes_), "file_size_mb": round(size, 1),
        "python": platform.python_version(), "scikit_learn": sklearn.__version__, "numpy": np.__version__,
        "data_credits": "SMS Spam Collection (CC BY 4.0), deepset/prompt-injections (Apache 2.0), own examples (CC BY 4.0)"}
(out / "model_card.json").write_text(json.dumps(card, indent=2), encoding="utf-8")
print(f"saved models/deploy/model.joblib ({size:.1f} MB) and model_card.json")