"""
toolbox/languages/scripts.py

The writing systems (scripts) the assistant knows: their Unicode ranges, digits, writing direction,
sentence-ending marks and fonts. Everything else in toolbox/languages builds on this table.

What happens in this file:
  - SCRIPTS: one entry per script - Devanagari, Bengali, Assamese (Bengali letters ৰ ৱ), Gurmukhi,
    Gujarati, Odia, Tamil, Telugu, Kannada, Malayalam, Ol Chiki, Meetei Mayek, Tirhuta, Perso-Arabic,
    Latin, Cyrillic, Greek, Hebrew, Han (Chinese characters), Kana (Japanese), Hangul (Korean), Thai,
    Sinhala, Tibetan and Myanmar. Assamese is a variant of the Bengali block (same Unicode range).
  - script_of_char(ch): which script a character belongs to ("" for spaces, digits and punctuation
    that every script shares).
  - script_counts(text): how many letters of each script a text has.
  - script_runs(text): the text cut into pieces that each use one script (used by transliteration
    and by detection of mixed text such as Hindi with English words).
  - digits_of(script) / sentence_ends(): native digits and the full stops of every script.

Nothing here needs a network or a library outside Python.
"""

import unicodedata

# key -> details. "ranges" are inclusive (start, end) code points.
SCRIPTS = {
    "devanagari": {"name": "Devanagari", "ranges": [(0x0900, 0x097F), (0xA8E0, 0xA8FF), (0x1CD0, 0x1CFF)],
                   "digit_zero": 0x0966, "direction": "ltr", "font": "NotoSansDevanagari",
                   "google_font": "Noto Sans Devanagari", "ends": "।॥"},
    "bengali": {"name": "Bengali", "ranges": [(0x0980, 0x09FF)], "digit_zero": 0x09E6, "direction": "ltr",
                "font": "NotoSansBengali", "google_font": "Noto Sans Bengali", "ends": "।॥"},
    "assamese": {"name": "Assamese (Bengali-Assamese)", "ranges": [], "variant_of": "bengali",
                 "digit_zero": 0x09E6, "direction": "ltr", "font": "NotoSansBengali",
                 "google_font": "Noto Sans Bengali", "ends": "।॥"},
    "gurmukhi": {"name": "Gurmukhi", "ranges": [(0x0A00, 0x0A7F)], "digit_zero": 0x0A66, "direction": "ltr",
                 "font": "NotoSansGurmukhi", "google_font": "Noto Sans Gurmukhi", "ends": "।॥"},
    "gujarati": {"name": "Gujarati", "ranges": [(0x0A80, 0x0AFF)], "digit_zero": 0x0AE6, "direction": "ltr",
                 "font": "NotoSansGujarati", "google_font": "Noto Sans Gujarati", "ends": "."},
    "odia": {"name": "Odia", "ranges": [(0x0B00, 0x0B7F)], "digit_zero": 0x0B66, "direction": "ltr",
             "font": "NotoSansOriya", "google_font": "Noto Sans Oriya", "ends": "।॥"},
    "tamil": {"name": "Tamil", "ranges": [(0x0B80, 0x0BFF), (0x11FC0, 0x11FFF)], "digit_zero": 0x0BE6,
              "direction": "ltr", "font": "NotoSansTamil", "google_font": "Noto Sans Tamil", "ends": "."},
    "telugu": {"name": "Telugu", "ranges": [(0x0C00, 0x0C7F)], "digit_zero": 0x0C66, "direction": "ltr",
               "font": "NotoSansTelugu", "google_font": "Noto Sans Telugu", "ends": "."},
    "kannada": {"name": "Kannada", "ranges": [(0x0C80, 0x0CFF)], "digit_zero": 0x0CE6, "direction": "ltr",
                "font": "NotoSansKannada", "google_font": "Noto Sans Kannada", "ends": "."},
    "malayalam": {"name": "Malayalam", "ranges": [(0x0D00, 0x0D7F)], "digit_zero": 0x0D66, "direction": "ltr",
                  "font": "NotoSansMalayalam", "google_font": "Noto Sans Malayalam", "ends": "."},
    "ol_chiki": {"name": "Ol Chiki", "ranges": [(0x1C50, 0x1C7F)], "digit_zero": 0x1C50, "direction": "ltr",
                 "font": "NotoSansOlChiki", "google_font": "Noto Sans Ol Chiki", "ends": "᱾᱿"},
    "meetei_mayek": {"name": "Meetei Mayek", "ranges": [(0xABC0, 0xABFF), (0xAAE0, 0xAAFF)],
                     "digit_zero": 0xABF0, "direction": "ltr", "font": "NotoSansMeeteiMayek",
                     "google_font": "Noto Sans Meetei Mayek", "ends": "꯫"},
    "tirhuta": {"name": "Tirhuta (Mithilakshar)", "ranges": [(0x11480, 0x114DF)], "digit_zero": 0x114D0,
                "direction": "ltr", "font": "NotoSansTirhuta", "google_font": "Noto Sans Tirhuta", "ends": "।॥"},
    "perso_arabic": {"name": "Perso-Arabic", "ranges": [(0x0600, 0x06FF), (0x0750, 0x077F), (0x08A0, 0x08FF),
                                                        (0xFB50, 0xFDFF), (0xFE70, 0xFEFF)],
                     "digit_zero": 0x06F0, "direction": "rtl", "font": "NotoNaskhArabic",
                     "google_font": "Noto Naskh Arabic", "ends": "۔.؟"},
    "latin": {"name": "Latin", "ranges": [(0x0041, 0x005A), (0x0061, 0x007A), (0x00C0, 0x024F),
                                          (0x1E00, 0x1EFF)],
              "digit_zero": 0x0030, "direction": "ltr", "font": "DejaVuSans", "google_font": "Noto Sans",
              "ends": ".?!"},
    "cyrillic": {"name": "Cyrillic", "ranges": [(0x0400, 0x052F)], "digit_zero": 0x0030, "direction": "ltr",
                 "font": "DejaVuSans", "google_font": "Noto Sans", "ends": ".?!"},
    "greek": {"name": "Greek", "ranges": [(0x0370, 0x03FF), (0x1F00, 0x1FFF)], "digit_zero": 0x0030,
              "direction": "ltr", "font": "DejaVuSans", "google_font": "Noto Sans", "ends": ".;"},
    "hebrew": {"name": "Hebrew", "ranges": [(0x0590, 0x05FF)], "digit_zero": 0x0030, "direction": "rtl",
               "font": "NotoSansHebrew", "google_font": "Noto Sans Hebrew", "ends": ".?!"},
    "han": {"name": "Han (Chinese characters)", "ranges": [(0x4E00, 0x9FFF), (0x3400, 0x4DBF), (0xF900, 0xFAFF),
                                                          (0x20000, 0x2A6DF)],
            "digit_zero": 0x0030, "direction": "ltr", "font": "NotoSansSC", "google_font": "Noto Sans SC",
            "ends": "。！？"},
    "kana": {"name": "Kana (Japanese)", "ranges": [(0x3040, 0x30FF), (0x31F0, 0x31FF), (0xFF66, 0xFF9F)],
             "digit_zero": 0x0030, "direction": "ltr", "font": "NotoSansJP", "google_font": "Noto Sans JP",
             "ends": "。！？"},
    "hangul": {"name": "Hangul (Korean)", "ranges": [(0x1100, 0x11FF), (0x3130, 0x318F), (0xAC00, 0xD7AF)],
               "digit_zero": 0x0030, "direction": "ltr", "font": "NotoSansKR", "google_font": "Noto Sans KR",
               "ends": ".?!"},
    "thai": {"name": "Thai", "ranges": [(0x0E00, 0x0E7F)], "digit_zero": 0x0E50, "direction": "ltr",
             "font": "NotoSansThai", "google_font": "Noto Sans Thai", "ends": " "},
    "sinhala": {"name": "Sinhala", "ranges": [(0x0D80, 0x0DFF)], "digit_zero": 0x0030, "direction": "ltr",
                "font": "NotoSansSinhala", "google_font": "Noto Sans Sinhala", "ends": "."},
    "tibetan": {"name": "Tibetan", "ranges": [(0x0F00, 0x0FFF)], "digit_zero": 0x0F20, "direction": "ltr",
                "font": "NotoSerifTibetan", "google_font": "Noto Serif Tibetan", "ends": "།༎"},
    "myanmar": {"name": "Myanmar (Burmese)", "ranges": [(0x1000, 0x109F)], "digit_zero": 0x1040,
                "direction": "ltr", "font": "NotoSansMyanmar", "google_font": "Noto Sans Myanmar", "ends": "။"},
}

# Characters every Indian script shares (the Devanagari full stops are used by Bengali, Odia, Gurmukhi ...)
SHARED_MARKS = {"\u0964", "\u0965"}
_LOOKUP = sorted((start, end, key) for key, data in SCRIPTS.items() for start, end in data["ranges"])


def script_of_char(ch):
    """
    Which script one character belongs to.

    Inputs:
        ch (str): One character.

    Returns:
        str: A SCRIPTS key, or "" for spaces, digits, punctuation, the shared full stops । ॥ and
             characters of scripts this module does not know.
    """
    try:
        if not ch or ch in SHARED_MARKS:
            return ""
        category = unicodedata.category(ch)
        if not (category.startswith("L") or category.startswith("M")):
            return ""
        point = ord(ch)
        for start, end, key in _LOOKUP:
            if start <= point <= end:
                return key
            if point < start:
                break
        return ""
    except (TypeError, ValueError):
        return ""


def script_counts(text):
    """
    Count the letters of each script in a text.

    Inputs:
        text (str): Any text.

    Returns:
        dict: script key -> number of letters (vowel signs included), largest first.
    """
    counts = {}
    for ch in str(text or ""):
        key = script_of_char(ch)
        if key:
            counts[key] = counts.get(key, 0) + 1
    return dict(sorted(counts.items(), key=lambda item: -item[1]))


def main_script(text):
    """
    The script most of a text's letters use.

    Inputs:
        text (str): Any text.

    Returns:
        str: A SCRIPTS key, or "" when the text has no letters.
    """
    counts = script_counts(text)
    return next(iter(counts), "")


def script_runs(text):
    """
    Cut a text into pieces that each use one script. Spaces, digits and punctuation stay with the
    piece before them (so "नमस्ते, Ram!" gives ["नमस्ते, ", "Ram!"]).

    Inputs:
        text (str): Any text.

    Returns:
        list[tuple[str, str]]: (script key or "", piece) in order; joining the pieces gives the text back.
    """
    runs = []
    for ch in str(text or ""):
        key = script_of_char(ch)
        if runs and (key == "" or key == runs[-1][0] or runs[-1][0] == ""):
            current_key = runs[-1][0] or key
            runs[-1] = (current_key, runs[-1][1] + ch)
        else:
            runs.append((key, ch))
    return runs


def digits_of(script):
    """
    The ten digits a script uses (Western digits for scripts without their own).

    Inputs:
        script (str): A SCRIPTS key.

    Returns:
        str: Ten characters, "0" to "9" in that script.
    """
    data = SCRIPTS.get(script) or SCRIPTS["latin"]
    zero = data.get("digit_zero", 0x30)
    return "".join(chr(zero + n) for n in range(10))


def sentence_ends():
    """
    Every sentence-ending mark of every script (used to split long texts into sentences).

    Inputs:
        None.

    Returns:
        str: The marks, e.g. ". ? ! । ॥ ۔ ؟ 。 ！ ？ ᱾ ᱿ ꯫ ། ။".
    """
    marks = set(".?!")
    for data in SCRIPTS.values():
        marks.update(mark for mark in data.get("ends", "") if not mark.isspace())
    return "".join(sorted(marks))


def is_rtl(script):
    """
    Whether a script is written right to left.

    Inputs:
        script (str): A SCRIPTS key.

    Returns:
        bool: True for Perso-Arabic and Hebrew.
    """
    return (SCRIPTS.get(script) or {}).get("direction") == "rtl"
