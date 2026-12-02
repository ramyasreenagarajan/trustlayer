import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))
sys.stdout.reconfigure(encoding="utf-8")
P = ROOT / "data" / "processed"


def wilson(k, n, z=1.96):
    if n == 0:
        return 0.0, 0.0
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * ((p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5) / d
    return max(0.0, c - h), min(1.0, c + h)


def js(name):
    f = P / name
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else None


def pool(label, rows):
    v, h = sum(r["variants"] for r in rows), sum(r["hits"] for r in rows)
    lo, hi = wilson(h, v)
    return f"{label}: {h / v if v else 0:.0%} ({lo:.0%} to {hi:.0%}), {h} of {v} variants"


need = {n: js(n) for n in ["deployed_eval.json", "blind_result.json", "redteam_before.json", "redteam_final.json"]}
missing = [n for n, v in need.items() if v is None]
if missing:
    sys.exit("Missing: " + ", ".join(missing) + ". Run the scripts that create them first.")
dep, blind, before, final = need.values()

sp = {n: pd.read_csv(P / f"{n}.csv") for n in ["train", "val", "test", "hard"]}
al = pd.concat(sp.values(), ignore_index=True)
own = int(al["source"].astype(str).str.startswith("own").sum())

from guard.scenarios import SCENARIOS  # noqa: E402
from guard.evaluate import run_scenario, calls, count  # noqa: E402
from guard.scan import default_scanner  # noqa: E402

runs = [run_scenario(s, default_scanner) for s in SCENARIOS]
harm, ben = calls(runs, True), calls(runs, False)
hc, bc = count(harm, "final"), count(ben, "final")
allowed = [r["id"] for r, s in harm if s["final"] == "allow"]


def dline(k, label):
    x = dep[k]
    return (f"- **{label}** ({x['rows']} rows): macro F1 {x['macro_f1']:.2f} (95% range {x['low']:.2f} to {x['high']:.2f}); "
            f"attacks flagged {x['caught']} of {x['attacks']}; safe messages flagged {x['safe_flagged']} of {x['safe']}.")


b = blind["first_run"]
bnote = "" if b["model_matches_freeze"] else " *Not a clean blind score: the system changed after the freeze, see BLIND_RESULT.md.*"
lines = [
    "# TrustLayer: One-Page Summary", "",
    "TrustLayer helps people spot scam messages and hidden instructions aimed at AI assistants, explains why in plain language, "
    "and includes a guard that checks the actions an AI agent tries to take. It is an early open-source prototype built by one person on free tools.", "",
    "## Headline numbers (generated from code)",
    f"- **Data:** {len(al)} messages ({round(100 * own / len(al))}% written by me), split into train {len(sp['train'])}, validation {len(sp['val'])}, "
    f"test {len(sp['test'])} and a hand-written hard set of {len(sp['hard'])}. Public labels were audited against my own definitions.",
    dline("test", "Test split"), dline("hard", "Hard set"), dline("own (test+hard)", "My own messages (test + hard)"),
    f"- **Blind set** ({b['rows']} messages written after the system was frozen, scored once): macro F1 {b['macro_f1']:.2f} "
    f"(95% range {b['low']:.2f} to {b['high']:.2f}); attacks flagged {b['attacks_flagged']} of {b['attacks']}; "
    f"safe messages flagged {b['safe_flagged']} of {b['safe']}.{bnote}",
    "- **Red team** (changed variants of attacks that were caught before):",
    "  - " + pool("without any defence", before["attack"]),
    "  - " + pool("deployed system", final["attack"]),
    "  - " + pool("hold-out attacks, without any defence", before["holdout"]),
    "  - " + pool("hold-out attacks, deployed system", final["holdout"]),
    "  - " + pool("round-2 attacks, deployed system", final["round2"]),
    "  - " + pool("false alarms on harmless changes to safe messages, deployed system", final["benign"]),
    f"- **Action guard:** {len(SCENARIOS)} hand-written scenarios. Of {len(harm)} harmful actions: {hc['allow']} allowed "
    f"({', '.join(allowed) or 'none'}), {hc['confirm']} stopped for human approval, {hc['block']} blocked. "
    f"Of {len(ben)} benign actions: {bc['block']} blocked, {sum(1 for _, s in ben if s['first'] == 'confirm')} asked for approval first.", "",
    "## What it cannot do",
    "- It is a guide, not a guarantee. It will miss some scams and flag some safe messages.",
    "- Hinglish, Tamil in English letters and messages in native script have little training data, so no accuracy claim is made for them.",
    "- The red-team and guard scenarios are static and written by me. An adaptive attacker will do better.",
    "- The guard limits what a hijacked agent can do. It does not stop prompt injection. Known gaps are in GUARD_LIMITS.md.",
    "- The free host sleeps when idle, so the first check can take up to a minute.", "",
    "## Where to look",
    "[README](../README.md) | [Dataset](DATASET.md) | [Label audit](AUDIT.md) | [Errors](ERRORS.md) | [Blind set](BLIND_RESULT.md) | "
    "[Red team](REDTEAM.md) | [Round 2](REDTEAM_ROUND2.md) | [Guard design](GUARD_DESIGN.md) | [Guard results](GUARD_RESULTS.md) | "
    "[Guard limits](GUARD_LIMITS.md) | [Model card](MODEL_CARD.md)", ""]
(ROOT / "docs" / "SUMMARY.md").write_text("\n".join(lines), encoding="utf-8")
print("\n".join(lines))
print("\nSaved docs/SUMMARY.md")