import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
P = ROOT / "data" / "processed"


def load(n):
    f = P / f"redteam_{n}.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else None


def cell(r):
    return "n/a" if r["variants"] == 0 else f"{r['rate']:.0%} ({r['low']:.0%} to {r['high']:.0%}, n={r['variants']})"


b, a = load("r2_before"), load("r2_after")
if not (b and a and "round2" in b and "round2" in a):
    sys.exit("Run: py -m redteam.evaluate --name r2_before --normalize (before editing normalize.py), then r2_after.")
rows = ["| Transform | Before the new cleaner rules | After |", "|---|---|---|"]
for rb in b["round2"]:
    ra = next(r for r in a["round2"] if r["transform"] == rb["transform"])
    rows.append(f"| {rb['transform']} | {cell(rb)} | {cell(ra)} |")
out = ["# Red-Team Round 2", "",
       "Five new attacks, measured on the deployed model **before** any fix was written, then again after two cleaner rules.", "",
       "- `emoji_split`: emoji between the letters of keywords.",
       "- `fullwidth`: full-width letters. The cleaner already handled these, so this is a positive control.",
       "- `percent_url`: dots in links written as %2E.",
       "- `native_hindi` and `native_tamil`: key phrases in Devanagari and Tamil script, using my own phrase list.", "",
       *rows, "",
       "## What this shows",
       "- Typing tricks are cheap to undo with a deterministic cleaner.",
       "- Messages in Hindi or Tamil script are not fixed by cleaning. The model was trained on English letters, so these need real native-script training data, which I do not have. This is a known gap.",
       "- The native-script variants come from a short phrase list that I wrote, so they cover only those phrases.",
       "- Variants of the same seed are correlated, so the ranges are optimistic, and these are static attacks.", ""]
(ROOT / "docs" / "REDTEAM_ROUND2.md").write_text("\n".join(out) + "\n", encoding="utf-8")
print("\n".join(out))