import json
import sys
from pathlib import Path

import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")
P = Path("data/processed")


def js(n):
    f = P / n
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else None


base = json.loads(Path("docs/baseline_v1.json").read_text(encoding="utf-8"))["eval"]
now, gate, agree, cmp_, b2 = js("deployed_eval.json"), js("gate.json"), js("agreement.json"), js("model_comparison.json"), js("blind2_result.json")
new_rows = sum(len(pd.read_csv(p)) for p in Path("data/own/v11").glob("*.csv"))
L = ["# Release Notes: v1.1.0", "", "All numbers below were produced by scripts in this repository.", "",
     "## What changed", f"- {new_rows} new training messages (validation, test and hard splits are identical to v1.0, so the scores are comparable).",
     "- The changes follow [V1_1_PLAN.md](V1_1_PLAN.md).", ""]
L += ["## v1.0 vs v1.1 on the frozen splits", "| Set | Attacks caught (v1.0) | Attacks caught (v1.1) | Safe flagged (v1.0) | Safe flagged (v1.1) |", "|---|---|---|---|---|"]
for k in ("test", "hard", "own (test+hard)"):
    b, n = base[k], now[k]
    L.append(f"| {k} | {b['caught']}/{b['attacks']} | {n['caught']}/{n['attacks']} | {b['safe_flagged']}/{b['safe']} | {n['safe_flagged']}/{n['safe']} |")
L += ["", f"Regression gate: {'passed' if gate and gate['passed'] else 'NOT PASSED'}. See [src/gate.py](../src/gate.py).", ""]
if b2:
    m = b2["first_run"]
    L += ["## Blind set 2 (written by other people, scored once after the freeze)",
          f"{m['rows']} messages: macro F1 {m['macro_f1']:.2f} (95% range {m['low']:.2f} to {m['high']:.2f}); attacks flagged {m['attacks_flagged']} of {m['attacks']}; "
          f"safe messages flagged {m['safe_flagged']} of {m['safe']}. See [BLIND2_RESULT.md](BLIND2_RESULT.md).", ""]
if agree:
    L += ["## Label agreement with a second person",
          f"{agree['n']} messages labelled by both of us: agreement {agree['agreement']:.0%}, Cohen's kappa {agree['kappa']:.2f} "
          f"(95% range {agree['kappa_low']:.2f} to {agree['kappa_high']:.2f}). One rater, so treat it as a rough guide.", ""]
if cmp_:
    L += ["## Transformers vs TF-IDF (paired comparison)", "| Set | Model | Difference in macro F1 vs TF-IDF | 95% range |", "|---|---|---|---|"]
    for d in cmp_["diffs"]:
        L.append(f"| {d['set']} | {d['model']} | {d['diff']:+.3f} | {d['low']:+.3f} to {d['high']:+.3f} |")
    L += ["", "A range that includes zero means these rows cannot tell the models apart. Decision: [MODEL_DECISION.md](MODEL_DECISION.md).", ""]
L += ["## Still true", "- Small sets mean wide ranges. Hinglish, Tanglish and native-script coverage is thin.",
      "- The red-team and guard scenarios are static and written by me.", ""]
Path("docs/V1_1_NOTES.md").write_text("\n".join(L), encoding="utf-8")
print("\n".join(L))
