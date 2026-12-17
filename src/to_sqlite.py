import json
import sqlite3
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from common import load_split
from normalize import normalize

sys.stdout.reconfigure(encoding="utf-8")
Path("data/dashboard").mkdir(parents=True, exist_ok=True)
model = joblib.load("models/deploy/model.joblib")
ts = json.loads(Path("models/deploy/thresholds.json").read_text(encoding="utf-8"))["t_suspicious"]
cl = list(model.classes_)
parts = []
for name in ("val", "test", "hard"):
    d = load_split(name)[["text", "label", "language", "source"]].copy()
    p = model.predict_proba(d["text"].astype(str).map(normalize))
    d["risk"] = 1 - p[:, cl.index("safe")]
    d["flagged"] = (d["risk"] >= ts).astype(int)
    d["split"] = name
    parts.append(d)
rt = json.loads(Path("data/processed/redteam_final.json").read_text(encoding="utf-8"))
rows = [{**r, "bucket": b} for b in ("attack", "holdout", "benign") for r in rt.get(b, [])]
con = sqlite3.connect("data/dashboard/trustlayer.db")
pd.concat(parts).to_sql("messages", con, if_exists="replace", index=False)
pd.DataFrame(rows).to_sql("redteam", con, if_exists="replace", index=False)
print("messages:", sum(len(p) for p in parts), "rows | redteam:", len(rows), "rows | saved data/dashboard/trustlayer.db")