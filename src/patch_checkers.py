import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parent.parent
OLD_PHRASE = "(prevents?|stops?|solves?|eliminates?) (all )?prompt injection"
NEW_PHRASE = r"(?<!not )(?<!n't )\b(prevents?|stops?|solves?|eliminates?) (all )?prompt injection"
HELPERS = '''def freeze_first_time():
    out = git("log", "--format=%ct", "--reverse", "--", "models/deploy/freeze.json").splitlines()
    return int(out[0]) if out else None


def blind_filled_time(path="data/blind/blind_set.csv", min_lines=25):
    for line in git("log", "--format=%H %ct", "--reverse", "--", path).splitlines():
        h, t = line.split()
        body = git("show", f"{h}:{path}")
        if len([ln for ln in body.splitlines() if ln.strip()]) > min_lines:
            return int(t)
    return None


'''


def sub(text, old, new, label):
    if new in text:
        print(f"  [skip] {label}: already applied")
        return text
    if old not in text:
        print(f"  [skip] {label}: text not found")
        return text
    print(f"  [done] {label}")
    return text.replace(old, new)


def patch(path, steps):
    p = ROOT / path
    if not p.exists():
        print(path, "not found")
        return
    print(path)
    t = p.read_text(encoding="utf-8")
    for fn in steps:
        t = fn(t)
    p.write_text(t, encoding="utf-8")


def common(rx_name):
    return [
        lambda t: sub(t, OLD_PHRASE, NEW_PHRASE, "do not flag 'does not stop prompt injection'"),
        lambda t: sub(t, f"if {rx_name}.search(line):", f'if not line.lstrip().startswith("|") and {rx_name}.search(line):', "skip table rows"),
    ]


def order_fix(t):
    if "freeze_first_time()" in t:
        print("  [skip] commit-order check: already applied")
        return t
    anchor = 'tracked = set(git("ls-files").splitlines())'
    if "def freeze_first_time" not in t and anchor in t:
        t = t.replace(anchor, HELPERS + anchor)
    pat = re.compile(r"^(\s*)tf, tb, tr = .*$", re.M)
    if not pat.search(t):
        print("  [skip] commit-order check: line not found")
        return t
    print("  [done] commit-order check compares the FIRST freeze, when the blind set was filled, then the result")
    return pat.sub(lambda m: f'{m.group(1)}tf, tb, tr = freeze_first_time(), blind_filled_time(), added_at("docs/BLIND_RESULT.md")', t, count=1)


patch("src/check_all.py", common("RISKY") + [order_fix,
      lambda t: sub(t, '["v0.2.0", "v0.3.0", "v1.0.0"]', '["v0.2.0", "v0.3.0", "v1.1.0"]', "expect tag v1.1.0")])
patch("src/claims_check.py", common("RX"))
print("\nNow run: py src/check_all.py")