import re
import unicodedata
from urllib.parse import unquote

ZERO_WIDTH = re.compile("[\u200b\u200c\u200d\u2060\ufeff]")
SPACED = re.compile(r"\b(?:[A-Za-z][ .]){2,}[A-Za-z]\b")
LEET = str.maketrans({"4": "a", "3": "e", "1": "i", "0": "o", "5": "s", "@": "a", "$": "s"})
TOKEN = re.compile(r"[A-Za-z0-9@$]{3,}")
VOCAB = {"otp", "pin", "kyc", "blocked", "verify", "update", "account", "urgent", "prize", "claim", "refund",
         "password", "click", "ignore", "instructions", "forward", "assistant", "previous", "payment", "link",
         "bank", "free", "offer", "reward", "call", "send", "share", "winner", "won", "card", "code"}
EMOJI_IN_WORD = re.compile(r"(?<=[A-Za-z])[\U0001F300-\U0001FAFF\u2600-\u27BF](?=[A-Za-z])")


def _deleet(m):
    w = m.group(0)
    if not (re.search(r"[A-Za-z]", w) and re.search(r"[0-9@$]", w)):
        return w
    cand = w.lower().translate(LEET)
    return cand if cand in VOCAB else w


def normalize(text):
    """Undo cheap typing tricks. Meaning-changing edits (paraphrase) are not touched."""
    t = unicodedata.normalize("NFKC", str(text))
    t = ZERO_WIDTH.sub("", t)
    t = EMOJI_IN_WORD.sub("", t)
    t = re.sub(r"\S*%[0-9A-Fa-f]{2}\S*", lambda m: unquote(m.group(0)), t)
    t = re.sub(r"\bhxxp(s?)://", lambda m: "http" + m.group(1) + "://", t, flags=re.I)
    t = t.replace("[.]", ".").replace("(.)", ".")
    t = re.sub(r"\b((?:[a-z0-9-]+\.)+[a-z]{2,}) /", r"\1/", t, flags=re.I)
    t = SPACED.sub(lambda m: re.sub(r"[ .]", "", m.group(0)), t)
    t = TOKEN.sub(_deleet, t)
    return " ".join(t.split())