import sys
from pathlib import Path

import pandas as pd

from common import load_split
from predict import analyze, explain_text

sys.stdout.reconfigure(encoding="utf-8")
d = pd.concat([load_split("test"), load_split("hard")], ignore_index=True)
d = d[d["source"].astype(str).str.startswith("own")]  # invented messages only
parts = [g.sample(n=min(7, len(g)), random_state=5) for _, g in d.groupby("label")]
s = pd.concat(parts).sample(frac=1, random_state=2).reset_index(drop=True)
rows = []
for i, r in s.iterrows():
    res = analyze(str(r["text"]))
    rows.append({"id": i + 1, "message": r["text"], "tool_verdict": res["verdict"], "tool_risk": res["score"],
                 "tool_explanation": explain_text(res).replace("\n", " "), "verdict_right": "", "explanation_correct": "",
                 "explanation_helpful_1_to_5": "", "comment": ""})
Path("data/feedback").mkdir(parents=True, exist_ok=True)
pd.DataFrame(rows).to_csv("data/feedback/study_sheet.csv", index=False, encoding="utf-8-sig")
print(len(rows), "messages in data/feedback/study_sheet.csv:", s["label"].value_counts().to_dict())