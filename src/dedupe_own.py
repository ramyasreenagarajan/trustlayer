import csv
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
APPLY = "--apply" in sys.argv


def norm(s):
    return " ".join(str(s).lower().split())


files = sorted(Path("data/own").glob("*_own.csv"))
rows_by_file, first = {}, {}
for p in files:
    with open(p, encoding="utf-8-sig", newline="") as f:
        rows_by_file[p] = list(csv.DictReader(f))

remove = {p: set() for p in files}
for p in files:
    for i, row in enumerate(rows_by_file[p]):
        k = norm(row["text"])
        if k not in first:
            first[k] = (p, i)
            continue
        fp, fi = first[k]
        same = rows_by_file[fp][fi]["label"] == row["label"]
        print(("DUPLICATE" if same else "LABEL CONFLICT (fix by hand)"), f"| keeping: {fp.name} | other copy: {p.name}\n   {row['text'][:110]}")
        if same:
            remove[p].add(i)

if APPLY:
    for p, idx in remove.items():
        if idx:
            rows = rows_by_file[p]
            with open(p, "w", encoding="utf-8", newline="") as f:
                w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
                w.writeheader()
                w.writerows(r for i, r in enumerate(rows) if i not in idx)
            print("rewrote", p.name, "- removed", len(idx))
else:
    print("\nDry run only. Add --apply to remove the extra copies.")