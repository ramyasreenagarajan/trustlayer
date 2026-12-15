import re
import sys
from pathlib import Path

import pandas as pd

from common import load_split, PROC

sys.stdout.reconfigure(encoding="utf-8")
URL = re.compile(r"[\w.-]+\.(?:ly|com|net|org|in|co|xyz|info)(?:/\S*)?", re.I)
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")
NUM = re.compile(r"\d[\d,.:-]{2,}\d|\b\d{3,}\b")


def anchors(t):
    t = str(t)
    a = {x.lower().strip(".,") for x in URL.findall(t)} | {x.lower().strip(".,") for x in EMAIL.findall(t)}
    a |= {re.sub(r"[,.\s]", "", x) for x in NUM.findall(t)}
    return {x for x in a if len(x) >= 3}


ref = pd.concat([load_split("train"), load_split("val")], ignore_index=True)
idx = {}
for i, t in enumerate(ref["text"].astype(str)):
    for a in anchors(t):
        idx.setdefault(a, []).append(i)
common = {a for a, v in idx.items() if len(v) > 3}  # too common to be distinctive

rows = []
for name in ("test", "hard"):
    d = load_split(name)
    for t, lab, lang in zip(d["text"], d["label"], d["language"]):
        hits = {}
        for a in anchors(t) - common:
            for i in idx.get(a, []):
                hits.setdefault(i, set()).add(a)
        for i, shared in hits.items():
            rows.append({"set": name, "label": lab, "language": lang, "text": t, "train_label": ref["label"][i],
                         "train_language": ref["language"][i], "train_text": ref["text"][i],
                         "shared_details": "; ".join(sorted(shared)), "verdict": ""})
out = pd.DataFrame(rows)
out.to_csv(PROC / "leak_candidates.csv", index=False, encoding="utf-8-sig")
n = out[["set", "text"]].drop_duplicates().shape[0]
print(f"{len(out)} candidate pairs involving {n} distinct test or hard rows")
for _, r in out.head(12).iterrows():
    print(f"\n[{r['set']}/{r['language']}] {r['text'][:90]}\n   shares {r['shared_details']} with train/{r['train_language']}: {r['train_text'][:90]}")
print("\nOpen data/processed/leak_candidates.csv, and in the 'verdict' column type: copy (a rewrite or translation of the training row) or different.")