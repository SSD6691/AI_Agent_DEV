"""
toolbox/languages/grammar/sanskrit_tools.py

Exact Sanskrit grammar engines (no AI): sandhi, noun forms (śabda-rūpa) and verb forms (dhātu-rūpa).

What happens in this file:
  - Words can be given in Devanagari (देव) or IAST (deva); the work is done in IAST and the results are
    given in both (the script converter in toolbox/languages/transliterate.py does the conversion).
  - sandhi(first, second, compound=True): joins two words with the classical rules
        vowel sandhi      savarṇa-dīrgha (a+a=ā), guṇa (a+i=e, a+u=o, a+ṛ=ar), vṛddhi (a+e=ai, a+o=au),
                          yaṇ (i/u/ṛ + other vowel = y/v/r), ayādi (e/ai/o/au before vowels inside a word),
                          pūrvarūpa (e/o + a = eऽ/oऽ at a word boundary)
        visarga sandhi    aḥ + a = oऽ, aḥ + voiced = o, aḥ + other vowel = a, āḥ + voiced = ā,
                          iḥ/uḥ + voiced = ir/ur (before r: the r drops and the vowel lengthens),
                          ḥ + c/ch = ś, ḥ + ṭ/ṭh = ṣ, ḥ + t/th = s
        consonant sandhi  final k/ṭ/t/p voiced before vowels and voiced sounds (jaśtva), t + c/j/ṭ/ḍ/l = the same
                          sound, t + ś = c ch, t + n/m = n, t + h = d dh, k + nasal = ṅ, m + consonant = ṃ,
                          n + c/ch = ṃś, n + t/th = ṃs
    It returns the result and the name of the rule used.
  - decline(word, gender=None): all 24 forms (8 cases x 3 numbers) for the common stem types:
        a-stems masculine (rāma, deva) and neuter (phala), ā-stems feminine (ramā), i-stems masculine (muni,
        hari) and feminine (mati), ī-stems feminine (nadī), u-stems masculine (guru) and feminine (dhenu),
        ṛ-stems of relationship (pitṛ) and agent nouns (dātṛ), t-stems neuter (jagat)
    with the n -> ṇ rule (rāmeṇa but devena) and the s -> ṣ rule (rāmeṣu).
  - conjugate(root, lakara=None): the forms of 26 common roots in five tense-moods - laṭ (present), laṅ
    (imperfect past), loṭ (imperative), vidhiliṅ (optative) and lṛṭ (future) - in parasmaipada or
    ātmanepada as the root takes, and the irregular root as (to be).
Every result was checked against standard textbook tables (tests/test_grammar_tools.py). Words outside these
patterns are refused with a clear message instead of being guessed.
"""

import re
import unicodedata

from toolbox.errors import ToolboxError

try:
    from indic_transliteration.sanscript import transliterate as _convert
except Exception:                                      # the library is optional; Devanagari needs it
    _convert = None

VOWELS = ["ai", "au", "a", "ā", "i", "ī", "u", "ū", "ṛ", "ṝ", "ḷ", "e", "o"]
VOICED = set("g gh j jh ḍ ḍh d dh b bh ṅ ñ ṇ n m y r l v h".split())
CASES = [("prathamā", "nominative"), ("dvitīyā", "accusative"), ("tṛtīyā", "instrumental"),
         ("caturthī", "dative"), ("pañcamī", "ablative"), ("ṣaṣṭhī", "genitive"), ("saptamī", "locative"),
         ("sambodhana", "vocative")]
NUMBERS = [("ekavacana", "singular"), ("dvivacana", "dual"), ("bahuvacana", "plural")]
PERSONS = [("prathama puruṣa", "3rd person"), ("madhyama puruṣa", "2nd person"), ("uttama puruṣa", "1st person")]


# ---------------------------------------------------------------------------
# Scripts and sounds
# ---------------------------------------------------------------------------
def to_iast(word):
    """
    A word in IAST (Devanagari is converted; IAST is kept).

    Inputs:
        word (str): Devanagari or IAST.

    Returns:
        str: IAST, lower case, NFC.

    Raises:
        ToolboxError: For empty input, or Devanagari without the conversion library.
    """
    text = unicodedata.normalize("NFC", str(word or "").strip())
    if not text:
        raise ToolboxError("Give a Sanskrit word.")
    if re.search("[\u0900-\u097F]", text):
        if _convert is None:
            raise ToolboxError("Devanagari input needs the indic-transliteration package; type IAST instead.")
        text = _convert(text, "devanagari", "iast")
    return unicodedata.normalize("NFC", text.lower())


def to_devanagari(iast):
    """
    IAST -> Devanagari (avagraha ' -> ऽ).

    Inputs:
        iast (str): IAST text.

    Returns:
        str: Devanagari (the IAST itself if the library is missing).
    """
    if _convert is None:
        return iast
    return unicodedata.normalize("NFC", _convert(iast.replace("'", "ऽ"), "iast", "devanagari"))


def _split_last_vowel(word):
    """
    Split a word into (everything before its final vowel, the final vowel), if it ends in a vowel.

    Inputs:
        word (str): IAST.

    Returns:
        tuple[str, str]: (head, vowel) or (word, "") when it does not end in a vowel.
    """
    for vowel in VOWELS:
        if word.endswith(vowel):
            return word[:-len(vowel)], vowel
    return word, ""


def _split_first_vowel(word):
    """
    Split a word into (its first vowel, the rest), if it starts with a vowel.

    Inputs:
        word (str): IAST.

    Returns:
        tuple[str, str]: (vowel, rest) or ("", word).
    """
    for vowel in VOWELS:
        if word.startswith(vowel):
            return vowel, word[len(vowel):]
    return "", word


def _first_sound(word):
    """
    The first sound of a word (aspirated consonants such as "kh" count as one sound).

    Inputs:
        word (str): IAST.

    Returns:
        str: The sound.
    """
    vowel, _ = _split_first_vowel(word)
    if vowel:
        return vowel
    if len(word) > 1 and word[1] == "h" and word[0] in "kgcjṭḍtdpb":
        return word[:2]
    return word[:1]


# ---------------------------------------------------------------------------
# Sandhi
# ---------------------------------------------------------------------------
_SAVARNA = {"a": "a", "ā": "a", "i": "i", "ī": "i", "u": "u", "ū": "u", "ṛ": "ṛ", "ṝ": "ṛ"}
_LONG = {"a": "ā", "i": "ī", "u": "ū", "ṛ": "ṝ"}
_YAN = {"i": "y", "ī": "y", "u": "v", "ū": "v", "ṛ": "r", "ṝ": "r"}
_AYADI = {"e": "ay", "ai": "āy", "o": "av", "au": "āv"}


def _vowel_sandhi(head, last, first, rest, within_word):
    """
    Join two vowels.

    Inputs:
        head (str):         The first word without its last vowel.
        last (str):         Its last vowel.
        first (str):        The second word's first vowel.
        rest (str):         The second word after that vowel.
        within_word (bool): The join is inside one word (ayādi applies fully).

    Returns:
        tuple[str, str]: (result, rule name).
    """
    if _SAVARNA.get(last) and _SAVARNA.get(last) == _SAVARNA.get(first):
        return head + _LONG[_SAVARNA[last]] + rest, f"savarṇa-dīrgha sandhi ({last} + {first} → {_LONG[_SAVARNA[last]]})"
    if last in ("a", "ā"):
        if first in ("i", "ī"):
            return head + "e" + rest, f"guṇa sandhi ({last} + {first} → e)"
        if first in ("u", "ū"):
            return head + "o" + rest, f"guṇa sandhi ({last} + {first} → o)"
        if first in ("ṛ", "ṝ"):
            return head + "ar" + rest, f"guṇa sandhi ({last} + {first} → ar)"
        if first == "ḷ":
            return head + "al" + rest, f"guṇa sandhi ({last} + ḷ → al)"
        if first in ("e", "ai"):
            return head + "ai" + rest, f"vṛddhi sandhi ({last} + {first} → ai)"
        if first in ("o", "au"):
            return head + "au" + rest, f"vṛddhi sandhi ({last} + {first} → au)"
    if last in _YAN:
        return head + _YAN[last] + first + rest, f"yaṇ sandhi ({last} + {first} → {_YAN[last]}{first})"
    if last in _AYADI:
        if within_word:
            return head + _AYADI[last] + first + rest, f"ayādi sandhi ({last} + {first} → {_AYADI[last]}{first})"
        if last in ("e", "o") and first == "a":
            return head + last + "'" + rest, f"pūrvarūpa sandhi ({last} + a → {last}ऽ)"
        if last in ("e", "o"):
            return head + "a " + first + rest, f"ayādi sandhi at a word boundary ({last} + {first} → a {first})"
        if last == "ai":
            return head + "ā " + first + rest, "ayādi sandhi at a word boundary (ai + vowel → ā + vowel)"
        return head + "āv" + first + rest, "ayādi sandhi (au + vowel → āv)"
    return head + last + first + rest, "no change"


def _visarga_sandhi(head, second, joiner):
    """
    Join a word ending in visarga (ḥ) to the next word.

    Inputs:
        head (str):   The first word without the final ḥ.
        second (str): The second word.
        joiner (str): "" inside a compound, " " between words.

    Returns:
        tuple[str, str]: (result, rule name).
    """
    sound = _first_sound(second)
    vowel_before = _split_last_vowel(head)[1]
    voiced_next = sound in VOICED or sound in VOWELS
    if vowel_before == "a":
        if sound == "a":
            return head[:-1] + "o'" + second[1:], "visarga sandhi (aḥ + a → oऽ)"
        if sound in VOWELS:
            return head + joiner.strip() + " " + second, "visarga sandhi (aḥ + vowel → a, the ḥ drops)"
        if voiced_next:
            return head[:-1] + "o" + joiner + second, "visarga sandhi (aḥ + voiced sound → o)"
    elif vowel_before == "ā":
        if voiced_next:
            return head + " " + second, "visarga sandhi (āḥ + vowel or voiced sound → ā)"
    elif vowel_before:
        if sound == "r":
            longer = head[:-len(vowel_before)] + _LONG.get(_SAVARNA.get(vowel_before, ""), vowel_before)
            return longer + " " + second, "visarga sandhi (ḥ + r: the r drops, the vowel lengthens)"
        if voiced_next:
            return head + "r" + joiner + second, f"visarga sandhi ({vowel_before}ḥ + voiced sound → {vowel_before}r)"
    if sound in ("c", "ch"):
        return head + "ś" + joiner + second, "visarga sandhi (ḥ + c/ch → ś)"
    if sound in ("ṭ", "ṭh"):
        return head + "ṣ" + joiner + second, "visarga sandhi (ḥ + ṭ/ṭh → ṣ)"
    if sound in ("t", "th"):
        return head + "s" + joiner + second, "visarga sandhi (ḥ + t/th → s)"
    return head + "ḥ" + " " + second, "visarga stays (before k, p, ś, ṣ, s)"


_VOICE = {"k": "g", "ṭ": "ḍ", "t": "d", "p": "b"}
_NASAL_OF = {"k": "ṅ", "ṭ": "ṇ", "t": "n", "p": "m"}


def _consonant_sandhi(head, last, second, joiner):
    """
    Join a word ending in a consonant to the next word.

    Inputs:
        head (str):   The first word without its last consonant.
        last (str):   That consonant.
        second (str): The second word.
        joiner (str): "" inside a compound, " " between words.

    Returns:
        tuple[str, str]: (result, rule name).
    """
    sound = _first_sound(second)
    if last == "m":
        if sound in VOWELS:
            return head + "m" + joiner + second, "m before a vowel stays"
        return head + "ṃ" + " " + second, "anusvāra sandhi (m + consonant → ṃ)"
    if last == "n":
        if sound in ("c", "ch"):
            return head + "ṃś" + " " + second, "n + c/ch → ṃś"
        if sound in ("t", "th"):
            return head + "ṃs" + " " + second, "n + t/th → ṃs"
        return head + "n" + joiner + second, "n stays"
    if last == "t":
        if sound in ("c", "ch"):
            return head + "c" + joiner + second, "t + c/ch → c (assimilation)"
        if sound in ("j", "jh"):
            return head + "j" + joiner + second, "t + j → j (assimilation)"
        if sound in ("ṭ", "ṭh"):
            return head + "ṭ" + joiner + second, "t + ṭ → ṭ (assimilation)"
        if sound in ("ḍ", "ḍh"):
            return head + "ḍ" + joiner + second, "t + ḍ → ḍ (assimilation)"
        if sound == "l":
            return head + "l" + joiner + second, "t + l → l (assimilation)"
        if sound == "ś":
            return head + "c" + joiner + "ch" + second[1:], "t + ś → c ch"
        if sound == "h":
            return head + "d" + joiner + "dh" + second[1:], "t + h → d dh"
    if last in _NASAL_OF and sound in ("n", "m"):
        return head + _NASAL_OF[last] + joiner + second, f"{last} + nasal → {_NASAL_OF[last]} (anunāsika)"
    if last in _VOICE and (sound in VOWELS or sound in VOICED):
        return head + _VOICE[last] + joiner + second, f"jaśtva sandhi ({last} → {_VOICE[last]} before a voiced sound)"
    return head + last + joiner + second, "no change"


def sandhi(first, second, compound=True, within_word=False):
    """
    Join two Sanskrit words (or a stem and an ending) by the rules of sandhi.

    Inputs:
        first (str):        The first word (Devanagari or IAST), e.g. "देव" or "deva".
        second (str):       The second word, e.g. "इन्द्र".
        compound (bool):    Join into one word (a compound) where the rules allow; False keeps a space
                            between words where Sanskrit writes one (rāmo gacchati).
        within_word (bool): The join is inside a word (ne + anam = nayanam: ayādi before every vowel).

    Returns:
        dict: {"iast": result, "devanagari": result, "rule": name of the rule, "type": "vowel" | "visarga" |
               "consonant"}.

    Raises:
        ToolboxError: For empty words.
    """
    a, b = to_iast(first), to_iast(second)
    joiner = "" if compound else " "
    if a.endswith("ḥ"):
        result, rule = _visarga_sandhi(a[:-1], b, joiner)
        kind = "visarga"
    else:
        head, last = _split_last_vowel(a)
        first_vowel, rest = _split_first_vowel(b)
        if last and first_vowel:
            result, rule = _vowel_sandhi(head, last, first_vowel, rest, within_word)
            kind = "vowel"
        elif last:
            result, rule, kind = a + joiner + b, "no change (vowel + consonant)", "vowel"
        else:
            sound = a[-2:] if len(a) > 1 and a[-1] == "h" and a[-2] in "kgcjṭḍtdpb" else a[-1]
            result, rule = _consonant_sandhi(a[:-len(sound)], sound, b, joiner)
            kind = "consonant"
    result = re.sub(" +", " ", result).strip()
    return {"iast": result, "devanagari": to_devanagari(result), "rule": rule, "type": kind}


# ---------------------------------------------------------------------------
# Noun forms (śabda-rūpa)
# ---------------------------------------------------------------------------
# paradigm -> 8 rows (cases) x 3 numbers of endings added to the stem without its final sound
_A_M = [["aḥ", "au", "āḥ"], ["am", "au", "ān"], ["ena", "ābhyām", "aiḥ"], ["āya", "ābhyām", "ebhyaḥ"],
        ["āt", "ābhyām", "ebhyaḥ"], ["asya", "ayoḥ", "ānām"], ["e", "ayoḥ", "eṣu"], ["a", "au", "āḥ"]]
PARADIGMS = {
    "a_m": {"example": "rāma", "label": "a-stem, masculine", "strip": "a", "endings": _A_M},
    "a_n": {"example": "phala", "label": "a-stem, neuter", "strip": "a",
            "endings": [["am", "e", "āni"], ["am", "e", "āni"]] + _A_M[2:7] + [["a", "e", "āni"]]},
    "aa_f": {"example": "ramā", "label": "ā-stem, feminine", "strip": "ā",
             "endings": [["ā", "e", "āḥ"], ["ām", "e", "āḥ"], ["ayā", "ābhyām", "ābhiḥ"], ["āyai", "ābhyām", "ābhyaḥ"],
                         ["āyāḥ", "ābhyām", "ābhyaḥ"], ["āyāḥ", "ayoḥ", "ānām"], ["āyām", "ayoḥ", "āsu"],
                         ["e", "e", "āḥ"]]},
    "i_m": {"example": "muni", "label": "i-stem, masculine", "strip": "i",
            "endings": [["iḥ", "ī", "ayaḥ"], ["im", "ī", "īn"], ["inā", "ibhyām", "ibhiḥ"], ["aye", "ibhyām", "ibhyaḥ"],
                        ["eḥ", "ibhyām", "ibhyaḥ"], ["eḥ", "yoḥ", "īnām"], ["au", "yoḥ", "iṣu"], ["e", "ī", "ayaḥ"]]},
    "i_f": {"example": "mati", "label": "i-stem, feminine", "strip": "i",
            "endings": [["iḥ", "ī", "ayaḥ"], ["im", "ī", "īḥ"], ["yā", "ibhyām", "ibhiḥ"], ["aye", "ibhyām", "ibhyaḥ"],
                        ["eḥ", "ibhyām", "ibhyaḥ"], ["eḥ", "yoḥ", "īnām"], ["au", "yoḥ", "iṣu"], ["e", "ī", "ayaḥ"]]},
    "ii_f": {"example": "nadī", "label": "ī-stem, feminine", "strip": "ī",
             "endings": [["ī", "yau", "yaḥ"], ["īm", "yau", "īḥ"], ["yā", "ībhyām", "ībhiḥ"], ["yai", "ībhyām", "ībhyaḥ"],
                         ["yāḥ", "ībhyām", "ībhyaḥ"], ["yāḥ", "yoḥ", "īnām"], ["yām", "yoḥ", "īṣu"], ["i", "yau", "yaḥ"]]},
    "u_m": {"example": "guru", "label": "u-stem, masculine", "strip": "u",
            "endings": [["uḥ", "ū", "avaḥ"], ["um", "ū", "ūn"], ["unā", "ubhyām", "ubhiḥ"], ["ave", "ubhyām", "ubhyaḥ"],
                        ["oḥ", "ubhyām", "ubhyaḥ"], ["oḥ", "voḥ", "ūnām"], ["au", "voḥ", "uṣu"], ["o", "ū", "avaḥ"]]},
    "u_f": {"example": "dhenu", "label": "u-stem, feminine", "strip": "u",
            "endings": [["uḥ", "ū", "avaḥ"], ["um", "ū", "ūḥ"], ["vā", "ubhyām", "ubhiḥ"], ["ave", "ubhyām", "ubhyaḥ"],
                        ["oḥ", "ubhyām", "ubhyaḥ"], ["oḥ", "voḥ", "ūnām"], ["au", "voḥ", "uṣu"], ["o", "ū", "avaḥ"]]},
    "r_rel": {"example": "pitṛ", "label": "ṛ-stem, relationship noun (masculine)", "strip": "ṛ",
              "endings": [["ā", "arau", "araḥ"], ["aram", "arau", "ṝn"], ["rā", "ṛbhyām", "ṛbhiḥ"],
                          ["re", "ṛbhyām", "ṛbhyaḥ"], ["uḥ", "ṛbhyām", "ṛbhyaḥ"], ["uḥ", "roḥ", "ṝṇām"],
                          ["ari", "roḥ", "ṛṣu"], ["aḥ", "arau", "araḥ"]]},
    "r_agent": {"example": "dātṛ", "label": "ṛ-stem, agent noun (masculine)", "strip": "ṛ",
                "endings": [["ā", "ārau", "āraḥ"], ["āram", "ārau", "ṝn"], ["rā", "ṛbhyām", "ṛbhiḥ"],
                            ["re", "ṛbhyām", "ṛbhyaḥ"], ["uḥ", "ṛbhyām", "ṛbhyaḥ"], ["uḥ", "roḥ", "ṝṇām"],
                            ["ari", "roḥ", "ṛṣu"], ["aḥ", "ārau", "āraḥ"]]},
    "t_n": {"example": "jagat", "label": "t-stem, neuter", "strip": "t",
            "endings": [["t", "tī", "nti"], ["t", "tī", "nti"], ["tā", "dbhyām", "dbhiḥ"], ["te", "dbhyām", "dbhyaḥ"],
                        ["taḥ", "dbhyām", "dbhyaḥ"], ["taḥ", "toḥ", "tām"], ["ti", "toḥ", "tsu"], ["t", "tī", "nti"]]},
}
NEUTER_A = {"phala", "vana", "jala", "pustaka", "nagara", "jñāna", "sukha", "duḥkha", "gṛha", "anna", "mitra",
            "puṣpa", "nayana", "mukha", "śarīra", "dhana", "patra", "kārya", "satya", "vacana", "hṛdaya", "bhojana"}
FEMININE_I = {"mati", "buddhi", "bhakti", "śakti", "kīrti", "gati", "rātri", "prīti", "nīti", "bhūmi", "jāti",
              "śānti", "mukti", "dṛṣṭi", "sṛṣṭi"}
FEMININE_U = {"dhenu", "tanu", "rajju", "cañcu"}
RELATION_R = {"pitṛ", "bhrātṛ", "jāmātṛ", "devṛ"}
IRREGULAR = {"pati", "sakhi", "mātṛ", "svasṛ", "duhitṛ", "go", "nau", "rai"}
_NATVA_TRIGGERS = set("rṛṝṣ")
_NATVA_ALLOWED = set("aāiīuūṛṝḷeokgṅpbmyvhṃ")


def natva(word):
    """
    The n -> ṇ rule (ṇatva): an n becomes ṇ after r, ṛ, ṝ or ṣ in the same word when only vowels,
    gutturals, labials, y, v, h or ṃ come between, and a vowel, n, m, y or v follows.

    Inputs:
        word (str): IAST.

    Returns:
        str: The word with the rule applied (rāmena -> rāmeṇa, devena unchanged).
    """
    chars = list(word)
    for index, ch in enumerate(chars):
        if ch != "n" or index + 1 >= len(chars) or chars[index + 1] not in "aāiīuūṛṝeonmyv":
            continue
        back = index - 1
        while back >= 0 and chars[back] in _NATVA_ALLOWED and chars[back] not in _NATVA_TRIGGERS:
            back -= 1
        if back >= 0 and chars[back] in _NATVA_TRIGGERS:
            chars[index] = "ṇ"
    return "".join(chars)


def paradigm_for(stem, gender=None):
    """
    Choose the declension pattern of a stem.

    Inputs:
        stem (str):          IAST stem in its dictionary form (rāma, phala, ramā, muni, nadī, guru, pitṛ, jagat).
        gender (str | None): "m", "f" or "n" (masculine, feminine, neuter); None = the usual gender for the ending.

    Returns:
        str: A PARADIGMS key.

    Raises:
        ToolboxError: For irregular nouns and stems of other patterns.
    """
    g = (gender or "").lower()[:1]
    if stem in IRREGULAR:
        raise ToolboxError(f"'{stem}' is irregular - its forms are not generated (see a grammar table).")
    if stem.endswith("ā"):
        return "aa_f"
    if stem.endswith("a"):
        return "a_n" if g == "n" or (not g and stem in NEUTER_A) else "a_m"
    if stem.endswith("ī"):
        return "ii_f"
    if stem.endswith("i"):
        return "i_f" if g == "f" or (not g and stem in FEMININE_I) else "i_m"
    if stem.endswith("u"):
        return "u_f" if g == "f" or (not g and stem in FEMININE_U) else "u_m"
    if stem.endswith("ṛ"):
        return "r_rel" if stem in RELATION_R or g == "rel" else "r_agent"
    if stem.endswith("t") and (g in ("n", "") ):
        return "t_n"
    raise ToolboxError(f"The stem '{stem}' is not one of the patterns this tool knows (a, ā, i, ī, u, ṛ, t).")


def decline(word, gender=None):
    """
    All forms of a Sanskrit noun: 8 cases x 3 numbers.

    Inputs:
        word (str):          The stem (Devanagari or IAST), e.g. "राम", "rāma", "phala", "nadī", "pitṛ".
        gender (str | None): "m", "f", "n"; None = the usual gender for the ending.

    Returns:
        dict: {"stem", "paradigm", "label", "cases": [{"case", "english", "forms": [{"iast", "devanagari"} x3]}]}.

    Raises:
        ToolboxError: For unknown patterns or irregular nouns.
    """
    stem = to_iast(word)
    stem = re.sub(r"[ḥm]$", "", stem) if stem.endswith(("aḥ", "am")) and len(stem) > 3 else stem   # rāmaḥ -> rāma
    key = paradigm_for(stem, gender)
    pattern = PARADIGMS[key]
    base = stem[:-len(pattern["strip"])]
    rows = []
    for (case, english), endings in zip(CASES, pattern["endings"]):
        forms = []
        for ending in endings:
            form = natva(base + ending)
            forms.append({"iast": form, "devanagari": to_devanagari(form)})
        rows.append({"case": case, "english": english, "forms": forms})
    return {"stem": stem, "paradigm": key, "label": pattern["label"], "cases": rows}


# ---------------------------------------------------------------------------
# Verb forms (dhātu-rūpa)
# ---------------------------------------------------------------------------
ROOTS = {
    "bhū": {"stem": "bhava", "future": "bhaviṣya", "pada": "P", "class": 1, "meaning": "to be, to become"},
    "gam": {"stem": "gaccha", "future": "gamiṣya", "pada": "P", "class": 1, "meaning": "to go"},
    "paṭh": {"stem": "paṭha", "future": "paṭhiṣya", "pada": "P", "class": 1, "meaning": "to read, to study"},
    "vad": {"stem": "vada", "future": "vadiṣya", "pada": "P", "class": 1, "meaning": "to speak"},
    "likh": {"stem": "likha", "future": "lekhiṣya", "pada": "P", "class": 6, "meaning": "to write"},
    "pā": {"stem": "piba", "future": "pāsya", "pada": "P", "class": 1, "meaning": "to drink"},
    "sthā": {"stem": "tiṣṭha", "future": "sthāsya", "pada": "P", "class": 1, "meaning": "to stand, to stay"},
    "dṛś": {"stem": "paśya", "future": "drakṣya", "pada": "P", "class": 1, "meaning": "to see"},
    "khād": {"stem": "khāda", "future": "khādiṣya", "pada": "P", "class": 1, "meaning": "to eat"},
    "smṛ": {"stem": "smara", "future": "smariṣya", "pada": "P", "class": 1, "meaning": "to remember"},
    "vas": {"stem": "vasa", "future": "vatsya", "pada": "P", "class": 1, "meaning": "to live, to dwell"},
    "jīv": {"stem": "jīva", "future": "jīviṣya", "pada": "P", "class": 1, "meaning": "to live"},
    "pat": {"stem": "pata", "future": "patiṣya", "pada": "P", "class": 1, "meaning": "to fall"},
    "nī": {"stem": "naya", "future": "neṣya", "pada": "P", "class": 1, "meaning": "to lead, to carry"},
    "ji": {"stem": "jaya", "future": "jeṣya", "pada": "P", "class": 1, "meaning": "to win, to conquer"},
    "iṣ": {"stem": "iccha", "future": "eṣiṣya", "pada": "P", "class": 6, "meaning": "to wish"},
    "prach": {"stem": "pṛccha", "future": "prakṣya", "pada": "P", "class": 6, "meaning": "to ask"},
    "nṛt": {"stem": "nṛtya", "future": "nartiṣya", "pada": "P", "class": 4, "meaning": "to dance"},
    "cur": {"stem": "coraya", "future": "corayiṣya", "pada": "P", "class": 10, "meaning": "to steal"},
    "kath": {"stem": "kathaya", "future": "kathayiṣya", "pada": "P", "class": 10, "meaning": "to tell"},
    "labh": {"stem": "labha", "future": "lapsya", "pada": "A", "class": 1, "meaning": "to obtain"},
    "sev": {"stem": "seva", "future": "seviṣya", "pada": "A", "class": 1, "meaning": "to serve"},
    "vṛdh": {"stem": "vardha", "future": "vardhiṣya", "pada": "A", "class": 1, "meaning": "to grow"},
    "ram": {"stem": "rama", "future": "raṃsya", "pada": "A", "class": 1, "meaning": "to enjoy, to play"},
    "bhāṣ": {"stem": "bhāṣa", "future": "bhāṣiṣya", "pada": "A", "class": 1, "meaning": "to speak"},
    "man": {"stem": "manya", "future": "maṃsya", "pada": "A", "class": 4, "meaning": "to think"},
}
LAKARAS = {"laṭ": "present (vartamāna)", "laṅ": "imperfect past (anadyatana bhūta)", "loṭ": "imperative (ājñā)",
           "vidhiliṅ": "optative (vidhi, 'should')", "lṛṭ": "future (bhaviṣyat)"}
# endings after the stem's final "a" is removed; rows: 3rd, 2nd, 1st person; columns: singular, dual, plural
ENDINGS = {
    "P": {"laṭ": [["ati", "ataḥ", "anti"], ["asi", "athaḥ", "atha"], ["āmi", "āvaḥ", "āmaḥ"]],
          "laṅ": [["at", "atām", "an"], ["aḥ", "atam", "ata"], ["am", "āva", "āma"]],
          "loṭ": [["atu", "atām", "antu"], ["a", "atam", "ata"], ["āni", "āva", "āma"]],
          "vidhiliṅ": [["et", "etām", "eyuḥ"], ["eḥ", "etam", "eta"], ["eyam", "eva", "ema"]]},
    "A": {"laṭ": [["ate", "ete", "ante"], ["ase", "ethe", "adhve"], ["e", "āvahe", "āmahe"]],
          "laṅ": [["ata", "etām", "anta"], ["athāḥ", "ethām", "adhvam"], ["e", "āvahi", "āmahi"]],
          "loṭ": [["atām", "etām", "antām"], ["asva", "ethām", "adhvam"], ["ai", "āvahai", "āmahai"]],
          "vidhiliṅ": [["eta", "eyātām", "eran"], ["ethāḥ", "eyāthām", "edhvam"], ["eya", "evahi", "emahi"]]},
}
AS_FORMS = {"laṭ": [["asti", "staḥ", "santi"], ["asi", "sthaḥ", "stha"], ["asmi", "svaḥ", "smaḥ"]],
            "laṅ": [["āsīt", "āstām", "āsan"], ["āsīḥ", "āstam", "āsta"], ["āsam", "āsva", "āsma"]],
            "loṭ": [["astu", "stām", "santu"], ["edhi", "stam", "sta"], ["asāni", "asāva", "asāma"]],
            "vidhiliṅ": [["syāt", "syātām", "syuḥ"], ["syāḥ", "syātam", "syāta"], ["syām", "syāva", "syāma"]],
            "lṛṭ": [["bhaviṣyati", "bhaviṣyataḥ", "bhaviṣyanti"], ["bhaviṣyasi", "bhaviṣyathaḥ", "bhaviṣyatha"],
                    ["bhaviṣyāmi", "bhaviṣyāvaḥ", "bhaviṣyāmaḥ"]]}
_AUGMENT = {"a": "ā", "ā": "ā", "i": "ai", "ī": "ai", "u": "au", "ū": "au", "ṛ": "ār", "e": "ai", "o": "au"}


def _augment(stem):
    """
    Add the past augment a- (a vowel-initial stem takes vṛddhi: iccha -> aiccha).

    Inputs:
        stem (str): IAST present stem.

    Returns:
        str: The augmented stem.
    """
    vowel, rest = _split_first_vowel(stem)
    return _AUGMENT[vowel] + rest if vowel in _AUGMENT else "a" + stem


def find_root(root):
    """
    Find a root in ROOTS (Devanagari or IAST; "गम्", "gam" and "गच्छति" style present forms are accepted).

    Inputs:
        root (str): The root.

    Returns:
        str: The ROOTS key.

    Raises:
        ToolboxError: For roots this tool does not know.
    """
    text = to_iast(root)
    text = text[:-1] if text.endswith("a") and text[:-1] in ROOTS else text        # गम -> gam
    if text in ROOTS or text == "as":
        return text
    for key, data in ROOTS.items():                                               # gacchati -> gam
        if text.startswith(data["stem"][:-1]):
            return key
    raise ToolboxError(f"The root '{root}' is not in the tool's list. Known roots: as, {', '.join(ROOTS)}.")


def conjugate(root, lakara=None):
    """
    The forms of a Sanskrit verb (3 persons x 3 numbers) in one or all of five tense-moods.

    Inputs:
        root (str):           A root (Devanagari or IAST), e.g. "gam", "गम्", "labh", "as".
        lakara (str | None):  "laṭ", "laṅ", "loṭ", "vidhiliṅ" or "lṛṭ" ("lat", "present" ... also work); None = all.

    Returns:
        dict: {"root", "meaning", "pada" ("parasmaipada" / "ātmanepada"), "class", "tables": {lakāra:
               {"name", "rows": [{"person", "english", "forms": [{"iast", "devanagari"} x3]}]}}}.

    Raises:
        ToolboxError: For unknown roots or lakāras.
    """
    key = find_root(root)
    aliases = {"lat": "laṭ", "present": "laṭ", "lan": "laṅ", "imperfect": "laṅ", "past": "laṅ", "lot": "loṭ",
               "imperative": "loṭ", "vidhilin": "vidhiliṅ", "optative": "vidhiliṅ", "lrt": "lṛṭ", "future": "lṛṭ"}
    wanted = None
    if lakara:
        name = unicodedata.normalize("NFC", str(lakara).strip().lower())
        wanted = aliases.get(name, name)
        if wanted not in LAKARAS:
            raise ToolboxError(f"Unknown lakāra '{lakara}'. Choose: {', '.join(LAKARAS)}.")
    tables = {}
    for lakara_key, name in LAKARAS.items():
        if wanted and lakara_key != wanted:
            continue
        if key == "as":
            grid = AS_FORMS[lakara_key]
        else:
            data = ROOTS[key]
            pada = data["pada"]
            if lakara_key == "lṛṭ":
                stem, endings = data["future"], ENDINGS[pada]["laṭ"]          # bhaviṣya + ti ...
            elif lakara_key == "laṅ":
                stem, endings = _augment(data["stem"]), ENDINGS[pada]["laṅ"]
            else:
                stem, endings = data["stem"], ENDINGS[pada][lakara_key]
            grid = [[stem[:-1] + ending for ending in row] for row in endings]
        rows = [{"person": person, "english": english,
                 "forms": [{"iast": form, "devanagari": to_devanagari(form)} for form in forms]}
                for (person, english), forms in zip(PERSONS, grid)]
        tables[lakara_key] = {"name": name, "rows": rows}
    if key == "as":
        info = {"meaning": "to be", "pada": "P", "class": 2}
    else:
        info = ROOTS[key]
    return {"root": key, "meaning": info["meaning"], "class": info["class"],
            "pada": "parasmaipada" if info["pada"] == "P" else "ātmanepada", "tables": tables}


def format_declension(table):
    """
    A declension as printable text.

    Inputs:
        table (dict): decline() result.

    Returns:
        str: Lines "case  singular  dual  plural".
    """
    lines = [f"{table['stem']} - {table['label']}", f"{'case':<26}{'singular':<22}{'dual':<22}plural"]
    for row in table["cases"]:
        forms = [f"{f['devanagari']} ({f['iast']})" for f in row["forms"]]
        lines.append(f"{row['case'] + ' (' + row['english'] + ')':<26}" + "".join(f"{x:<22}" for x in forms[:2])
                     + forms[2])
    return "\n".join(lines)


def format_conjugation(result):
    """
    A conjugation as printable text.

    Inputs:
        result (dict): conjugate() result.

    Returns:
        str: One block per lakāra.
    """
    lines = [f"√{result['root']} ({result['meaning']}) - class {result['class']}, {result['pada']}"]
    for key, table in result["tables"].items():
        lines.append(f"\n{key} - {table['name']}")
        for row in table["rows"]:
            forms = [f"{f['devanagari']} ({f['iast']})" for f in row["forms"]]
            lines.append(f"  {row['english']:<12}" + "".join(f"{x:<26}" for x in forms))
    return "\n".join(lines)
