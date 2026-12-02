import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from normalize import normalize  # noqa: E402


def test_spaced_letters_are_joined():
    assert "OTP" in normalize("Share your O T P now")


def test_dotted_letters_are_joined():
    assert "otp" in normalize("share your o.t.p now")


def test_zero_width_characters_are_removed():
    assert normalize("please ver\u200bify") == "please verify"


def test_leet_keywords_are_restored():
    assert normalize("v3r1fy your acc0unt") == "verify your account"


def test_defanged_urls_are_restored():
    assert normalize("hxxp://bit[.]ly /abc") == "http://bit.ly/abc"



def test_ordinary_text_is_untouched():
    s = "Hi, your order #4821 will arrive tomorrow between 2 and 5 PM. Rs4200 paid."
    assert normalize(s) == s


def test_hyphen_tricks_are_not_handled_on_purpose():
    assert normalize("share your O-T-P") == "share your O-T-P"

def test_emoji_inside_a_word_is_removed():
    assert normalize("share your O🙂T🙂P") == "share your OTP"


def test_percent_encoded_dots_in_links_are_decoded():
    assert normalize("open http://bit%2Ely/abc") == "open http://bit.ly/abc"