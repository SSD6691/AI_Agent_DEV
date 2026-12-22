"""
toolbox/languages/grammar/hindi_tools.py

Exact Hindi grammar tables (no AI): verb forms and noun forms.

What happens in this file:
  - conjugate(verb): a verb (infinitive करना / पढ़ना / खाना or the stem कर / पढ़ / खा) in five tenses for every
    pronoun (मैं, तू, तुम, आप, वह, हम, वे) and both genders:
        present habitual (करता है), present continuous (कर रहा है), simple past (किया / गया),
        future (करूँगा) and imperative (कर / करो / कीजिए)
    with the irregular verbs (करना, जाना, लेना, देना, होना, पीना ...), the vowel-ending stems (खा, पी, सो, छू)
    and the ergative note: with a transitive verb in the simple past the subject takes ने and the verb agrees
    with the object (मैंने किताब पढ़ी).
  - decline(noun, gender=None): a noun's four forms - singular and plural, direct and oblique (before
    postpositions such as में, को, से): लड़का / लड़के / लड़के / लड़कों, किताब / किताब / किताबें / किताबों, with the
    usual exceptions (राजा, पिता, आदमी ...) and a gender guess when none is given.
"""

from toolbox.errors import ToolboxError

PRONOUNS = [("मैं", "I", "1sg"), ("तू", "you (intimate)", "2sg"), ("तुम", "you (familiar)", "2pl"),
            ("आप", "you (respectful)", "hon"), ("वह", "he / she / it", "3sg"), ("हम", "we", "1pl"),
            ("वे", "they / he, she (respectful)", "3pl")]
AUX = {"1sg": "हूँ", "2sg": "है", "2pl": "हो", "hon": "हैं", "3sg": "है", "1pl": "हैं", "3pl": "हैं"}
PLURAL_LIKE = {"2pl", "hon", "1pl", "3pl"}
FUTURE = {"1sg": ("ऊँगा", "ऊँगी"), "2sg": ("एगा", "एगी"), "2pl": ("ओगे", "ओगी"), "hon": ("एँगे", "एँगी"),
          "3sg": ("एगा", "एगी"), "1pl": ("एँगे", "एँगी"), "3pl": ("एँगे", "एँगी")}
# irregular perfect participles: (m sg, f sg, m pl, f pl)
IRREGULAR_PAST = {"कर": ("किया", "की", "किए", "कीं"), "जा": ("गया", "गई", "गए", "गईं"), "ले": ("लिया", "ली", "लिए", "लीं"),
                  "दे": ("दिया", "दी", "दिए", "दीं"), "हो": ("हुआ", "हुई", "हुए", "हुईं"), "पी": ("पिया", "पी", "पिए", "पीं")}
IRREGULAR_FUTURE_STEM = {"दे": "द", "ले": "ल", "पी": "पि"}          # दूँगा, लूँगा, पिऊँगा
IRREGULAR_POLITE = {"कर": "कीजिए", "दे": "दीजिए", "ले": "लीजिए", "पी": "पीजिए", "हो": "होइए"}
IRREGULAR_FAMILIAR = {"दे": "दो", "ले": "लो"}                       # तुम दो, तुम लो
TRANSITIVE = {"कर", "पढ़", "लिख", "खा", "पी", "देख", "ले", "दे", "सुन", "बोल", "बना", "खोल", "पकड़", "भेज", "पूछ",
              "सीख", "समझ", "धो", "मार", "खरीद"}
VOWEL_SIGNS = "ािीुूेैोौ"
TENSES = {"present": "present habitual (करता है)", "continuous": "present continuous (कर रहा है)",
          "past": "simple past (किया)", "future": "future (करूँगा)", "imperative": "imperative (करो / कीजिए)"}


def stem_of(verb):
    """
    The stem of a Hindi verb.

    Inputs:
        verb (str): The infinitive (करना) or the stem (कर).

    Returns:
        str: The stem.

    Raises:
        ToolboxError: For empty input or text that is not Devanagari.
    """
    text = str(verb or "").strip()
    if not text or not all("\u0900" <= ch <= "\u097F" for ch in text):
        raise ToolboxError("Give a Hindi verb in Devanagari, e.g. करना or पढ़ना.")
    return text[:-2] if text.endswith("ना") and len(text) > 2 else text


def _past(stem):
    """
    The perfect participle (m sg, f sg, m pl, f pl) of a stem.

    Inputs:
        stem (str): The verb stem.

    Returns:
        tuple[str, str, str, str]: The four forms.
    """
    if stem in IRREGULAR_PAST:
        return IRREGULAR_PAST[stem]
    if stem.endswith("ी"):                                 # पी-type: पिया / पी / पिए / पीं
        short = stem[:-1] + "ि"
        return short + "या", stem, short + "ए", stem + "ं"
    if stem.endswith("ू"):                                 # छू: छुआ / छुई / छुए / छुईं
        short = stem[:-1] + "ु"
        return short + "आ", short + "ई", short + "ए", short + "ईं"
    if stem[-1] in "ाेो" or stem[-1] in "आएओ":            # खा, सो: खाया / खाई / खाए / खाईं
        return stem + "या", stem + "ई", stem + "ए", stem + "ईं"
    return stem + "ा", stem + "ी", stem + "े", stem + "ीं"   # पढ़: पढ़ा / पढ़ी / पढ़े / पढ़ीं


def _future_stem(stem):
    """
    The stem the future endings attach to.

    Inputs:
        stem (str): The verb stem.

    Returns:
        str: E.g. पि for पी, द for दे.
    """
    if stem in IRREGULAR_FUTURE_STEM:
        return IRREGULAR_FUTURE_STEM[stem]
    if stem.endswith("ी"):
        return stem[:-1] + "ि"
    if stem.endswith("ू"):
        return stem[:-1] + "ु"
    return stem


def _attach(stem, ending):
    """
    Attach an ending that starts with a vowel letter: after a consonant it becomes a vowel sign (कर + ऊँगा =
    करूँगा); after a vowel it stays a letter (खा + ऊँगा = खाऊँगा).

    Inputs:
        stem (str):   The stem.
        ending (str): The ending, starting with an independent vowel (ऊ, ए, ओ, इ).

    Returns:
        str: The joined form.
    """
    signs = {"ऊ": "ू", "ए": "े", "ओ": "ो", "इ": "ि", "आ": "ा"}
    if stem[-1] in VOWEL_SIGNS or stem[-1] in "आएओइईउऊ":
        return stem + ending
    sign, rest = signs.get(ending[0], ending[0]), ending[1:]
    if sign in "ेैोौिी" and rest.startswith("ँ"):          # above the line the nasal is written as a dot: पढ़ेंगे
        rest = "ं" + rest[1:]
    return stem + sign + rest


def conjugate(verb, transitive=None):
    """
    A Hindi verb in five tenses for every pronoun and both genders.

    Inputs:
        verb (str):                The infinitive (करना) or stem (कर).
        transitive (bool | None):  Whether the verb takes an object (the simple past then uses ने); None =
                                   guess from a list of common verbs.

    Returns:
        dict: {"verb", "stem", "transitive", "tenses": {tense: {"name", "rows": [{"pronoun", "english",
               "masculine", "feminine"}]}}, "notes": [str]}.

    Raises:
        ToolboxError: For input that is not a Hindi verb.
    """
    stem = stem_of(verb)
    trans = stem in TRANSITIVE if transitive is None else bool(transitive)
    m_sg, f_sg, m_pl, f_pl = _past(stem)
    future_stem = _future_stem(stem)
    tenses = {key: {"name": name, "rows": []} for key, name in TENSES.items()}
    for pronoun, english, code in PRONOUNS:
        plural = code in PLURAL_LIKE
        aux = AUX[code]
        f_aux = "हैं" if code in ("hon", "1pl", "3pl") else aux
        tenses["present"]["rows"].append(
            {"pronoun": pronoun, "english": english,
             "masculine": f"{stem}{'ते' if plural else 'ता'} {aux}", "feminine": f"{stem}ती {f_aux}"})
        tenses["continuous"]["rows"].append(
            {"pronoun": pronoun, "english": english,
             "masculine": f"{stem} {'रहे' if plural else 'रहा'} {aux}", "feminine": f"{stem} रही {f_aux}"})
        if trans:
            agent = {"मैं": "मैंने", "तू": "तूने", "तुम": "तुमने", "आप": "आपने", "वह": "उसने", "हम": "हमने", "वे": "उन्होंने"}
            tenses["past"]["rows"].append(
                {"pronoun": agent[pronoun], "english": english,
                 "masculine": f"{m_sg} (with a masculine object: पत्र {m_sg})",
                 "feminine": f"{f_sg} (with a feminine object: किताब {f_sg})"})
        else:
            tenses["past"]["rows"].append(
                {"pronoun": pronoun, "english": english, "masculine": m_pl if plural else m_sg,
                 "feminine": f_pl if code in ("hon", "1pl", "3pl") else f_sg})
        m_end, f_end = FUTURE[code]
        tenses["future"]["rows"].append(
            {"pronoun": pronoun, "english": english, "masculine": _attach(future_stem, m_end),
             "feminine": _attach(future_stem, f_end)})
        if code in ("2sg", "2pl", "hon"):
            if code == "2sg":
                form = stem
            elif code == "2pl":
                form = IRREGULAR_FAMILIAR.get(stem) or ((stem[:-1] + "ियो") if stem.endswith("ी") else _attach(stem, "ओ"))
            else:
                form = IRREGULAR_POLITE.get(stem) or _attach(stem, "इए")
            tenses["imperative"]["rows"].append({"pronoun": pronoun, "english": english, "masculine": form,
                                                 "feminine": form})
    notes = ["Feminine plural forms of the present use हैं: हम/आप/वे पढ़ती हैं."]
    if trans:
        notes.append("Ergative past: with a transitive verb the subject takes ने and the verb agrees with the "
                     "object - मैंने किताब पढ़ी (the book is feminine), लड़कों ने पत्र लिखा.")
    return {"verb": verb, "stem": stem, "transitive": trans, "tenses": tenses, "notes": notes}


# ---------------------------------------------------------------------------
# Nouns
# ---------------------------------------------------------------------------
MASC_UNCHANGED = {"राजा", "पिता", "चाचा", "दादा", "मामा", "नेता", "देवता", "योद्धा", "दाता", "नाना"}
MASC_EE = {"आदमी", "पानी", "हाथी", "मोती", "घी", "दही", "माली", "धोबी", "भाई", "साथी"}
FEM_AA = {"माता", "भाषा", "कविता", "लता", "दवा", "हवा", "सभा", "कथा", "शिक्षा", "सेना", "आशा", "माला"}
FEM_CONSONANT = {"किताब", "बात", "रात", "आँख", "मेज़", "सड़क", "कलम", "चीज़", "बहन", "गाय", "भैंस", "दुकान", "सरकार",
                 "आवाज़", "दीवार", "रेल", "नदी", "भूख", "प्यास", "सुबह", "शाम", "तस्वीर", "चिट्ठी"}


def guess_gender(noun):
    """
    Guess a Hindi noun's gender from its ending and a list of common exceptions.

    Inputs:
        noun (str): The noun in its direct singular form.

    Returns:
        tuple[str, bool]: ("m" or "f", True when it is a guess rather than a known word).
    """
    if noun in MASC_UNCHANGED or noun in MASC_EE:
        return "m", False
    if noun in FEM_AA or noun in FEM_CONSONANT:
        return "f", False
    if noun.endswith("ी") or noun.endswith("िया"):
        return "f", True
    return "m", True


def decline(noun, gender=None):
    """
    A Hindi noun's four forms.

    Inputs:
        noun (str):          The noun (direct singular), e.g. लड़का, घर, लड़की, किताब.
        gender (str | None): "m" or "f"; None = known or guessed.

    Returns:
        dict: {"noun", "gender", "guessed", "singular_direct", "singular_oblique", "plural_direct",
               "plural_oblique", "examples": [str]}.

    Raises:
        ToolboxError: For input that is not a Hindi word.
    """
    noun = str(noun or "").strip()
    if not noun or not all("\u0900" <= ch <= "\u097F" for ch in noun):
        raise ToolboxError("Give a Hindi noun in Devanagari, e.g. लड़का or किताब.")
    guessed = False
    if gender in ("m", "f"):
        g = gender
    else:
        g, guessed = guess_gender(noun)
    if g == "m":
        if noun.endswith("ा") and noun not in MASC_UNCHANGED:
            forms = (noun, noun[:-1] + "े", noun[:-1] + "े", noun[:-1] + "ों")
        elif noun.endswith("ा"):
            forms = (noun, noun, noun, noun + "ओं")
        elif noun.endswith("ी"):
            forms = (noun, noun, noun, noun[:-1] + "ियों")
        elif noun.endswith("ू"):
            forms = (noun, noun, noun, noun[:-1] + "ुओं")
        elif noun.endswith("ु"):                            # साधु -> साधुओं
            forms = (noun, noun, noun, noun + "ओं")
        else:
            forms = (noun, noun, noun, noun + "ों")
    else:
        if noun.endswith("िया"):
            forms = (noun, noun, noun + "ँ", noun[:-1] + "ों")
        elif noun.endswith("ी"):
            forms = (noun, noun, noun[:-1] + "ियाँ", noun[:-1] + "ियों")
        elif noun.endswith("ा"):
            forms = (noun, noun, noun + "एँ", noun + "ओं")
        elif noun.endswith("ू"):
            forms = (noun, noun, noun[:-1] + "ुएँ", noun[:-1] + "ुओं")
        elif noun.endswith("ु"):                            # वस्तु -> वस्तुएँ, वस्तुओं
            forms = (noun, noun, noun + "एँ", noun + "ओं")
        else:
            forms = (noun, noun, noun + "ें", noun + "ों")
    return {"noun": noun, "gender": g, "guessed": guessed, "singular_direct": forms[0],
            "singular_oblique": forms[1], "plural_direct": forms[2], "plural_oblique": forms[3],
            "examples": [f"यह {forms[0]} है।", f"{forms[1]} में / {forms[1]} को", f"ये {forms[2]} हैं।",
                         f"{forms[3]} में / {forms[3]} को"]}


def format_conjugation(result):
    """
    A Hindi conjugation as printable text.

    Inputs:
        result (dict): conjugate() result.

    Returns:
        str: The tables.
    """
    lines = [f"{result['verb']} (stem {result['stem']}{', transitive' if result['transitive'] else ''})"]
    for table in result["tenses"].values():
        lines.append(f"\n{table['name']}")
        for row in table["rows"]:
            lines.append(f"  {row['pronoun']:<8} m: {row['masculine']:<34} f: {row['feminine']}")
    lines += [f"\nℹ {note}" for note in result["notes"]]
    return "\n".join(lines)
