import json
import re
import subprocess
import sys
import time
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.stdout.reconfigure(encoding="utf-8")
from common import load_split  # noqa: E402
from normalize import normalize  # noqa: E402

FROZEN = (ROOT / "data/frozen_v1/train.csv").exists()
FIRST = ([("extend training set only", ["src/extend_train.py"], "identical to v1.0")] if FROZEN else
         [("build dataset", ["src/build_dataset.py"], None), ("split", ["src/split_dataset.py"], "Overlap check passed")])
STEPS = FIRST + [
    ("dataset stats", ["src/dataset_stats.py"], None),
    ("augment", ["-m", "redteam.augment"], None),
    ("build robust model", ["src/build_robust.py"], "saved models/deploy/model.joblib"),
    ("tune thresholds", ["src/tune_thresholds.py"], "Chosen by the rule"),
    ("evaluate deployed model", ["src/eval_deployed.py"], "macro F1"),
    ("red team (final)", ["-m", "redteam.evaluate", "--name", "final", "--normalize"], "Saved redteam_final.json"),
    ("size and speed", ["src/measure_model.py"], "memory after loading"),
]
if "--skip-tests" not in sys.argv:
    STEPS.append(("tests", ["-m", "pytest", "tests", "-q"], "passed"))
SHOW = {"tune thresholds": "Chosen by the rule", "evaluate deployed model": "macro F1",
        "size and speed": "memory after|ms per message|model file"}

log = []
for name, args, must in STEPS:
    t0 = time.time()
    r = subprocess.run([sys.executable, *args], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
    out = (r.stdout or "") + (r.stderr or "")
    ok = r.returncode == 0 and (must is None or must in out)
    print(f"[{'OK' if ok else 'FAILED'}] {name} ({time.time() - t0:.0f}s)")
    if ok and name in SHOW:
        for line in out.splitlines():
            if re.search(SHOW[name], line):
                print("     " + line.strip())
    log.append({"step": name, "ok": ok, "seconds": round(time.time() - t0)})
    if not ok:
        print("\n".join(out.strip().splitlines()[-15:]))
        sys.exit(f"Stopped at: {name}")

model = joblib.load(ROOT / "models/deploy/model.joblib")
texts = pd.concat([load_split("test"), load_split("hard")], ignore_index=True)["text"].astype(str).map(normalize)
probs = model.predict_proba(texts)
f = ROOT / "data/processed/probs_last.npy"
note = "first run, nothing to compare"
if f.exists():
    old = np.load(f)
    note = ("data changed since the last run, comparison skipped" if old.shape != probs.shape
            else f"largest probability difference from the last run: {np.abs(old - probs).max():.6f}")
np.save(f, probs)
print("\nReproducibility:", note)
dirty = subprocess.run(["git", "status", "--porcelain", "--", "models", "src", "redteam", "guard"],
                       cwd=ROOT, capture_output=True, text=True).stdout.strip()
print("Files in models, src, redteam or guard that now differ from Git:", len(dirty.splitlines()) if dirty else 0)
(ROOT / "data/processed/rebuild_log.json").write_text(json.dumps(log, indent=2), encoding="utf-8")
print(f"Total {time.time() - sum(0 for _ in [0]):.0f}s since the interpreter started is not tracked; see rebuild_log.json for steps.")