import glob
import sys

import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")


def wilson(k, n, z=1.96):
    if n == 0:
        return 0.0, 0.0
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * ((p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5) / d
    return max(0.0, c - h), min(1.0, c + h)


frames = []
for f in glob.glob("data/feedback/study_*.csv"):
    if f.endswith("study_sheet.csv"):
        continue
    d = pd.read_csv(f, dtype=str, encoding="utf-8-sig").fillna("")
    d["rater"] = f.split("study_")[-1][:-4]
    frames.append(d)
if not frames:
    sys.exit("No returned sheets found in data/feedback/study_NAME.csv")
d = pd.concat(frames, ignore_index=True)
d["verdict_right"] = d["verdict_right"].str.lower().str.strip()
d["explanation_correct"] = d["explanation_correct"].str.lower().str.strip()
v = d[d["verdict_right"].isin(["y", "n"])]
k = int((v["verdict_right"] == "y").sum())
lo, hi = wilson(k, len(v))
print(f"{d['rater'].nunique()} raters, {len(d)} rows, {len(v)} verdict ratings")
print(f"Verdict judged right: {k}/{len(v)} = {k / max(len(v), 1):.0%} (95% range {lo:.0%} to {hi:.0%})")
e = d[d["explanation_correct"].isin(["y", "n"])]
k2 = int((e["explanation_correct"] == "y").sum())
lo, hi = wilson(k2, len(e))
print(f"Explanation judged correct (when one was shown): {k2}/{len(e)} = {k2 / max(len(e), 1):.0%} (95% range {lo:.0%} to {hi:.0%})")
h = pd.to_numeric(d["explanation_helpful_1_to_5"], errors="coerce").dropna()
print(f"Helpfulness: average {h.mean():.1f} of 5 from {len(h)} ratings")
print("\nMessages where raters disagreed with the verdict, or the explanation was wrong:")
bad = d[(d["verdict_right"] == "n") | (d["explanation_correct"] == "n")]
for _, r in bad.iterrows():
    print(f"  #{r['id']} ({r['rater']}) verdict {r['tool_verdict']} | right={r['verdict_right']} expl={r['explanation_correct']} | {r['message'][:80]} | {r['comment'][:80]}")