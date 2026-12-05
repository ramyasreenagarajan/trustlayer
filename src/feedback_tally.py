import sys

import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")
df = pd.read_csv("data/feedback/feedback.csv", dtype=str).fillna("")
print(len(df), "items")
print("\nBy type:\n", df["type"].value_counts().to_string())
print("\nBy language:\n", df["language"].replace("", "unknown").value_counts().to_string())
print("\nBy channel:\n", df["channel"].value_counts().to_string())
open_items = df[df["action"] == ""]
print(f"\nOpen items: {len(open_items)}")
for _, r in open_items.iterrows():
    print(f"- [{r['type']}] {r['language']}: {r['note'][:120]}")