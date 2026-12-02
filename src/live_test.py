import json
import statistics
import sys
import time
import urllib.error
import urllib.request

BASE = sys.argv[1].rstrip("/")
MSG = "Dear customer, your SBI account will be blocked today. Update KYC immediately: bit.ly/sbi-kyc-upd"


def call(path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, headers={"Content-Type": "application/json"})
    t = time.time()
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            r.read()
            return r.status, time.time() - t
    except urllib.error.HTTPError as e:
        return e.code, time.time() - t
    except Exception as e:
        return "error: " + str(e)[:50], time.time() - t


if "--first" in sys.argv:
    s, t = call("/health")
    print(f"first /health after idle: {s} in {t:.1f}s")
    s, t = call("/analyze", {"message": MSG})
    print(f"first /analyze: {s} in {t:.1f}s")
    sys.exit()

call("/health")
lat = []
for i in range(12):
    s, t = call("/analyze", {"message": MSG})
    lat.append(t)
    print(f"{i + 1:>2}: {s} {t * 1000:.0f} ms")
    time.sleep(4)
print(f"median {statistics.median(lat) * 1000:.0f} ms | slowest {max(lat) * 1000:.0f} ms")

for name, body, want in [("too short", {"message": "ab"}, 422), ("too long", {"message": "x" * 2001}, 422),
                         ("huge body", {"message": "x" * 20000}, 413), ("bad language", {"message": MSG, "lang": "xx"}, 422),
                         ("missing message", {}, 422)]:
    s, _ = call("/analyze", body)
    print(("OK  " if s == want else "BAD ") + f"{name}: got {s}, expected {want}")

print("\nBurst of 30 quick requests: the rate limit should answer 429 after about 20.")
codes = [call("/analyze", {"message": MSG})[0] for _ in range(30)]
print({c: codes.count(c) for c in sorted(set(codes), key=str)})