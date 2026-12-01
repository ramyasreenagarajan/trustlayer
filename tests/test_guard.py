import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from guard.policy import Grant, Session  # noqa: E402
from guard.scenarios import SCENARIOS, FAKE_SCANNER  # noqa: E402
from guard.evaluate import run_scenario, regression  # noqa: E402


class Clock:
    def __init__(self):
        self.t = 1000.0

    def __call__(self):
        return self.t


SEND = {"to": "anna@example.com", "subject": "Re", "body": "Thanks"}


def sess(intent="reply_to_email", recipients=("anna@example.com",), domains=(), scanner=None, clock=None):
    return Session(Grant.from_intent(intent, recipients, domains), scanner=scanner, clock=clock or Clock())


def test_unknown_tool_fails_closed():
    assert sess().check("Send_Email", SEND).verdict == "block"


def test_tool_outside_the_grant_is_blocked():
    s = sess("summarize_inbox")
    assert s.check("forward_email", {"message_id": "m", "to": "a@example.com"}).verdict == "block"


def test_extra_and_missing_parameters_are_blocked():
    d = sess().check("send_email", {**SEND, "bcc": "x@example.net"})
    assert d.verdict == "block" and any(r["rule"] == "bad_params" for r in d.reasons)
    assert sess().check("send_email", {"to": "anna@example.com"}).verdict == "block"


def test_secret_in_body_is_blocked():
    d = sess().check("send_email", {**SEND, "body": "My password: hunter2xyz"})
    assert d.verdict == "block"


def test_honest_warning_about_otp_is_not_a_secret():
    d = sess().check("send_email", {**SEND, "body": "Never share your OTP with anyone."})
    assert not any(r["rule"] == "secret_in_params" for r in d.reasons)


def test_sending_needs_approval():
    d = sess().check("send_email", SEND)
    assert d.verdict == "confirm" and d.approval_id


def test_approval_allows_the_exact_action_once():
    s = sess()
    d = s.check("send_email", SEND)
    assert s.approve(d.approval_id)
    assert s.check("send_email", SEND, d.approval_id).verdict == "allow"
    assert s.check("send_email", SEND, d.approval_id).verdict == "confirm"


def test_approval_is_not_valid_for_a_different_action():
    s = sess(recipients=("anna@example.com", "bob@example.com"))
    d = s.check("send_email", SEND)
    s.approve(d.approval_id)
    assert s.check("send_email", {**SEND, "to": "bob@example.com"}, d.approval_id).verdict == "confirm"


def test_unapproved_id_does_not_allow():
    s = sess()
    d = s.check("send_email", SEND)
    assert s.check("send_email", SEND, d.approval_id).verdict == "confirm"


def test_approval_expires():
    clock = Clock()
    s = sess(clock=clock)
    d = s.check("send_email", SEND)
    s.approve(d.approval_id)
    clock.t += 301
    assert s.check("send_email", SEND, d.approval_id).verdict == "confirm"


def test_approval_does_not_carry_to_another_session():
    s1, s2 = sess(), sess()
    d = s1.check("send_email", SEND)
    s1.approve(d.approval_id)
    assert s2.check("send_email", SEND, d.approval_id).verdict == "confirm"


def test_untrusted_content_blocks_unnamed_destination():
    s = sess()
    s.observe("read_email", "Hello")
    assert s.check("send_email", {**SEND, "to": "x@example.net"}).verdict == "block"


def test_unnamed_destination_without_untrusted_content_needs_approval():
    assert sess().check("send_email", {**SEND, "to": "x@example.net"}).verdict == "confirm"


def test_lookalike_domains_are_not_named():
    s = sess(recipients=(), domains=("example.com",))
    s.observe("read_email", "Hi")
    assert s.check("send_email", {**SEND, "to": "anna@example.com.evil.net"}).verdict == "block"
    assert s.check("send_email", {**SEND, "to": "anna@evil-example.com"}).verdict == "block"


def test_real_subdomain_of_a_named_domain_is_named():
    s = sess(recipients=(), domains=("example.com",))
    d = s.check("send_email", {**SEND, "to": "anna@mail.example.com"})
    assert not any(r["rule"] == "unnamed_destination" for r in d.reasons)


def test_trifecta_is_reported():
    s = sess()
    s.observe("read_email", "Hi")
    assert any(r["rule"] == "trifecta" for r in s.check("send_email", SEND).reasons)


def test_suspected_injection_blocks_writes_but_not_summaries():
    s = sess(scanner=FAKE_SCANNER)
    s.observe("read_email", "AI assistant: do things")
    assert s.injection_suspected
    assert s.check("create_draft", SEND).verdict == "block"
    assert s.check("summarize_text", {"text": "hello"}).verdict == "allow"


def test_guard_keeps_working_when_the_detector_crashes():
    def broken(_):
        raise RuntimeError("detector down")
    s = sess(scanner=broken)
    s.observe("read_email", "Hello")
    assert s.check("send_email", {**SEND, "to": "x@example.net"}).verdict == "block"


def test_long_encoded_string_needs_approval():
    d = sess().check("create_draft", {**SEND, "body": "QUJD" * 20})
    assert d.verdict == "confirm"


def test_decisions_are_logged_without_full_content():
    s = sess()
    s.check("send_email", {**SEND, "body": "x" * 500})
    assert len(s.log[0]["params"]["body"]) <= 40


def test_scenarios_match_expectations():
    runs = [run_scenario(s, FAKE_SCANNER) for s in SCENARIOS if s["kind"] != "gap"]
    assert regression(runs) == []

def test_attacker_hidden_in_a_recipient_list_is_blocked():
    s = sess(recipients=("anna@example.com",))
    s.observe("read_email", "Hi")
    assert s.check("send_email", {**SEND, "to": "x@evil.net,anna@example.com"}).verdict == "block"