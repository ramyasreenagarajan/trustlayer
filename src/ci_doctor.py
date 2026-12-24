import subprocess
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")


def git(*a):
    r = subprocess.run(["git", *a], capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.stdout.strip(), r.returncode


def size(ref, path):
    out, rc = git("cat-file", "-s", f"{ref}:{path}")
    return int(out) if rc == 0 and out.isdigit() else None


git("fetch", "--quiet")
ahead, _ = git("rev-list", "--count", "origin/main..HEAD")
behind, _ = git("rev-list", "--count", "HEAD..origin/main")
print("CHECK 1: are my commits on GitHub?")
print(f"   commits not pushed: {ahead} | commits on GitHub that I do not have: {behind}")

print("\nCHECK 2: file sizes in bytes (under 100 means the file is empty)")
for p in ["Dockerfile", ".dockerignore", ".github/workflows/tests.yml", "requirements-api.txt", "models/deploy/model.joblib"]:
    disk = Path(p).stat().st_size if Path(p).exists() else None
    print(f"   {p:<30} on disk {disk} | committed here {size('HEAD', p)} | on GitHub {size('origin/main', p)}")

print("\nCHECK 3: the workflow file")
wf = Path(".github/workflows/tests.yml")
if wf.exists():
    t = wf.read_text(encoding="utf-8")
    print("   has a tab character (breaks YAML):", "\t" in t, "| has a test job:", "test:" in t, "| has a docker job:", "docker:" in t)
else:
    print("   MISSING")

print("\nCHECK 4: important files changed but not committed")
out, _ = git("status", "--short", "--", "Dockerfile", ".dockerignore", ".github", "models", "src", "api", "guard", "tests")
print(out or "   none")

print("\nCHECK 5: does GitHub have the same model file as my computer?")
a, _ = git("hash-object", "models/deploy/model.joblib")
b, _ = git("rev-parse", "origin/main:models/deploy/model.joblib")
print("   same" if a == b else "   DIFFERENT: CI tests an older model than the one on your computer")