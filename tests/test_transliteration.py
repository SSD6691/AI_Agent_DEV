"""
tests/test_transliteration.py

Tests for writing text in another script (toolbox/languages/transliterate.py):
  - Brahmic scripts: Devanagari -> Bengali, Assamese (ৰ), Gujarati, Odia, Tamil, Telugu, Kannada, Malayalam,
    Tirhuta, and back again unchanged
  - Punjabi spelling in Gurmukhi (no stray virama, the addak for double consonants, ੍ਰ kept)
  - romanisations: ISO 15919, IAST, ITRANS, Harvard-Kyoto and simple Latin (silent final "a" dropped for
    Hindi, kept for Sanskrit and for short words); Latin input read with a named romanisation
  - own tables: Ol Chiki (both ways, straight to Latin with ᱚ = o, nasal before k/g, the full stop ᱾), Meetei Mayek (reading it, final
    letters ꯟ ꯛ ...), Perso-Arabic the way Urdu and Sindhi are written, and back to Devanagari
  - targets given by language name (santali -> Ol Chiki, urdu -> Perso-Arabic, shahmukhi), approximate flags
    and notes, English words left alone in mixed text, clear errors (unknown target, missing romanisation
    name, too long, library missing)

How to run (from any folder):  python tests/test_transliteration.py
It needs no network and prints "FAILURES: 0" when everything passes.
"""


def _find_project_root():
    """
    Find the project folder (the one that contains assistant_5.py), so the tests run from anywhere.

    Inputs:
        None (starts from this file's folder and walks up).

    Returns:
        str: The project folder.

    Raises:
        SystemExit: If assistant_5.py cannot be found above this file.
    """
    from pathlib import Path as _Path
    for folder in _Path(__file__).resolve().parents:
        if (folder / "assistant_5.py").is_file():
            return str(folder)
    raise SystemExit("Could not find assistant_5.py above " + str(_Path(__file__).resolve()))


PROJECT_ROOT = _find_project_root()

import os
import sys
import unicodedata

sys.path.insert(0, PROJECT_ROOT)
os.chdir(PROJECT_ROOT)
from toolbox import ToolboxError
from toolbox.languages import transliterate as t

fails = 0
HELLO = "नमस्ते भारत राम"


def check(label, got, expected):
    """
    Compare a result with the expected value; print and count a failure when they differ.

    Inputs:
        label (str): name of the check, printed if it fails
        got (any): the value the code produced
        expected (any): the value it should have produced

    Returns:
        None. Adds 1 to the global failure counter on a mismatch.
    """
    global fails
    if isinstance(got, str) and isinstance(expected, str):      # ड़ can be one character or two (NFC)
        got, expected = unicodedata.normalize("NFC", got), unicodedata.normalize("NFC", expected)
    if got != expected:
        fails += 1
        print(f"FAIL {label}: got {got!r}, expected {expected!r}")


def text(value, to, **options):
    """
    Shortcut: the converted text only.

    Inputs:
        value (str):  The text.
        to (str):     The target.
        **options:    source= / language= for transliterate().

    Returns:
        str: The converted text.
    """
    return t.transliterate(value, to, **options)["text"]


def raises(label, function, *args, **kwargs):
    """
    Check that a call raises ToolboxError.

    Inputs:
        label (str):        Name of the check.
        function (callable): The function.
        *args, **kwargs:     Its arguments.

    Returns:
        str: The error message ("" when nothing was raised - then a failure is counted).
    """
    try:
        function(*args, **kwargs)
    except ToolboxError as error:
        return str(error)
    check(label, "no error", "ToolboxError")
    return ""


try:
    # ---------------- Brahmic scripts ----------------
    expected = {"bengali": "নমস্তে ভারত রাম", "assamese": "নমস্তে ভাৰত ৰাম", "gujarati": "નમસ્તે ભારત રામ",
                "odia": "ନମସ୍ତେ ଭାରତ ରାମ", "tamil": "நமஸ்தே பாரத ராம", "telugu": "నమస్తే భారత రామ",
                "kannada": "ನಮಸ್ತೇ ಭಾರತ ರಾಮ", "malayalam": "നമസ്തേ ഭാരത രാമ"}
    for target, wanted in expected.items():
        result = t.transliterate(HELLO, target)
        check(f"to {target}", result["text"], wanted)
        if target != "tamil":
            check(f"{target} back to Devanagari", text(result["text"], "devanagari"), HELLO)
    check("tirhuta round trip", text(text(HELLO, "tirhuta"), "devanagari"), HELLO)
    tamil = t.transliterate(HELLO, "tamil")
    check("tamil is approximate", (tamil["approximate"], any("aspirated" in n for n in tamil["notes"])), (True, True))
    check("bengali exact", t.transliterate(HELLO, "bengali")["approximate"], False)
    check("bengali ব is b", text("বই বাবা", "devanagari"), "बइ बाबा")
    check("assamese ৱ is w", text("ৱাৰ", "devanagari"), "वार")
    check("no hiatus colon in simple latin", text("আমি বই", "latin", language="bengali"), "ami bai")
    check("assamese to devanagari", text("অসমীয়া ৰাজ্য", "devanagari"), "असमीय\u093cा राज्य")
    check("language name as target", text(HELLO, "Kannada"), expected["kannada"])

    # ---------------- Gurmukhi spelling ----------------
    check("no stray virama", text("नमस्ते", "gurmukhi"), "ਨਮਸਤੇ")
    check("addak for double consonants", text("अज्ज", "gurmukhi"), "ਅੱਜ")
    check("joined ra kept", text("प्रेम", "gurmukhi"), "ਪ੍ਰੇਮ")
    check("punjabi -> gurmukhi", t.resolve_target("punjabi"), ("gurmukhi", "punjabi"))

    # ---------------- romanisation ----------------
    check("iast", text(HELLO, "iast"), "namaste bhārata rāma")
    check("iso", text(HELLO, "iso"), "namastē bhārata rāma")
    check("itrans", text(HELLO, "itrans"), "namaste bhArata rAma")
    check("harvard-kyoto", text(HELLO, "hk"), "namaste bhArata rAma")
    check("simple latin (hindi)", text(HELLO, "latin", language="hindi"), "namaste bharat ram")
    check("simple latin (sanskrit keeps a)", text(HELLO, "latin", language="sanskrit"), "namaste bharata rama")
    check("short words keep a", text("न कमल", "latin", language="hindi"), "na kamal")
    check("sh and ch", text("शिक्षा चाय", "latin", language="hindi"), "shiksha chay")
    check("latin read as itrans", text("namaste bhArata", "devanagari", source="itrans"), "नमस्ते भारत")
    check("latin read as iast", text("dharmakṣetre", "devanagari", source="iast"), "धर्मक्षेत्रे")
    left = t.transliterate("hello world", "devanagari")
    check("latin without a romanisation is left alone", (left["text"], left["converted"]), ("hello world", 0))
    raises("unknown romanisation", t.transliterate, "namaste", "devanagari", source="morse")

    # ---------------- Ol Chiki (Santali) ----------------
    check("ol chiki -> latin", text("ᱥᱟᱱᱛᱟᱲᱤ", "latin"), "santari")
    check("ol chiki -> iso", text("ᱥᱟᱱᱛᱟᱲᱤ", "iso"), "sāntāṛi")
    check("ol chiki -> devanagari", text("ᱥᱟᱱᱛᱟᱲᱤ", "devanagari"), "सान्ताड़ि")
    check("devanagari -> ol chiki", text("संताड़ी भाषा", "santali"), "ᱥᱚᱱᱛᱟᱲᱤ ᱵᱷᱟᱥᱟ")
    check("nasal before g", text("गंगा", "ol_chiki"), "ᱜᱚᱝᱜᱟ")
    check("full stop", text("राम।", "ol_chiki").endswith("᱾"), True)
    check("ol chiki approximate", t.transliterate("ᱥᱟᱱᱛᱟᱲᱤ", "devanagari")["approximate"], True)

    # ---------------- Meetei Mayek (Manipuri) ----------------
    check("meetei -> latin (ꯩ is ei)", text("ꯃꯤꯇꯩꯂꯣꯟ", "latin"), "miteilon")
    check("meetei final ng sign", (text("ꯅꯪ", "latin"), text("ꯑꯩꯒꯤ", "latin")), ("nang", "eigi"))
    check("ol chiki -> latin (ᱚ is o, ñ kept)", (text("ᱡᱚᱦᱟᱨ", "latin"), text("ᱤᱧ", "latin"), text("ᱦᱚᱲᱠᱚ", "latin")),
          ("johar", "iñ", "horko"))
    check("meetei -> devanagari", text("ꯃꯤꯇꯩꯂꯣꯟ", "devanagari"), "मितैलोन्")
    check("meetei -> bengali", text("ꯃꯤꯇꯩꯂꯣꯟ", "bengali"), "মিতৈলোন্")
    check("devanagari -> meetei with final letter", text("मणिपुर मीतैलोन्", "manipuri"), "ꯃꯅꯤꯄꯨꯔ ꯃꯤꯇꯩꯂꯣꯟ")
    check("meetei inherent a", t.meetei_to_iso("ꯀꯔ"), "kara")
    check("meetei vowel carrier", t.meetei_to_iso("ꯑꯩ"), "ai")

    # ---------------- Perso-Arabic ----------------
    check("urdu spelling", text("मैं भारत में हूँ", "urdu"), "میں بھارت میں ہوں")
    check("urdu long vowels, no short ones", text("बड़ा पानी है किताब", "urdu"), "بڑا پانی ہے کتاب")
    check("sindhi letters", text("बड़ा घर", "sindhi"), "بڙا گھر")
    check("sindhi k", text("कर", "sindhi"), "ڪر")
    check("urdu full stop", text("राम।", "urdu"), "رام۔")
    check("word-initial vowel", text("आम", "urdu"), "آم")
    check("urdu -> devanagari", text("بازار", "devanagari"), "बाज़ार")
    check("aspirate", text("بھارت", "devanagari"), "भारत")
    check("sindhi reads ک as kh", t.perso_arabic_to_devanagari("ک", "sindhi"), "ख")
    back = t.transliterate("میں آج بازار جا رہا ہوں", "devanagari")
    check("urdu reading is approximate", (back["approximate"], bool(back["notes"])), (True, True))
    check("shahmukhi target", t.resolve_target("shahmukhi"), ("perso_arabic", "punjabi"))

    # ---------------- targets, mixed text, errors ----------------
    for name, wanted in (("santali", ("ol_chiki", "santali")), ("urdu", ("perso_arabic", "urdu")),
                         ("Oriya", ("odia", None)), ("roman", ("latin", None)), ("meitei", ("meetei_mayek", None)),
                         ("IAST", ("iast", None)), ("hindi", ("devanagari", "hindi"))):
        check(f"target {name}", t.resolve_target(name), wanted)
    raises("unknown target", t.resolve_target, "klingon")
    mixed = t.transliterate("नमस्ते Ram, how are you?", "bengali")
    check("english kept", mixed["text"], "নমস্তে Ram, how are you?")
    check("converted pieces", mixed["converted"], 1)
    check("same script unchanged", text("নমস্তে", "bengali"), "নমস্তে")
    check("empty text", text("", "tamil"), "")
    check("target name", t.transliterate(HELLO, "iast")["target_name"], "IAST")
    raises("too long", t.transliterate, "क" * 50001, "tamil")
    real = t._library
    t._library = None
    try:
        message = raises("library missing", t.transliterate, HELLO, "tamil")
        check("library hint", "indic-transliteration" in message, True)
    finally:
        t._library = real
except Exception as error:                                    # an unexpected crash counts as a failure
    import traceback
    traceback.print_exc()
    fails += 1
    print(f"FAIL unexpected error: {type(error).__name__}: {error}")

print(f"FAILURES: {fails}")
sys.exit(1 if fails else 0)
