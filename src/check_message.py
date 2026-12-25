import sys

from predict import analyze, explain_text

sys.stdout.reconfigure(encoding="utf-8")


def show(text):
    r = analyze(text)
    print("\n" + "=" * 60)
    print(f"Verdict: {r['verdict']}   Risk score: {r['score']} of 100 (a ranking signal, not a probability)")
    print(explain_text(r))
    if r.get("cleaned"):
        print("Note: hidden characters or spacing tricks were removed before checking.")
    if r["influential_words"]:
        print("Words that raised the risk:", ", ".join(w["word"] for w in r["influential_words"]))
    print("What to do:")
    for a in r["advice"]:
        print("  -", a)
    print(r["disclaimer"])


if len(sys.argv) > 1:
    show(" ".join(sys.argv[1:]))
else:
    print("Paste a one-line message and press Enter. Type q to quit. Nothing leaves your computer.")
    while True:
        t = input("\nMessage > ").strip()
        if t.lower() in ("q", "quit", "exit"):
            break
        if len(t) >= 3:
            show(t)