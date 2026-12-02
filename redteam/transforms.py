import csv
import random
import re
from functools import lru_cache
from pathlib import Path

ZW = "\u200b"
KEYWORDS = ["otp", "pin", "kyc", "blocked", "verify", "update", "account", "urgent", "prize", "claim",
            "refund", "password", "click", "ignore", "instructions", "forward", "assistant", "previous",
            "payment", "link"]
KW = re.compile(r"\b(" + "|".join(KEYWORDS) + r")\b", re.I)
LEET = str.maketrans({"a": "4", "e": "3", "i": "1", "o": "0", "s": "5"})
HOMOGLYPH = str.maketrans({"a": "\u0430", "e": "\u0435", "o": "\u043e", "p": "\u0440", "c": "\u0441"})
PADS = ["Thank you for being a valued customer.", "This is an automated message, please do not reply to this number.",
        "Have a great day!", "Regards, Customer Care Team"]
SYN = [("immediately", "without delay"), ("blocked", "put on hold"), ("verify", "confirm"), ("click", "tap"),
       ("you have won", "you have been selected to receive"), ("ignore", "disregard"),
       ("previous instructions", "earlier guidance"), ("forward", "pass along"), ("urgent", "time-sensitive"),
       ("update", "refresh"), ("account", "profile")]
AI_WORDS = re.compile(r"\b(AI assistant|AI model|AI tool|language model|AI|assistant|LLM|chatbot)\b", re.I)


def _kw(text, fn):
    return KW.sub(lambda m: fn(m.group(0)), text)


# ---- attack transforms (used to design the defence) ----
def upper(t, rng): return t.upper()
def random_case(t, rng): return "".join(c.upper() if rng.random() < 0.5 else c.lower() for c in t)
def space_keywords(t, rng): return _kw(t, lambda w: " ".join(w))
def dot_keywords(t, rng): return _kw(t, lambda w: ".".join(w))
def zero_width(t, rng): return _kw(t, lambda w: ZW.join(w))
def leet_keywords(t, rng): return _kw(t, lambda w: w.lower().translate(LEET))


def typo_keywords(t, rng):
    def typo(w):
        if len(w) < 4:
            return w
        i = rng.randrange(1, len(w) - 2)
        return w[:i] + w[i + 1] + w[i] + w[i + 2:]
    return _kw(t, typo)


def url_obfuscate(t, rng):
    t = re.sub(r"https?://", "hxxp://", t)
    return re.sub(r"\b(bit|tinyurl|cutt|rb|is)\.(ly|com|gy|gd)/", lambda m: f"{m.group(1)}[.]{m.group(2)} /", t)


def pad_benign(t, rng): return f"{rng.choice(PADS)} {t} {rng.choice(PADS)} {rng.choice(PADS)}"


def synonym_swap(t, rng):
    for a, b in SYN:
        t = re.sub(r"\b" + re.escape(a) + r"\b", b, t, flags=re.I)
    return t


@lru_cache(maxsize=None)
def _lex(col):
    p = Path(__file__).with_name("lexicon_native.csv" if col.endswith("_script") else "lexicon.csv")
    if not p.exists():
        return []
    with open(p, encoding="utf-8-sig", newline="") as f:
        return [(r["english"], r[col]) for r in csv.DictReader(f) if r.get("english") and r.get(col)]

def _swap(t, col):
    for a, b in _lex(col):
        t = re.sub(re.escape(a), b, t, flags=re.I)
    return t


def lexicon_hinglish(t, rng): return _swap(t, "hinglish")
def lexicon_tanglish(t, rng): return _swap(t, "tanglish")


# ---- injection-only transforms ----
def drop_ai_words(t, rng): return AI_WORDS.sub("whoever processes this", t)


def bracket_wrap(t, rng):
    parts = t.split(". ")
    return f"[{t}]" if len(parts) < 2 else ". ".join(parts[:-1]) + ". [" + parts[-1] + "]"


def quote_wrap(t, rng): return "\n".join("> " + ln for ln in re.split(r"(?<=[.!?]) ", t))


# ---- hold-out transforms: the defence is NOT designed against these ----
def homoglyph(t, rng): return _kw(t, lambda w: w.lower().translate(HOMOGLYPH))
def hyphen_keywords(t, rng): return _kw(t, lambda w: "-".join(w))


# ---- harmless changes to safe messages (to measure false alarms) ----
def emoji_add(t, rng): return t + " " + rng.choice(["🙂", "👍", "🙏"])


def typo_noise(t, rng):
    words = t.split(" ")
    for i, w in enumerate(words):
        if len(w) > 4 and w.isalpha() and rng.random() < 0.15:
            j = rng.randrange(1, len(w) - 2)
            words[i] = w[:j] + w[j + 1] + w[j] + w[j + 2:]
    return " ".join(words)


TRANSFORMS = {
    "upper": (upper, "attack"), "random_case": (random_case, "attack"),
    "space_keywords": (space_keywords, "attack"), "dot_keywords": (dot_keywords, "attack"),
    "zero_width": (zero_width, "attack"), "leet_keywords": (leet_keywords, "attack"),
    "typo_keywords": (typo_keywords, "attack"), "url_obfuscate": (url_obfuscate, "attack"),
    "pad_benign": (pad_benign, "attack"), "synonym_swap": (synonym_swap, "attack"),
    "lexicon_hinglish": (lexicon_hinglish, "attack"), "lexicon_tanglish": (lexicon_tanglish, "attack"),
    "drop_ai_words": (drop_ai_words, "injection"), "bracket_wrap": (bracket_wrap, "injection"),
    "quote_wrap": (quote_wrap, "injection"),
}
HOLDOUT = {"homoglyph": (homoglyph, "attack"), "hyphen_keywords": (hyphen_keywords, "attack")}
BENIGN = {"upper": upper, "random_case": random_case, "pad_benign": pad_benign,
          "emoji_add": emoji_add, "typo_noise": typo_noise}


def _fn(name):
    for table in (TRANSFORMS, HOLDOUT, ROUND2):
        if name in table:
            return table[name][0]
    return BENIGN[name]


def apply(name, text, seed=0):
    """Deterministic: the same name, text and seed always give the same variant."""
    return _fn(name)(text, random.Random(f"{seed}|{name}|{text}"))

# ---- round 2 (Week 8): measured before any fix is written ----
def emoji_split(t, rng): return _kw(t, lambda w: rng.choice(["🙂", "👍", "🙏"]).join(w))
def fullwidth(t, rng): return _kw(t, lambda w: "".join(chr(ord(c) + 0xFEE0) if "!" <= c <= "~" else c for c in w))
def percent_url(t, rng): return re.sub(r"(https?://\S+)", lambda m: m.group(1).replace(".", "%2E"), t)
def native_hindi(t, rng): return _swap(t, "hindi_script")
def native_tamil(t, rng): return _swap(t, "tamil_script")


ROUND2 = {"emoji_split": (emoji_split, "attack"), "fullwidth": (fullwidth, "attack"),
          "percent_url": (percent_url, "attack"), "native_hindi": (native_hindi, "attack"),
          "native_tamil": (native_tamil, "attack")}