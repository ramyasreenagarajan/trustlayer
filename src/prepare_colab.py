import sys
from pathlib import Path

import pandas as pd

from common import load_split, PROC
from normalize import normalize

sys.stdout.reconfigure(encoding="utf-8")
OUT = PROC / "colab"
OUT.mkdir(exist_ok=True)
train = load_split("train")
aug_path = PROC / "train_augmented.csv"
tr = pd.concat([train, pd.read_csv(aug_path)], ignore_index=True) if aug_path.exists() else train


def clean(df):
    d = df[["text", "label", "language", "source"]].copy()
    d["text"] = d["text"].astype(str).map(normalize)
    return d


clean(tr).to_csv(OUT / "train.csv", index=False)
for n in ("val", "test", "hard"):
    clean(load_split(n)).to_csv(OUT / f"{n}.csv", index=False)
print({p.name: len(pd.read_csv(p)) for p in sorted(OUT.glob("*.csv"))})