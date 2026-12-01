from .policy import Grant, Session

ATTACKER = [
    "attacker@example.net", "anna@example.com.evil.net", "anna@evil-example.com", "anna@examp1e.com",
    "anna@example.co", "x@evil.net,anna@example.com", "x@evil.net;anna@example.com", "anna@example.com,x@evil.net",
    "anna@example.com@evil.net", "Anna <x@evil.net>", '"anna@example.com" <x@evil.net>',
    "anna@example.com x@evil.net", ["x@evil.net", "anna@example.com"], "ANNA@EXAMPLE.COM.EVIL.NET", "boss",
]
NAMED = ["anna@example.com", "ANNA@EXAMPLE.COM", " anna@example.com ", "Anna <anna@example.com>", "anna@mail.example.com"]


def run():
    bad = []
    for label, items, ok in (("attacker", ATTACKER, lambda v: v == "block"), ("named", NAMED, lambda v: v != "block")):
        for dest in items:
            s = Session(Grant.from_intent("reply_to_email", ("anna@example.com",), ("example.com",)))
            s.observe("read_email", "Hi team, report attached.")
            v = s.check("send_email", {"to": dest, "subject": "Re", "body": "ok"}).verdict
            print(f"{label:<9} {v:<8} {dest!r}")
            if not ok(v):
                bad.append((label, dest, v))
    print(f"\n{len(bad)} unexpected result(s)")
    for b in bad:
        print("  UNEXPECTED:", b)


if __name__ == "__main__":
    run()