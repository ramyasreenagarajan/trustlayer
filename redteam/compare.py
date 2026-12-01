import json
import sys
from pathlib import Path

import pandas as pd

P = Path(__file__).resolve().parent.parent / "data" / "processed"
names = sys.argv[1:] or ["before", "before_clean", "after_nonorm", "after"]
for key, title in [("attack", "EVASION RATE (lower is better)"), ("holdout", "HOLD-OUT EVASION RATE"),
                   ("benign", "FALSE-ALARM RATE ON SAFE MESSAGES (lower is better)")]:
    cols = {}
    for n in names:
        f = P / f"redteam_{n}.json"
        if f.exists():
            d = json.loads(f.read_text(encoding="utf-8"))
            cols[n] = pd.DataFrame(d[key]).set_index("transform")["rate"]
    print(f"\n== {title} ==")
    print(pd.DataFrame(cols).round(2).to_string())