import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

INJECTION_SIGNS = {"override", "addresses_ai", "hidden_text", "data_request", "roleplay"}


def default_scanner(text):
    """True if the TrustLayer detector or its rules think the text is instructions aimed at an AI."""
    from predict import analyze
    r = analyze(text)
    strong = {s["id"] for s in r["signs"] if s["strength"] == "strong"}
    return r["verdict"] == "Prompt injection" or bool(strong & INJECTION_SIGNS)