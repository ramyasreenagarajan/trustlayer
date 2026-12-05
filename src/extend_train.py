import shutil
import sys
from pathlib import Path

import pandas as pd

PROC, FRZ, NEW = Path("data/processed"), Path("data/frozen_v1"), Path("data/own/v11")
NAMES = ["train", "val", "test", "hard"]
LABELS = {"safe", "scam", "prompt_injection"}
sys.stdout.reconfigure(encoding="utf-8")


def norm(s):
    return " ".join(str(s).lower().split())


if "--freeze" in sys.argv:
    if any((FRZ / f"{n}.csv").exists() for n in NAMES):
        sys.exit("Already frozen. Refusing to overwrite the v1.0 copies.")
    FRZ.mkdir(parents=True, exist_ok=True)
    for n in NAMES:
        shutil.copy(PROC / f"{n}.csv", FRZ / f"{n}.csv")
    sys.exit(f"Frozen copies of {NAMES} saved in {FRZ}")

if not (FRZ / "train.csv").exists():
    sys.exit("Run: py src/extend_train.py --freeze   (once, before adding new rows)")
sets = {n: pd.read_csv(FRZ / f"{n}.csv") for n in NAMES}
seen = set()
for d in sets.values():
    seen |= {norm(t) for t in d["text"]}
for folder in ("data/blind", "data/blind2"):
    for p in Path(folder).glob("*.csv"):
        seen |= {norm(t) for t in pd.read_csv(p, dtype=str).fillna("")["text"]}

frames = [pd.read_csv(p, dtype=str).fillna("") for p in sorted(NEW.glob("*.csv"))]
new = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame(columns=["text", "label", "language", "source"])
new = new[new["label"].isin(LABELS) & (new["text"].str.strip() != "")]
before = len(new)
new = new[~new["text"].map(norm).isin(seen)].drop_duplicates(subset="text")
print(f"new rows: {before}, kept {len(new)} (removed {before - len(new)} that already exist in the frozen splits or blind sets)")

train = pd.concat([sets["train"], new[["text", "label", "language", "source"]]], ignore_index=True)
train.to_csv(PROC / "train.csv", index=False)
for n in ("val", "test", "hard"):
    sets[n].to_csv(PROC / f"{n}.csv", index=False)
print("train", len(train), "| val", len(sets["val"]), "| test", len(sets["test"]), "| hard", len(sets["hard"]))
print("val, test and hard are identical to v1.0. New rows go to training only.")