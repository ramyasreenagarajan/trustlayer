import json
import sys
from pathlib import Path

P = Path("data/processed")
out = Path("docs/baseline_v1.json")
if out.exists() and "--force" not in sys.argv:
    sys.exit("docs/baseline_v1.json already exists. It is the v1.0 reference and should not change.")
ev = json.loads((P / "deployed_eval.json").read_text(encoding="utf-8"))
rt = json.loads((P / "redteam_final.json").read_text(encoding="utf-8"))
out.write_text(json.dumps({"note": "v1.0 numbers on the frozen val, test and hard splits", "eval": ev,
                           "redteam": {k: rt[k] for k in ("attack", "holdout", "benign")}}, indent=2), encoding="utf-8")
print("saved", out)