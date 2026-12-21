import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parent.parent
RISKY = [r"detects? (all|every)", r"\b100%", r"production[- ]ready", r"state[- ]of[- ]the[- ]art", r"(?<!not )(?<!n't )\b(prevents?|stops?|solves?|eliminates?) (all )?prompt injection",
         r"guarantee", r"unbreakable|bulletproof|foolproof|impossible to", r"\bperfect", r"best[- ]in[- ]class", r"\b(always|never) (catches|misses)"]
RX = re.compile("|".join(RISKY), re.I)
files = [ROOT / "README.md", *sorted((ROOT / "docs").glob("*.md")), *sorted(ROOT.glob("*.md"))]
seen, n = set(), 0
for f in files:
    if f in seen or not f.exists():
        continue
    seen.add(f)
    for i, line in enumerate(f.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
        if not line.lstrip().startswith("|") and RX.search(line):
            n += 1
            print(f"{f.name}:{i}: {line.strip()[:140]}")
print(f"\n{n} line(s) to review. Keep a phrase only if a number and its context back it up, or if it is a disclaimer such as 'not a guarantee'.")