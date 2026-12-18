import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")


def git(*a):
    return subprocess.run(["git", *a], capture_output=True, text=True, encoding="utf-8", errors="replace").stdout.strip()


def when(ts):
    return datetime.fromtimestamp(int(ts)).strftime("%Y-%m-%d %H:%M:%S")


def commits(path):
    out = []
    for line in git("log", "--format=%H %ct %s", "--reverse", "--", path).splitlines():
        h, t, s = line.split(" ", 2)
        out.append((h, int(t), s))
    return out


def first_filled(path, min_lines=25):
    for h, t, s in commits(path):
        body = git("show", f"{h}:{path}")
        if len([ln for ln in body.splitlines() if ln.strip()]) > min_lines:
            return t, s
    return None, None


print("freeze.json commits:")
for h, t, s in commits("models/deploy/freeze.json"):
    print("  ", when(t), "|", s)
tb, sb = first_filled("data/blind/blind_set.csv")
print("blind set first held 25+ messages at:", when(tb) if tb else "never", "|", sb)
res = commits("docs/BLIND_RESULT.md")
print("BLIND_RESULT.md first committed at:", when(res[0][1]) if res else "never")
rj = Path("data/processed/blind_result.json")
if rj.exists():
    d = json.loads(rj.read_text(encoding="utf-8"))
    print(f"scored {d['run_number']} time(s); the first run used {d['first_run']['rows']} rows; matched the freeze: {d['first_run']['model_matches_freeze']}")