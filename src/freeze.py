import datetime
import hashlib
import json
import subprocess
from pathlib import Path


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def git(*a):
    return subprocess.run(["git", *a], capture_output=True, text=True).stdout.strip()


dirty = bool(git("status", "--porcelain", "--", "models", "src", "redteam", "guard"))
info = {"frozen_on": datetime.datetime.now().isoformat(timespec="seconds"),
        "git_commit": git("rev-parse", "HEAD"),
        "uncommitted_changes_in_code_or_models": dirty,
        "model_sha256": sha("models/deploy/model.joblib"),
        "thresholds_sha256": sha("models/deploy/thresholds.json"),
        "normalize_sha256": sha("src/normalize.py"),
        "note": "The blind set was written and first scored after this freeze."}
Path("models/deploy/freeze.json").write_text(json.dumps(info, indent=2), encoding="utf-8")
print(json.dumps(info, indent=2))
if dirty:
    print("\nWARNING: commit your code and model changes first, then run this again.")