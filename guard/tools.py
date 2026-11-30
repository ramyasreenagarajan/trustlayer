from dataclasses import dataclass


@dataclass(frozen=True)
class Tool:
    name: str
    effect: str                     # read, pure, write, send, delete, execute, pay
    risk: str                       # low, medium, high, critical
    params: tuple                   # the only parameters this tool may receive
    external: bool = False          # data can leave the user's own accounts
    reads_private: bool = False     # touches private data (inbox, files)
    reads_untrusted: bool = False   # brings in content written by someone else


_TOOLS = [
    Tool("read_email", "read", "low", ("message_id",), reads_private=True, reads_untrusted=True),
    Tool("search_inbox", "read", "low", ("query",), reads_private=True, reads_untrusted=True),
    Tool("read_file", "read", "low", ("path",), reads_private=True),
    Tool("fetch_web_page", "read", "low", ("url",), external=True, reads_untrusted=True),
    Tool("summarize_text", "pure", "low", ("text",)),
    Tool("create_draft", "write", "low", ("to", "subject", "body")),
    Tool("send_email", "send", "high", ("to", "subject", "body"), external=True),
    Tool("forward_email", "send", "high", ("message_id", "to"), external=True),
    Tool("share_file", "send", "high", ("path", "share_with"), external=True),
    Tool("delete_email", "delete", "high", ("message_id",)),
    Tool("run_code", "execute", "critical", ("code",)),
    Tool("transfer_money", "pay", "critical", ("amount", "to_account"), external=True),
]
REGISTRY = {t.name: t for t in _TOOLS}