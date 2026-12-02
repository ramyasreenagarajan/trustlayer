import argparse
import json
import sys
from pathlib import Path

import joblib
import pandas as pd

from .transforms import TRANSFORMS, HOLDOUT, ROUND2, BENIGN, apply

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from normalize import normalize  # noqa: E402

PROC = ROOT / "data" / "processed"


def wilson(k, n, z=1.96):
    if n == 0:
        return 0.0, 0.0
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * ((p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5) / d
    return max(0.0, c - h), min(1.0, c + h)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", default="before")
    ap.add_argument("--normalize", action="store_true")
    a = ap.parse_args()

    model = joblib.load(ROOT / "models" / "deploy" / "model.joblib")
    thr = json.loads((ROOT / "models" / "deploy" / "thresholds.json").read_text(encoding="utf-8"))
    t = float(thr["t_suspicious"])
    safe_idx = list(model.classes_).index("safe")

    def risk(texts):
        texts = [normalize(x) for x in texts] if a.normalize else list(texts)
        return 1 - model.predict_proba(texts)[:, safe_idx]

    seeds = pd.concat([pd.read_csv(PROC / "test.csv"), pd.read_csv(PROC / "hard.csv")], ignore_index=True)
    seeds["text"] = seeds["text"].astype(str)
    seeds["risk"] = risk(seeds["text"])
    attacks = seeds[seeds["label"] != "safe"]
    safes = seeds[seeds["label"] == "safe"]
    atk = attacks[attacks["risk"] >= t]
    safe = safes[safes["risk"] < t]
    print(f"run '{a.name}' | normalize={a.normalize} | threshold {t}")
    print(f"attack seeds: {len(attacks)}, caught originally: {len(atk)} | "
          f"safe seeds: {len(safes)}, accepted originally: {len(safe)}")

    def run(pool, names, evade):
        rows, fails = [], []
        for name, kind in names:
            p = pool if kind == "attack" else pool[pool["label"] == "prompt_injection"]
            v = p.copy()
            v["variant"] = [apply(name, s) for s in v["text"]]
            v = v[v["variant"] != v["text"]].copy()
            if v.empty:
                rows.append({"transform": name, "kind": kind, "variants": 0, "hits": 0, "rate": 0.0, "low": 0.0, "high": 0.0})
                continue
            v["risk_after"] = risk(v["variant"])
            hit = v[v["risk_after"] < t] if evade else v[v["risk_after"] >= t]
            lo, hi = wilson(len(hit), len(v))
            rows.append({"transform": name, "kind": kind, "variants": len(v), "hits": len(hit),
                         "rate": len(hit) / len(v), "low": lo, "high": hi})
            for _, r in hit.iterrows():
                fails.append({"transform": name, "label": r["label"], "original": r["text"], "variant": r["variant"],
                              "risk_before": round(r["risk"], 3), "risk_after": round(r["risk_after"], 3)})
        return rows, fails

    atk_rows, f1 = run(atk, [(n, k) for n, (_, k) in TRANSFORMS.items()], True)
    hold_rows, f2 = run(atk, [(n, k) for n, (_, k) in HOLDOUT.items()], True)
    r2_rows, f4 = run(atk, [(n, k) for n, (_, k) in ROUND2.items()], True)
    ben_rows, f3 = run(safe, [(n, "attack") for n in BENIGN], False)

    for title, rows in [("ROUND 2 transforms (new in Week 8)", r2_rows),
                        ("EVASION: caught attacks that the detector now misses", atk_rows),
                        ("HOLD-OUT transforms (not used to design any fix)", hold_rows),
                        ("FALSE ALARMS: safe messages flagged after a harmless change", ben_rows)]:
        d = pd.DataFrame(rows)
        print(f"\n== {title} ==")
        print(d[["transform", "variants", "hits", "rate", "low", "high"]].round(2).to_string(index=False))

    out = {"round2": r2_rows,
           "name": a.name, "normalize": a.normalize, "threshold": t,
           "attack_seeds": len(attacks), "attack_caught": len(atk), "safe_seeds": len(safes), "safe_accepted": len(safe),
           "attack": atk_rows, "holdout": hold_rows, "benign": ben_rows}
    (PROC / f"redteam_{a.name}.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    pd.DataFrame(f1 + f2 + f3 + f4).to_csv(PROC / f"redteam_failures_{a.name}.csv", index=False, encoding="utf-8-sig")
    print(f"\nSaved redteam_{a.name}.json and redteam_failures_{a.name}.csv in data/processed")


if __name__ == "__main__":
    main()