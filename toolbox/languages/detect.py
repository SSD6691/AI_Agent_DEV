"""
toolbox/languages/detect.py

Finds the language (and script) of any text - all 22 Indian languages and the world languages in
toolbox/languages/world.py - so the user never has to say what they typed.

How it works (three steps):
  1. Script. Unicode tells the script of every letter (scripts.py). Many scripts belong to one language
     only: Gurmukhi -> Punjabi, Ol Chiki -> Santali, Meetei Mayek -> Manipuri, Hangul -> Korean,
     kana -> Japanese ...
  2. Language inside a shared script, with rules written for it:
       Devanagari  - Hindi, Marathi, Nepali, Sanskrit, Bodo, Dogri, Maithili, Konkani (common words,
                     word endings and letters such as Marathi ळ or the Sanskrit visarga ः), plus Kashmiri
                     and Sindhi letters that only they use (ॳ ॵ / ॻ ॼ ॾ ॿ)
       Bengali     - Assamese (ৰ ৱ), Bengali, Manipuri written in Bengali letters
       Perso-Arabic- Urdu, Punjabi (Shahmukhi), Sindhi (ڄ ٻ ڃ ۽ ...), Kashmiri (ٲ ۆ ...), Pashto (ځ ښ ...),
                     Persian, Arabic
       Kannada     - Kannada or Konkani in Kannada letters;  Tibetan - Tibetan or Dzongkha
       Han         - Chinese Simplified or Traditional (from characters only one of them uses)
       Latin       - Sanskrit in IAST (ā ī ṛ ṣ ...), romanised Hindi ("aap kaise ho"), romanised Konkani,
                     then English, French, Spanish ... with the lingua library when it is installed,
                     otherwise with a built-in list of common words
       Cyrillic    - Russian or Ukrainian
  3. When the result is still uncertain, an optional AI tie-breaker (a function the caller passes in)
     chooses between the best candidates; without it, the result says "certain": False so the app can
     ask the user.

Mixed text (Hindi with English words) reports the main language plus the other parts.
detect_document() and detect_many() check long texts paragraph by paragraph in parallel processes.

Every function catches its own errors: detection never crashes a caller, it only becomes uncertain.
"""

import re
import threading
import unicodedata

from toolbox.languages import LANGUAGES
from toolbox.languages.scripts import script_counts, script_runs

# ---------------------------------------------------------------------------
# Word lists and letter hints (kept small and specific: words that mark one language)
# ---------------------------------------------------------------------------
DEVANAGARI = {
    "hindi": {"words": "है हैं था थी थे का की के में को से और यह वह ये वो नहीं क्या आप मैं हम तुम मेरा मेरे मेरी "
                       "उसका उनके कि भी जा रहा रही रहे हूँ हूं हो गया गई कर करना लिए साथ जो तो पर एक बहुत अपने अब "
                       "कैसे क्यों कहाँ घर आज चलो",
              "endings": ("ेंगे", "ेगा", "ेगी", "ूँगा", "ूंगा", "ूँगी", "ूंगी", "ाएँ", "ाओ"), "prior": 0.8},
    "marathi": {"words": "आहे आहेत आणि नाही मी तू तुम्ही आम्ही आपण काय कसे होते होता होती त्या त्याचे माझे माझा "
                         "माझी माझ्या तुमचे पण केले करतो करते जात येईन येणार सोबत म्हणून आता खूप परत",
                "endings": ("ाला", "ाची", "ाचा", "ाचे", "च्या", "ून", "णार", "ात", "ईन")},
    "nepali": {"words": "छ छन् छु छौं छैन हो र मा लाई ले म तपाईं तिमी हामी यो त्यो पनि थियो थिए हुन्छ हुनुहुन्छ "
                        "गर्नु गर्छ के कसरी",
               "endings": ("छु", "छन्", "छौं", "न्छ", "्छ", "ैछ", "ैछु", "न्छु", "नुहुन्छ", "सँग")},
    "sanskrit": {"words": "अस्ति सन्ति च एव इति तत् सः सा अहम् अहं त्वम् वयम् यूयम् किम् अपि न वा यथा तथा भवति "
                          "गच्छति गच्छामि करोति अत्र तत्र सह विद्या इदम् एतत् मम तव",
                 "endings": ("ामि", "ावः", "ामः", "न्ति", "ति", "सि", "स्य", "ेन", "ाय", "ात्", "ानाम्", "ेषु", "ः",
                             "म्", "त्")},
    "maithili": {"words": "अछि छी छल छलहुँ छथि छैक अहाँ हम आ सँ केँ मे नहि जे ई ओ कहलनि गेल हमरा अहाँक हुनका "
                          "एहि ओहि आइ रहल संग",
                 "endings": ("लनि", "छथि", "ैक", "लहुँ", "एब", "ाएब")},
    "dogri": {"words": "ऐ हा ही नेईं ते तुस असें बी कन्नै च एह् ओह् इक होंदा करदा करदी जंदा गेआ आखेआ अज्ज आं",
              "endings": ("ेआ", "ंदा", "ंदी", "ोंदा")},
    "bodo": {"words": "आरो दं दङ आं नों नङ बे बेयो जों नो फरायो थांगोन बिजाब मोनसे गोबां जायो थाखाय सिम दिनै "
                      "बिलाइ हायो",
             "endings": ("आव", "ाव", "खौ", "गोन")},
    "konkani": {"words": "हांव आनी आसा आसात म्हजे म्हजो म्हजी म्हजें तुजे तूं तुमी आमी कितें हें तें वता वतां येतलों "
                         "येतलो म्हाका तुका जाल्यार खातीर वांगडा आयज सांजे घरा आसलें आमकां आमीक तुमकां ताका तिका "
                         "गजाली उदक मात्शें भोवं पयलें नाका ताणें तिणें पियात",
                "endings": ("तलों", "तलो", "ल्यार", "ांत", "चें", "ाक")},
}
BENGALI_SCRIPT = {
    "bengali": {"words": "এবং আমি তুমি আপনি কি না আছে হয় করে এই যে ও আর বাড়ি আমার সঙ্গে তোমার কেন", "prior": 0.8},
    "assamese": {"words": "আৰু মই নহয় কিয় আপুনি তোমাৰ মোৰ আজি"},
    "manipuri": {"words": "অমসুং ঐহাক ঐহাক্না ঐ নহাক মসি অদু ঙসি য়ুমদা চৎলি লৈ"},
}
PERSO_ARABIC = {
    "urdu": {"words": "ہے ہیں کا کی کے اور کو سے نہیں کیا آپ یہ وہ تھا تھی ساتھ ہوں", "prior": 0.8},
    "punjabi": {"words": "نوں دا دی دے تے وچ نال سی ہاں اے ایہہ اوہ رہیا"},
    "sindhi": {"words": "۾ آهي ۽ جو جي کي مان ته آهيان"},
    "kashmiri": {"words": "چھ چھس تہ بہ میون گژھ"},
    "pashto": {"words": "دی ده او ته زه چې"},
    "persian": {"words": "است را می این به من امروز عصر خانه"},
    "arabic": {"words": "في من إلى على أنا اليوم السوق المنزل المساء هذا"},
}
LETTER_HINTS = {                                     # character -> {language: weight}
    "ळ": {"marathi": 0.6, "konkani": 0.4}, "ः": {"sanskrit": 1.0}, "ॲ": {"marathi": 0.5}, "ऑ": {"marathi": 0.2},
    "ॳ": {"kashmiri": 3}, "ॴ": {"kashmiri": 3}, "ॵ": {"kashmiri": 3}, "ॶ": {"kashmiri": 3}, "ॷ": {"kashmiri": 3},
    "ॻ": {"sindhi": 3}, "ॼ": {"sindhi": 3}, "ॾ": {"sindhi": 3}, "ॿ": {"sindhi": 3},
    "ৰ": {"assamese": 3}, "ৱ": {"assamese": 3},
    **{ch: {"sindhi": 3} for ch in "ڄٻڃڇڊڌڏڍڙڳڱڻٺٽٿڦڪ۽"},
    **{ch: {"kashmiri": 3} for ch in "ٲٳۄۆێؠ"}, "\u0655": {"kashmiri": 1},
    **{ch: {"pashto": 3} for ch in "ټډړږښګڼېۍځڅ"},
    **{ch: {"urdu": 0.3, "punjabi": 0.3, "kashmiri": 0.2} for ch in "ٹڈڑںےھ"},
    **{ch: {"arabic": 1} for ch in "ةىيك"}, "ژ": {"persian": 1}, "\u200c": {"persian": 2},
}
KANNADA_KONKANI = "ಹಾಂವ್ ಆನಿ ಆಸಾ ಮ್ಹಜೆ ತುಕಾ ಮ್ಹಾಕಾ ಕಿತೆಂ"
TIBETAN = {"dzongkha": "ཨིན ལུ འགྱོ ད་རིས ཨིན་", "tibetan": "རེད ཡིན འགྲོ དེ་རིང ལ"}
SIMPLIFIED = set("这们说国来时会对发经么还进过东车书长门问间关开习学爱气电话为与后见现动")
TRADITIONAL = set("這們說國來時會對發經麼還進過東車書長門問間關開習學愛氣電話為與後見現動")
IAST_LETTERS = set("āīūṛṝḷḹṃṁḥṅṭḍṇśṣ")
ROMANISED = {
    "hindi": set("hai hain kya nahi nahin aap aapka mera meri tum tumhara kaise kaisa kaisi ho hoon hun raha rahi "
                 "rahe tha thi ka ki ke ko se mein aur yeh woh accha acha achha theek thik bahut kyun kyon kab kahan "
                 "kuch sab bhi haan ji yaar lag karo karna kar jao chalo".split()),
    "konkani": set("hanv asa asat ani mhaka tuka kitem kiteak mhojem tum tumi ami vochta yetolo".split()),
}
CERTAIN = 0.55                                       # confidence needed to call a result certain
SINGLE_LANGUAGE_SCRIPTS = {"gurmukhi": "punjabi", "gujarati": "gujarati", "odia": "odia", "tamil": "tamil",
                           "telugu": "telugu", "malayalam": "malayalam", "ol_chiki": "santali",
                           "meetei_mayek": "manipuri", "tirhuta": "maithili", "greek": "greek", "hebrew": "hebrew",
                           "hangul": "korean", "kana": "japanese", "thai": "thai", "sinhala": "sinhala",
                           "myanmar": "burmese"}

_WORD_SPLIT = re.compile(r"[\s\.,;:!?\"'()\[\]{}<>«»“”‘’।॥۔؟،:—–\-/\\|0-9]+")
_LINGUA_LOCK = threading.Lock()
_LINGUA_CACHE = {}


def _words_set(text):
    """
    A word list written as one space-separated string -> a set.

    Inputs:
        text (str): Words separated by spaces.

    Returns:
        set[str]: The words.
    """
    return set(str(text).split())


for _table in (DEVANAGARI, BENGALI_SCRIPT, PERSO_ARABIC):          # turn the word strings into sets once
    for _entry in _table.values():
        _entry["words"] = _words_set(_entry["words"])
_KANNADA_KONKANI = _words_set(KANNADA_KONKANI)
_TIBETAN = {key: _words_set(value) for key, value in TIBETAN.items()}


def _strip_marks(word):
    """
    Remove Arabic vowel marks (zer, zabar, pesh ...) so a word matches its plain spelling.

    Inputs:
        word (str): One word.

    Returns:
        str: The word without the marks U+064B-U+065F and U+0670.
    """
    return "".join(ch for ch in word if not ("\u064b" <= ch <= "\u065f" or ch == "\u0670"))


def tokens(text):
    """
    Split a text into words (any script).

    Inputs:
        text (str): Any text.

    Returns:
        list[str]: The words, in order (punctuation and digits removed).
    """
    return [word for word in _WORD_SPLIT.split(str(text or "")) if word]


# ---------------------------------------------------------------------------
# Scoring inside one script
# ---------------------------------------------------------------------------
def _score_table(text, table, strip_marks=False):
    """
    Score each language of a shared script: +2 per known word, +1 per typical ending, letter hints, prior.

    Inputs:
        text (str):         The text (letters of that script).
        table (dict):       language -> {"words": set, "endings": tuple, "prior": float}.
        strip_marks (bool): Remove Arabic vowel marks before matching words.

    Returns:
        dict: language -> score (>= 0).
    """
    scores = {language: float(entry.get("prior", 0)) for language, entry in table.items()}
    all_words = set().union(*(entry["words"] for entry in table.values()))
    for word in tokens(text):
        plain = _strip_marks(word) if strip_marks else word
        for language, entry in table.items():
            if plain in entry["words"]:
                scores[language] += 2
            elif plain not in all_words and len(plain) >= 3 and plain.endswith(tuple(entry.get("endings", ()))):
                scores[language] += 1
        if table is DEVANAGARI and len(word) > 2 and word.endswith("्"):
            scores["sanskrit"] += 0.4
            scores["nepali"] += 0.3
    for ch in str(text):
        for language, weight in LETTER_HINTS.get(ch, {}).items():
            scores[language] = scores.get(language, 0) + weight
    return scores


def _score_tibetan(text):
    """
    Tibetan or Dzongkha (they share the Tibetan script), from a few marker words.

    Inputs:
        text (str): Text in Tibetan script.

    Returns:
        dict: {"tibetan": score, "dzongkha": score}.
    """
    scores = {"tibetan": 0.6, "dzongkha": 0.0}
    syllables = [s.strip("།༎ ") for s in re.split(r"[་\s]+", text)]
    joined = " ".join(syllables)
    for language, words in _TIBETAN.items():
        for word in words:
            parts = [w for w in re.split(r"[་\s]+", word) if w]
            if parts and " ".join(parts) in joined:
                scores[language] += 2
    return scores


def _score_han(text, has_kana):
    """
    Chinese (Simplified or Traditional) or Japanese.

    Inputs:
        text (str):      The text.
        has_kana (bool): Whether it contains Japanese kana.

    Returns:
        dict: language -> score.
    """
    if has_kana:
        return {"japanese": 10.0}
    simple = sum(ch in SIMPLIFIED for ch in text)
    traditional = sum(ch in TRADITIONAL for ch in text)
    return {"chinese_simplified": 0.6 + 2 * simple, "chinese_traditional": 0.4 + 2 * traditional}


def _lingua_scores(text, candidates):
    """
    Ask the lingua library (when installed) which of some languages a text is in.

    Inputs:
        text (str):            The text.
        candidates (list[str]): Language keys that have a "lingua" name.

    Returns:
        dict | None: language -> confidence (0-1), or None when lingua is not available or fails.
    """
    names = {LANGUAGES[key]["lingua"]: key for key in candidates if LANGUAGES[key].get("lingua")}
    if len(names) < 2:
        return None
    try:
        from lingua import Language, LanguageDetectorBuilder
    except Exception:                                  # lingua is optional
        return None
    try:
        wanted = frozenset(names)
        with _LINGUA_LOCK:
            detector = _LINGUA_CACHE.get(wanted)
            if detector is None:
                detector = LanguageDetectorBuilder.from_languages(
                    *[getattr(Language, name) for name in sorted(wanted) if hasattr(Language, name)]).build()
                _LINGUA_CACHE[wanted] = detector
        totals, counted = {}, 0
        for sample in _samples(text):
            try:
                values = detector.compute_language_confidence_values(sample)
            except Exception:                          # one bad sample must not spoil the rest
                continue
            counted += 1
            for value in values:
                if value.language.name in names:
                    key = names[value.language.name]
                    totals[key] = totals.get(key, 0.0) + float(value.value)
        return {key: value / counted for key, value in totals.items()} if counted else None
    except Exception:
        return None


def _samples(text, size=300, most=5):
    """
    Short samples of a text for lingua: whole sentences (at most `size` characters each), spread evenly over
    the text. Lingua 1.3 (the version for Python 3.15) fails on long texts with current numpy, and short
    samples are also faster and steadier.

    Inputs:
        text (str): The text.
        size (int): Longest sample.
        most (int): Most samples.

    Returns:
        list[str]: 1 to `most` samples.
    """
    text = " ".join(str(text).split())
    if len(text) <= size:
        return [text]
    sentences = [s.strip()[:size] for s in re.split(r"(?<=[.!?;])\s+", text) if len(s.strip()) >= 12]
    if not sentences:
        return [text[i:i + size] for i in range(0, min(len(text), size * most), size)]
    step = max(1, len(sentences) // most)
    return sentences[::step][:most]


def _word_scores(text, candidates):
    """
    The built-in fallback for Latin and Cyrillic text: count very common words of each candidate.

    Inputs:
        text (str):            The text.
        candidates (list[str]): Language keys with a "words" list.

    Returns:
        dict: language -> score.
    """
    words = [word.lower() for word in tokens(text)]
    scores = {key: 0.0 for key in candidates}
    for key in candidates:
        known = set(LANGUAGES[key].get("words") or [])
        scores[key] = float(sum(word in known for word in words))
    if "english" in scores:
        scores["english"] += 0.3                       # a tiny preference when nothing else is known
    if "russian" in scores:
        lower = text.lower()
        scores["ukrainian"] = scores.get("ukrainian", 0) + 2 * sum(lower.count(ch) for ch in "іїєґ")
        scores["russian"] += 2 * sum(lower.count(ch) for ch in "ыэъё") + 0.3
    return scores


def _score_latin(text):
    """
    Latin letters: Sanskrit in IAST, romanised Hindi or Konkani, or a world language.

    Inputs:
        text (str): Text in Latin letters.

    Returns:
        tuple[dict, str, bool]: (language -> score or confidence, method, romanised?)
    """
    lower = text.lower()
    words = [word.lower() for word in tokens(text)]
    if words:
        iast_words = sum(any(ch in IAST_LETTERS for ch in word) for word in words)
        if sum(ch in IAST_LETTERS for ch in lower) >= 2 and iast_words / len(words) >= 0.2:
            return {"sanskrit": 3.0, "hindi": 0.5}, "rules", True
        for key, known in ROMANISED.items():
            hits = sum(word in known for word in words)
            if hits >= 2 and hits / len(words) >= 0.3:
                return {key: 2.0 * hits, "english": 0.5}, "rules", True
    candidates = [key for key, data in LANGUAGES.items() if data["scripts"][0] == "latin"
                  and data["group"] != "indian"]
    found = _lingua_scores(text, candidates)
    if found:
        return found, "lingua", False
    return _word_scores(text, candidates), "words", False


def _score_script(script, text, counts):
    """
    Score the languages that use one script.

    Inputs:
        script (str): The main script key.
        text (str):   The letters of that script (with spaces).
        counts (dict): All script counts of the whole text (to see kana next to Han).

    Returns:
        tuple[dict, str, bool]: (language -> score, method, romanised?)
    """
    if script in SINGLE_LANGUAGE_SCRIPTS:
        return {SINGLE_LANGUAGE_SCRIPTS[script]: 10.0}, "script", False
    if script == "devanagari":
        return _score_table(text, DEVANAGARI), "rules", False
    if script == "bengali":
        return _score_table(text, BENGALI_SCRIPT), "rules", False
    if script == "perso_arabic":
        scores = _score_table(text, PERSO_ARABIC, strip_marks=True)
        best = max(scores.values())
        if best < 2:                                   # no clear sign: let lingua choose Urdu/Persian/Arabic
            found = _lingua_scores(text, ["urdu", "persian", "arabic"])
            if found:
                return found, "lingua", False
        return scores, "rules", False
    if script == "kannada":
        hits = sum(word in _KANNADA_KONKANI for word in tokens(text))
        return {"kannada": 2.0, "konkani": 2.0 * hits}, "rules", False
    if script == "tibetan":
        return _score_tibetan(text), "rules", False
    if script in ("han", "kana"):
        return _score_han(text, counts.get("kana", 0) > 0), "script", False
    if script == "latin":
        return _score_latin(text)
    if script == "cyrillic":
        found = _lingua_scores(text, ["russian", "ukrainian"])
        return (found, "lingua", False) if found else (_word_scores(text, ["russian", "ukrainian"]), "words", False)
    return {}, "none", False


# ---------------------------------------------------------------------------
# The public functions
# ---------------------------------------------------------------------------
def _empty(letters=0):
    """
    The result for text with no recognisable letters.

    Inputs:
        letters (int): How many letters were seen.

    Returns:
        dict: A detect() result with no language.
    """
    return {"language": "", "name": "", "native": "", "script": "", "confidence": 0.0, "certain": False,
            "method": "none", "romanised": False, "alternatives": [], "mixed": [], "letters": letters}


def _script_for(language, script):
    """
    The script name to report: Assamese text is reported as the Assamese variant of the Bengali letters.

    Inputs:
        language (str): The language key.
        script (str):   The detected script key.

    Returns:
        str: The script key to report.
    """
    if language == "assamese" and script == "bengali":
        return "assamese"
    return script


def _decide(scores, method="rules"):
    """
    Turn scores into the best language, a confidence and the runners-up.

    Inputs:
        scores (dict): language -> score (any scale >= 0).
        method (str):  How the scores were made; rule scores with almost no evidence are never certain,
                       while lingua's values are already probabilities.

    Returns:
        tuple[str, float, list]: (best key, confidence 0-1, [{"language", "confidence"}] for the next two).
    """
    positive = {key: max(0.0, float(value)) for key, value in scores.items() if key in LANGUAGES}
    total = sum(positive.values())
    if not positive or total <= 0:
        return "", 0.0, []
    ranked = sorted(positive.items(), key=lambda item: -item[1])
    best, best_score = ranked[0]
    confidence = best_score / total
    if method == "rules" and best_score < 1.5 and len(ranked) > 1:   # almost no evidence: not certain
        confidence = min(confidence, 0.5)
    alternatives = [{"language": key, "confidence": round(value / total, 2)} for key, value in ranked[1:3] if value > 0]
    return best, round(confidence, 2), alternatives


def detect(text, ai=None, min_confidence=CERTAIN):
    """
    Find the language and script of a text.

    Inputs:
        text (str):              Any text (one word to a few paragraphs; long texts: detect_document).
        ai (callable | None):    Optional tie-breaker ai(text, candidates) -> language key or None, called
                                 only when the rules are unsure.
        min_confidence (float):  Confidence needed for "certain" (default 0.55).

    Returns:
        dict: {"language": key ("" when unknown), "name", "native", "script", "confidence" (0-1),
               "certain" (bool), "method" ("script", "rules", "lingua", "words", "ai" or "none"),
               "romanised" (True when an Indian language is written in Latin letters),
               "alternatives": [{"language", "confidence"}], "mixed": [{"language", "name", "script",
               "share"}] for other parts of the text, "letters": number of letters}.
    """
    try:
        text = unicodedata.normalize("NFC", str(text or ""))[:20000]
        counts = script_counts(text)
        letters = sum(counts.values())
        if not letters:
            return _empty()
        if "kana" in counts and "han" in counts:      # Japanese mixes kana and kanji: count them together
            counts = dict(counts)
            counts["kana"] += counts.pop("han")
        main = max(counts, key=counts.get)
        own_text = " ".join(piece for key, piece in script_runs(text)
                            if key == main or (main == "kana" and key in ("han", "kana")))
        scores, method, romanised = _score_script(main, own_text, counts)
        best, confidence, alternatives = _decide(scores, method)
        if not best:
            result = _empty(letters)
            result["script"] = main
            return result
        result = {"language": best, "name": LANGUAGES[best]["name"], "native": LANGUAGES[best]["native"],
                  "script": _script_for(best, main), "confidence": confidence,
                  "certain": _is_certain(confidence, alternatives, method, min_confidence), "method": method,
                  "romanised": romanised,
                  "alternatives": alternatives, "mixed": [], "letters": letters}
        if not result["certain"] and callable(ai):
            result = _ask_ai(text, result, ai)
        result["mixed"] = _mixed_parts(text, counts, main, letters)
        return result
    except Exception:                                  # detection must never break the caller
        return _empty()


def _is_certain(confidence, alternatives, method, min_confidence=CERTAIN):
    """
    Whether a result is clear enough: the confidence reaches the threshold, or - for lingua and the word
    lists, whose values spread over many languages - the best language is far ahead (4x the runner-up and
    at least 35%).

    Inputs:
        confidence (float):    The best language's confidence.
        alternatives (list):   [{"language", "confidence"}] runners-up.
        method (str):          How it was found.
        min_confidence (float): The threshold.

    Returns:
        bool: True when certain.
    """
    if confidence >= min_confidence:
        return True
    if method in ("lingua", "words") and confidence >= 0.35:
        runner_up = alternatives[0]["confidence"] if alternatives else 0.0
        return confidence >= 4 * runner_up
    return False


def _ask_ai(text, result, ai):
    """
    Let the AI choose between the best candidates when the rules are unsure.

    Inputs:
        text (str):     The text.
        result (dict):  The uncertain detect() result.
        ai (callable):  ai(text, candidates) -> language key or None.

    Returns:
        dict: The result, updated when the AI gave a known language.
    """
    candidates = [result["language"]] + [alt["language"] for alt in result["alternatives"]]
    try:
        chosen = ai(text[:2000], candidates)
    except Exception:                                  # the AI is only a helper
        return result
    key = chosen if chosen in LANGUAGES else None
    if key is None and isinstance(chosen, str):
        from toolbox.languages import find_language
        key = find_language(chosen)
    if not key:
        return result
    updated = dict(result, language=key, name=LANGUAGES[key]["name"], native=LANGUAGES[key]["native"],
                   method="ai", certain=True, confidence=max(result["confidence"], 0.7))
    updated["script"] = _script_for(key, result["script"])
    return updated


def _mixed_parts(text, counts, main, letters):
    """
    The other languages in a mixed text (e.g. English words inside Hindi), when they are a real part of it.

    Inputs:
        text (str):    The whole text.
        counts (dict): Letters per script.
        main (str):    The main script.
        letters (int): All letters.

    Returns:
        list[dict]: [{"language", "name", "script", "share"}] for scripts with at least 15% of the letters.
    """
    parts = []
    for script, count in counts.items():
        if script == main or count < 3 or count / letters < 0.15:
            continue
        piece = " ".join(run for key, run in script_runs(text) if key == script)
        found = detect(piece, ai=None)
        if found["language"]:
            parts.append({"language": found["language"], "name": found["name"], "script": found["script"],
                          "share": round(count / letters, 2)})
    return parts


def detect_many(texts, workers=None):
    """
    Detect the language of many texts at once (in parallel processes for big batches).

    Inputs:
        texts (list[str]):    The texts.
        workers (int | None): Most processes; None = the project default (PARALLEL_WORKERS).

    Returns:
        list[dict]: One detect() result per text, in the same order.
    """
    texts = [str(t or "") for t in texts or []]
    if len(texts) < 8 or sum(len(t) for t in texts) < 20000:
        return [detect(t) for t in texts]              # small jobs: starting processes would cost more
    try:
        from toolbox import parallel
        results = parallel.map_processes(detect, texts, workers=workers)
        return [value if status == "ok" else _empty() for status, value in results]
    except Exception:
        return [detect(t) for t in texts]


def detect_document(text, workers=None):
    """
    Detect the languages of a long text paragraph by paragraph and sum them up.

    Inputs:
        text (str):           A long text (a document, a chapter ...).
        workers (int | None): Most processes for the paragraphs.

    Returns:
        dict: {"language": the main language key, "name", "languages": [{"language", "name", "share"}]
               by share of letters, "paragraphs": [detect() result per paragraph]}.
    """
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", str(text or "")) if p.strip()]
    results = detect_many(paragraphs, workers=workers)
    totals = {}
    for result in results:
        if result["language"]:
            totals[result["language"]] = totals.get(result["language"], 0) + result["letters"]
    all_letters = sum(totals.values()) or 1
    ranked = sorted(totals.items(), key=lambda item: -item[1])
    shares = [{"language": key, "name": LANGUAGES[key]["name"], "share": round(value / all_letters, 2)}
              for key, value in ranked]
    main = ranked[0][0] if ranked else ""
    return {"language": main, "name": LANGUAGES[main]["name"] if main else "", "languages": shares,
            "paragraphs": results}
