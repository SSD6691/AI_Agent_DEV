"""
toolbox/languages/grammar/dravidian_tools.py

Exact tables for the Dravidian languages (no AI).

What happens in this file:
  - tamil_cases(noun): the eight common case forms of a Tamil noun, built by the noun's pattern:
        -ம் nouns          மரம் → மரத்தை, மரத்துக்கு, மரத்தில் (oblique stem -த்த-)
        -டு / -று nouns     வீடு → வீட்டை, வீட்டுக்கு (the consonant doubles)
        other -உ nouns     கதவு → கதவை, கதவுக்கு; short words take the v-glide: பசு → பசுவை
        vowel nouns        அம்மா → அம்மாவை (v-glide), தம்பி → தம்பியை, தம்பிக்கு (y-glide)
        consonant nouns    பால் → பாலை, பாலுக்கு; அவன் → அவனை
    Persons often take -இடம் for 'at / with' (அம்மாவிடம்); the table gives the general -இல் and says so.
  - tamil_verb(verb): present, past and future for every person of eight common verbs (செய், போ, வா, படி, சாப்பிடு,
    பார், கொடு, இரு), built from the verb's three tense stems.
  - number_words(number, language): numbers in words for Tamil (to 99,99,999 crore with the usual joined forms:
    இருபத்தொன்று, இருநூற்று ஐம்பது, மூவாயிரம், இருபத்தைந்தாயிரம்) and Telugu (ఇరవై ఒకటి, రెండు వందల యాభై, రెండు
    వేలు, లక్షలు, కోట్లు).
Words outside the known patterns are refused with a clear message, not guessed.
"""

from toolbox.errors import ToolboxError

PULLI = "்"
SIGNS = {"அ": "", "ஆ": "ா", "இ": "ி", "ஈ": "ீ", "உ": "ு", "ஊ": "ூ", "எ": "ெ", "ஏ": "ே", "ஐ": "ை", "ஒ": "ொ", "ஓ": "ோ",
         "ஔ": "ௌ"}
TAMIL_VOWEL_SIGNS = "ாிீுூெேைொோௌ"
LONG_VOWELS = "ாீூேைோௌஆஈஊஏஐஓஔ"                  # a long vowel before -டு / -று makes the consonant double
CASES = [("nominative", "எழுவாய்", ""), ("accusative", "இரண்டாம் வேற்றுமை (ஐ)", "ஐ"),
         ("dative", "நான்காம் வேற்றுமை (கு)", "உக்கு"), ("instrumental", "மூன்றாம் வேற்றுமை (ஆல்)", "ஆல்"),
         ("sociative", "மூன்றாம் வேற்றுமை (ஓடு)", "ஓடு"), ("genitive", "ஆறாம் வேற்றுமை (இன்)", "இன்"),
         ("locative", "ஏழாம் வேற்றுமை (இல்)", "இல்"), ("ablative", "ஐந்தாம் வேற்றுமை (இலிருந்து)", "இலிருந்து")]


def _join(stem, ending):
    """
    Join a stem that ends in a consonant with a dead mark (்) to an ending that starts with a vowel letter.

    Inputs:
        stem (str):   E.g. "மரத்த்".
        ending (str): E.g. "ஐ".

    Returns:
        str: E.g. "மரத்தை".
    """
    if not ending:
        return stem
    first, rest = ending[0], ending[1:]
    if stem.endswith(PULLI) and first in SIGNS:
        return stem[:-1] + SIGNS[first] + rest
    return stem + ending


def _syllables(word):
    """
    Count the vowel-carrying letters of a Tamil word (a rough syllable count).

    Inputs:
        word (str): Tamil.

    Returns:
        int: The count.
    """
    return sum(1 for index, ch in enumerate(word) if "\u0b85" <= ch <= "\u0bb9"
               and not (index + 1 < len(word) and word[index + 1] == PULLI))


def tamil_cases(noun):
    """
    The common case forms of a Tamil noun.

    Inputs:
        noun (str): The noun in Tamil script, e.g. மரம், வீடு, கதவு, அம்மா, தம்பி, பால்.

    Returns:
        dict: {"noun", "pattern", "forms": [{"case", "tamil_name", "form"}], "note"}.

    Raises:
        ToolboxError: For text that is not a Tamil word, or a pattern this tool does not know.
    """
    word = str(noun or "").strip()
    if not word or not all("\u0b80" <= ch <= "\u0bff" for ch in word):
        raise ToolboxError("Give a Tamil noun in Tamil script, e.g. மரம் or வீடு.")
    dative_direct = False
    if word.endswith("ம்"):
        stem, pattern = word[:-2] + "த்த்", "-ம் noun: oblique stem -த்த-"
    elif word.endswith(("டு", "று")) and len(word) > 2 and (word[-3] in LONG_VOWELS or _syllables(word) >= 3):
        consonant = word[-2]
        stem, pattern = word[:-1] + PULLI + consonant + PULLI, "-டு / -று noun: the consonant doubles"
    elif word.endswith("ு"):
        if _syllables(word) <= 2 and word[-3:-2] not in TAMIL_VOWEL_SIGNS and len(word) <= 3:
            stem, pattern = word + "வ்", "short -உ noun: v-glide"
        else:
            stem, pattern = word[:-1] + PULLI, "-உ noun: the u drops before a vowel"
    elif word[-1] in "ாூோௌ" or word[-1] in "ஆஊஓ":
        stem, pattern = word + "வ்", "noun ending in ā / ū / ō: v-glide"
    elif word[-1] in "ிீைே" or word[-1] in "இஈஐஏ":
        stem, pattern, dative_direct = word + "ய்", "noun ending in i / ī / ai / ē: y-glide", True
    elif word.endswith(PULLI) and word[-2] in "லளனணரயழ":
        stem, pattern = word, "noun ending in a consonant"
    else:
        raise ToolboxError(f"'{word}' does not fit the patterns this tool knows (-ம், -டு / -று, -உ, vowel endings, "
                           "-ல் -ள் -ன் -ண் -ர் -ய் -ழ்).")
    forms = []
    for case, tamil_name, ending in CASES:
        if not ending:
            form = word
        elif case == "dative" and dative_direct:
            form = word + "க்கு"                       # தம்பிக்கு, பூனைக்கு
        else:
            form = _join(stem, ending)
        forms.append({"case": case, "tamil_name": tamil_name, "form": form})
    return {"noun": word, "pattern": pattern, "forms": forms,
            "note": "For people, 'at / with' is usually -இடம் (அம்மாவிடம்) rather than -இல்."}


# ---------------------------------------------------------------------------
# Tamil verbs
# ---------------------------------------------------------------------------
TAMIL_VERBS = {
    "செய்": {"meaning": "to do", "present": "செய்கிற", "past": "செய்த", "future": "செய்வ"},
    "போ": {"meaning": "to go", "present": "போகிற", "past": "போன", "future": "போவ"},
    "வா": {"meaning": "to come", "present": "வருகிற", "past": "வந்த", "future": "வருவ"},
    "படி": {"meaning": "to read, to study", "present": "படிக்கிற", "past": "படித்த", "future": "படிப்ப"},
    "சாப்பிடு": {"meaning": "to eat", "present": "சாப்பிடுகிற", "past": "சாப்பிட்ட", "future": "சாப்பிடுவ"},
    "பார்": {"meaning": "to see", "present": "பார்க்கிற", "past": "பார்த்த", "future": "பார்ப்ப"},
    "கொடு": {"meaning": "to give", "present": "கொடுக்கிற", "past": "கொடுத்த", "future": "கொடுப்ப"},
    "இரு": {"meaning": "to be, to stay", "present": "இருக்கிற", "past": "இருந்த", "future": "இருப்ப"},
}
PERSONS = [("நான்", "I", "ஏன்"), ("நீ", "you (familiar)", "ஆய்"), ("அவன்", "he", "ஆன்"), ("அவள்", "she", "ஆள்"),
           ("நாங்கள் / நாம்", "we", "ஓம்"), ("நீங்கள்", "you (respectful / plural)", "ஈர்கள்"),
           ("அவர்கள்", "they", "ஆர்கள்")]


def tamil_verb(verb):
    """
    Present, past and future of a common Tamil verb for every person.

    Inputs:
        verb (str): One of TAMIL_VERBS (the imperative / root form, e.g. படி, வா).

    Returns:
        dict: {"verb", "meaning", "tenses": {"present" | "past" | "future": [{"pronoun", "english", "form"}]}}.

    Raises:
        ToolboxError: For verbs not in the list.
    """
    key = str(verb or "").strip()
    if key not in TAMIL_VERBS:
        raise ToolboxError(f"Tamil verb tables are available for: {', '.join(TAMIL_VERBS)}.")
    data = TAMIL_VERBS[key]
    tenses = {}
    for tense in ("present", "past", "future"):
        stem = data[tense] + PULLI                     # the stem ends in a consonant with the inherent a
        tenses[tense] = [{"pronoun": pronoun, "english": english, "form": _join(stem, ending)}
                         for pronoun, english, ending in PERSONS]
    return {"verb": key, "meaning": data["meaning"], "tenses": tenses}


# ---------------------------------------------------------------------------
# Numbers in words
# ---------------------------------------------------------------------------
TA_UNITS = ["", "ஒன்று", "இரண்டு", "மூன்று", "நான்கு", "ஐந்து", "ஆறு", "ஏழு", "எட்டு", "ஒன்பது"]
TA_TEENS = ["பத்து", "பதினொன்று", "பன்னிரண்டு", "பதின்மூன்று", "பதினான்கு", "பதினைந்து", "பதினாறு", "பதினேழு",
            "பதினெட்டு", "பத்தொன்பது"]
TA_TENS = {2: ("இருபது", "இருபத்து"), 3: ("முப்பது", "முப்பத்து"), 4: ("நாற்பது", "நாற்பத்து"), 5: ("ஐம்பது", "ஐம்பத்து"),
           6: ("அறுபது", "அறுபத்து"), 7: ("எழுபது", "எழுபத்து"), 8: ("எண்பது", "எண்பத்து"),
           9: ("தொண்ணூறு", "தொண்ணூற்று")}
TA_HUNDREDS = {1: ("நூறு", "நூற்று"), 2: ("இருநூறு", "இருநூற்று"), 3: ("முந்நூறு", "முந்நூற்று"),
               4: ("நானூறு", "நானூற்று"), 5: ("ஐந்நூறு", "ஐந்நூற்று"), 6: ("அறுநூறு", "அறுநூற்று"),
               7: ("எழுநூறு", "எழுநூற்று"), 8: ("எண்ணூறு", "எண்ணூற்று"), 9: ("தொள்ளாயிரம்", "தொள்ளாயிரத்து")}
TE_UNITS = ["", "ఒకటి", "రెండు", "మూడు", "నాలుగు", "ఐదు", "ఆరు", "ఏడు", "ఎనిమిది", "తొమ్మిది"]
TE_TEENS = ["పది", "పదకొండు", "పన్నెండు", "పదమూడు", "పద్నాలుగు", "పదిహేను", "పదహారు", "పదిహేడు", "పద్దెనిమిది",
            "పందొమ్మిది"]
TE_TENS = {2: "ఇరవై", 3: "ముప్పై", 4: "నలభై", 5: "యాభై", 6: "అరవై", 7: "డెబ్బై", 8: "ఎనభై", 9: "తొంభై"}


def _ta_glue(first, second):
    """
    Join a Tamil combining form ending in -த்து / -ற்று with the next number word (u drops before a vowel).

    Inputs:
        first (str):  E.g. "இருபத்து".
        second (str): E.g. "ஒன்று".

    Returns:
        str: E.g. "இருபத்தொன்று", "இருபத்துமூன்று".
    """
    if second and second[0] in SIGNS and first.endswith("ு"):
        return _join(first[:-1] + PULLI, second)
    return first + second


def _ta_below_100(n):
    """
    Tamil words for 1-99.

    Inputs:
        n (int): 1-99.

    Returns:
        str: The words.
    """
    if n < 10:
        return TA_UNITS[n]
    if n < 20:
        return TA_TEENS[n - 10]
    tens, units = divmod(n, 10)
    whole, combining = TA_TENS[tens]
    return whole if not units else _ta_glue(combining, TA_UNITS[units])


def _ta_below_1000(n):
    """
    Tamil words for 1-999 (hundreds with a remainder are written as two words: இருநூற்று ஐம்பது).

    Inputs:
        n (int): 1-999.

    Returns:
        str: The words.
    """
    hundreds, rest = divmod(n, 100)
    if not hundreds:
        return _ta_below_100(rest)
    whole, combining = TA_HUNDREDS[hundreds]
    return whole if not rest else f"{combining} {_ta_below_100(rest)}"


def _ta_thousands(n):
    """
    Tamil for n thousand (1-99): ஆயிரம், இரண்டாயிரம், மூவாயிரம், நாலாயிரம், ஐயாயிரம், பதினோராயிரம் ...

    Inputs:
        n (int): 1-99.

    Returns:
        str: The joined word.
    """
    if n == 1:
        return "ஆயிரம்"
    words = _ta_below_100(n)
    for old, new in (("மூன்று", "மூவாயிரம்"), ("நான்கு", "நாலாயிரம்"), ("ஐந்து", "ஐயாயிரம்"), ("ொன்று", "ோராயிரம்")):
        if words.endswith(old):
            return words[:-len(old)] + new
    return _join(words[:-1] + PULLI, "ஆயிரம்") if words.endswith("ு") else words + "ஆயிரம்"


def _ta_count(n):
    """
    A Tamil number used before லட்சம் / கோடி: ஒரு for 1, and -ஒரு for numbers ending in one (இருபத்தொரு).

    Inputs:
        n (int): 1-99.

    Returns:
        str: The words.
    """
    if n == 1:
        return "ஒரு"
    words = _ta_below_100(n)
    return words[:-len("ொன்று")] + "ொரு" if words.endswith("ொன்று") else words


def _te_below_100(n):
    """
    Telugu words for 1-99 (tens and units are separate words: ఇరవై ఒకటి).

    Inputs:
        n (int): 1-99.

    Returns:
        str: The words.
    """
    if n < 10:
        return TE_UNITS[n]
    if n < 20:
        return TE_TEENS[n - 10]
    tens, units = divmod(n, 10)
    return TE_TENS[tens] + (f" {TE_UNITS[units]}" if units else "")


def _te_below_1000(n):
    """
    Telugu words for 1-999.

    Inputs:
        n (int): 1-999.

    Returns:
        str: The words (వంద, నూట పది, రెండు వందలు, రెండు వందల యాభై).
    """
    hundreds, rest = divmod(n, 100)
    if not hundreds:
        return _te_below_100(rest)
    if hundreds == 1:
        return "వంద" if not rest else f"నూట {_te_below_100(rest)}"
    multiplier = _te_below_100(hundreds)
    return f"{multiplier} వందలు" if not rest else f"{multiplier} వందల {_te_below_100(rest)}"


def _te_count(n):
    """
    A Telugu number used before a big unit (ఒక instead of ఒకటి).

    Inputs:
        n (int): 1-999.

    Returns:
        str: The words.
    """
    if n == 1:
        return "ఒక"
    words = _te_below_1000(n)
    return words[:-len("ఒకటి")] + "ఒక్క" if words.endswith(" ఒకటి") else words      # ఇరవై ఒక్క వేలు


def number_words(number, language):
    """
    A whole number in words in Tamil or Telugu (Indian system: thousand, lakh, crore).

    Inputs:
        number (int):   0 to 99,99,99,999 (just under 100 crore).
        language (str): "tamil" or "telugu".

    Returns:
        str: The words.

    Raises:
        ToolboxError: For other languages or numbers out of range.
    """
    if language not in ("tamil", "telugu"):
        raise ToolboxError("Dravidian numbers in words are available for Tamil and Telugu.")
    if not isinstance(number, int) or isinstance(number, bool) or not 0 <= number < 10 ** 9:
        raise ToolboxError("Give a whole number from 0 to 99,99,99,999.")
    if number == 0:
        return "பூஜ்ஜியம்" if language == "tamil" else "సున్నా"
    crores, rest = divmod(number, 10 ** 7)
    lakhs, rest = divmod(rest, 10 ** 5)
    thousands, rest = divmod(rest, 1000)
    parts = []
    if language == "tamil":
        if crores:
            parts.append(f"{_ta_count(crores)} கோடி"
                         + ("யே" if (lakhs or thousands or rest) else ""))
        if lakhs:
            count = _ta_count(lakhs)
            parts.append(f"{count} லட்சம்" if not (thousands or rest) else f"{count} லட்சத்து")
        if thousands:
            word = _ta_thousands(thousands)
            parts.append(word if not rest else word[:-2] + "த்து")      # ஆயிரம் -> ஆயிரத்து before more
        if rest:
            parts.append(_ta_below_1000(rest))
        return " ".join(parts)
    if crores:
        parts.append(f"{_te_count(crores)} {'కోటి' if crores == 1 else ('కోట్లు' if not (lakhs or thousands or rest) else 'కోట్ల')}")
    if lakhs:
        parts.append(f"{_te_count(lakhs)} {'లక్ష' if lakhs == 1 else ('లక్షలు' if not (thousands or rest) else 'లక్షల')}")
    if thousands:
        if thousands == 1:
            parts.append("వెయ్యి")
        else:
            parts.append(f"{_te_count(thousands)} {'వేలు' if not rest else 'వేల'}")
    if rest:
        parts.append(_te_below_1000(rest))
    return " ".join(parts)
