import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import f1_score
from sklearn.pipeline import make_pipeline, make_union
from sklearn.svm import LinearSVC

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from common import load_split, PROC  # noqa: E402
from normalize import normalize  # noqa: E402
from redteam.transforms import TRANSFORMS, HOLDOUT, apply  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")
LABELS = ["safe", "scam", "prompt_injection"]
train = load_split("train")
aug_path = PROC / "train_augmented.csv"
aug = pd.read_csv(aug_path) if aug_path.exists() else None
both = pd.concat([load_split("test").assign(set="test"), load_split("hard").assign(set="hard")], ignore_index=True)
both["text"] = both["text"].astype(str)
SUBSETS = {"test": both[both["set"] == "test"], "hard": both[both["set"] == "hard"],
           "own (test+hard)": both[both["source"].astype(str).str.startswith("own")]}
VARIANTS = [("A. words only", "word", False, False), ("B. words + characters", "both", False, False),
            ("C. B + text cleaner", "both", True, False), ("D. C + attack-variant data (deployed recipe)", "both", True, True)]


def build(kind, clean, use_aug):
    d = pd.concat([train, aug], ignore_index=True) if use_aug else train
    t = d["text"].astype(str)
    t = t.map(normalize) if clean else t
    w = TfidfVectorizer(ngram_range=(1, 2), min_df=2, sublinear_tf=True)
    c = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5), min_df=2, sublinear_tf=True)
    m = make_pipeline(make_union(w, c) if kind == "both" else w, LinearSVC(C=0.3, class_weight="balanced"))
    m.fit(t, d["label"])
    return lambda xs: np.array(m.predict([normalize(x) for x in xs] if clean else list(xs)))


def mf1(y, p):
    return f1_score(y, p, labels=LABELS, average="macro", zero_division=0)


def ci(y, p, n=1000):
    rng = np.random.default_rng(0)
    y, p = np.array(y), np.array(p)
    s = [mf1(y[i], p[i]) for i in (rng.integers(0, len(y), len(y)) for _ in range(n))]
    return np.percentile(s, [2.5, 97.5])


def dci(y, a, b, n=1000):
    rng = np.random.default_rng(1)
    y, a, b = np.array(y), np.array(a), np.array(b)
    s = [mf1(y[i], a[i]) - mf1(y[i], b[i]) for i in (rng.integers(0, len(y), len(y)) for _ in range(n))]
    return np.percentile(s, [2.5, 97.5])


def wilson(k, n, z=1.96):
    if n == 0:
        return 0.0, 0.0
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * ((p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5) / d
    return max(0.0, c - h), min(1.0, c + h)


def evasion(pred, table):
    atk = both[both["label"] != "safe"]
    seeds = atk[pred(atk["text"].tolist()) != "safe"]
    v = h = 0
    for name, (_, kind) in table.items():
        pool = seeds if kind == "attack" else seeds[seeds["label"] == "prompt_injection"]
        pairs = [(o, apply(name, o)) for o in pool["text"]]
        pairs = [(o, x) for o, x in pairs if o != x]
        if pairs:
            q = pred([x for _, x in pairs])
            v += len(pairs)
            h += int((q == "safe").sum())
    return h, v


def rate(h, v):
    if not v:
        return "n/a"
    lo, hi = wilson(h, v)
    return f"{h / v:.0%} ({lo:.0%} to {hi:.0%}), {h} of {v}"


preds = {}
for name, kind, clean, use_aug in VARIANTS:
    if use_aug and aug is None:
        print("skipping", name, "(run: py -m redteam.augment)")
        continue
    preds[name] = build(kind, clean, use_aug)

table, out = {}, {}
for name, pred in preds.items():
    row = {}
    for s, sub in SUBSETS.items():
        p, y = pred(sub["text"].tolist()), sub["label"].to_numpy()
        out[(name, s)] = p
        lo, hi = ci(y, p)
        att = y != "safe"
        row[s] = (f"{mf1(y, p):.2f} ({lo:.2f} to {hi:.2f}); missed {int((att & (p == 'safe')).sum())} of {int(att.sum())}; "
                  f"false alarms {int((~att & (p != 'safe')).sum())} of {int((~att).sum())}")
    row["evasion by attack transforms"] = rate(*evasion(pred, TRANSFORMS))
    row["evasion by hold-out transforms"] = rate(*evasion(pred, HOLDOUT))
    table[name] = row

cols = list(next(iter(table.values())).keys())
lines = ["| Variant | " + " | ".join(cols) + " |", "|---|" + "---|" * len(cols)]
for name, row in table.items():
    lines.append(f"| {name} | " + " | ".join(row[c] for c in cols) + " |")

pairs = [("B. words + characters", "A. words only"), ("C. B + text cleaner", "B. words + characters"),
         ("D. C + attack-variant data (deployed recipe)", "C. B + text cleaner")]
dl = ["| Step | " + " | ".join(SUBSETS) + " |", "|---|" + "---|" * len(SUBSETS)]
for new, old in pairs:
    if new in preds and old in preds:
        cells = []
        for s, sub in SUBSETS.items():
            y = sub["label"].to_numpy()
            lo, hi = dci(y, out[(new, s)], out[(old, s)])
            d = mf1(y, out[(new, s)]) - mf1(y, out[(old, s)])
            cells.append(f"{d:+.3f} ({lo:+.2f} to {hi:+.2f})")
        dl.append(f"| {new[:2]} vs {old[:2]} | " + " | ".join(cells) + " |")

md = ["# Ablation Study: What Each Part Adds", "",
      "Four versions of the detector were trained on the same training rows and scored on the same frozen rows, using plain argmax predictions (no threshold). "
      "Evasion is the share of changed attack variants that a version stops flagging, among attacks it flagged before the change.", "",
      "## Scores and evasion", *lines, "",
      "## Paired difference in macro F1 for each added part (a range that includes zero means no clear effect)", *dl, "",
      "## Caveats",
      "- The test, hard and own sets are small, so most differences are within the ranges.",
      "- Variants of one attack message are correlated, so the evasion ranges are optimistic.",
      "- I designed the cleaner and the attack variants knowing the transforms, so their effect on those transforms is optimistic. The hold-out column shows how far the effect generalises.",
      "- Own rows overlap with test and hard rows, so the subsets are not independent.", ""]
Path("docs/ABLATION.md").write_text("\n".join(md), encoding="utf-8")
print("\n".join(md))
print("\nSaved docs/ABLATION.md")