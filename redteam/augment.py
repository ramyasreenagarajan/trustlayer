import random
import sys
from pathlib import Path

import pandas as pd

from .transforms import TRANSFORMS, BENIGN, apply

PROC = Path(__file__).resolve().parent.parent / "data" / "processed"


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    train = pd.read_csv(PROC / "train.csv")  # ONLY training rows are used as seeds
    rng = random.Random(7)
    rows = []
    for text, label, lang in zip(train["text"].astype(str), train["label"], train["language"]):
        if label == "safe":
            name = rng.choice(list(BENIGN))
            v = apply(name, text, 1)
            if v != text:
                rows.append((v, label, lang, f"aug:{name}"))
            continue
        pool = [n for n, (_, k) in TRANSFORMS.items() if k == "attack" or label == "prompt_injection"]
        for name in rng.sample(pool, k=min(3, len(pool))):
            v = apply(name, text, 1)
            if v != text:
                rows.append((v, label, lang, f"aug:{name}"))
    out = pd.DataFrame(rows, columns=["text", "label", "language", "source"]).drop_duplicates(subset="text")
    out.to_csv(PROC / "train_augmented.csv", index=False)
    print(f"{len(out)} augmented rows from {len(train)} training rows")
    print(out["label"].value_counts().to_dict())


if __name__ == "__main__":
    main()