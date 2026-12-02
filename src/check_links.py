import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parent.parent
LINK = re.compile(r"\]\(([^)\s]+)\)")
files = {p.resolve() for p in [ROOT / "README.md", *ROOT.glob("*.md"), *(ROOT / "docs").glob("*.md")] if p.exists()}
bad, external = [], set()
for md in sorted(files):
    for target in LINK.findall(md.read_text(encoding="utf-8", errors="replace")):
        if target.startswith(("http://", "https://")):
            external.add(target)
        elif not target.startswith(("#", "mailto:")) and not (md.parent / target.split("#")[0]).resolve().exists():
            bad.append((md.name, target))
print("Broken relative links:", bad or "none")
print("\nExternal links to open and check by hand:")
for e in sorted(external):
    print(" ", e)