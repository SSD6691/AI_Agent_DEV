"""
toolbox/languages/grammar/alphabet.py

The alphabet (varṇamālā) chart of every Indian language: vowels, consonants and signs, each with its
romanisation (ISO 15919) and, for the Devanagari languages, its sound in IPA.

What happens in this file:
  - Brahmic scripts that follow the Sanskrit order (Bengali, Assamese, Gujarati, Odia, Telugu, Kannada,
    Malayalam, Tirhuta) get their letters by converting the Devanagari order with the script converter, then
    adding the letters only they have (Malayalam ഴ റ, Assamese ৰ ৱ, Odia ଳ ୟ ...) and removing duplicates.
  - Scripts with their own order have hand-made lists: Tamil (12 vowels, 18 consonants, Grantha letters),
    Gurmukhi (the 35 letters of the Punjabi order and the dotted letters), Ol Chiki (30 letters, Santali),
    Meetei Mayek (18 + 9 letters, final letters, vowel signs), and the Perso-Arabic alphabets of Urdu, Sindhi
    (52 letters) and Kashmiri.
  - alphabet(language) returns the chart of one language; LANGUAGE_EXTRAS adds language-specific letters
    (Marathi ळ, Hindi ड़ ढ़ and the joined letters क्ष त्र ज्ञ ...).
"""

from toolbox.errors import ToolboxError
from toolbox.languages import LANGUAGES, find_language
from toolbox.languages.transliterate import transliterate

DEVA_VOWELS = "अ आ इ ई उ ऊ ऋ ए ऐ ओ औ".split()
DEVA_CONSONANTS = "क ख ग घ ङ च छ ज झ ञ ट ठ ड ढ ण त थ द ध न प फ ब भ म य र ल व श ष स ह".split()
DEVA_SIGNS = "ं ः ँ ्".split()
IPA = {"अ": "ə", "आ": "aː", "इ": "ɪ", "ई": "iː", "उ": "ʊ", "ऊ": "uː", "ऋ": "r̩ / rɪ", "ॠ": "r̩ː", "ऌ": "l̩", "ए": "eː",
       "ऐ": "ɛː", "ओ": "oː", "औ": "ɔː", "क": "k", "ख": "kʰ", "ग": "ɡ", "घ": "ɡʱ", "ङ": "ŋ", "च": "t͡ʃ", "छ": "t͡ʃʰ",
       "ज": "d͡ʒ", "झ": "d͡ʒʱ", "ञ": "ɲ", "ट": "ʈ", "ठ": "ʈʰ", "ड": "ɖ", "ढ": "ɖʱ", "ण": "ɳ", "त": "t̪", "थ": "t̪ʰ",
       "द": "d̪", "ध": "d̪ʱ", "न": "n", "प": "p", "फ": "pʰ", "ब": "b", "भ": "bʱ", "म": "m", "य": "j", "र": "r",
       "ल": "l", "व": "ʋ", "श": "ʃ", "ष": "ʂ", "स": "s", "ह": "ɦ", "ळ": "ɭ", "ड़": "ɽ", "ढ़": "ɽʱ", "क्ष": "kʃ",
       "त्र": "t̪r", "ज्ञ": "ɡj (Hindi) / d͡ʒɲ (Sanskrit)", "श्र": "ʃr", "ं": "nasal (anusvāra)", "ः": "h (visarga)",
       "ँ": "nasal vowel (candrabindu)", "्": "no vowel (halant)"}
# letters only some scripts have, added after the converted Sanskrit order
SCRIPT_EXTRAS = {"bengali": {"consonants": "ড় ঢ় য় ৎ"}, "assamese": {"consonants": "ড় ঢ় য় ৎ ক্ষ"},
                 "gujarati": {"consonants": "ળ ક્ષ જ્ઞ"}, "odia": {"consonants": "ଳ ୟ ଡ଼ ଢ଼ କ୍ଷ"},
                 "telugu": {"vowels": "ఎ ఒ", "consonants": "ళ ఱ క్ష"}, "kannada": {"vowels": "ಎ ಒ", "consonants": "ಳ ಕ್ಷ"},
                 "malayalam": {"vowels": "എ ഒ", "consonants": "ള ഴ റ"}, "tirhuta": {}}
OWN = {
    "tamil": {"vowels": "அ ஆ இ ஈ உ ஊ எ ஏ ஐ ஒ ஓ ஔ ஃ", "consonants": "க ங ச ஞ ட ண த ந ப ம ய ர ல வ ழ ள ற ன",
              "extra": "ஜ ஷ ஸ ஹ க்ஷ ஶ", "extra_note": "Grantha letters (for Sanskrit and other loanwords)"},
    "gurmukhi": {"vowels": "ਅ ਆ ਇ ਈ ਉ ਊ ਏ ਐ ਓ ਔ", "consonants": "ਸ ਹ ਕ ਖ ਗ ਘ ਙ ਚ ਛ ਜ ਝ ਞ ਟ ਠ ਡ ਢ ਣ ਤ ਥ ਦ ਧ ਨ ਪ ਫ ਬ ਭ ਮ ਯ ਰ ਲ ਵ ੜ",
                 "extra": "ਸ਼ ਖ਼ ਗ਼ ਜ਼ ਫ਼ ਲ਼", "extra_note": "letters with a dot (pairin bindi) for Persian and other sounds",
                 "signs": "ੰ ਂ ੱ ੍"},
    "ol_chiki": {"vowels": "ᱚ ᱟ ᱤ ᱩ ᱮ ᱳ", "consonants": "ᱛ ᱜ ᱝ ᱞ ᱠ ᱡ ᱢ ᱣ ᱥ ᱦ ᱧ ᱨ ᱪ ᱫ ᱬ ᱭ ᱯ ᱰ ᱱ ᱲ ᱴ ᱵ ᱶ ᱷ",
                 "signs": "ᱸ ᱹ ᱺ ᱻ ᱼ ᱽ", "extra_note": "Ol Chiki was created for Santali by Pandit Raghunath Murmu in 1925"},
    "meetei_mayek": {"vowels": "ꯑ ꯏ ꯎ", "consonants": "ꯀ ꯁ ꯂ ꯃ ꯄ ꯅ ꯆ ꯇ ꯈ ꯉ ꯊ ꯋ ꯌ ꯍ ꯐ ꯒ ꯓ ꯔ ꯕ ꯖ ꯗ ꯘ ꯙ ꯚ",
                     "extra": "ꯛ ꯜ ꯝ ꯞ ꯟ ꯠ ꯡ ꯢ", "extra_note": "lonsum (final) letters",
                     "signs": "ꯣ ꯤ ꯥ ꯦ ꯧ ꯨ ꯩ ꯪ ꯭"},
}
URDU = "ا ب پ ت ٹ ث ج چ ح خ د ڈ ذ ر ڑ ز ژ س ش ص ض ط ظ ع غ ف ق ک گ ل م ن و ہ ھ ء ی ے"
SINDHI = ("ا ب ٻ ڀ ت ٿ ٽ ٺ ث پ ج ڄ جھ ڃ چ ڇ ح خ د ڌ ڏ ڊ ڍ ذ ر ڙ ز ژ س ش ص ض ط ظ ع غ ف ڦ ق ڪ ک گ ڳ گھ ڱ ل م ن ڻ و ه ي")
KASHMIRI_EXTRA = "ٲ ۆ ۄ ێ ؠ"
PA_ROMAN = {"ا": "a / ā", "ب": "b", "پ": "p", "ت": "t", "ٹ": "ṭ", "ث": "s", "ج": "j", "چ": "c", "ح": "h", "خ": "x",
            "د": "d", "ڈ": "ḍ", "ذ": "z", "ر": "r", "ڑ": "ṛ", "ز": "z", "ژ": "ž", "س": "s", "ش": "š", "ص": "s",
            "ض": "z", "ط": "t", "ظ": "z", "ع": "ʿ", "غ": "ġ", "ف": "f", "ق": "q", "ک": "k", "گ": "g", "ل": "l",
            "م": "m", "ن": "n", "و": "v / ū / o", "ہ": "h", "ھ": "h (aspiration)", "ء": "ʾ", "ی": "y / ī", "ے": "e / ai",
            "ٻ": "ɓ", "ڀ": "bh", "ٿ": "th", "ٽ": "ṭ", "ٺ": "ṭh", "ڄ": "ʄ", "جھ": "jh", "ڃ": "ñ", "ڇ": "ch", "ڌ": "dh",
            "ڏ": "ɗ", "ڊ": "ḍ", "ڍ": "ḍh", "ڙ": "ṛ", "ڦ": "ph", "ڪ": "k", "ڳ": "ɠ", "گھ": "gh", "ڱ": "ṅ", "ڻ": "ṇ",
            "ه": "h", "ي": "y / ī", "ٲ": "ə̄ (long)", "ۆ": "o", "ۄ": "ɔ", "ێ": "e", "ؠ": "y (palatal)"}
SINDHI_ROMAN = {"ک": "kh"}
ROMAN_OVERRIDES = {"ற": "ṟa", "ன": "ṉa", "ழ": "ḻa"}   # Tamil letters the converter would write like ர / ந / ள                       # in Sindhi ک is the aspirated kh (k is ڪ)
LANGUAGE_EXTRAS = {
    "hindi": "क्ष त्र ज्ञ श्र ड़ ढ़", "marathi": "ळ क्ष ज्ञ", "konkani": "ळ क्ष ज्ञ", "nepali": "क्ष त्र ज्ञ",
    "sanskrit": "ॠ ऌ क्ष त्र ज्ञ", "maithili": "ड़ ढ़", "dogri": "ड़ ढ़", "bodo": "ड़", "sindhi_deva": "ॻ ॼ ॾ ॿ",
}


def _letter(letter, kind, script, language, roman=None):
    """
    One chart entry.

    Inputs:
        letter (str):        The letter.
        kind (str):          "vowel", "consonant", "extra" or "sign".
        script (str):        The script key.
        language (str):      The language key.
        roman (str | None):  A romanisation to use instead of the converter's.

    Returns:
        dict: {"letter", "kind", "roman", "ipa"}.
    """
    if roman is None and letter in ROMAN_OVERRIDES:
        roman = ROMAN_OVERRIDES[letter]
    if roman is None:
        try:
            roman = transliterate(letter, "iso", language=language)["text"] if kind != "sign" else ""
        except Exception:                              # a chart must never fail on one letter
            roman = ""
    deva = letter if script == "devanagari" else ""
    return {"letter": letter, "kind": kind, "roman": roman, "ipa": IPA.get(deva, "")}


def _converted(letters, script):
    """
    Convert Devanagari letters to another Brahmic script, dropping duplicates (Bengali writes व and ब the same).

    Inputs:
        letters (list[str]): Devanagari letters.
        script (str):        Target script key.

    Returns:
        list[str]: The letters in the target script, first occurrence kept.
    """
    out = []
    for letter in letters:
        try:
            converted = transliterate(letter, script)["text"]
        except Exception:
            continue
        if converted and converted not in out:
            out.append(converted)
    return out


def alphabet(language):
    """
    The alphabet chart of an Indian language.

    Inputs:
        language (str): A language key or name (e.g. "tamil", "Bangla", "सिंधी" is not needed - any name works).

    Returns:
        dict: {"language", "script", "groups": [{"name", "note", "letters": [{"letter", "kind", "roman", "ipa"}]}]}.

    Raises:
        ToolboxError: For a language that is not Indian or not known.
    """
    key = find_language(language)
    if not key or LANGUAGES[key]["group"] != "indian":
        raise ToolboxError(f"Alphabet charts are for the 22 Indian languages ('{language}' is not one of them).")
    script = LANGUAGES[key]["scripts"][0]
    groups = []
    if script == "perso_arabic":
        letters = (SINDHI if key == "sindhi" else URDU).split()
        roman = dict(PA_ROMAN, **(SINDHI_ROMAN if key == "sindhi" else {}))
        groups.append({"name": "Letters (right to left)", "note": "", "letters":
                       [_letter(l, "consonant", script, key, roman.get(l, "")) for l in letters]})
        if key == "kashmiri":
            groups.append({"name": "Kashmiri vowel letters", "note": "needs native-speaker review", "letters":
                           [_letter(l, "vowel", script, key, PA_ROMAN.get(l, "")) for l in KASHMIRI_EXTRA.split()]})
        return {"language": key, "script": script, "groups": groups}
    if script in OWN:
        data = OWN[script]
        groups.append({"name": "Vowels", "note": "", "letters": [_letter(l, "vowel", script, key) for l in data["vowels"].split()]})
        groups.append({"name": "Consonants", "note": "", "letters": [_letter(l, "consonant", script, key)
                                                                       for l in data["consonants"].split()]})
        if data.get("extra"):
            groups.append({"name": "More letters", "note": data.get("extra_note", ""),
                           "letters": [_letter(l, "extra", script, key) for l in data["extra"].split()]})
        if data.get("signs"):
            groups.append({"name": "Signs", "note": "" if data.get("extra") else data.get("extra_note", ""),
                           "letters": [_letter(l, "sign", script, key) for l in data["signs"].split()]})
        return {"language": key, "script": script, "groups": groups}
    if script == "devanagari":
        vowels, consonants = list(DEVA_VOWELS), list(DEVA_CONSONANTS)
        signs = list(DEVA_SIGNS)
    else:
        extras = SCRIPT_EXTRAS.get(script, {})
        vowels = _converted(DEVA_VOWELS, script) + extras.get("vowels", "").split()
        consonants = _converted(DEVA_CONSONANTS, script)
        consonants += [c for c in extras.get("consonants", "").split() if c not in consonants]
        signs = _converted(["कं", "कः", "क्"], script)
        signs = [s[1:] for s in signs if len(s) > 1]
    groups.append({"name": "Vowels", "note": "", "letters": [_letter(l, "vowel", script, key) for l in vowels]})
    groups.append({"name": "Consonants", "note": "", "letters": [_letter(l, "consonant", script, key) for l in consonants]})
    extra = LANGUAGE_EXTRAS.get(key, "")
    if extra:
        groups.append({"name": "More letters", "note": "letters and joined letters this language uses",
                       "letters": [_letter(l, "extra", script, key) for l in extra.split()]})
    if signs:
        groups.append({"name": "Signs", "note": "nasal, visarga and no-vowel signs",
                       "letters": [_letter(l, "sign", script, key, "") for l in signs]})
    return {"language": key, "script": script, "groups": groups}


def letter_count(chart):
    """
    How many letters a chart shows.

    Inputs:
        chart (dict): alphabet() result.

    Returns:
        int: The number of entries.
    """
    return sum(len(group["letters"]) for group in chart["groups"])
