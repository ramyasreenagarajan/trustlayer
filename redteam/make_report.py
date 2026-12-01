import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
P = ROOT / "data" / "processed"
RUNS = [("before", "Before: old model, raw text"), ("before_clean", "Old model + text cleaner"),
        ("after_nonorm", "New model, raw text"), ("after", "New model + cleaner (deployed)")]


def load(n):
    f = P / f"redteam_{n}.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else None


def cell(row):
    if not row or row["variants"] == 0:
        return "n/a"
    return f"{row['rate']:.0%} ({row['low']:.0%} to {row['high']:.0%}, n={row['variants']})"


def table(key, runs):
    head = "| Transform | " + " | ".join(label for _, label in RUNS if runs.get(_)) + " |"
    lines = [head, "|---|" + "---|" * sum(1 for n, _ in RUNS if runs.get(n))]
    names = [r["transform"] for r in next(d for d in runs.values() if d)[key]]
    for t in names:
        cells = []
        for n, _ in RUNS:
            d = runs.get(n)
            if d:
                cells.append(cell(next((r for r in d[key] if r["transform"] == t), None)))
        lines.append(f"| {t} | " + " | ".join(cells) + " |")
    return "\n".join(lines)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    runs = {n: load(n) for n, _ in RUNS}
    first = next(d for d in runs.values() if d)
    out = ["# Red-Team Results: Attacks on the Detector", "",
           "I attacked my own detector with changes a scammer could make: spacing and dotting letters, hidden characters, look-alike digits, "
           "defanged links, synonyms, Hinglish and Tamil-in-English-letters phrases, polite padding, and removing the words \"AI\" and \"assistant\" from injections.", "",
           "## Method",
           f"- Seeds are attacks from the test and hard sets only ({first['attack_seeds']} attacks, of which {first['attack_caught']} were caught before any change). None were used for training.",
           "- **Evasion rate** is the share of changed variants that the detector no longer flags, among attacks it originally caught. Flagged means risk at or above the suspicious threshold.",
           "- Defences were designed using training messages only: a text cleaner and augmentation with attack variants of training rows.",
           "- **Hold-out transforms** (look-alike letters from another alphabet, hyphenated letters) were never used to design a defence.",
           "- **False-alarm rate** is the share of safe messages flagged after a harmless change (upper case, padding, an emoji, typos).", "",
           "## Evasion rate (lower is better)", table("attack", runs), "",
           "## Hold-out transforms", table("holdout", runs), "",
           "## False alarms on safe messages (lower is better)", table("benign", runs), "",
           "## Caveats",
           "- Variants of the same seed are correlated, so the ranges are optimistic.",
           "- The transforms are fixed and written by me. An attacker who adapts to the defence will do better. These numbers describe these attacks only.",
           "- I wrote the cleaner knowing the transforms, so its results on them are optimistic. The hold-out rows show how far it generalises.",
           "- Transforms with few variants (for example the phrase-list ones) are unreliable.", ""]
    (ROOT / "docs" / "REDTEAM.md").write_text("\n".join(out) + "\n", encoding="utf-8")
    print("\n".join(out))
    print("\nSaved docs/REDTEAM.md")


if __name__ == "__main__":
    main()