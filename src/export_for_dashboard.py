import json
import sys
from pathlib import Path

import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")
P, OUT = Path("data/processed"), Path("data/dashboard")
OUT.mkdir(parents=True, exist_ok=True)
sets = {n: pd.read_csv(P / f"{n}.csv") for n in ["train", "val", "test", "hard"]}
al = pd.concat([d.assign(split=n) for n, d in sets.items()], ignore_index=True)
al["origin"] = al["source"].astype(str).map(lambda s: "own" if s.startswith("own") else "public")
al.groupby(["split", "label", "language", "origin"]).size().reset_index(name="rows").to_csv(OUT / "dataset_mix.csv", index=False)
ev = json.loads((P / "deployed_eval.json").read_text(encoding="utf-8"))
pd.DataFrame([{"set": k, **v} for k, v in ev.items()]).to_csv(OUT / "scores.csv", index=False)
rt = json.loads((P / "redteam_final.json").read_text(encoding="utf-8"))
pd.DataFrame(rt["attack"] + rt["holdout"]).to_csv(OUT / "redteam.csv", index=False)
print([p.name for p in OUT.glob("*.csv")])