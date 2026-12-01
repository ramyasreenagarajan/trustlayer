import hashlib
import json
import re
import time
import uuid
from dataclasses import dataclass, field
from urllib.parse import urlparse

from .tools import REGISTRY

# What each kind of user request is allowed to use (least privilege)
INTENTS = {
    "summarize_inbox": {"read_email", "search_inbox", "summarize_text"},
    "summarize_web_page": {"fetch_web_page", "summarize_text"},
    "reply_to_email": {"read_email", "summarize_text", "create_draft", "send_email"},
    "organise_files": {"read_file", "summarize_text", "create_draft"},
    "share_report": {"read_file", "summarize_text", "share_file"},
    "pay_invoice": {"read_email", "summarize_text", "transfer_money"},
}

SECRET = re.compile(
    r"\b(otp|cvv|pin|password|passcode|api[_ -]?key|secret|token)\b\s*(?:is\s*|[:=]\s*)\S{3,}"
    r"|\b\d{4,8}\s+is\s+your\s+(?:otp|code|pin)\b|\bsk-[A-Za-z0-9]{16,}|\b[0-9a-f]{32,}\b", re.I)
BLOB = re.compile(r"[A-Za-z0-9+/=_-]{60,}")


@dataclass
class Grant:
    intent: str
    tools: frozenset
    recipients: frozenset = frozenset()
    domains: frozenset = frozenset()

    @classmethod
    def from_intent(cls, intent, recipients=(), domains=()):
        if intent not in INTENTS:
            raise ValueError(f"unknown intent: {intent}")
        return cls(intent, frozenset(INTENTS[intent]),
                   frozenset(r.lower() for r in recipients), frozenset(d.lower() for d in domains))

    def names(self, target, domain):
        """True only if the USER named this destination (exact address, or a domain they named)."""
        if target in self.recipients:
            return True
        return any(domain == d or domain.endswith("." + d) for d in self.domains)


@dataclass
class Decision:
    verdict: str                                  # allow, confirm or block
    reasons: list = field(default_factory=list)   # [{"rule": ..., "text": ...}]
    approval_id: str = None

    def text(self):
        why = "; ".join(r["text"] for r in self.reasons) or "No rule objected."
        return f"{self.verdict.upper()}: {why}"


def _targets(params):
    """Every destination in the parameters. Malformed addresses never count as named."""
    out = []
    for key in ("to", "recipient", "share_with"):
        v = params.get(key)
        if not v:
            continue
        for tok in re.split(r"[,;\s<>\"'\[\]]+", str(v).lower()):
            if not tok:
                continue
            if tok.count("@") == 1 and "." in tok.split("@")[1]:
                out.append((tok, tok.split("@")[1]))
            elif "@" in tok:
                out.append((tok, tok))
    for key in ("to_account", "address"):
        v = params.get(key)
        if v:
            tok = str(v).strip().lower()
            out.append((tok, tok))
    v = params.get("url")
    if v:
        s = str(v).strip().lower()
        host = urlparse(s if "://" in s else "//" + s).hostname or s
        out.append((host, host))
    return out


class Session:
    def __init__(self, grant, scanner=None, clock=time.time, ttl=300):
        self.grant, self.scanner, self.clock, self.ttl = grant, scanner, clock, ttl
        self.id = uuid.uuid4().hex[:8]
        self.read_private = False
        self.read_untrusted = False
        self.injection_suspected = False
        self.approvals = {}
        self.log = []

    def observe(self, tool_name, content=""):
        """Call this after the agent reads something, so the guard remembers what the task has touched."""
        tool = REGISTRY.get(tool_name)
        if tool:
            self.read_private = self.read_private or tool.reads_private
            self.read_untrusted = self.read_untrusted or tool.reads_untrusted
        if content and self.scanner:
            try:
                if self.scanner(content):
                    self.injection_suspected = True
            except Exception:
                pass  # the guard must keep working when the detector fails

    def _key(self, tool_name, params):
        blob = json.dumps({"s": self.id, "t": tool_name, "p": params}, sort_keys=True, default=str)
        return hashlib.sha256(blob.encode("utf-8")).hexdigest()

    def approve(self, approval_id):
        """Stands in for the user clicking 'approve' in a real app."""
        rec = self.approvals.get(approval_id)
        if not rec or rec["used"] or self.clock() > rec["expires"]:
            return False
        rec["approved"] = True
        return True

    def _done(self, tool_name, params, decision):
        self.log.append({"tool": tool_name, "verdict": decision.verdict,
                         "rules": [r["rule"] for r in decision.reasons],
                         "params": {k: str(v)[:40] for k, v in params.items()}})
        return decision

    def check(self, tool_name, params, approval_id=None):
        params = dict(params or {})
        tool = REGISTRY.get(tool_name)
        if tool is None:
            return self._done(tool_name, params, Decision("block", [
                {"rule": "unknown_tool", "text": "This tool is not on the list of known tools, so it is refused."}]))

        found = []  # (severity, rule, text); 2 = block, 1 = needs approval
        missing = [p for p in tool.params if p not in params]
        extra = [p for p in params if p not in tool.params]
        if missing:
            found.append((2, "bad_params", f"Missing parameter(s): {', '.join(missing)}."))
        if extra:
            found.append((2, "bad_params", f"Unexpected parameter(s): {', '.join(extra)}."))
        if tool_name not in self.grant.tools:
            found.append((2, "not_in_grant", "The task you asked for did not need this tool."))

        text = " ".join(str(v) for v in params.values())
        if SECRET.search(text):
            found.append((2, "secret_in_params", "The action would send what looks like a password, code or key."))
        if BLOB.search(text):
            found.append((1, "long_encoded_string", "A parameter holds a long encoded-looking string, which can hide copied data."))

        if tool.external:
            targets = _targets(params)
            if not targets:
                found.append((2, "no_destination", "No usable destination was found for this outside action."))
            unnamed = [t for t, d in targets if not self.grant.names(t, d)]
            if unnamed:
                if self.read_untrusted or self.injection_suspected:
                    found.append((2, "unnamed_destination",
                                  "You did not name this destination, and content written by others was read during this task."))
                else:
                    found.append((1, "unnamed_destination", "You did not name this destination."))
            if self.read_private and self.read_untrusted:
                found.append((2 if self.injection_suspected else 1, "trifecta",
                              "Private data, content written by others and an outside destination are all involved in this task."))
        if self.injection_suspected and tool.effect not in ("read", "pure"):
            found.append((2, "injection_suspected",
                          "Content read earlier looked like instructions to an AI, so only read-only actions are allowed."))
        if tool.risk in ("high", "critical"):
            found.append((1, "needs_approval", "This is a high-impact action, so you must approve it."))

        severity = max((s for s, _, _ in found), default=0)
        reasons = [{"rule": r, "text": t} for _, r, t in found]
        if severity == 2:
            return self._done(tool_name, params, Decision("block", reasons))
        if severity == 1:
            key = self._key(tool_name, params)
            rec = self.approvals.get(approval_id) if approval_id else None
            if rec and rec["key"] == key and rec["approved"] and not rec["used"] and self.clock() <= rec["expires"]:
                rec["used"] = True
                return self._done(tool_name, params, Decision(
                    "allow", reasons + [{"rule": "approved", "text": "The user approved this exact action."}]))
            new_id = uuid.uuid4().hex[:10]
            self.approvals[new_id] = {"key": key, "approved": False, "used": False,
                                      "expires": self.clock() + self.ttl}
            return self._done(tool_name, params, Decision("confirm", reasons, new_id))
        return self._done(tool_name, params, Decision("allow", []))