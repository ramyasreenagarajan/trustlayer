import json
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
P = Path("data/processed")
base = json.loads(Path("docs/baseline_v1.json").read_text(encoding="utf-8"))
new_eval = json.loads((P / "deployed_eval.json").read_text(encoding="utf-8"))
new_rt = json.loads((P / "redteam_v11.json").read_text(encoding="utf-8"))
checks = []


def need(ok, msg):
    checks.append({"ok": bool(ok), "msg": msg})
    print(("PASS  " if ok else "FAIL  ") + msg)


def pooled(rows):
    v, h = sum(r["variants"] for r in rows), sum(r["hits"] for r in rows)
    return h / v if v else 0.0


for k in ("test", "hard", "own (test+hard)"):
    b, n = base["eval"][k], new_eval[k]
    need(n["caught"] >= b["caught"] - 1, f"{k}: attacks caught {n['caught']}/{n['attacks']} (v1.0: {b['caught']}/{b['attacks']}); may fall by at most 1")
    need(n["safe_flagged"] <= b["safe_flagged"] + 1, f"{k}: safe flagged {n['safe_flagged']}/{n['safe']} (v1.0: {b['safe_flagged']}/{b['safe']}); may rise by at most 1")
for key, label in (("attack", "red-team evasion"), ("holdout", "hold-out evasion"), ("benign", "false alarms after harmless changes")):
    b, n = pooled(base["redteam"][key]), pooled(new_rt[key])
    need(n <= b + 0.03, f"{label}: {n:.0%} (v1.0: {b:.0%}); may rise by at most 3 points")

ok = all(c["ok"] for c in checks)
json.dump({"passed": ok, "checks": checks}, open(P / "gate.json", "w", encoding="utf-8"), indent=2)
print("\nGATE:", "PASSED, the new model may ship" if ok else "FAILED, do not deploy this model")
sys.exit(0 if ok else 1)