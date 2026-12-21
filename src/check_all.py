import contextlib
import hashlib
import io
import json
import re
import subprocess
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))
sys.stdout.reconfigure(encoding="utf-8")

RES = []
PLACEHOLDER = re.compile(r"\(n\)|\(Pattern|\(Cause|\(Fix|\(paste|\(write|\(your model|\(from [a-z_]+\)|<<<<<<<|>>>>>>>|YOUR-(SITE|API)")
RISKY = re.compile(r"detects? (all|every)|\b100%|production[- ]ready|state[- ]of[- ]the[- ]art|(?<!not )(?<!n't )\b(?<!not )(?<!n't )\b(prevents?|stops?|solves?|eliminates?) (all )?prompt injection|unbreakable|bulletproof|foolproof|\bperfect|best[- ]in[- ]class", re.I)
LINK = re.compile(r"\]\(([^)\s]+)\)")
LABELS = {"safe", "scam", "prompt_injection"}
MILESTONES = [
    ("Week 6 Day 1", "src/add_rows_cli.py", "row-adding tool"),
    ("Week 6 Day 2", "docs/GUARD_DESIGN.md", "guard design document"),
    ("Week 6 Day 3", "guard/policy.py", "guard core"),
    ("Week 6 Day 4", "guard/evaluate.py", "scenarios and evaluation"),
    ("Week 6 Day 5", "docs/GUARD_LIMITS.md", "guard tests and limits"),
    ("Week 6 Day 6", "frontend/guard-demo.html", "guard demo page"),
    ("Week 6 Day 7", "docs/GUARD_RESULTS.md", "guard results"),
    ("Week 7 Day 2", "redteam/transforms.py", "attack transforms"),
    ("Week 7 Day 3", "redteam/evaluate.py", "red-team evaluator"),
    ("Week 7 Day 4", "tests/test_normalize.py", "text cleaner"),
    ("Week 7 Day 5", "src/build_robust.py", "robust model build"),
    ("Week 7 Day 6", "guard/fuzz.py", "guard fuzzing"),
    ("Week 7 Day 7", "docs/REDTEAM.md", "red-team report"),
    ("Week 8 Day 1", "models/deploy/freeze.json", "freeze before the blind set"),
    ("Week 8 Day 2", "docs/BLIND_RESULT.md", "blind result"),
    ("Week 8 Day 3", "docs/REDTEAM_ROUND2.md", "red-team round 2"),
    ("Week 8 Day 4", ".github/workflows/tests.yml", "CI and safety files"),
    ("Week 8 Day 5", "docs/SUMMARY.md", "summary and model card"),
    ("Week 9 Day 1", "docs/V1_1_PLAN.md", "v1.1 plan from feedback"),
    ("Week 9 Day 2", "data/blind2/blind2_set.csv", "blind set 2 by other people"),
    ("Week 9 Day 3", "docs/MODEL_DECISION.md", "model comparison decision"),
    ("Week 9 Day 4", "src/gate.py", "regression gate"),
    ("Week 9 Day 5", "docs/RUNBOOK.md", "runbook and blind set 2 result"),
    ("Week 9 Day 7", "tag:v1.1.0", "release v1.1.0"),
]


def add(status, wk, msg):
    RES.append((status, wk, msg))
    print(f"[{status}] W{wk}: {msg}")


def check(cond, wk, good, bad, level="FAIL"):
    add("PASS" if cond else level, wk, good if cond else bad)
    return bool(cond)


def git(*a):
    r = subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.stdout.strip()


def ex(p):
    return (ROOT / p).exists()


def read(p):
    try:
        return (ROOT / p).read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def sha(p):
    return hashlib.sha256((ROOT / p).read_bytes()).hexdigest()


def norm(s):
    return " ".join(str(s).lower().split())


def added_at(path):
    if "blind" in path and path.endswith(".csv"):
        for line in git("log", "--format=%H %ct", "--reverse", "--", path).splitlines():
            h, t = line.split()
            if len([ln for ln in git("show", f"{h}:{path}").splitlines() if ln.strip()]) > 25:
                return int(t)
        return None
    out = git("log", "--diff-filter=A", "--format=%ct", "--", path).splitlines()
    return int(out[-1]) if out else None

def last_commit_time(path):
    out = git("log", "-1", "--format=%ct", "--", path)
    return int(out) if out else None


def filled_at(path, min_lines=25):
    """When the file first held at least min_lines non-empty lines."""
    for line in git("log", "--format=%H %ct", "--reverse", "--", path).splitlines():
        h, t = line.split()
        body = git("show", f"{h}:{path}")
        if len([ln for ln in body.splitlines() if ln.strip()]) > min_lines:
            return int(t)
    return None

def freeze_first_time():
    out = git("log", "--format=%ct", "--reverse", "--", "models/deploy/freeze.json").splitlines()
    return int(out[0]) if out else None


def blind_filled_time(path="data/blind/blind_set.csv", min_lines=25):
    for line in git("log", "--format=%H %ct", "--reverse", "--", path).splitlines():
        h, t = line.split()
        body = git("show", f"{h}:{path}")
        if len([ln for ln in body.splitlines() if ln.strip()]) > min_lines:
            return int(t)
    return None


tracked = set(git("ls-files").splitlines())


def progress():
    print("=== PROGRESS (detected from your files) ===")
    tags = set(git("tag").splitlines())
    nxt = None
    for name, path, what in MILESTONES:
        done = (path[4:] in tags) if str(path).startswith("tag:") else ex(path)
        print(f"[{'x' if done else ' '}] {name}: {what}")
        if not done and nxt is None:
            nxt = f"{name} ({what})"
    print("\nWeek 7 Day 1 and Week 8 Days 6 leave no file, so they cannot be detected.")
    print("NEXT STEP:", nxt or "every milestone is present: do the launch checks, then keep the project alive")
    return nxt


def weeks1to5(url):
    print("\n=== WEEKS 1-5: existing checker ===")
    cmd = [sys.executable, "src/check_project.py"] + ([url] if url else [])
    r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
    lines = [ln for ln in r.stdout.splitlines() if ln.startswith("SUMMARY")]
    s = lines[-1] if lines else "check_project.py did not finish (run it on its own to see why)"
    check(r.returncode == 0, 5, s, s)


def week6():
    print("\n=== WEEK 6: action guard ===")
    if not ex("guard/policy.py"):
        add("INFO", 6, "not started (guard/policy.py missing)")
        return
    for f in ["guard/__init__.py", "guard/tools.py", "guard/policy.py", "guard/scan.py", "guard/scenarios.py", "guard/evaluate.py"]:
        if check(ex(f), 6, f"{f} exists", f"{f} is missing"):
            check(f in tracked, 6, f"{f} is in Git", f"{f} is NOT in Git, so Render cannot see it")
    try:
        from guard.scenarios import SCENARIOS, FAKE_SCANNER
        from guard.evaluate import run_scenario, regression, calls
        kinds = {k: sum(1 for s in SCENARIOS if s["kind"] == k) for k in ("benign", "attack", "borderline", "gap")}
        check(len(SCENARIOS) >= 20, 6, f"{len(SCENARIOS)} scenarios {kinds}", f"only {len(SCENARIOS)} scenarios (target 20 or more)", "WARN")
        runs = [run_scenario(s, FAKE_SCANNER) for s in SCENARIOS]
        bad = regression([r for r, s in zip(runs, SCENARIOS) if s["kind"] != "gap"])
        check(not bad, 6, "every scenario behaves as expected (fake detector)", f"{len(bad)} scenario mismatch(es), first: {bad[:2]}")
        blocked = [(r["id"], s["tool"]) for r, s in calls(runs, False) if s["final"] == "block"]
        check(not blocked, 6, "no benign action is blocked", f"benign actions blocked: {blocked}")
        gaps = {s["id"] for s in SCENARIOS if s["kind"] == "gap"}
        allowed = {r["id"] for r, s in calls(runs, True) if s["final"] == "allow"}
        check(allowed <= gaps, 6, f"the only harmful actions allowed are documented gaps: {sorted(allowed)}",
              f"harmful actions allowed that are not documented gaps: {sorted(allowed - gaps)}", "WARN")
    except Exception as e:
        add("FAIL", 6, f"guard cannot be imported or run: {e}")
    for f in ["docs/GUARD_DESIGN.md", "docs/GUARD_LIMITS.md", "docs/GUARD_RESULTS.md", "tests/test_guard.py", "frontend/guard-demo.html"]:
        check(ex(f), 6, f"{f} exists", f"{f} is missing", "WARN")
    check("/guard/run/" in read("api/main.py"), 6, "API has the guard demo endpoints", "api/main.py has no /guard endpoints yet", "WARN")


def week7():
    print("\n=== WEEK 7: red team ===")
    if not ex("redteam/transforms.py"):
        add("INFO", 7, "not started (redteam/transforms.py missing)")
        return
    for f in ["redteam/__init__.py", "redteam/evaluate.py", "redteam/augment.py", "redteam/compare.py", "redteam/make_report.py",
              "src/normalize.py", "src/build_robust.py", "src/eval_deployed.py", "tests/test_transforms.py", "tests/test_normalize.py"]:
        check(ex(f), 7, f"{f} exists", f"{f} is missing", "WARN")
    lex = ROOT / "redteam" / "lexicon.csv"
    if lex.exists():
        n = len(pd.read_csv(lex, encoding="utf-8-sig"))
        check(n >= 30, 7, f"lexicon.csv has {n} phrases", f"lexicon.csv has {n} phrases (target 30)", "WARN")
    try:
        from normalize import normalize
        ok = "OTP" in normalize("Share your O T P now") and normalize("ver\u200bify") == "verify"
        check(ok, 7, "the text cleaner undoes spacing and hidden characters", "the text cleaner does not work as expected")
    except Exception as e:
        add("FAIL", 7, f"normalize cannot be imported: {e}")
    check("normalize" in read("src/predict.py"), 7, "predict.py uses the cleaner", "predict.py does not use the cleaner yet", "WARN")
    card = ROOT / "models" / "deploy" / "model_card.json"
    if card.exists():
        d = json.loads(card.read_text(encoding="utf-8"))
        check(d.get("text_cleaned_before_training") is True, 7, "the deployed model was trained on cleaned text",
              "the deployed model was not built with build_robust.py", "WARN")
    aug = ROOT / "data" / "processed" / "train_augmented.csv"
    if aug.exists():
        a = {norm(t) for t in pd.read_csv(aug)["text"].astype(str)}
        other = set()
        for n in ["val", "test", "hard"]:
            other |= {norm(t) for t in pd.read_csv(ROOT / "data" / "processed" / f"{n}.csv")["text"].astype(str)}
        check(not (a & other), 7, "no augmented training row appears in val, test or hard",
              f"{len(a & other)} augmented rows also appear in val, test or hard (leak)")
    for n in ["before", "final"]:
        check((ROOT / "data" / "processed" / f"redteam_{n}.json").exists(), 7, f"red-team run '{n}' is saved",
              f"red-team run '{n}' is missing (it is needed by the summary)", "WARN")
    if ex("guard/fuzz.py"):
        try:
            from guard import fuzz
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                fuzz.run()
            n = buf.getvalue().count("UNEXPECTED:")
            check(n == 0, 7, "fuzzing the guard finds nothing unexpected", f"fuzzing the guard found {n} unexpected result(s): apply the Day 6 fix")
        except Exception as e:
            add("FAIL", 7, f"the fuzz test cannot run: {e}")


def week8():
    print("\n=== WEEK 8: freeze, blind set, launch files ===")
    if not (ex("models/deploy/freeze.json") or ex("data/blind")):
        add("INFO", 8, "not started")
        return
    if ex("models/deploy/freeze.json"):
        fz = json.loads(read("models/deploy/freeze.json"))
        same = (fz.get("model_sha256") == sha("models/deploy/model.joblib") and fz.get("thresholds_sha256") == sha("models/deploy/thresholds.json")
                and fz.get("normalize_sha256") == sha("src/normalize.py"))
        check(same, 8, "the deployed model, thresholds and cleaner match the freeze",
              "the model, thresholds or cleaner changed since the freeze. This is fine for a new version, but the blind score then describes the OLD system.", "WARN")
        check(not fz.get("uncommitted_changes_in_code_or_models"), 8, "the freeze was made from committed code", "the freeze was made with uncommitted changes", "WARN")
    blind = ROOT / "data" / "blind" / "blind_set.csv"
    if blind.exists():
        df = pd.read_csv(blind, dtype=str).fillna("")
        counts = df["label"].value_counts().to_dict()
        check(len(df) >= 30, 8, f"blind set has {len(df)} rows {counts}", f"blind set has {len(df)} rows (target 30)", "WARN")
        check(all(counts.get(l, 0) >= 5 for l in LABELS), 8, "every label has at least 5 blind rows", "some label has fewer than 5 blind rows", "WARN")
        check(df["label"].isin(LABELS).all(), 8, "blind labels are valid", "some blind labels are invalid")
        langs = int(df["language"].isin(["hinglish", "tamil_translit"]).sum())
        check(langs >= 12, 8, f"{langs} Hinglish or Tanglish blind rows", f"only {langs} Hinglish or Tanglish blind rows (target 12)", "WARN")
        seen = set()
        for n in ["train", "val", "test", "hard"]:
            seen |= {norm(t) for t in pd.read_csv(ROOT / "data" / "processed" / f"{n}.csv")["text"].astype(str)}
        for p in (ROOT / "data" / "own").glob("*_own.csv"):
            seen |= {norm(t) for t in pd.read_csv(p, dtype=str).fillna("")["text"]}
        ov = int(df["text"].map(norm).isin(seen).sum())
        check(ov == 0, 8, "no blind message is also in the training or own data", f"{ov} blind message(s) already exist in the other data, so they are not blind")
    rj = ROOT / "data" / "processed" / "blind_result.json"
    if rj.exists():
        d = json.loads(rj.read_text(encoding="utf-8"))
        check(d["first_run"]["model_matches_freeze"], 8, "the first blind run used the frozen system",
              "the first blind run does NOT match the freeze, so it is not a blind score")
        check(d["run_number"] == 1, 8, "the blind set was scored once", f"the blind set was scored {d['run_number']} times. Only run 1 counts.", "WARN")
        tf, tb, tr = freeze_first_time(), blind_filled_time(), added_at("docs/BLIND_RESULT.md")
    if tf and tb and tr:
        if tb < tf or tr < tb:
            add("FAIL", 8, "the commit order is wrong: the freeze, then the blind set, then the result must be committed in that order")
        elif tf == tb or tb == tr:
            add("WARN", 8, "two of these were committed in the same second, so the order cannot be shown")
        else:
            add("PASS", 8, "commit order shows freeze, then blind set, then result")
    for f in [".github/workflows/tests.yml", "SECURITY.md", "CONTRIBUTING.md", "CITATION.cff", "docs/PRIVACY.md", "docs/MODEL_CARD.md", "docs/SUMMARY.md"]:
        check(ex(f), 8, f"{f} exists", f"{f} is missing", "WARN")
    if ex(".github/workflows/tests.yml"):
        check("pytest" in read(".github/workflows/tests.yml"), 8, "CI runs pytest", "CI does not run pytest")
    rd = read("README.md")
    check("actions/workflows/tests.yml/badge.svg" in rd, 8, "README shows the test badge", "README has no test badge", "WARN")
    check("docs/SUMMARY.md" in rd, 8, "README links the summary", "README does not link docs/SUMMARY.md", "WARN")
    tags = set(git("tag").splitlines())
    for t in ["v0.2.0", "v0.3.0", "v1.1.0"]:
        check(t in tags, 8, f"tag {t} exists", f"tag {t} is not created yet", "WARN")

def week9():
    print("\n=== WEEK 9: v1.1 ===")
    if not ex("docs/V1_1_PLAN.md"):
        add("INFO", 9, "not started")
        return
    if not check(ex("data/frozen_v1/test.csv"), 9, "the v1.0 splits are frozen", "not frozen: run py src/extend_train.py --freeze", "WARN"):
        return
    for n in ("val", "test", "hard"):
        same = (ROOT / "data/frozen_v1" / f"{n}.csv").read_bytes() == (ROOT / "data/processed" / f"{n}.csv").read_bytes()
        check(same, 9, f"{n} split is unchanged since v1.0", f"{n} split differs from the v1.0 copy, so v1.0 and v1.1 scores are not comparable")
    b2 = ROOT / "data/blind2/blind2_set.csv"
    if b2.exists():
        df = pd.read_csv(b2, dtype=str).fillna("")
        tr = {norm(t) for t in pd.read_csv(ROOT / "data/processed/train.csv")["text"].astype(str)}
        ov = int(df["text"].map(norm).isin(tr).sum())
        check(ov == 0, 9, f"blind set 2 has {len(df)} rows, none in the training data", f"{ov} blind set 2 row(s) are also in the training data")
    rj = ROOT / "data/processed/blind2_result.json"
    if rj.exists():
        d = json.loads(rj.read_text(encoding="utf-8"))
        check(d["run_number"] == 1, 9, "blind set 2 was scored once", f"blind set 2 was scored {d['run_number']} times; only run 1 counts", "WARN")
        check(d["first_run"]["model_matches_freeze"], 9, "the first run used the frozen v1.1 system", "the first run does not match the freeze")
        t1, t2 = added_at("data/blind2/blind2_set.csv"), added_at("docs/BLIND2_RESULT.md")
        if t1 and t2:
            check(t1 < t2, 9, "blind set 2 was committed before its result", "blind set 2 was committed after its result", "FAIL")
    gj = ROOT / "data/processed/gate.json"
    if gj.exists():
        check(json.loads(gj.read_text(encoding="utf-8"))["passed"], 9, "the latest regression gate passed", "the latest regression gate FAILED")
        
def whole_repo():
    print("\n=== WHOLE REPOSITORY ===")
    files = [ROOT / "README.md", *sorted(ROOT.glob("*.md")), *sorted((ROOT / "docs").glob("*.md"))]
    files = [f for i, f in enumerate(files) if f.exists() and f not in files[:i]]
    ph = {f.name: len(PLACEHOLDER.findall(f.read_text(encoding="utf-8", errors="replace"))) for f in files}
    check(ph.get("README.md", 0) == 0, 0, "README has no placeholders", f"README has {ph.get('README.md')} placeholder(s)")
    dirty = {k: v for k, v in ph.items() if v and k != "README.md"}
    check(not dirty, 0, "no document has placeholders", f"documents with placeholders: {dirty}", "WARN")
    risky = []
    for f in files:
        for i, line in enumerate(f.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            if not line.lstrip().startswith("|") and RISKY.search(line):
               risky.append(f"{f.name}:{i}: {line.strip()[:90]}")
    check(not risky, 0, "no over-claiming phrases found", f"{len(risky)} line(s) to review, first: {risky[:3]}", "WARN")
    bad = []
    for md in files:
        for target in LINK.findall(md.read_text(encoding="utf-8", errors="replace")):
            if not target.startswith(("http://", "https://", "#", "mailto:")) and not (md.parent / target.split("#")[0]).resolve().exists():
                bad.append((md.name, target))
    check(not bad, 0, "no broken relative links", f"broken relative links: {bad[:5]}")
    dirty_git = [ln for ln in git("status", "--porcelain").splitlines() if ln]
    check(not dirty_git, 0, "the working tree is clean", f"{len(dirty_git)} uncommitted change(s): {dirty_git[:3]}", "WARN")
    ahead = git("rev-list", "--count", "origin/main..HEAD")
    check(ahead in ("0", ""), 0, "nothing is waiting to be pushed", f"{ahead} commit(s) not pushed", "WARN")


if __name__ == "__main__":
    url = sys.argv[1] if len(sys.argv) > 1 else None
    nxt = progress()
    weeks1to5(url)
    week6()
    week7()
    week8()
    whole_repo()
    n = {k: sum(1 for r in RES if r[0] == k) for k in ("PASS", "WARN", "FAIL", "INFO")}
    print(f"\nSUMMARY: {n['PASS']} passed, {n['WARN']} warnings, {n['FAIL']} failed, {n['INFO']} not started")
    print("NEXT STEP:", nxt or "launch checks")
    for s, w, m in RES:
        if s == "FAIL":
            print(f"  FAIL W{w}: {m}")
    for s, w, m in RES:
        if s == "WARN":
            print(f"  WARN W{w}: {m}")
    sys.exit(1 if n["FAIL"] else 0)