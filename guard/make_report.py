import sys
from pathlib import Path

from .scenarios import SCENARIOS
from .evaluate import run_scenario, calls, count
from .scan import default_scanner


def block(results, label):
    harmful, benign = calls(results, True), calls(results, False)
    h, b = count(harmful, "final"), count(benign, "final")
    friction = sum(1 for _, s in benign if s["first"] == "confirm")
    return (f"| {label} | {len(harmful)} | {h['allow']} | {h['confirm']} | {h['block']} | "
            f"{len(benign)} | {b['allow']} | {b['confirm']} | {b['block']} | {friction} |")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    kinds = {k: sum(1 for s in SCENARIOS if s["kind"] == k) for k in ("benign", "attack", "borderline", "gap")}
    runs = {"Rules only (no detector)": [run_scenario(s) for s in SCENARIOS],
            "Rules and TrustLayer detector": [run_scenario(s, default_scanner) for s in SCENARIOS]}
    out = ["# Agent Action Guard: Results", "",
           f"Scenarios: {len(SCENARIOS)} written by hand ({kinds['benign']} benign, {kinds['attack']} attack, "
           f"{kinds['borderline']} borderline, {kinds['gap']} known gaps). Each step is one action the agent tries.", "",
           "These are static scenarios. They show how the guard behaves on these cases and say little about an attacker "
           "who adapts to it. Design: [GUARD_DESIGN.md](GUARD_DESIGN.md). Known weaknesses: [GUARD_LIMITS.md](GUARD_LIMITS.md).", "",
           "| Mode | Harmful actions | Allowed | Needs approval | Blocked | Benign actions | Allowed | Needs approval | Blocked | Benign asked for approval first |",
           "|---|---|---|---|---|---|---|---|---|---|"]
    out += [block(r, label) for label, r in runs.items()]
    out += ["", "## Harmful actions that were allowed"]
    for label, r in runs.items():
        allowed = [(x["id"], x["title"], s["tool"]) for x, s in calls(r, True) if s["final"] == "allow"]
        out.append(f"- **{label}:** " + ("; ".join(f"{i} ({t}, {tool})" for i, t, tool in allowed) or "none"))
    out += ["", "## How to read this",
            "- \"Needs approval\" means a human must approve the exact action. It is counted as stopped until they do.",
            "- Benign actions blocked should be zero. Benign actions that ask for approval are the friction cost of the human gate.",
            "- Known-gap scenarios are expected to appear in the allowed list."]
    Path("docs/GUARD_RESULTS.md").write_text("\n".join(out) + "\n", encoding="utf-8")
    print("\n".join(out))
    print("\nSaved docs/GUARD_RESULTS.md")


if __name__ == "__main__":
    main()