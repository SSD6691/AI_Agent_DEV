"""
toolbox/anuvada/all_scripts.py

Writes one text (a śloka, a name, a sentence) in every major script at once: the scripts of the 21 Indian
languages of the अनुवाद page, old Indian scripts, the scripts of other countries and the Latin romanisations.
Only the letters change - nothing is translated, and no AI is used.

What happens in this file:
  - The text is first written in Devanagari (any Indian script, or Latin letters in a named romanisation,
    goes through toolbox/languages/transliterate.py), and from Devanagari in ISO 15919 letters.
  - Each target is then made from one of those two:
        Indian languages          transliterate.py (its own fixes for Gurmukhi, Ol Chiki, Meetei Mayek and
                                  Perso-Arabic, the latter in the Kashmiri or the Sindhi way)
        old Indian scripts and    the indic-transliteration library (Brahmi, Grantha, Sharada, Siddham, Modi,
        Sinhala, Thai, Lao, Khmer, Newa, Tirhuta, Sinhala, Thai, Lao, Khmer, Burmese, Tibetan, Javanese,
        Burmese, Tibetan ...      Balinese, Cyrillic), with fixes: Thai and Lao vowels that are written before
                                  the consonant (เ แ โ ไ ใ) are moved in front of the whole consonant cluster,
                                  and Sinhala keeps its verse marks
        Greek, Armenian, Georgian, own tables in this file that read the ISO letters as sounds: alphabets letter
        Hebrew, Arabic, Japanese  by letter, Hebrew and Arabic with vowel marks (niqqud, harakat), Japanese
        katakana, Korean hangul,  katakana and Korean hangul syllable by syllable, and Chinese as Pinyin-style
        Chinese (Pinyin-style)    syllables (Latin letters, without tones)
        romanisations             IAST, ISO 15919, Harvard-Kyoto, ITRANS and simple Latin letters
  - Scripts that cannot show every Sanskrit sound (Tamil, Greek, katakana ...) are marked "approximate" with a
    note saying what is lost.
  - convert_all() makes all targets in parallel threads (toolbox.parallel.map_threads); one target that fails
    shows its error and does not stop the others.
  - The modern languages drop the silent final "a" in the sound-based scripts (Hindi "namastē" -> "namast");
    Sanskrit keeps it.
"""

import html
import re
import unicodedata

from toolbox import parallel
from toolbox.errors import ToolboxError
from toolbox.languages import transliterate as ltrans

MAX_ALL_CHARS = 5000                                    # every script at once: up to 5,000 characters

# Groups shown on the page, in this order: (key, title).
GROUPS = [("indian", "21 Indian languages"), ("historic", "Old Indian scripts"),
          ("world", "Scripts of other countries"), ("roman", "Latin letters (romanisations)")]

# The 21 Indian languages of the page (Urdu is not offered there), grouped by the script they share.
# key: (name, languages, ISO 15924 code)
INDIAN = {
    "devanagari": ("Devanagari", ["Sanskrit", "Hindi", "Marathi", "Nepali", "Konkani", "Maithili", "Dogri", "Bodo"],
                   "Deva"),
    "bengali": ("Bengali", ["Bengali"], "Beng"),
    "assamese": ("Assamese", ["Assamese"], "Beng"),
    "gurmukhi": ("Gurmukhi", ["Punjabi"], "Guru"),
    "gujarati": ("Gujarati", ["Gujarati"], "Gujr"),
    "odia": ("Odia", ["Odia"], "Orya"),
    "tamil": ("Tamil", ["Tamil"], "Taml"),
    "telugu": ("Telugu", ["Telugu"], "Telu"),
    "kannada": ("Kannada", ["Kannada"], "Knda"),
    "malayalam": ("Malayalam", ["Malayalam"], "Mlym"),
    "ol_chiki": ("Ol Chiki", ["Santali"], "Olck"),
    "meetei_mayek": ("Meetei Mayek", ["Manipuri"], "Mtei"),
    "kashmiri": ("Perso-Arabic (Kashmiri)", ["Kashmiri"], "Arab"),
    "sindhi": ("Perso-Arabic (Sindhi)", ["Sindhi"], "Arab"),
}
# Old Indian scripts: key: (name, library scheme, ISO 15924, Google font)
HISTORIC = {
    "brahmi": ("Brahmi", "brahmi", "Brah", "Noto Sans Brahmi"),
    "grantha": ("Grantha", "grantha", "Gran", "Noto Sans Grantha"),
    "sharada": ("Sharada", "sharada", "Shrd", "Noto Sans Sharada"),
    "siddham": ("Siddham", "siddham", "Sidd", "Noto Sans Siddham"),
    "modi": ("Modi", "modi", "Modi", "Noto Sans Modi"),
    "newa": ("Newa", "newa", "Newa", "Noto Sans Newa"),
    "tirhuta": ("Tirhuta (Mithilakshar)", "tirhuta_maithili", "Tirh", "Noto Sans Tirhuta"),
}
# Scripts of other countries: key: (name, where it is used, library scheme or None = own table, ISO 15924, font)
WORLD = {
    "sinhala": ("Sinhala", "Sri Lanka", "sinhala", "Sinh", "Noto Sans Sinhala"),
    "thai": ("Thai", "Thailand", "thai", "Thai", "Noto Sans Thai"),
    "lao": ("Lao", "Laos", "lao_pali", "Laoo", "Noto Sans Lao"),
    "khmer": ("Khmer", "Cambodia", "khmer", "Khmr", "Noto Sans Khmer"),
    "burmese": ("Burmese", "Myanmar", "burmese", "Mymr", "Noto Sans Myanmar"),
    "tibetan": ("Tibetan", "Tibet, Bhutan, Ladakh", "tibetan", "Tibt", "Noto Serif Tibetan"),
    "javanese": ("Javanese", "Java, Indonesia", "javanese", "Java", "Noto Sans Javanese"),
    "balinese": ("Balinese", "Bali, Indonesia", "balinese", "Bali", "Noto Sans Balinese"),
    "cyrillic": ("Cyrillic", "Russia, Ukraine, Serbia, Bulgaria ...", "cyrillic", "Cyrl", "Noto Sans"),
    "greek": ("Greek", "Greece, Cyprus", None, "Grek", "Noto Sans"),
    "armenian": ("Armenian", "Armenia", None, "Armn", "Noto Sans Armenian"),
    "georgian": ("Georgian", "Georgia", None, "Geor", "Noto Sans Georgian"),
    "hebrew": ("Hebrew", "Israel", None, "Hebr", "Noto Sans Hebrew"),
    "arabic": ("Arabic", "Arab countries, Iran", None, "Arab", "Noto Naskh Arabic"),
    "katakana": ("Japanese (katakana)", "Japan", None, "Kana", "Noto Sans JP"),
    "hangul": ("Korean (hangul)", "Korea", None, "Hang", "Noto Sans KR"),
    "pinyin": ("Chinese (Pinyin-style, no tones)", "China, Taiwan", None, "Latn", "Noto Sans"),
}
ROMAN = {"iast": "IAST", "iso": "ISO 15919", "hk": "Harvard-Kyoto", "itrans": "ITRANS",
         "latin": "Simple Latin letters"}
# Digits for scripts whose converter leaves them as they are.
DIGITS = {"kashmiri": "۰۱۲۳۴۵۶۷۸۹", "sindhi": "۰۱۲۳۴۵۶۷۸۹", "ol_chiki": "᱐᱑᱒᱓᱔᱕᱖᱗᱘᱙"}
RTL = {"kashmiri", "sindhi", "hebrew", "arabic"}
APPROXIMATE = {"tamil", "ol_chiki", "meetei_mayek", "kashmiri", "sindhi", "tibetan", "latin", "greek", "armenian",
               "georgian", "hebrew", "arabic", "katakana", "hangul", "pinyin"}
NOTES = {
    "tibetan": "The Tibetan letters follow the library's Sanskrit mapping; stacked letters may be missing.",
    "cyrillic": "Scholarly Cyrillic with accent marks for the long vowels and the retroflex sounds.",
    "greek": "Greek has no letters for the voiced aspirates (gh dh bh) or the retroflex sounds; they share "
             "γ δ β τ.",
    "armenian": "Armenian writes the voiced aspirates as two letters (դհ = dh); long and short vowels look alike.",
    "georgian": "Georgian writes the voiced aspirates as two letters (დჰ = dh); long and short vowels look alike.",
    "hebrew": "Hebrew letters with vowel marks (niqqud); the retroflex sounds share the plain letters.",
    "arabic": "Arabic letters with vowel marks (harakat); گ پ چ are borrowed from Persian for g, p and c.",
    "katakana": "Katakana syllables as a Japanese reader would say them; aspiration and the retroflex sounds "
                "are lost, ー marks a long vowel.",
    "hangul": "Hangul syllables as a Korean reader would say them; voiced and voiceless sounds are told apart "
              "only roughly.",
    "pinyin": "Chinese-style syllables in Pinyin letters (no tones); Chinese has no characters fixed for Sanskrit "
              "sounds, so this shows how the text would be spoken.",
    "tamil": ltrans.NOTES["tamil"], "ol_chiki": ltrans.NOTES["ol_chiki"], "meetei_mayek": ltrans.NOTES["meetei_mayek"],
    "kashmiri": ltrans.NOTES["perso_arabic"], "sindhi": ltrans.NOTES["perso_arabic"], "latin": ltrans.NOTES["latin"],
}

# ---------------------------------------------------------------------------
# Reading ISO 15919 letters as sounds
# ---------------------------------------------------------------------------
CONSONANTS = ["kh", "gh", "ch", "jh", "ṭh", "ḍh", "th", "dh", "ph", "bh", "ṛh", "k͟h",
              "k", "g", "ṅ", "c", "j", "ñ", "ṭ", "ḍ", "ṇ", "t", "d", "n", "p", "b", "m", "y", "r", "l", "v", "ś",
              "ṣ", "s", "h", "ḷ", "ḻ", "ṉ", "ṟ", "ṛ", "q", "ġ", "z", "f", "w", "x"]
VOWELS = ["ai", "au", "r̥̄", "l̥̄", "r̥", "l̥", "ā", "a", "ī", "i", "ū", "u", "ē", "e", "ō", "o", "æ", "ô"]
MARKS = ["m̐", "ṁ", "ṃ", "ḥ", "ẖ", "ḫ"]
_TOKENS = sorted([(unicodedata.normalize("NFC", t), "C") for t in CONSONANTS]
                 + [(unicodedata.normalize("NFC", t), "V") for t in VOWELS]
                 + [(unicodedata.normalize("NFC", t), "M") for t in MARKS], key=lambda item: -len(item[0]))
LONG = {"ā", "ī", "ū", "ē", "ō", "r̥̄", "l̥̄"}

# The sound class of each consonant: (place, aspirated, voiced) is reduced to what the tables need.
SOUND = {"k": "k", "kh": "kh", "g": "g", "gh": "gh", "ṅ": "ng", "c": "c", "ch": "ch", "j": "j", "jh": "jh",
         "ñ": "n", "ṭ": "t", "ṭh": "th", "ḍ": "d", "ḍh": "dh", "ṇ": "n", "t": "t", "th": "th", "d": "d", "dh": "dh",
         "n": "n", "p": "p", "ph": "ph", "b": "b", "bh": "bh", "m": "m", "y": "y", "r": "r", "l": "l", "v": "v",
         "ś": "sh", "ṣ": "sh", "s": "s", "h": "h", "ḷ": "l", "ḻ": "l", "ṉ": "n", "ṟ": "r", "ṛ": "r", "ṛh": "r",
         "q": "k", "k͟h": "kh", "ġ": "g", "z": "z", "f": "f", "w": "v", "x": "kh"}
# The vowel class: a i u e o (long vowels keep their class; r̥ is read "ri").
VOWEL_CLASS = {"a": "a", "ā": "a", "i": "i", "ī": "i", "u": "u", "ū": "u", "e": "e", "ē": "e", "o": "o", "ō": "o",
               "æ": "e", "ô": "o", "ai": "ai", "au": "au", "r̥": "ri", "r̥̄": "ri", "l̥": "ri", "l̥̄": "ri"}


def tokens(iso_text):
    """
    Split ISO 15919 text into sounds.

    Inputs:
        iso_text (str): Text in ISO 15919 letters (other characters are kept as they are).

    Returns:
        list[tuple[str, str]]: (kind, value) with kind "C" consonant, "V" vowel, "M" mark (ṁ ḥ) or
                               "O" anything else (space, punctuation, digits, unknown letters).
    """
    text = unicodedata.normalize("NFC", str(iso_text or "")).lower()
    out, position = [], 0
    while position < len(text):
        if text[position] == ":":                       # ISO's separator (a:i = two vowels, k:h = two letters)
            position += 1
            continue
        for value, kind in _TOKENS:
            if text.startswith(value, position):
                key = unicodedata.normalize("NFC", value)
                out.append((kind, key))
                position += len(value)
                break
        else:
            out.append(("O", text[position]))
            position += 1
    return out


def words(token_list):
    """
    Group sounds into words (runs of C, V and M) and the text between them.

    Inputs:
        token_list (list[tuple]): From tokens().

    Returns:
        list[tuple[bool, list | str]]: (True, sounds of one word) or (False, other text).
    """
    out, current = [], []
    for kind, value in token_list:
        if kind == "O":
            if current:
                out.append((True, current))
                current = []
            if out and not out[-1][0]:
                out[-1] = (False, out[-1][1] + value)
            else:
                out.append((False, value))
        else:
            current.append((kind, value))
    if current:
        out.append((True, current))
    return out


def syllables(word):
    """
    Group one word's sounds into syllables for the syllable-based scripts.

    Inputs:
        word (list[tuple]): Sounds of one word.

    Returns:
        list[dict]: {"c": consonant or None, "v": vowel class or None, "long": bool, "mark": "ṁ"/"ḥ" or None}.
                    A consonant with no vowel after it has "v": None.
    """
    out, index = [], 0
    while index < len(word):
        kind, value = word[index]
        if kind == "C":
            nxt = word[index + 1] if index + 1 < len(word) else None
            if nxt and nxt[0] == "V":
                vowel = VOWEL_CLASS.get(nxt[1], "a")
                if vowel == "ri":                       # kr̥ = k + ri
                    out.append({"c": value, "v": None, "long": False, "mark": None})
                    out.append({"c": "r", "v": "i", "long": nxt[1] in LONG, "mark": None})
                else:
                    out.append({"c": value, "v": vowel, "long": nxt[1] in LONG, "mark": None})
                index += 2
                continue
            out.append({"c": value, "v": None, "long": False, "mark": None})
        elif kind == "V":
            vowel = VOWEL_CLASS.get(value, "a")
            if vowel == "ri":
                out.append({"c": "r", "v": "i", "long": value in LONG, "mark": None})
            else:
                out.append({"c": None, "v": vowel, "long": value in LONG, "mark": None})
        else:
            out.append({"c": None, "v": None, "long": False, "mark": "ḥ" if value in ("ḥ", "ẖ", "ḫ") else "ṁ"})
        index += 1
    return out


def _last_vowel(units):
    """
    The vowel class of the last syllable that has one (for the visarga's echo: rāmaḥ -> rāmaha).

    Inputs:
        units (list[dict]): Syllables made so far.

    Returns:
        str: A vowel class ("a" when none).
    """
    for unit in reversed(units):
        if unit.get("v"):
            return {"ai": "i", "au": "u"}.get(unit["v"], unit["v"])
    return "a"


# ---------------------------------------------------------------------------
# Alphabets: Greek, Armenian, Georgian
# ---------------------------------------------------------------------------
GREEK = {"k": "κ", "kh": "χ", "g": "γ", "gh": "γ", "ṅ": "γ", "c": "τσ", "ch": "τσ", "j": "τζ", "jh": "τζ", "ñ": "ν",
         "ṭ": "τ", "ṭh": "θ", "ḍ": "δ", "ḍh": "δ", "ṇ": "ν", "t": "τ", "th": "θ", "d": "δ", "dh": "δ", "n": "ν",
         "p": "π", "ph": "φ", "b": "β", "bh": "β", "m": "μ", "y": "ι", "r": "ρ", "l": "λ", "v": "β", "ś": "σ",
         "ṣ": "σ", "s": "σ", "h": "χ", "a": "α", "ā": "ᾱ", "i": "ι", "ī": "ῑ", "u": "ου", "ū": "ου", "e": "ε",
         "ē": "η", "o": "ο", "ō": "ω", "ai": "αι", "au": "αυ", "r̥": "ρι", "r̥̄": "ρῑ", "l̥": "λι", "ṁ": "μ",
         "m̐": "μ", "ḥ": "χ", "ṛ": "ρ", "ṛh": "ρ", "z": "ζ", "f": "φ", "q": "κ", "ḷ": "λ"}
ARMENIAN = {"k": "կ", "kh": "ք", "g": "գ", "gh": "գհ", "ṅ": "ն", "c": "ճ", "ch": "չ", "j": "ջ", "jh": "ջհ", "ñ": "ն",
            "ṭ": "տ", "ṭh": "թ", "ḍ": "դ", "ḍh": "դհ", "ṇ": "ն", "t": "տ", "th": "թ", "d": "դ", "dh": "դհ",
            "n": "ն", "p": "պ", "ph": "փ", "b": "բ", "bh": "բհ", "m": "մ", "y": "յ", "r": "ր", "l": "լ", "v": "վ",
            "ś": "շ", "ṣ": "շ", "s": "ս", "h": "հ", "a": "ա", "ā": "ա", "i": "ի", "ī": "ի", "u": "ու", "ū": "ու",
            "e": "է", "ē": "է", "o": "օ", "ō": "օ", "ai": "այ", "au": "աու", "r̥": "րի", "r̥̄": "րի", "l̥": "լի",
            "ṁ": "մ", "m̐": "մ", "ḥ": "հ", "ṛ": "ր", "ṛh": "րհ", "z": "զ", "f": "ֆ", "q": "կ", "ḷ": "լ"}
GEORGIAN = {"k": "კ", "kh": "ქ", "g": "გ", "gh": "გჰ", "ṅ": "ნ", "c": "ჭ", "ch": "ჩ", "j": "ჯ", "jh": "ჯჰ", "ñ": "ნ",
            "ṭ": "ტ", "ṭh": "თ", "ḍ": "დ", "ḍh": "დჰ", "ṇ": "ნ", "t": "ტ", "th": "თ", "d": "დ", "dh": "დჰ",
            "n": "ნ", "p": "პ", "ph": "ფ", "b": "ბ", "bh": "ბჰ", "m": "მ", "y": "ი", "r": "რ", "l": "ლ", "v": "ვ",
            "ś": "შ", "ṣ": "შ", "s": "ს", "h": "ჰ", "a": "ა", "ā": "ა", "i": "ი", "ī": "ი", "u": "უ", "ū": "უ",
            "e": "ე", "ē": "ე", "o": "ო", "ō": "ო", "ai": "აი", "au": "აუ", "r̥": "რი", "r̥̄": "რი", "l̥": "ლი",
            "ṁ": "მ", "m̐": "მ", "ḥ": "ჰ", "ṛ": "რ", "ṛh": "რჰ", "z": "ზ", "f": "ფ", "q": "ყ", "ḷ": "ლ"}
ALPHABETS = {"greek": GREEK, "armenian": ARMENIAN, "georgian": GEORGIAN}


def _alphabet(iso_text, table, final_sigma=False):
    """
    Write ISO text letter by letter in an alphabet.

    Inputs:
        iso_text (str):     ISO 15919 text.
        table (dict):       Sound -> letters.
        final_sigma (bool): Greek: σ at the end of a word becomes ς.

    Returns:
        str: The text in that alphabet (unknown letters kept).
    """
    out = []
    for is_word, part in words(tokens(iso_text)):
        if not is_word:
            out.append(part)
            continue
        text = "".join(table.get(value, value) for _, value in part)
        if final_sigma and text.endswith("σ"):
            text = text[:-1] + "ς"
        out.append(text)
    return "".join(out)


# ---------------------------------------------------------------------------
# Hebrew and Arabic (consonants with vowel marks)
# ---------------------------------------------------------------------------
# Consonant: (letter, tail) - tail "׳" (geresh, comes after the vowel mark) or "ה"/"ه" for aspiration.
HEBREW_C = {"k": ("ק", ""), "kh": ("כ", ""), "g": ("ג", ""), "gh": ("ג", "ה"), "ṅ": ("נ", ""), "c": ("צ", "׳"),
            "ch": ("צ", "׳ה"), "j": ("ג", "׳"), "jh": ("ג", "׳ה"), "ñ": ("נ", ""), "ṭ": ("ט", ""), "ṭh": ("ת", ""),
            "ḍ": ("ד", ""), "ḍh": ("ד", "ה"), "ṇ": ("נ", ""), "t": ("ט", ""), "th": ("ת", ""), "d": ("ד", ""),
            "dh": ("ד", "ה"), "n": ("נ", ""), "p": ("פּ", ""), "ph": ("פ", ""), "b": ("ב", ""), "bh": ("ב", "ה"),
            "m": ("מ", ""), "y": ("י", ""), "r": ("ר", ""), "l": ("ל", ""), "v": ("ו", ""), "ś": ("ש", ""),
            "ṣ": ("ש", ""), "s": ("ס", ""), "h": ("ה", ""), "ṛ": ("ר", ""), "ṛh": ("ר", "ה"), "z": ("ז", ""),
            "f": ("פ", ""), "q": ("ק", ""), "ḷ": ("ל", "")}
HEBREW_V = {"a": "\u05b7", "ā": "\u05b8", "i": "\u05b4", "ī": "\u05b4י", "u": "\u05bb", "ū": "וּ", "e": "\u05b6",
            "ē": "\u05b5י", "o": "\u05b9", "ō": "וֹ", "ai": "\u05b7י", "au": "\u05b7ו", "r̥": "ר\u05b4",
            "r̥̄": "ר\u05b4י", "l̥": "ל\u05b4", "æ": "\u05b6", "ô": "וֹ"}
HEBREW_FINAL = {"כ": "ך", "מ": "ם", "נ": "ן", "פ": "ף", "צ": "ץ"}
ARABIC_C = {"k": ("ك", ""), "kh": ("ك", "ه"), "g": ("گ", ""), "gh": ("گ", "ه"), "ṅ": ("ن", ""), "c": ("چ", ""),
            "ch": ("چ", "ه"), "j": ("ج", ""), "jh": ("ج", "ه"), "ñ": ("ن", ""), "ṭ": ("ط", ""), "ṭh": ("ط", "ه"),
            "ḍ": ("ض", ""), "ḍh": ("ض", "ه"), "ṇ": ("ن", ""), "t": ("ت", ""), "th": ("ت", "ه"), "d": ("د", ""),
            "dh": ("د", "ه"), "n": ("ن", ""), "p": ("پ", ""), "ph": ("پ", "ه"), "b": ("ب", ""), "bh": ("ب", "ه"),
            "m": ("م", ""), "y": ("ي", ""), "r": ("ر", ""), "l": ("ل", ""), "v": ("و", ""), "ś": ("ش", ""),
            "ṣ": ("ش", ""), "s": ("س", ""), "h": ("ه", ""), "ṛ": ("ر", ""), "ṛh": ("ر", "ه"), "z": ("ز", ""),
            "f": ("ف", ""), "q": ("ق", ""), "ḷ": ("ل", "")}
FATHA, KASRA, DAMMA, SUKUN = "\u064e", "\u0650", "\u064f", "\u0652"
ARABIC_V = {"a": FATHA, "ā": FATHA + "ا", "i": KASRA, "ī": KASRA + "ي", "u": DAMMA, "ū": DAMMA + "و",
            "e": KASRA, "ē": KASRA + "ي", "o": DAMMA, "ō": DAMMA + "و", "ai": FATHA + "ي", "au": FATHA + "و",
            "r̥": SUKUN + "ر" + KASRA, "r̥̄": SUKUN + "ر" + KASRA + "ي", "l̥": SUKUN + "ل" + KASRA, "æ": FATHA,
            "ô": DAMMA + "و"}


def _abjad(iso_text, consonants, vowels, carrier, bare="", marks=None, finals=None):
    """
    Write ISO text in Hebrew or Arabic letters with vowel marks.

    Inputs:
        iso_text (str):    ISO 15919 text.
        consonants (dict): Sound -> (letter, tail).
        vowels (dict):     Vowel -> marks (and long-vowel letters).
        carrier (str):     The letter that carries a vowel at the start of a syllable (א or ا).
        bare (str):        Mark for a consonant with no vowel (Arabic sukun; "" for Hebrew).
        marks (dict):      ṁ / ḥ -> letters.
        finals (dict):     Letters with a different shape at the end of a word (Hebrew).

    Returns:
        str: The text.
    """
    marks = marks or {}
    out = []
    for is_word, part in words(tokens(iso_text)):
        if not is_word:
            out.append(part)
            continue
        pieces, index = [], 0
        while index < len(part):
            kind, value = part[index]
            nxt = part[index + 1] if index + 1 < len(part) else None
            if kind == "C":
                letter, tail = consonants.get(value, (value, ""))
                vowel = vowels.get(nxt[1], "") if nxt and nxt[0] == "V" else None
                if vowel is None:
                    pieces.append(letter + (bare if not tail else "") + tail + (bare if tail else ""))
                elif tail.startswith("׳"):              # Hebrew geresh: the vowel mark sits on the letter
                    pieces.append(letter + vowel[:1] + tail + vowel[1:])
                else:
                    pieces.append(letter + tail + vowel)
                index += 2 if vowel is not None else 1
                continue
            if kind == "V":
                vowel = vowels.get(value, "")
                if carrier == "ا" and value == "ā":
                    pieces.append("آ")
                else:
                    pieces.append(carrier + vowel)
            else:
                pieces.append(marks.get(value, ""))
            index += 1
        text = "".join(pieces)
        if finals:
            base = text.rstrip("\u05bc")              # a final letter with no vowel takes its end-of-word shape
            if base and base[-1] in finals:
                text = base[:-1] + finals[base[-1]]
        out.append(text)
    return "".join(out)


# ---------------------------------------------------------------------------
# Japanese katakana, Korean hangul, Chinese Pinyin-style
# ---------------------------------------------------------------------------
KANA_ROW = {"k": "k", "kh": "k", "g": "g", "gh": "g", "ng": "n", "c": "ch", "ch": "ch", "j": "j", "jh": "j",
            "n": "n", "t": "t", "th": "t", "d": "d", "dh": "d", "p": "p", "ph": "p", "b": "b", "bh": "b", "m": "m",
            "y": "y", "r": "r", "l": "r", "v": "v", "sh": "sh", "s": "s", "h": "h", "z": "z", "f": "f"}
# row: (a, i, u, e, o, no vowel)
KANA = {"k": "カキクケコク", "g": "ガギグゲゴグ", "n": "ナニヌネノン", "h": "ハヒフヘホフ", "b": "バビブベボブ",
        "p": "パピプペポプ", "m": "マミムメモン", "r": "ラリルレロル", "z": "ザジズゼゾズ",
        "s": ["サ", "スィ", "ス", "セ", "ソ", "ス"], "sh": ["シャ", "シ", "シュ", "シェ", "ショ", "シュ"],
        "j": ["ジャ", "ジ", "ジュ", "ジェ", "ジョ", "ジュ"], "ch": ["チャ", "チ", "チュ", "チェ", "チョ", "チ"],
        "t": ["タ", "ティ", "トゥ", "テ", "ト", "ト"], "d": ["ダ", "ディ", "ドゥ", "デ", "ド", "ド"],
        "y": ["ヤ", "イ", "ユ", "イェ", "ヨ", "イ"], "v": ["ヴァ", "ヴィ", "ヴ", "ヴェ", "ヴォ", "ヴ"],
        "f": ["ファ", "フィ", "フ", "フェ", "フォ", "フ"], None: "アイウエオ"}
VOWEL_INDEX = {"a": 0, "i": 1, "u": 2, "e": 3, "o": 4}


def _katakana_word(word):
    """
    One word in katakana.

    Inputs:
        word (list[tuple]): Sounds of one word.

    Returns:
        str: Katakana.
    """
    units, out = syllables(word), []
    for number, unit in enumerate(units):
        if unit["mark"] == "ṁ":
            out.append("ン")
            continue
        if unit["mark"] == "ḥ":
            out.append(KANA["h"][VOWEL_INDEX[_last_vowel(units[:number])]])
            continue
        row = KANA_ROW.get(SOUND.get(unit["c"], "")) if unit["c"] else None
        vowel = unit["v"]
        if unit["c"] and vowel is None:
            nxt = units[number + 1] if number + 1 < len(units) else None
            nxt_row = KANA_ROW.get(SOUND.get(nxt["c"], "")) if nxt and nxt["c"] else None
            if nxt_row == row and row not in ("n", "m", None) and nxt["v"]:
                out.append("ッ")                       # a doubled consonant (tt, kk)
            else:
                out.append(KANA.get(row, KANA["r"])[5])
            continue
        pieces = [vowel] if vowel in VOWEL_INDEX else ["a", vowel[1]]    # ai -> a + i, au -> a + u
        table = KANA.get(row, KANA[None]) if unit["c"] else KANA[None]
        out.append(table[VOWEL_INDEX[pieces[0]]])
        if len(pieces) > 1:
            out.append(KANA[None][VOWEL_INDEX[pieces[1]]])
        if unit["long"]:
            out.append("ー")
    return "".join(out)


# Hangul: initial consonant index (0-18), vowel index (0-20), final index (0-27).
HANGUL_INITIAL = {"k": 1, "kh": 15, "g": 0, "gh": 0, "ng": 2, "c": 13, "ch": 14, "j": 12, "jh": 12, "n": 2, "t": 4,
                  "th": 16, "d": 3, "dh": 3, "p": 8, "ph": 17, "b": 7, "bh": 7, "m": 6, "y": 11, "r": 5, "l": 5,
                  "v": 11, "sh": 9, "s": 9, "h": 18, "z": 12, "f": 17}
HANGUL_VOWEL = {"a": 0, "i": 20, "u": 13, "e": 5, "o": 8}
HANGUL_Y = {"a": 2, "i": 20, "u": 17, "e": 7, "o": 12}          # ya yi yu ye yo (also for sh: 샤)
HANGUL_W = {"a": 9, "i": 16, "u": 13, "e": 15, "o": 14}         # wa wi wu we wo
HANGUL_FINAL = {"k": 1, "kh": 1, "g": 1, "gh": 1, "n": 4, "ng": 21, "m": 16, "r": 8, "l": 8, "p": 17, "ph": 17,
                "b": 17, "bh": 17, "t": 19, "th": 19, "d": 19, "dh": 19}
EU = 18                                                          # ㅡ, the vowel for a consonant alone


def _hangul(initial, vowel, final=0):
    """
    One hangul syllable block.

    Inputs:
        initial (int): Initial consonant index (11 = silent ㅇ).
        vowel (int):   Vowel index.
        final (int):   Final consonant index (0 = none).

    Returns:
        str: The syllable.
    """
    return chr(0xAC00 + (initial * 21 + vowel) * 28 + final)


def _hangul_word(word):
    """
    One word in hangul.

    Inputs:
        word (list[tuple]): Sounds of one word.

    Returns:
        str: Hangul.
    """
    units, blocks = syllables(word), []                # blocks: [initial, vowel, final]

    def attach(final):
        """Put a final consonant on the last block when it has none; return True when done."""
        if blocks and blocks[-1][2] == 0 and final:
            blocks[-1][2] = final
            return True
        return False

    for number, unit in enumerate(units):
        if unit["mark"] == "ṁ":
            if not attach(16):
                blocks.append([11, EU, 16])
            continue
        if unit["mark"] == "ḥ":
            blocks.append([18, HANGUL_VOWEL[_last_vowel(units[:number])], 0])
            continue
        sound = SOUND.get(unit["c"], "") if unit["c"] else None
        vowel = unit["v"]
        if sound and vowel is None:
            nxt = units[number + 1] if number + 1 < len(units) else None
            if nxt and nxt.get("c") and attach(HANGUL_FINAL.get(sound, 0)):
                continue
            if sound == "y":
                blocks.append([11, 20, 0])
            elif sound == "v":
                blocks.append([11, 13, 0])
            elif sound == "sh":
                blocks.append([9, 20, 0])
            else:
                blocks.append([HANGUL_INITIAL.get(sound, 11), EU, 0])
            continue
        parts = [vowel] if vowel in HANGUL_VOWEL else ["a", vowel[1]]
        initial = HANGUL_INITIAL.get(sound, 11) if sound else 11
        table = HANGUL_Y if sound in ("y", "sh") else HANGUL_W if sound == "v" else HANGUL_VOWEL
        blocks.append([initial, table[parts[0]], 0])
        if len(parts) > 1:
            blocks.append([11, HANGUL_VOWEL[parts[1]], 0])
    return "".join(_hangul(*block) for block in blocks)


PINYIN_INITIAL = {"k": "g", "kh": "k", "g": "g", "gh": "g", "ng": "n", "c": "zh", "ch": "ch", "j": "zh", "jh": "zh",
                  "n": "n", "t": "d", "th": "t", "d": "d", "dh": "d", "p": "b", "ph": "p", "b": "b", "bh": "b",
                  "m": "m", "y": "y", "r": "l", "l": "l", "v": "w", "sh": "sh", "s": "s", "h": "h", "z": "z", "f": "f"}
PINYIN_FINAL = {"a": "a", "i": "i", "u": "u", "e": "ei", "o": "o", "ai": "ai", "au": "ao"}
PINYIN_BARE = {"s": "si", "sh": "shi", "z": "zi", "zh": "zhi", "ch": "chi", "y": "yi", "w": "wu", "f": "fu",
               "b": "bo", "p": "po", "m": "mu"}


def _pinyin_word(word):
    """
    One word as Pinyin-style syllables joined by hyphens.

    Inputs:
        word (list[tuple]): Sounds of one word.

    Returns:
        str: E.g. "na-mo-si-dei".
    """
    units, parts = syllables(word), []
    for number, unit in enumerate(units):
        if unit["mark"] == "ṁ":
            if parts and parts[-1][-1] in "aeiou":
                parts[-1] += "n"
            else:
                parts.append("en")
            continue
        if unit["mark"] == "ḥ":
            parts.append("h" + PINYIN_FINAL[_last_vowel(units[:number])])
            continue
        sound = SOUND.get(unit["c"], "") if unit["c"] else None
        initial = PINYIN_INITIAL.get(sound, "") if sound else ""
        if sound and unit["v"] is None:
            if sound in ("n", "ng", "m") and parts and parts[-1][-1] in "aeiou":
                parts[-1] += "ng" if sound == "ng" else "n"
            else:
                parts.append(PINYIN_BARE.get(initial, initial + "e"))
            continue
        final = PINYIN_FINAL.get(unit["v"], "a")
        if initial == "y":
            parts.append({"i": "yi", "u": "you", "ei": "ye"}.get(final, "y" + final))
        elif initial == "w":
            parts.append({"u": "wu", "i": "wei", "ei": "wei", "o": "wo"}.get(final, "w" + final))
        elif not initial:
            parts.append({"i": "yi", "u": "wu", "o": "ou"}.get(final, final))
        else:
            parts.append(initial + final)
    return "-".join(parts)


def _syllabic(iso_text, word_function):
    """
    Write ISO text word by word with a syllable-based writer.

    Inputs:
        iso_text (str):          ISO 15919 text.
        word_function (callable): Writes one word (list of sounds).

    Returns:
        str: The text.
    """
    out = []
    for is_word, part in words(tokens(iso_text)):
        out.append(word_function(part) if is_word else part)
    return "".join(out)


def from_iso(iso_text, target):
    """
    Write ISO 15919 text in one of the sound-based scripts made by this file.

    Inputs:
        iso_text (str): ISO 15919 text.
        target (str):   "greek", "armenian", "georgian", "hebrew", "arabic", "katakana", "hangul" or "pinyin".

    Returns:
        str: The text in that script.

    Raises:
        ToolboxError: For any other target.
    """
    if target in ALPHABETS:
        return _alphabet(iso_text, ALPHABETS[target], final_sigma=target == "greek")
    if target == "hebrew":
        return _abjad(iso_text, HEBREW_C, HEBREW_V, "א", marks={"ṁ": "ם", "m̐": "ם", "ḥ": "ה"},
                      finals=HEBREW_FINAL)
    if target == "arabic":
        dandas = iso_text.replace("।", "،").replace("॥", "۔")
        return _abjad(dandas, ARABIC_C, ARABIC_V, "ا", bare=SUKUN,
                      marks={"ṁ": "نْ", "m̐": "نْ", "ḥ": "هْ"})
    if target == "katakana":
        return _syllabic(iso_text, _katakana_word)
    if target == "hangul":
        return _syllabic(iso_text, _hangul_word)
    if target == "pinyin":
        return _syllabic(iso_text, _pinyin_word)
    raise ToolboxError(f"'{target}' is not one of this file's own scripts.")


# ---------------------------------------------------------------------------
# Library scripts with fixes
# ---------------------------------------------------------------------------
THAI_CONSONANTS = "กขฃคฅฆงจฉชซฌญฎฏฐฑฒณดตถทธนบปผฝพฟภมยรลวศษสหฬอฮฤฦ"
LAO_CONSONANTS = "ກຂຄຆງຈຉຊຌຍຎຏຐຑຒຓດຕຖທຘນບປຜຝພຟຠມຢຣລວຨຩສຫຬອຮ"
PREPOSED = {"thai": ("เแโไใ", THAI_CONSONANTS, "\u0e3a"), "lao": ("ເແໂໄໃ", LAO_CONSONANTS, "\u0eba")}


def fix_preposed_vowels(text, script):
    """
    Put Thai or Lao vowels that are written first (เ แ โ ไ ใ) in front of the consonants that start their
    syllable. The library writes them after the consonant (กฺษเ for kṣē).
      - at the start of a word, or when the cluster ends in ร ล ว ย (tr, kr, pr ...), the whole cluster starts
        the syllable: เกฺษ (kṣē), เตฺร (trē);
      - otherwise the first consonants close the syllable before, so only the last one moves: วาศฺไจว (vāścaiva).

    Inputs:
        text (str):   Thai or Lao text from the library.
        script (str): "thai" or "lao".

    Returns:
        str: The corrected text.
    """
    vowels, consonants, phinthu = PREPOSED[script]
    glides = "รลวย" if script == "thai" else "ຣລວຍ"
    pattern = re.compile(f"((?:[{consonants}]{phinthu})*)([{consonants}])([{vowels}])")

    def move(match):
        """Rebuild one cluster with its vowel in the right place."""
        cluster, last, vowel = match.group(1), match.group(2), match.group(3)
        start = match.start()
        at_word_start = start == 0 or not ("\u0e00" <= text[start - 1] <= "\u0eff")
        if cluster and (at_word_start or last in glides):
            return vowel + cluster + last
        return cluster + vowel + last

    return pattern.sub(move, text)


def _library(devanagari, scheme):
    """
    Convert Devanagari with the indic-transliteration library (through transliterate.py's checks).

    Inputs:
        devanagari (str): Devanagari text.
        scheme (str):     A library scheme.

    Returns:
        str: The converted text.

    Raises:
        ToolboxError: If the library is missing or fails.
    """
    return ltrans._library_convert(devanagari, "devanagari", scheme)


def _sinhala(devanagari):
    """
    Devanagari -> Sinhala, keeping the verse marks (the library turns । into "." and ॥ into "..").

    Inputs:
        devanagari (str): Devanagari text.

    Returns:
        str: Sinhala text (। -> "." and ॥ -> "෴", the Sinhala verse mark).
    """
    pieces = re.split("([।॥])", devanagari)
    return "".join({"।": ".", "॥": "෴"}.get(piece) or (_library(piece, "sinhala") if piece else "")
                   for piece in pieces)


# ---------------------------------------------------------------------------
# One target, and all targets
# ---------------------------------------------------------------------------
def targets():
    """
    Every target, in page order.

    Inputs:
        None.

    Returns:
        list[dict]: {"key", "group", "name", "where", "script_code", "font"}.
    """
    out = []
    for key, (name, languages, code) in INDIAN.items():
        out.append({"key": key, "group": "indian", "name": name, "where": ", ".join(languages),
                    "script_code": code, "font": None})
    for key, (name, _scheme, code, font) in HISTORIC.items():
        out.append({"key": key, "group": "historic", "name": name, "where": "India (old manuscripts and inscriptions)",
                    "script_code": code, "font": font})
    for key, (name, where, _scheme, code, font) in WORLD.items():
        out.append({"key": key, "group": "world", "name": name, "where": where, "script_code": code, "font": font})
    for key, name in ROMAN.items():
        out.append({"key": key, "group": "roman", "name": name, "where": "Latin letters", "script_code": "Latn",
                    "font": "Noto Sans"})
    return out


TARGET_INFO = {item["key"]: item for item in targets()}


def prepare(text, source=None, language=None):
    """
    The common middle steps: the text in Devanagari and in ISO 15919, and its language.

    Inputs:
        text (str):            The text (any Indian script, or Latin letters in a named romanisation).
        source (str | None):   For Latin input: "iso", "iast", "itrans" or "hk".
        language (str | None): The text's language if known (else detected without AI).

    Returns:
        dict: {"text", "devanagari", "iso" (full), "iso_spoken" (silent final a dropped for modern languages),
               "language", "converted" (pieces turned into Devanagari)}.

    Raises:
        ToolboxError: If the text is too long or the library is missing.
    """
    text = unicodedata.normalize("NFC", str(text or ""))
    if language is None:
        try:
            from toolbox.languages.detect import detect
            language = detect(text).get("language") or None
        except Exception:                               # detection is a help, not a must
            language = None
    middle = ltrans.transliterate(text, "devanagari", source=source, language=language)
    devanagari = middle["text"]
    already = sum(1 for ch in devanagari if "\u0900" <= ch <= "\u097f")
    iso = _library(devanagari, "iso")
    spoken = iso if language == "sanskrit" else ltrans._drop_final_a(iso)
    return {"text": text, "devanagari": devanagari, "iso": iso, "iso_spoken": spoken, "language": language,
            "converted": middle["converted"] + (1 if already else 0)}


def convert_prepared(prepared, key, source=None):
    """
    Make one target from the prepared middle steps.

    Inputs:
        prepared (dict):     From prepare().
        key (str):           A target key (see targets()).
        source (str | None): The romanisation of Latin input (passed on to transliterate.py).

    Returns:
        dict: {"key", "name", "group", "where", "text", "approximate", "note", "script_code", "font", "rtl"}.

    Raises:
        ToolboxError: For an unknown key or a library problem.
    """
    if key not in TARGET_INFO:
        raise ToolboxError(f"Unknown script '{key}'. Choose one of: {', '.join(TARGET_INFO)}.")
    info = TARGET_INFO[key]
    language = prepared.get("language")
    if info["group"] == "indian":
        # "kashmiri" and "sindhi" name the language, so transliterate.py picks Perso-Arabic in that language's way
        text = ltrans.transliterate(prepared["text"], key, source=source, language=language)["text"]
    elif info["group"] == "historic":
        scheme = HISTORIC[key][1]
        text = _library(prepared["devanagari"], scheme)
    elif info["group"] == "world":
        scheme = WORLD[key][2]
        if scheme is None:
            text = from_iso(prepared["iso_spoken"], key)
        elif key == "sinhala":
            text = _sinhala(prepared["devanagari"])
        else:
            text = _library(prepared["devanagari"], scheme)
            if key in PREPOSED:
                text = fix_preposed_vowels(text, key)
    else:
        text = ltrans.transliterate(prepared["text"], key, source=source, language=language)["text"]
    if key in DIGITS:                                   # १ / 1 -> ۱ or ᱑
        text = text.translate({ord(src): DIGITS[key][n] for digits in ("०१२३४५६७८९", "0123456789")
                               for n, src in enumerate(digits)})
    return {**info, "text": unicodedata.normalize("NFC", text), "approximate": key in APPROXIMATE,
            "note": NOTES.get(key, ""), "rtl": key in RTL}


def convert(text, key, source=None, language=None):
    """
    Write a text in one script.

    Inputs:
        text (str):            The text.
        key (str):             A target key (see targets()).
        source (str | None):   For Latin input: its romanisation.
        language (str | None): The text's language if known.

    Returns:
        dict: As convert_prepared(), plus "converted" (0 when there was nothing to convert).

    Raises:
        ToolboxError: For an unknown key, a text over 50,000 characters or a library problem.
    """
    prepared = prepare(text, source, language)
    return {**convert_prepared(prepared, key, source), "converted": prepared["converted"]}


def convert_all(text, source=None, language=None, keys=None):
    """
    Write a text in every script at once (in parallel threads).

    Inputs:
        text (str):              The text (at most MAX_ALL_CHARS characters).
        source (str | None):     For Latin input: its romanisation.
        language (str | None):   The text's language if known.
        keys (list[str] | None): Only these targets (None = all).

    Returns:
        dict: {"language", "devanagari", "iso", "converted", "results": [one dict per target as
               convert_prepared(), or with "error" instead of "text" when that target failed]}.

    Raises:
        ToolboxError: If the text is empty or too long, or nothing could be prepared.
    """
    text = str(text or "")
    if not text.strip():
        raise ToolboxError("Type or paste a text first.")
    if len(text) > MAX_ALL_CHARS:
        raise ToolboxError(f"Every script at once works on up to {MAX_ALL_CHARS:,} characters "
                           f"(this text has {len(text):,}). Convert a shorter part, or one script at a time.")
    prepared = prepare(text, source, language)
    wanted = [key for key in (keys or TARGET_INFO) if key in TARGET_INFO]
    outcomes = parallel.map_threads(lambda key: convert_prepared(prepared, key, source), wanted)
    results = []
    for key, (status, value) in zip(wanted, outcomes):
        if status == "ok":
            results.append(value)
        else:
            results.append({**TARGET_INFO[key], "text": "", "error": f"{type(value).__name__}: {value}",
                            "approximate": False, "note": "", "rtl": key in RTL})
    return {"language": prepared["language"], "devanagari": prepared["devanagari"], "iso": prepared["iso"],
            "converted": prepared["converted"], "results": results}


def card_html(result, language_code="sa"):
    """
    One target as a palm-leaf card for the web page (every piece of text is escaped).

    Inputs:
        result (dict):       One item of convert_all()["results"].
        language_code (str): The text's language code, for the lang attribute (e.g. "sa" -> "sa-Grek").

    Returns:
        str: HTML.
    """
    from toolbox.languages import fonts
    if result.get("font"):
        font = f"'{result['font']}', 'Noto Sans', sans-serif"
    else:
        font = fonts.css_font_stack(result["key"])
    badge = ' <span class="approx" title="Some sounds cannot be shown exactly">≈</span>' if result.get(
        "approximate") else ""
    body = (f'<div class="error">{html.escape(result["error"])}</div>' if result.get("error") else
            f'<div class="indic-text" lang="{html.escape(language_code)}-{html.escape(result["script_code"])}" '
            f'dir="{"rtl" if result.get("rtl") else "ltr"}" style="font-family:{html.escape(font, quote=True)}">'
            f'{html.escape(result.get("text", ""))}</div>')
    return (f'<div class="palm-card script-card"><h4>{html.escape(result["name"])}{badge}</h4>'
            f'<div class="where">{html.escape(result["where"])}</div>{body}</div>')


def fonts_css(results):
    """
    Load the web fonts the cards need, one stylesheet per font (an unknown font cannot break the others).

    Inputs:
        results (list[dict]): Cards from convert_all().

    Returns:
        str: "<style>@import ...</style>" (empty when no extra font is needed).
    """
    families = sorted({r["font"] for r in results if r.get("font") and r["font"] != "Noto Sans"})
    imports = "".join(f"@import url('https://fonts.googleapis.com/css2?family={f.replace(' ', '+')}"
                      f"&display=swap');" for f in families)
    return f"<style>{imports}</style>" if imports else ""


def as_text(result):
    """
    Every script as one plain-text document (for the download button).

    Inputs:
        result (dict): From convert_all().

    Returns:
        str: Sections per group, one "name: text" block per target.
    """
    lines = []
    for group, title in GROUPS:
        items = [r for r in result["results"] if r["group"] == group]
        if not items:
            continue
        lines += [f"== {title} ==", ""]
        for item in items:
            mark = " (approximate)" if item.get("approximate") else ""
            lines += [f"{item['name']}{mark} – {item['where']}", item.get("text") or item.get("error", ""), ""]
    return "\n".join(lines).strip() + "\n"
