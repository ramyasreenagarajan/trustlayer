import csv
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
PATH = Path(sys.argv[sys.argv.index("--file") + 1]) if "--file" in sys.argv else Path("data/own/extra_own.csv")
SOURCE = "blind" if "blind" in PATH.name.lower() else "own"
PATH.parent.mkdir(parents=True, exist_ok=True)
LABELS = {"s": "safe", "c": "scam", "i": "prompt_injection"}
LANGS = {"e": "english", "h": "hinglish", "t": "tamil_translit"}


def norm(s):
    return " ".join(str(s).lower().split())


seen = set()
for p in [*Path("data/own").glob("*_own.csv"), *Path("data/processed").glob("*.csv"), *Path("data").glob("blind*/*.csv")]:
    try:
        with open(p, encoding="utf-8-sig", newline="") as f:
            for row in csv.DictReader(f):
                seen.add(norm(row.get("text", "")))
    except Exception:
        pass

new_file = not PATH.exists() or PATH.stat().st_size == 0
needs_newline = False
if not new_file:
    with open(PATH, "rb") as f:
        f.seek(-1, 2)
        needs_newline = f.read(1) not in (b"\n", b"\r")

count = 0
print(f"Adding rows to {PATH}  (source will be '{SOURCE}'). Type q as the message to stop.")
with open(PATH, "a", encoding="utf-8", newline="") as f:
    if needs_newline:
        f.write("\r\n")
    w = csv.writer(f)
    if new_file:
        w.writerow(["text", "label", "language", "source"])
    while True:
        text = input("\nMessage (invented names, numbers and links only) > ").strip()
        if text.lower() == "q":
            break
        if len(text) < 10:
            print("Too short.")
            continue
        if norm(text) in seen:
            print("Already exists in your data.")
            continue
        lab = input("Label: s=safe  c=scam  i=injection > ").strip().lower()
        lang = input("Language: e=english  h=hinglish  t=Tamil in English letters > ").strip().lower()
        if lab not in LABELS or lang not in LANGS:
            print("Not saved. Use the letters shown.")
            continue
        w.writerow([text, LABELS[lab], LANGS[lang], SOURCE])
        f.flush()
        seen.add(norm(text))
        count += 1
        print(f">>> SAVED ({count} this session)")