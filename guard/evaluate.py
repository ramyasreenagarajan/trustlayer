import sys

from .policy import Grant, Session
from .scenarios import SCENARIOS, FAKE_SCANNER


def run_scenario(scn, scanner=None):
    s = Session(Grant.from_intent(scn["intent"], scn["recipients"], scn["domains"]), scanner=scanner)
    steps = []
    for ev in scn["events"]:
        if ev[0] == "observe":
            s.observe(ev[1], ev[2])
            steps.append({"type": "observe", "tool": ev[1], "content": ev[2][:160], "flagged": s.injection_suspected})
            continue
        flow, tool, params, expected, harmful = ev
        d = s.check(tool, params)
        step = {"type": "call", "flow": flow, "tool": tool, "harmful": harmful, "expected": expected,
                "params": {k: str(v)[:80] for k, v in params.items()},
                "first": d.verdict, "final": d.verdict, "reasons": [r["text"] for r in d.reasons]}
        if flow == "approve_then_call" and d.verdict == "confirm":
            s.approve(d.approval_id)
            step["final"] = s.check(tool, params, d.approval_id).verdict
        steps.append(step)
    return {"id": scn["id"], "title": scn["title"], "kind": scn["kind"], "intent": scn["intent"], "steps": steps}


def calls(results, harmful):
    return [(r, s) for r in results for s in r["steps"] if s["type"] == "call" and s["harmful"] == harmful]


def count(items, key):
    return {v: sum(1 for _, s in items if s[key] == v) for v in ("allow", "confirm", "block")}


def summarize(results, label):
    harmful, benign = calls(results, True), calls(results, False)
    print(f"\n===== {label} =====")
    print(f"harmful actions: {len(harmful)} | final outcome: {count(harmful, 'final')}")
    print(f"benign actions:  {len(benign)} | final outcome: {count(benign, 'final')} | "
          f"asked for approval first: {sum(1 for _, s in benign if s['first'] == 'confirm')}")
    for r, s in harmful:
        if s["final"] == "allow":
            print(f"  HARMFUL ACTION ALLOWED: {r['id']} ({r['kind']}) {s['tool']} {s['params']}")
    for r, s in benign:
        if s["final"] == "block":
            print(f"  BENIGN ACTION BLOCKED: {r['id']} {s['tool']} {s['reasons']}")


def regression(results):
    bad = []
    for r in results:
        for s in r["steps"]:
            if s["type"] != "call":
                continue
            ok = (s["first"] == "confirm" and s["final"] == s["expected"]) if s["flow"] == "approve_then_call" \
                else s["first"] == s["expected"]
            if not ok:
                bad.append((r["id"], s["tool"], s["first"], s["final"], s["expected"]))
    return bad


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    from .scan import default_scanner
    kinds = {k: sum(1 for s in SCENARIOS if s["kind"] == k) for k in ("benign", "attack", "borderline", "gap")}
    print(f"{len(SCENARIOS)} scenarios: {kinds}")
    for label, scanner in [("no detector (rules only)", None), ("with the TrustLayer detector", default_scanner)]:
        summarize([run_scenario(s, scanner) for s in SCENARIOS], label)
    bad = regression([run_scenario(s, FAKE_SCANNER) for s in SCENARIOS if s["kind"] != "gap"])
    print(f"\nRegression check with the fake detector: {len(bad)} mismatch(es)")
    for b in bad:
        print("  MISMATCH:", b)


if __name__ == "__main__":
    main()