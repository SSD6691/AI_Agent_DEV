"""
toolbox/languages/numbers.py

Numbers in Indian and world languages.

What happens in this file:
  - to_native_digits(text, language_or_script): 2026 -> २०२६ (Hindi), ২০২৬ (Bengali), ௨௦௨௬ (Tamil),
    ᱒᱐᱒᱖ (Santali), ꯲꯰꯲꯶ (Manipuri), ۲۰۲۶ (Urdu), ٢٠٢٦ (Arabic) ...
  - to_ascii_digits(text): any of those digits back to 0-9 (Unicode knows the value of every digit).
  - group_indian(number): 1234567 -> "12,34,567" (lakh and crore grouping); group_international -> "1,234,567".
  - number_to_words(number, language): words in the Indian system (thousand, lakh, crore):
        english - "twelve lakh thirty-four thousand five hundred sixty-seven"
        hindi   - "बारह लाख चौंतीस हज़ार पाँच सौ सड़सठ" (every number 1-99 has its own word in Hindi)
        tamil   - "பன்னிரண்டு லட்சத்து முப்பத்துநாலாயிரத்து ஐந்நூற்று அறுபத்தேழு" (grammar/dravidian_tools.py)
        telugu  - "పన్నెండు లక్షల ముప్పై నాలుగు వేల ఐదు వందల అరవై ఏడు"
    Other languages raise a clear error (their irregular forms are not built in yet).
"""

import unicodedata

from toolbox.errors import ToolboxError
from toolbox.languages import LANGUAGES, find_language
from toolbox.languages.scripts import SCRIPTS, digits_of

HINDI_1_99 = ("एक दो तीन चार पाँच छह सात आठ नौ दस ग्यारह बारह तेरह चौदह पंद्रह सोलह सत्रह अठारह उन्नीस बीस "
              "इक्कीस बाईस तेईस चौबीस पच्चीस छब्बीस सत्ताईस अट्ठाईस उनतीस तीस इकतीस बत्तीस तैंतीस चौंतीस "
              "पैंतीस छत्तीस सैंतीस अड़तीस उनतालीस चालीस इकतालीस बयालीस तैंतालीस चवालीस पैंतालीस छियालीस "
              "सैंतालीस अड़तालीस उनचास पचास इक्यावन बावन तिरपन चौवन पचपन छप्पन सत्तावन अट्ठावन उनसठ साठ इकसठ "
              "बासठ तिरसठ चौंसठ पैंसठ छियासठ सड़सठ अड़सठ उनहत्तर सत्तर इकहत्तर बहत्तर तिहत्तर चौहत्तर पचहत्तर "
              "छिहत्तर सतहत्तर अठहत्तर उन्यासी अस्सी इक्यासी बयासी तिरासी चौरासी पचासी छियासी सत्तासी अट्ठासी "
              "नवासी नब्बे इक्यानवे बानवे तिरानवे चौरानवे पंचानवे छियानवे सत्तानवे अट्ठानवे निन्यानवे").split()
ENGLISH_UNITS = ("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen "
                 "sixteen seventeen eighteen nineteen").split()
ENGLISH_TENS = "  twenty thirty forty fifty sixty seventy eighty ninety".split(" ")
WORDS = {
    "english": {"zero": "zero", "hundred": "hundred", "thousand": "thousand", "lakh": "lakh", "crore": "crore",
                "minus": "minus"},
    "hindi": {"zero": "शून्य", "hundred": "सौ", "thousand": "हज़ार", "lakh": "लाख", "crore": "करोड़", "minus": "ऋण"},
}
MAX_WORDS = 10 ** 15                                 # up to 99,99,999 crore


def _script_for(language_or_script):
    """
    The digit script for a language or script name.

    Inputs:
        language_or_script (str): A language ("hindi", "tamil", "urdu") or a script key ("bengali").

    Returns:
        str: A script key.

    Raises:
        ToolboxError: If the name is unknown.
    """
    name = str(language_or_script or "").strip().lower()
    if name in SCRIPTS:
        return name
    key = find_language(name)
    if not key:
        raise ToolboxError(f"Unknown language or script '{language_or_script}'.")
    return LANGUAGES[key].get("digits") or "latin"


def to_native_digits(text, language_or_script):
    """
    Write the digits 0-9 of a text in a language's own digits.

    Inputs:
        text (str | int):         The text or number.
        language_or_script (str): E.g. "hindi", "bengali", "santali", "urdu", "arabic" or a script key.

    Returns:
        str: The text with its digits replaced (other characters unchanged).

    Raises:
        ToolboxError: If the language or script is unknown.
    """
    key = find_language(language_or_script)
    if key and LANGUAGES[key].get("digits_zero"):
        zero = LANGUAGES[key]["digits_zero"]
        digits = "".join(chr(zero + n) for n in range(10))
    else:
        digits = digits_of(_script_for(language_or_script))
    return "".join(digits[int(ch)] if "0" <= ch <= "9" else ch for ch in str(text))


def to_ascii_digits(text):
    """
    Turn digits of any script into 0-9 (२०२६ -> 2026, ௨௦௨௬ -> 2026, ۲۰۲۶ -> 2026).

    Inputs:
        text (str): Any text.

    Returns:
        str: The text with every decimal digit written as 0-9.
    """
    out = []
    for ch in str(text or ""):
        try:
            out.append(str(unicodedata.decimal(ch)) if not ("0" <= ch <= "9") else ch)
        except (TypeError, ValueError):
            out.append(ch)
    return "".join(out)


def _as_int(number):
    """
    Read a whole number from an int or text (any script's digits, commas allowed).

    Inputs:
        number (int | str): The number.

    Returns:
        int: Its value.

    Raises:
        ToolboxError: If it is not a whole number.
    """
    if isinstance(number, bool):
        raise ToolboxError("Please give a whole number.")
    if isinstance(number, int):
        return number
    text = to_ascii_digits(str(number)).replace(",", "").replace("_", "").strip()
    try:
        return int(text)
    except ValueError:
        raise ToolboxError(f"'{number}' is not a whole number.") from None


def group_indian(number):
    """
    Group digits the Indian way: the last three, then pairs (12,34,567).

    Inputs:
        number (int | str): A whole number.

    Returns:
        str: The grouped number, e.g. "-1,00,00,000".

    Raises:
        ToolboxError: If it is not a whole number.
    """
    value = _as_int(number)
    sign, digits = ("-" if value < 0 else ""), str(abs(value))
    if len(digits) <= 3:
        return sign + digits
    head, tail = digits[:-3], digits[-3:]
    pairs = []
    while len(head) > 2:
        pairs.insert(0, head[-2:])
        head = head[:-2]
    return sign + ",".join([head] + pairs + [tail])


def group_international(number):
    """
    Group digits in threes (1,234,567).

    Inputs:
        number (int | str): A whole number.

    Returns:
        str: The grouped number.
    """
    return f"{_as_int(number):,}"


def _english_below_100(n):
    """
    English words for 0-99.

    Inputs:
        n (int): 0-99.

    Returns:
        str: E.g. "sixty-seven".
    """
    if n < 20:
        return ENGLISH_UNITS[n]
    tens, units = divmod(n, 10)
    return ENGLISH_TENS[tens] + (f"-{ENGLISH_UNITS[units]}" if units else "")


def _below_100(n, language):
    """
    Words for 1-99 in a language.

    Inputs:
        n (int):        1-99.
        language (str): "english" or "hindi".

    Returns:
        str: The words.
    """
    return HINDI_1_99[n - 1] if language == "hindi" else _english_below_100(n)


def _below_1000(n, language):
    """
    Words for 1-999.

    Inputs:
        n (int):        1-999.
        language (str): "english" or "hindi".

    Returns:
        str: The words, e.g. "five hundred sixty-seven" / "पाँच सौ सड़सठ".
    """
    hundreds, rest = divmod(n, 100)
    parts = []
    if hundreds:
        parts.append(f"{_below_100(hundreds, language)} {WORDS[language]['hundred']}")
    if rest:
        parts.append(_below_100(rest, language))
    return " ".join(parts)


def number_to_words(number, language="english"):
    """
    Write a whole number in words, in the Indian system (thousand, lakh, crore).

    Inputs:
        number (int | str): A whole number (any script's digits; commas allowed), up to 10^15.
        language (str):     "english", "hindi", "tamil" or "telugu".

    Returns:
        str: The words, e.g. 1234567 -> "twelve lakh thirty-four thousand five hundred sixty-seven".

    Raises:
        ToolboxError: For a language without number words yet, a non-number, or a number that is too big.
    """
    key = find_language(language) or str(language).lower()
    if key in ("tamil", "telugu"):                     # Dravidian words with their own joining rules
        from toolbox.languages.grammar.dravidian_tools import number_words
        value = _as_int(number)
        if value < 0:
            return ("கழித்தல் " if key == "tamil" else "మైనస్ ") + number_words(-value, key)
        return number_words(value, key)
    if key not in WORDS:
        raise ToolboxError(f"Numbers in words are available in {', '.join(sorted([*WORDS, 'tamil', 'telugu']))} "
                           "so far.")
    value = _as_int(number)
    if abs(value) >= MAX_WORDS:
        raise ToolboxError("That number is too big to write in words (up to 99,99,999 crore).")
    words = WORDS[key]
    if value == 0:
        return words["zero"]
    sign, value = ((words["minus"] + " ") if value < 0 else ""), abs(value)
    crores, value = divmod(value, 10 ** 7)
    lakhs, value = divmod(value, 10 ** 5)
    thousands, rest = divmod(value, 1000)
    parts = []
    if crores:
        crore_words = number_to_words(crores, key) if crores >= 100 else _below_100(crores, key)
        parts.append(f"{crore_words} {words['crore']}")
    if lakhs:
        parts.append(f"{_below_100(lakhs, key)} {words['lakh']}")
    if thousands:
        parts.append(f"{_below_100(thousands, key)} {words['thousand']}")
    if rest:
        parts.append(_below_1000(rest, key))
    return sign + " ".join(parts)
