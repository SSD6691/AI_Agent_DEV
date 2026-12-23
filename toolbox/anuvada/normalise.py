"""
toolbox/anuvada/normalise.py

Layer 0 of the rules-first translator: cleans a text the same way every time before anything else looks at it,
and says what it changed. Nothing here guesses words - it only fixes the way letters are typed.

What is cleaned (each change is reported, so the visitor can see it):
  - Unicode NFC, so "क" + "़" and "क़", or a vowel sign typed in two pieces, compare as equal.
  - Invisible characters that break matching: zero-width spaces, BOMs, soft hyphens; a zero-width joiner or
    non-joiner is kept only between two letters of an Indian script (where it changes how a conjunct is drawn).
  - Danda typed as Latin bars after an Indian letter: "|" -> "।" and "||" -> "॥".
  - Several spaces or tabs in a row -> one space (line breaks are kept).
  - Look-alike digits: Latin "0" between Bengali/Assamese letters stays, but the Bengali zero "০" typed among
    Latin digits becomes "0" (the two look the same).

match_key(text) is a stricter form used only to look texts up (the phrase book, the cache): it also drops
punctuation, dandas, verse numbers and spaces, writes a nasal consonant + virama before a consonant as the
anusvara, and chandrabindu as anusvara, so "सत्यमेव जयते ॥" and "सत्यमेवजयते" find the same entry.
"""

import re
import unicodedata

INDIC_LETTER = r"\u0900-\u0DFF\u1C50-\u1C7F\uABC0-\uABFF"      # Devanagari ... Sinhala, Ol Chiki, Meetei Mayek
_INVISIBLE = re.compile("[\u200B\u2060\uFEFF\u00AD]")
_JOINERS = re.compile(f"(?<![{INDIC_LETTER}])[\u200C\u200D]|[\u200C\u200D](?![{INDIC_LETTER}])")
_DOUBLE_BAR = re.compile(f"(?<=[{INDIC_LETTER}])\\s*\\|\\|")
_SINGLE_BAR = re.compile(f"(?<=[{INDIC_LETTER}])\\s*\\|(?!\\|)")
_SPACES = re.compile(r"[ \t\u00A0]{2,}")
_BENGALI_ZERO = re.compile(r"(?<=[0-9])\u09E6|\u09E6(?=[0-9])")
_NASALS = "ङञणनम"                                             # class nasals of Devanagari
_KEY_DROP = re.compile(r"[\s\u0964\u0965\u0970\u0966-\u096F0-9.,;:!?'\"“”‘’()\[\]{}\-–—|/\\*_~`ऽ]+")


def normalise(text):
    """
    Clean a text the same way every time and list what was changed.

    Inputs:
        text (str): Any text.

    Returns:
        dict: {"text": the cleaned text, "changes": [plain-English descriptions], "changed": bool}.
    """
    original = "" if text is None else str(text)
    changes = []
    value = unicodedata.normalize("NFC", original)
    if value != original:
        changes.append("letters typed in pieces were joined (Unicode NFC)")
    cleaned = _INVISIBLE.sub("", value)
    cleaned = _JOINERS.sub("", cleaned)
    if cleaned != value:
        changes.append("invisible characters were removed")
    value = cleaned
    cleaned = _SINGLE_BAR.sub("।", _DOUBLE_BAR.sub("॥", value))
    if cleaned != value:
        changes.append("'|' and '||' after Indian letters were written as । and ॥")
    value = cleaned
    cleaned = _BENGALI_ZERO.sub("0", value)
    if cleaned != value:
        changes.append("the Bengali zero ০ among Latin digits was written as 0")
    value = cleaned
    cleaned = _SPACES.sub(" ", value)
    if cleaned != value:
        changes.append("repeated spaces were made single")
    value = cleaned
    return {"text": value, "changes": changes, "changed": value != original}


def match_key(text):
    """
    A strict form of a text for looking it up: no spaces, punctuation, dandas or verse numbers, nasals unified.

    Inputs:
        text (str): Any text.

    Returns:
        str: The key ("" for a text with no letters). Latin letters are lower-cased.
    """
    value = normalise(text)["text"].casefold()
    value = value.replace("\u0901", "\u0902")                     # chandrabindu -> anusvara
    value = re.sub(f"[{_NASALS}]\u094D(?=[\u0915-\u0939])", "\u0902", value)   # ङ्ग -> ंग, न्त -> ंत ...
    value = value.replace("\u200C", "").replace("\u200D", "")
    return _KEY_DROP.sub("", value)
