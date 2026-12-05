import re
import sys
from collections import Counter
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
STOP = set("the and for with you our are will your from that this have has not but all can any who their they about into more than other such also able via per use using work working team teams years year experience ability skills role job company join well new may must should including etc within across both each".split())


def words(t):
    return re.findall(r"[a-z][a-z+#.\-]{2,}", t.lower())


jd = Path(sys.argv[1]).read_text(encoding="utf-8", errors="replace")
resume = Path(sys.argv[2]).read_text(encoding="utf-8", errors="replace").lower()
proof = (Path("docs/SUMMARY.md").read_text(encoding="utf-8") + Path("README.md").read_text(encoding="utf-8")).lower()
cnt = Counter(w for w in words(jd) if w not in STOP)
print(f"{'term':<22}{'in JD':>6}  {'resume':<7} project docs")
for w, n in cnt.most_common(30):
    print(f"{w:<22}{n:>6}  {'yes' if w in resume else 'NO':<7} {'yes' if w in proof else '-'}")