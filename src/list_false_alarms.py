import sys

import pandas as pd

from common import load_split, PROC
from predict import analyze

sys.stdout.reconfigure(encoding="utf-8")
rows = []
for name in ("val", "test", "hard"):
    d = load_split(name)
    for _, r in d[d["label"] == "safe"].iterrows():
        res = analyze(str(r["text"]))
        if res["verdict"] != "Low risk":
            rows.append({"set": name, "language": r["language"], "source": r["source"], "verdict": res["verdict"],
                         "risk": res["score"], "signs": "; ".join(s["title"] for s in res["signs"] if s["strength"] == "strong"),
                         "words": ", ".join(w["word"] for w in res["influential_words"][:4]), "text": r["text"], "cause": ""})
out = pd.DataFrame(rows).sort_values("risk", ascending=False)
out.to_csv(PROC / "false_alarms.csv", index=False, encoding="utf-8-sig")
print(f"{len(out)} honest messages flagged:\n", out.groupby(["set", "verdict"]).size().to_string())
for _, r in out.head(15).iterrows():
    print(f"\n[{r['set']}/{r['language']}] risk {r['risk']} {r['verdict']} | {r['text'][:100]}\n   signs: {r['signs'] or '-'} | words: {r['words']}")