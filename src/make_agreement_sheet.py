import sys
from pathlib import Path

import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")
frames = [pd.read_csv(p, dtype=str).fillna("") for p in Path("data/own").glob("*_own.csv") if p.name != "hard_own.csv"]
df = pd.concat(frames, ignore_index=True)
df = df[df["label"].isin(["safe", "scam", "prompt_injection"])].drop_duplicates(subset="text")
parts = [g.sample(n=min(20, len(g)), random_state=11) for _, g in df.groupby("label")]
s = pd.concat(parts).sample(frac=1, random_state=3).reset_index(drop=True)
s.insert(0, "id", range(1, len(s) + 1))
Path("data/agreement").mkdir(parents=True, exist_ok=True)
s[["id", "text", "language"]].assign(label_friend="").to_csv("data/agreement/for_friend.csv", index=False, encoding="utf-8-sig")
s[["id", "label"]].to_csv("data/agreement/mine.csv", index=False)
print(len(s), "messages. Send for_friend.csv to your friend. Do not show them mine.csv.")
print(s["language"].value_counts().to_dict())