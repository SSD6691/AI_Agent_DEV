"""
toolbox/languages/transliterate.py

Writes a text in another script without translating it: नमस्ते -> நமஸ்தே -> নমস্তে -> namastē -> نمستے.

What happens in this file:
  - Every conversion goes through Devanagari as the common middle step:
        source script --to_devanagari()--> Devanagari --from_devanagari()--> target script
  - The Brahmic scripts (Devanagari, Bengali, Assamese, Gurmukhi, Gujarati, Odia, Tamil, Telugu, Kannada,
    Malayalam, Tirhuta, Sinhala ...) and the romanisations ISO 15919, IAST, ITRANS and Harvard-Kyoto use
    the indic-transliteration library (MIT licence), with small fixes:
        Gurmukhi  - Punjabi spelling drops the virama (ਨਮਸ੍ਤੇ -> ਨਮਸਤੇ) and writes double consonants with
                    the addak (ਅਜ੍ਜ -> ਅੱਜ)
        "ऱ"       - normalised to "र" after converting back
  - Own tables (the library gets these wrong):
        Ol Chiki      (Santali)  - both directions
        Meetei Mayek  (Manipuri) - reading it back (the library handles writing it, plus the final-letter
                                   forms ꯛ ꯜ ꯝ ꯞ ꯟ ꯠ ꯡ added here)
        Perso-Arabic  (Urdu, Kashmiri, Sindhi, Shahmukhi Punjabi) - both directions, the way these
                       languages are really written (no vowel mark on every letter); Sindhi letters
                       (ڪ ٽ ڊ ڄ ٻ ...) when the target is Sindhi
  - "latin" is a simple, readable romanisation for beginners (bhārata -> bharat): no accents, and the
    silent final "a" of modern languages (not Sanskrit) is left out.
  - Results say "approximate": True when the target cannot show every sound (Tamil has no letters for
    aspirated sounds; Urdu letters leave out short vowels; Ol Chiki and Meetei Mayek mappings are
    simplified), so the app can warn.
  - Text in other scripts (e.g. English words inside Hindi) is left as it is.
"""

import re
import unicodedata

from toolbox.errors import ToolboxError
from toolbox.languages import LANGUAGES, find_language
from toolbox.languages.scripts import SCRIPTS, script_runs

try:
    from indic_transliteration import sanscript as _sanscript
    from indic_transliteration.sanscript import transliterate as _library
except Exception:                                      # the library is optional: own tables still work
    _sanscript, _library = None, None

LIBRARY_SCHEMES = {"devanagari": "devanagari", "bengali": "bengali", "assamese": "assamese",
                   "gurmukhi": "gurmukhi", "gujarati": "gujarati", "odia": "oriya", "tamil": "tamil",
                   "telugu": "telugu", "kannada": "kannada", "malayalam": "malayalam", "tirhuta": "tirhuta_maithili",
                   "sinhala": "sinhala", "tibetan": "tibetan", "myanmar": "burmese", "thai": "thai",
                   "iso": "iso", "iast": "iast", "itrans": "itrans", "hk": "hk"}
ROMANISATIONS = {"iso": "ISO 15919", "iast": "IAST", "itrans": "ITRANS", "hk": "Harvard-Kyoto",
                 "latin": "simple Latin letters"}
TARGETS = ["devanagari", "bengali", "assamese", "gurmukhi", "gujarati", "odia", "tamil", "telugu", "kannada",
           "malayalam", "ol_chiki", "meetei_mayek", "tirhuta", "perso_arabic", "sinhala", "tibetan", "myanmar",
           "thai", *ROMANISATIONS]
LANGUAGE_TARGET = {"santali": "ol_chiki", "manipuri": "meetei_mayek", "urdu": "perso_arabic",
                   "kashmiri": "perso_arabic", "sindhi": "perso_arabic", "assamese": "assamese",
                   "shahmukhi": "perso_arabic"}
APPROXIMATE_TARGETS = {"tamil", "ol_chiki", "meetei_mayek", "perso_arabic", "tibetan", "myanmar", "thai", "latin"}
APPROXIMATE_SOURCES = {"ol_chiki", "meetei_mayek", "perso_arabic", "tamil"}
NOTES = {
    "tamil": "Tamil script has no separate letters for aspirated or voiced sounds (क ख ग घ all become க).",
    "perso_arabic": "Urdu-style spelling leaves out most short vowels, so reading it back is approximate.",
    "ol_chiki": "Ol Chiki writes every vowel; the short 'a' of Indian scripts becomes ᱚ - check the spelling.",
    "meetei_mayek": "Meetei Mayek has fewer consonants than Devanagari; some sounds are merged.",
    "latin": "Simple Latin letters drop accents and the silent final 'a' - use ISO or IAST for exact spelling.",
}
M_NASAL_LANGUAGES = {"sanskrit", "tamil", "telugu", "kannada", "malayalam"}   # final nasal written "m"
VIRAMA = "\u094d"
NUKTA = "\u093c"

# ---------------------------------------------------------------------------
# Ol Chiki (Santali)
# ---------------------------------------------------------------------------
OL_TO_ISO = {"ᱚ": "a", "ᱟ": "ā", "ᱤ": "i", "ᱩ": "u", "ᱮ": "ē", "ᱳ": "ō", "ᱛ": "t", "ᱜ": "g", "ᱝ": "ṅ", "ᱞ": "l",
             "ᱠ": "k", "ᱡ": "j", "ᱢ": "m", "ᱣ": "v", "ᱥ": "s", "ᱦ": "h", "ᱧ": "ñ", "ᱨ": "r", "ᱪ": "c", "ᱫ": "d",
             "ᱬ": "ṇ", "ᱭ": "y", "ᱯ": "p", "ᱰ": "ḍ", "ᱱ": "n", "ᱲ": "ṛ", "ᱴ": "ṭ", "ᱵ": "b", "ᱶ": "v", "ᱷ": "h",
             "ᱸ": "ṁ", "ᱺ": "ṁ", "ᱹ": "", "ᱻ": "", "ᱼ": "", "ᱽ": "", "᱾": "।", "᱿": "॥"}
ISO_TO_OL = {"a": "ᱚ", "ā": "ᱟ", "i": "ᱤ", "ī": "ᱤ", "u": "ᱩ", "ū": "ᱩ", "e": "ᱮ", "ē": "ᱮ", "ai": "ᱟᱭ",
             "o": "ᱳ", "ō": "ᱳ", "au": "ᱟᱣ", "r̥": "ᱨᱤ", "r̥̄": "ᱨᱤ", "k": "ᱠ", "kh": "ᱠᱷ", "g": "ᱜ", "gh": "ᱜᱷ",
             "ṅ": "ᱝ", "c": "ᱪ", "ch": "ᱪᱷ", "j": "ᱡ", "jh": "ᱡᱷ", "ñ": "ᱧ", "ṭ": "ᱴ", "ṭh": "ᱴᱷ", "ḍ": "ᱰ",
             "ḍh": "ᱰᱷ", "ṇ": "ᱬ", "t": "ᱛ", "th": "ᱛᱷ", "d": "ᱫ", "dh": "ᱫᱷ", "n": "ᱱ", "p": "ᱯ", "ph": "ᱯᱷ",
             "b": "ᱵ", "bh": "ᱵᱷ", "m": "ᱢ", "y": "ᱭ", "ẏ": "ᱭ", "r": "ᱨ", "l": "ᱞ", "ḷ": "ᱞ", "v": "ᱣ", "ś": "ᱥ",
             "ṣ": "ᱥ", "s": "ᱥ", "h": "ᱦ", "ṛ": "ᱲ", "ṛh": "ᱲᱷ", "ṁ": "ᱱ", "ṃ": "ᱱ", "m̐": "ᱸ", "ḥ": "ᱦ", "q": "ᱠ", "z": "ᱡ",
             "f": "ᱯᱷ", "ġ": "ᱜ", "k͟h": "ᱠᱷ", "।": "᱾", "॥": "᱿"}

# ---------------------------------------------------------------------------
# Meetei Mayek (Manipuri) -> ISO
# ---------------------------------------------------------------------------
MEETEI_CONSONANTS = {"ꯀ": "k", "ꯁ": "s", "ꯂ": "l", "ꯃ": "m", "ꯄ": "p", "ꯅ": "n", "ꯆ": "c", "ꯇ": "t", "ꯈ": "kh",
                     "ꯉ": "ṅ", "ꯊ": "th", "ꯋ": "v", "ꯌ": "y", "ꯍ": "h", "ꯐ": "ph", "ꯒ": "g", "ꯓ": "jh", "ꯔ": "r",
                     "ꯕ": "b", "ꯖ": "j", "ꯗ": "d", "ꯘ": "gh", "ꯙ": "dh", "ꯚ": "bh", "ꫢ": "ch", "ꫣ": "ñ", "ꫤ": "ṭ",
                     "ꫥ": "ṭh", "ꫦ": "ḍ", "ꫧ": "ḍh", "ꫨ": "ṇ", "ꫩ": "ś", "ꫪ": "ṣ"}
MEETEI_FINALS = {"ꯛ": "k", "ꯜ": "l", "ꯝ": "m", "ꯞ": "p", "ꯟ": "n", "ꯠ": "t", "ꯡ": "ṅ", "ꯢ": "i",
                 "ꯪ": "ṅ"}                                  # ꯪ (nung): a final ng sign, as in ꯅꯪ nang
MEETEI_SIGNS = {"ꯣ": "ō", "ꯤ": "i", "ꯥ": "ā", "ꯦ": "ē", "ꯧ": "au", "ꯨ": "u", "ꯩ": "ai", "ꫫ": "ī", "ꫬ": "ū",
                "ꫭ": "ai", "ꫮ": "au", "ꫯ": "au"}
MEETEI_VOWELS = {"ꯑ": "a", "ꯏ": "i", "ꯎ": "u", "ꫠ": "ē", "ꫡ": "ō"}
MEETEI_TO_FINAL = {"ꯀ": "ꯛ", "ꯂ": "ꯜ", "ꯃ": "ꯝ", "ꯄ": "ꯞ", "ꯅ": "ꯟ", "ꯇ": "ꯠ", "ꯉ": "ꯡ"}

# ---------------------------------------------------------------------------
# Perso-Arabic (Urdu, Kashmiri, Sindhi, Shahmukhi)
# ---------------------------------------------------------------------------
DEVA_TO_PA = {"क": "ک", "ख": "کھ", "ग": "گ", "घ": "گھ", "ङ": "ن", "च": "چ", "छ": "چھ", "ज": "ج", "झ": "جھ",
              "ञ": "ن", "ट": "ٹ", "ठ": "ٹھ", "ड": "ڈ", "ढ": "ڈھ", "ण": "ن", "त": "ت", "थ": "تھ", "द": "د",
              "ध": "دھ", "न": "ن", "प": "پ", "फ": "پھ", "ब": "ب", "भ": "بھ", "म": "م", "य": "ی", "र": "ر", "ल": "ل",
              "ळ": "ل", "व": "و", "श": "ش", "ष": "ش", "स": "س", "ह": "ہ", "क" + NUKTA: "ق", "ख" + NUKTA: "خ",
              "ग" + NUKTA: "غ", "ज" + NUKTA: "ز", "झ" + NUKTA: "ژ", "फ" + NUKTA: "ف", "ड" + NUKTA: "ڑ",
              "ढ" + NUKTA: "ڑھ", "य" + NUKTA: "ی"}
SINDHI_PA = {"क": "ڪ", "ख": "ک", "घ": "گھ", "ट": "ٽ", "ठ": "ٺ", "ड": "ڊ", "ढ": "ڍ", "थ": "ٿ", "ध": "ڌ", "भ": "ڀ",
             "फ": "ڦ", "छ": "ڇ", "ञ": "ڃ", "ङ": "ڱ", "ण": "ڻ", "ड" + NUKTA: "ڙ", "ह": "ه", "ॻ": "ڳ", "ॼ": "ڄ",
             "ॾ": "ڏ", "ॿ": "ٻ"}
PA_VOWEL_SIGNS = {"ा": "ا", "ी": "ی", "ू": "و", "ृ": "ر", "ो": "و", "ौ": "و", "ि": "", "ु": "", "ॅ": "", "ॉ": "ا"}
PA_INITIAL = {"अ": "ا", "आ": "آ", "इ": "ا", "ई": "ای", "उ": "ا", "ऊ": "او", "ए": "اے", "ऐ": "اے", "ओ": "او",
              "औ": "او", "ऋ": "رِ"}
PA_TO_DEVA = {"ب": "ब", "پ": "प", "ت": "त", "ٹ": "ट", "ث": "स", "ج": "ज", "چ": "च", "ح": "ह", "خ": "ख़", "د": "द",
              "ڈ": "ड", "ذ": "ज़", "ر": "र", "ڑ": "ड़", "ز": "ज़", "ژ": "झ़", "س": "स", "ش": "श", "ص": "स", "ض": "ज़",
              "ط": "त", "ظ": "ज़", "غ": "ग़", "ف": "फ़", "ق": "क़", "ک": "क", "ك": "क", "گ": "ग", "ل": "ल", "م": "म",
              "ن": "न", "ہ": "ह", "ه": "ह", "ة": "त", "ڄ": "ॼ", "ٻ": "ॿ", "ڳ": "ॻ", "ڏ": "ॾ", "ڃ": "ञ", "ڇ": "छ",
              "ڊ": "ड", "ڌ": "ध", "ڍ": "ढ", "ڙ": "ड़", "ڱ": "ङ", "ڻ": "ण", "ٺ": "ठ", "ٽ": "ट", "ٿ": "थ", "ڦ": "फ",
              "ڪ": "क", "ڀ": "भ", "ؠ": "य"}
PA_ASPIRATE = {"क": "ख", "ग": "घ", "च": "छ", "ज": "झ", "ट": "ठ", "ड": "ढ", "त": "थ", "द": "ध", "प": "फ", "ब": "भ",
               "ड़": "ढ़"}
PA_MARKS = {"\u0650": "ि", "\u064f": "ु", "\u0652": VIRAMA}      # zer, pesh, sukun (zabar = the inherent a)


def _library_convert(text, source, target):
    """
    Convert with indic-transliteration, normalising its eyelash-ra.

    Inputs:
        text (str):   The text.
        source (str): A library scheme name.
        target (str): A library scheme name.

    Returns:
        str: The converted text.

    Raises:
        ToolboxError: If the library is missing or fails.
    """
    if _library is None:
        raise ToolboxError("Script conversion needs the indic-transliteration package "
                           "(pip install indic-transliteration).")
    try:
        result = _library(text, source, target)
    except Exception as error:
        raise ToolboxError(f"Could not convert the script: {type(error).__name__}: {error}") from error
    return result.replace("ऱ", "र") if target == "devanagari" else result


# ---------------------------------------------------------------------------
# Into Devanagari
# ---------------------------------------------------------------------------
def ol_chiki_to_iso(text):
    """
    Ol Chiki letters -> ISO 15919 Latin letters.

    Inputs:
        text (str): Santali in Ol Chiki (ᱥᱟᱱᱛᱟᱲᱤ).

    Returns:
        str: The ISO spelling (sāntāṛi); other characters unchanged.
    """
    return "".join(OL_TO_ISO.get(ch, ch) for ch in text)


def ol_chiki_to_latin(text):
    """
    Ol Chiki -> simple Latin letters in the Santali convention (ᱚ is o, not the Devanagari short a).

    Inputs:
        text (str): Santali in Ol Chiki (ᱡᱚᱦᱟᱨ).

    Returns:
        str: Simple Latin letters (johar, iñ).
    """
    iso = "".join("o" if ch == "ᱚ" else OL_TO_ISO.get(ch, ch) for ch in text)
    return iso_to_simple(iso.replace("ñ", "\x01"), final_nasal="n").replace("\x01", "ñ")   # Santali keeps ñ (iñ)


def meetei_to_iso(text, ei=False):
    """
    Meetei Mayek -> ISO 15919 Latin letters (consonants without a vowel sign get the inherent "a").

    Inputs:
        text (str): Manipuri in Meetei Mayek (ꯃꯤꯇꯩꯂꯣꯟ).
        ei (bool):  Write the sign ꯩ as "ei" (the Manipuri convention, as in Meitei) instead of "ai" (needed
                    when the result goes on to Devanagari, where it becomes ै).

    Returns:
        str: The ISO spelling (mitailōn; miteilōn with ei=True).
    """
    out = []
    chars = list(text)
    for index, ch in enumerate(chars):
        following = chars[index + 1] if index + 1 < len(chars) else ""
        if ch in MEETEI_CONSONANTS:
            out.append(MEETEI_CONSONANTS[ch])
            if following not in MEETEI_SIGNS and following != "꯭" and following != "\uaaf6":
                out.append("a")
        elif ch == "ꯑ":
            if following not in MEETEI_SIGNS:
                out.append("a")
        elif ch in MEETEI_VOWELS:
            out.append(MEETEI_VOWELS[ch])
        elif ch in MEETEI_SIGNS:
            out.append("ei" if ei and ch == "ꯩ" else MEETEI_SIGNS[ch])
        elif ch in MEETEI_FINALS:
            out.append(MEETEI_FINALS[ch])
        elif ch in ("꯭", "\uaaf6", "꯬"):              # apun iyek (no vowel), virama, tone mark
            continue
        elif ch == "꯫":
            out.append("।")
        else:
            out.append(ch)
    return "".join(out)


def perso_arabic_to_devanagari(text, language="urdu"):
    """
    Perso-Arabic letters -> Devanagari (approximate: Urdu spelling leaves out most short vowels).

    Inputs:
        text (str):     Urdu, Kashmiri, Sindhi or Shahmukhi text.
        language (str): The language (Sindhi reads ک as "kh").

    Returns:
        str: Devanagari, e.g. "بازار" -> "बाज़ार".
    """
    letters = dict(PA_TO_DEVA)
    if language == "sindhi":
        letters["ک"] = "ख"
    out = []                                             # list of (kind, text): kind "c" consonant, "v" vowel
    chars = unicodedata.normalize("NFC", text)
    for index, ch in enumerate(chars):
        previous_kind = out[-1][0] if out else ""
        word_start = index == 0 or not (unicodedata.category(chars[index - 1])[0] in "LM")
        if ch == "ھ" and out and out[-1][0] == "c":     # do-chashmi he: aspirate the consonant before it
            base = out[-1][1]
            out[-1] = ("c", PA_ASPIRATE.get(base, base + "ह"))
        elif ch in letters:
            out.append(("c", letters[ch]))
        elif ch in ("ا", "آ"):
            if ch == "آ":
                out.append(("v", "आ" if previous_kind != "c" else "ा"))
            elif word_start or previous_kind != "c":
                out.append(("v", "अ"))
            else:
                out.append(("v", "ा"))
        elif ch in ("و", "ؤ", "ۄ", "ۆ"):
            if word_start:
                out.append(("c", "व"))
            elif previous_kind == "c":
                out.append(("v", "ो"))
            elif out and out[-1][1] == "अ":
                out[-1] = ("v", "औ")
            else:
                out.append(("c", "व"))
        elif ch in ("ی", "ي", "ى", "ێ"):
            if word_start:
                out.append(("c", "य"))
            elif previous_kind == "c":
                out.append(("v", "ी"))
            elif out and out[-1][1] == "अ":
                out[-1] = ("v", "ई")
            else:
                out.append(("c", "य"))
        elif ch in ("ے", "ۓ"):
            out.append(("v", "े" if previous_kind == "c" else "ए"))
        elif ch == "ں":
            out.append(("v", "ं"))
        elif ch == "ٲ":
            out.append(("v", "ा" if previous_kind == "c" else "आ"))
        elif ch in PA_MARKS:
            if previous_kind == "c":
                out.append(("m", PA_MARKS[ch]))
        elif ch == "\u0651" and out and out[-1][0] == "c":   # shadda: double the consonant
            out.append(("c", VIRAMA + out[-1][1]))
        elif ch in ("ئ", "ء", "ع", "\u064e", "\u064b", "\u064c", "\u064d", "\u0655", "\u0670"):
            continue                                    # hamza seats, ain, zabar, tanween: no Devanagari letter
        else:
            out.append(("x", {"۔": "।", "؟": "?", "،": ","}.get(ch, ch)))
    return "".join(piece for _, piece in out).replace("ा" + "ा", "ा")


def to_devanagari(text, script, scheme=None, language=None):
    """
    Convert a piece of text in one script to Devanagari (the middle step of every conversion).

    Inputs:
        text (str):            The text, all in one script.
        script (str):          Its script key.
        scheme (str | None):   For Latin text: "iso", "iast", "itrans" or "hk" (Latin is otherwise left alone).
        language (str | None): The language (only matters for Perso-Arabic).

    Returns:
        str: Devanagari text.

    Raises:
        ToolboxError: If the script cannot be converted.
    """
    if script == "devanagari":
        return text
    if script == "ol_chiki":
        return _library_convert(ol_chiki_to_iso(text), "iso", "devanagari")
    if script == "meetei_mayek":
        return _library_convert(meetei_to_iso(text), "iso", "devanagari")
    if script == "perso_arabic":
        return perso_arabic_to_devanagari(text, language or "urdu")
    if script == "latin":
        if scheme not in ("iso", "iast", "itrans", "hk"):
            raise ToolboxError("Say which romanisation the Latin text uses: iso, iast, itrans or hk.")
        return _library_convert(text, scheme, "devanagari")
    if script == "bengali":                               # Bengali and Assamese letters
        # ব is always b (Bengali has no v); the Assamese ৱ is w. The library writes ব as व, so swap it back.
        marked = text.replace("ৱ", "\ue000")
        converted = _library_convert(marked, "bengali", "devanagari").replace("व", "ब")
        return converted.replace("\ue000", "व")
    if script in LIBRARY_SCHEMES:
        return _library_convert(text, LIBRARY_SCHEMES[script], "devanagari")
    raise ToolboxError(f"Converting from {SCRIPTS.get(script, {}).get('name', script)} is not supported.")


# ---------------------------------------------------------------------------
# Out of Devanagari
# ---------------------------------------------------------------------------
def _drop_final_a(iso_text):
    """
    Leave out the silent final "a" of modern Indian languages (bhārata -> bhārat).

    Inputs:
        iso_text (str): ISO 15919 text.

    Returns:
        str: The text with word-final short "a" after a consonant removed (words of 3+ letters).
    """
    return re.sub(r"(?<=\w[bcdfghjklmnpqrstvwyzḍḥḷṁṅñṇṛṣśṭẏ])a\b", "", iso_text)


def iso_to_simple(iso_text, final_nasal="m"):
    """
    ISO 15919 -> simple Latin letters without accents (namastē -> namaste, ś -> sh, c -> ch, । -> .).

    Inputs:
        iso_text (str):    ISO 15919 text.
        final_nasal (str): How a nasal at the end of a word is written: "m" (Sanskrit, Tamil ... - aham,
                           vanakkam) or "n" (Hindi and other modern languages - karen, main).

    Returns:
        str: Readable ASCII-like text.
    """
    text = unicodedata.normalize("NFC", iso_text)
    text = re.sub(r"ṁ(?=[pbm])", "m", text)              # nasal before p/b/m: m (sambandh)
    text = re.sub(r"ṁ\b", final_nasal, text)
    text = text.replace("।", ".").replace("॥", ".")
    text = re.sub(r"(?<=\w):(?=\w)", "", text)          # ISO's vowel-separation mark (ba:i) is not needed here
    for old, new in (("r̥̄", "ri"), ("r̥", "ri"), ("l̥", "li"), ("m̐", "n"), ("k͟h", "kh"), ("ch", "\x00"), ("c", "ch"), ("\x00", "chh"),
                     ("ś", "sh"), ("ṣ", "sh"), ("ṅ", "ng"), ("ñ", "ny"), ("ṁ", "n"), ("ẏ", "y")):
        text = text.replace(old, new)
    text = unicodedata.normalize("NFD", text)
    return "".join(ch for ch in text if unicodedata.category(ch) != "Mn")


def devanagari_to_perso_arabic(text, language="urdu"):
    """
    Devanagari -> Perso-Arabic the way Urdu (or Sindhi) is written: long vowels as letters, short
    vowels left out, ے at the end of words, ں for a final nasal.

    Inputs:
        text (str):     Devanagari text.
        language (str): "urdu", "kashmiri", "punjabi" (Shahmukhi) or "sindhi" (Sindhi letters).

    Returns:
        str: Perso-Arabic text, e.g. "मैं भारत में हूँ" -> "میں بھارت میں ہوں".
    """
    letters = dict(DEVA_TO_PA)
    if language == "sindhi":
        letters.update(SINDHI_PA)
    final_e = "ي" if language == "sindhi" else "ے"
    text = unicodedata.normalize("NFC", text)
    out = []
    index, chars = 0, list(text)
    while index < len(chars):
        ch = chars[index]
        following = chars[index + 1] if index + 1 < len(chars) else ""
        word_start = index == 0 or not (unicodedata.category(chars[index - 1])[0] in "LM")
        if following == NUKTA and ch + NUKTA in letters:
            out.append(letters[ch + NUKTA])
            index += 2
            continue
        if ch in letters:
            out.append(letters[ch])
        elif ch in ("े", "ै"):
            at_end = not following or unicodedata.category(following)[0] not in "LM"
            out.append(final_e if at_end else "ی")
        elif ch in PA_VOWEL_SIGNS:
            out.append(PA_VOWEL_SIGNS[ch])
        elif ch in ("ं", "ँ"):
            at_end = not following or unicodedata.category(following)[0] not in "LM"
            out.append("ں" if at_end else "ن")
        elif ch == "ः":
            out.append("ہ")
        elif ch == VIRAMA:
            pass
        elif ch in PA_INITIAL:
            if word_start:
                at_end = not following or unicodedata.category(following)[0] not in "LM"
                value = PA_INITIAL[ch]
                if ch in ("ए", "ऐ") and not at_end:
                    value = "ای"
                out.append(value)
            elif ch in ("इ", "ई", "ए", "ऐ"):
                out.append("ئ" + ("ی" if ch != "इ" else ""))
            else:
                out.append("ؤ")
        else:
            out.append({"।": "۔", "॥": "۔", "?": "؟", ",": "،"}.get(ch, ch))
        index += 1
    return "".join(out)


def devanagari_to_meetei(text):
    """
    Devanagari -> Meetei Mayek (library letters + the final-consonant letters ꯛ ꯜ ꯝ ꯞ ꯟ ꯠ ꯡ).

    Inputs:
        text (str): Devanagari text.

    Returns:
        str: Meetei Mayek text.
    """
    converted = _library_convert(text, "devanagari", "manipuri")
    return re.sub("([ꯀꯂꯃꯄꯅꯇꯉ])꯭(?=$|[^\uabc0-\uabff])", lambda m: MEETEI_TO_FINAL[m.group(1)], converted)


def iso_to_ol_chiki(iso_text):
    """
    ISO 15919 -> Ol Chiki (longest letter groups first: "kh" before "k").

    Inputs:
        iso_text (str): ISO text (from Devanagari).

    Returns:
        str: Ol Chiki text.
    """
    text = unicodedata.normalize("NFC", iso_text)
    keys = sorted(ISO_TO_OL, key=len, reverse=True)
    out, index = [], 0
    while index < len(text):
        for key in keys:
            if text.startswith(key, index):
                following = text[index + len(key):index + len(key) + 1]
                if key == "ṁ":
                    out.append("ᱝ" if following in ("k", "g") else "ᱱ")
                else:
                    out.append(ISO_TO_OL[key])
                index += len(key)
                break
        else:
            out.append(text[index])
            index += 1
    return "".join(out)


def _gurmukhi_spelling(text):
    """
    Punjabi spelling fixes: double consonants with the addak (ਜ੍ਜ -> ੱਜ), and no virama except before
    the joined letters ਰ ਵ ਹ ਯ.

    Inputs:
        text (str): Gurmukhi from the library.

    Returns:
        str: Gurmukhi as Punjabi is usually written.
    """
    text = re.sub("([\u0a15-\u0a39])\u0a4d\\1", "\u0a71\\1", text)
    return re.sub("\u0a4d(?![ਰਵਹਯ])", "", text)


def from_devanagari(text, target, language=None):
    """
    Convert Devanagari text to a target script or romanisation.

    Inputs:
        text (str):            Devanagari text.
        target (str):          A TARGETS key.
        language (str | None): The text's language (for the silent final "a" and Perso-Arabic flavour).

    Returns:
        str: The converted text.

    Raises:
        ToolboxError: For an unknown target.
    """
    if target == "devanagari":
        return text
    keep_final_a = language == "sanskrit"
    if target == "latin":
        iso = _library_convert(text, "devanagari", "iso")
        nasal = "m" if language in M_NASAL_LANGUAGES else "n"
        return iso_to_simple(iso if keep_final_a else _drop_final_a(iso), nasal)
    if target == "ol_chiki":
        iso = _library_convert(text, "devanagari", "iso").replace(".", "।")
        return iso_to_ol_chiki(iso if keep_final_a else _drop_final_a(iso))
    if target == "meetei_mayek":
        return devanagari_to_meetei(text)
    if target == "perso_arabic":
        return devanagari_to_perso_arabic(text, language or "urdu")
    if target == "gurmukhi":
        return _gurmukhi_spelling(_library_convert(text, "devanagari", "gurmukhi"))
    if target in LIBRARY_SCHEMES:
        return _library_convert(text, "devanagari", LIBRARY_SCHEMES[target])
    raise ToolboxError(f"Unknown target '{target}'. Choose one of: {', '.join(TARGETS)}.")


# ---------------------------------------------------------------------------
# The public function
# ---------------------------------------------------------------------------
def resolve_target(to):
    """
    Work out the target script from a script name, romanisation or language name.

    Inputs:
        to (str): E.g. "tamil" (script), "iast", "latin", "santali" (-> Ol Chiki), "urdu" (-> Perso-Arabic),
                  "punjabi" (-> Gurmukhi), "shahmukhi".

    Returns:
        tuple[str, str | None]: (target key, language key or None).

    Raises:
        ToolboxError: If the target is unknown or a language has no script this module can write.
    """
    name = str(to or "").strip().lower().replace(" ", "_").replace("-", "_")
    aliases = {"roman": "latin", "english": "latin", "romanised": "latin", "romanized": "latin", "oriya": "odia",
               "meitei": "meetei_mayek", "meitei_mayek": "meetei_mayek", "olchiki": "ol_chiki", "arabic": "perso_arabic",
               "nastaliq": "perso_arabic", "iso15919": "iso", "harvard_kyoto": "hk", "burmese": "myanmar"}
    name = aliases.get(name, name)
    if name in LANGUAGE_TARGET:
        return LANGUAGE_TARGET[name], ("punjabi" if name == "shahmukhi" else name)
    if name in TARGETS:
        return name, None
    key = find_language(to)
    if key:
        script = LANGUAGE_TARGET.get(key) or LANGUAGES[key]["scripts"][0]
        if script in TARGETS:
            return script, key
    raise ToolboxError(f"Cannot write in '{to}'. Choose a script ({', '.join(TARGETS[:18])}), "
                       "a romanisation (iso, iast, itrans, hk, latin) or an Indian language.")


def transliterate(text, to, source=None, language=None):
    """
    Write a text in another script (letters change, words and meaning stay the same).

    Inputs:
        text (str):            The text (Indian scripts are found automatically; other scripts stay as they are).
        to (str):              Target script, romanisation or language (see resolve_target), e.g. "tamil",
                               "iast", "latin", "santali", "urdu".
        source (str | None):   Only for Latin input: the romanisation it uses ("iso", "iast", "itrans", "hk").
        language (str | None): The text's language when known (better results for Sanskrit, Sindhi ...).

    Returns:
        dict: {"text": converted text (Unicode NFC), "target": target key, "target_name": readable name,
               "approximate": bool, "notes": [str], "converted": number of pieces converted}.

    Raises:
        ToolboxError: For an unknown target, or when a needed library is missing.
    """
    text = unicodedata.normalize("NFC", str(text or ""))
    if len(text) > 50000:
        raise ToolboxError("The text is too long to convert at once (50,000 characters at most).")
    target, target_language = resolve_target(to)
    source_scheme = str(source).lower() if source else None
    if language is None:
        try:
            from toolbox.languages.detect import detect
            language = detect(text).get("language") or None
        except Exception:
            language = None
    flavour = target_language or language
    pieces, converted, approximate, notes = [], 0, target in APPROXIMATE_TARGETS, set()
    for script, piece in script_runs(text):
        same = script == target or (script == "bengali" and target == "assamese" and "ৰ" in piece)
        if not script or same or (script == "latin" and not source_scheme) or script not in (
                set(LIBRARY_SCHEMES) | {"ol_chiki", "meetei_mayek", "perso_arabic", "latin"}):
            pieces.append(piece)
            continue
        if target == "latin" and script == "ol_chiki":          # direct: keeps ᱚ as o
            pieces.append(ol_chiki_to_latin(piece))
        elif target == "latin" and script == "meetei_mayek":    # direct: keeps ꯩ as ei
            pieces.append(iso_to_simple(meetei_to_iso(piece, ei=True), final_nasal="n"))
        else:
            devanagari = to_devanagari(piece, script, source_scheme, language)
            pieces.append(from_devanagari(devanagari, target, flavour if target == "perso_arabic" else language))
        converted += 1
        if script in APPROXIMATE_SOURCES:
            approximate = True
            notes.add(NOTES.get(script, ""))
    if target in NOTES and converted:
        notes.add(NOTES[target])
    name = ROMANISATIONS.get(target) or SCRIPTS.get(target, {}).get("name", target)
    return {"text": unicodedata.normalize("NFC", "".join(pieces)), "target": target, "target_name": name,
            "approximate": bool(approximate and converted), "notes": sorted(n for n in notes if n),
            "converted": converted}
