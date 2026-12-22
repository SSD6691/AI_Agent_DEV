"""
tests/test_grammar_tools.py

Tests for the exact grammar tools (toolbox/languages/grammar/sanskrit_tools.py and hindi_tools.py) against
standard textbook forms:
  - Sanskrit sandhi: vowel (savarṇa, guṇa, vṛddhi, yaṇ, ayādi inside a word, pūrvarūpa with avagraha), visarga
    (o, oऽ, ā, ir, the r rule, ś / s), consonant (jaśtva, assimilation, t + ś, anunāsika, anusvāra, n + c),
    Devanagari input and output, the rule names
  - Sanskrit nouns: all 24 forms of rāma, phala, ramā, hari, mati, nadī, guru, dhenu, pitṛ, dātṛ, jagat; the
    n -> ṇ rule (rāmeṇa / devena); gender choice; refusals for irregular and unknown stems
  - Sanskrit verbs: laṭ, laṅ, loṭ, vidhiliṅ and lṛṭ of bhū, gam, likh, iṣ (augment ai-), labh (ātmanepada) and
    the irregular as; roots given in Devanagari or as a present form; refusals
  - Hindi verbs: present, continuous, past (regular, irregular, vowel stems, the ergative note), future
    (करूँगा, करेंगे, दूँगा, खाऊँगा, पिऊँगा) and imperative (करो, कीजिए, दो, पियो)
  - Hindi nouns: लड़का, राजा, घर, आदमी, साधु, लड़की, चिड़िया, किताब, माता, बहू, वस्तु; gender guesses
  - Tamil (dravidian_tools.py): case forms of மரம், வீடு, ஆறு, பாட்டு, அம்மா, தம்பி, பால்;
    present, past and future of படி, வா, போ; numbers in words in Tamil and Telugu; refusals

How to run (from any folder):  python tests/test_grammar_tools.py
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

sys.path.insert(0, PROJECT_ROOT)
os.chdir(PROJECT_ROOT)
from toolbox import ToolboxError
from toolbox.languages.grammar import dravidian_tools as d, hindi_tools as h, sanskrit_tools as s

fails = 0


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
    if got != expected:
        fails += 1
        print(f"FAIL {label}: got {got!r}, expected {expected!r}")


def raises(label, function, *args):
    """
    Check that a call raises ToolboxError.

    Inputs:
        label (str):        Name of the check.
        function (callable): The function.
        *args:               Its arguments.

    Returns:
        None. Counts a failure when nothing was raised.
    """
    try:
        function(*args)
    except ToolboxError:
        return
    check(label, "no error", "ToolboxError")


def forms(table):
    """
    All 24 IAST forms of a declension, as one space-separated string per case.

    Inputs:
        table (dict): sanskrit_tools.decline() result.

    Returns:
        list[str]: 8 strings of 3 forms.
    """
    return [" ".join(f["iast"] for f in row["forms"]) for row in table["cases"]]


def verb_row(root, lakara, person=0):
    """
    One row (singular dual plural) of a Sanskrit conjugation.

    Inputs:
        root (str):   The root.
        lakara (str): The tense-mood.
        person (int): 0 = 3rd, 1 = 2nd, 2 = 1st person.

    Returns:
        str: The three forms.
    """
    return " ".join(f["iast"] for f in s.conjugate(root, lakara)["tables"][lakara]["rows"][person]["forms"])


try:
    # ---------------- Sanskrit sandhi ----------------
    joins = [("deva", "indra", {}, "devendra", "guṇa"), ("gaja", "ānana", {}, "gajānana", "savarṇa"),
             ("mahā", "ṛṣi", {}, "maharṣi", "guṇa"), ("sadā", "eva", {}, "sadaiva", "vṛddhi"),
             ("vana", "oṣadhi", {}, "vanauṣadhi", "vṛddhi"), ("su", "āgatam", {}, "svāgatam", "yaṇ"),
             ("iti", "ādi", {}, "ityādi", "yaṇ"), ("ne", "anam", {"within_word": True}, "nayanam", "ayādi"),
             ("po", "anam", {"within_word": True}, "pavanam", "ayādi"), ("te", "api", {"compound": False}, "te'pi", "pūrvarūpa"),
             ("rāmaḥ", "gacchati", {"compound": False}, "rāmo gacchati", "visarga"),
             ("rāmaḥ", "atra", {"compound": False}, "rāmo'tra", "visarga"),
             ("bālāḥ", "gacchanti", {"compound": False}, "bālā gacchanti", "visarga"),
             ("hariḥ", "gacchati", {"compound": False}, "harir gacchati", "visarga"),
             ("hariḥ", "ramate", {"compound": False}, "harī ramate", "visarga"),
             ("manaḥ", "ramaḥ", {}, "manoramaḥ", "visarga"), ("namaḥ", "te", {"compound": False}, "namas te", "visarga"),
             ("rāmaḥ", "ca", {"compound": False}, "rāmaś ca", "visarga"),
             ("jagat", "īśa", {}, "jagadīśa", "jaśtva"), ("vāk", "īśa", {}, "vāgīśa", "jaśtva"),
             ("ṣaṭ", "ānana", {}, "ṣaḍānana", "jaśtva"), ("sat", "jana", {}, "sajjana", "assimilation"),
             ("tat", "ca", {"compound": False}, "tac ca", "assimilation"), ("tat", "śivaḥ", {"compound": False}, "tac chivaḥ", "t + ś"),
             ("vāk", "maya", {}, "vāṅmaya", "anunāsika"), ("tān", "ca", {"compound": False}, "tāṃś ca", "ṃś"),
             ("sam", "kalpa", {"compound": False}, "saṃ kalpa", "anusvāra")]
    for first, second, options, expected, rule in joins:
        result = s.sandhi(first, second, **options)
        check(f"sandhi {first}+{second}", result["iast"], expected)
        check(f"rule for {first}+{second}", rule in result["rule"], True)
    devanagari = s.sandhi("देव", "इन्द्र")
    check("devanagari in and out", (devanagari["iast"], devanagari["devanagari"]), ("devendra", "देवेन्द्र"))
    check("avagraha", s.sandhi("te", "api", compound=False)["devanagari"], "तेऽपि")
    raises("empty word", s.sandhi, "", "x")

    # ---------------- Sanskrit nouns ----------------
    expected_nouns = {
        "rāma": ["rāmaḥ rāmau rāmāḥ", "rāmam rāmau rāmān", "rāmeṇa rāmābhyām rāmaiḥ", "rāmāya rāmābhyām rāmebhyaḥ",
                 "rāmāt rāmābhyām rāmebhyaḥ", "rāmasya rāmayoḥ rāmāṇām", "rāme rāmayoḥ rāmeṣu", "rāma rāmau rāmāḥ"],
        "phala": ["phalam phale phalāni", "phalam phale phalāni", "phalena phalābhyām phalaiḥ",
                  "phalāya phalābhyām phalebhyaḥ", "phalāt phalābhyām phalebhyaḥ", "phalasya phalayoḥ phalānām",
                  "phale phalayoḥ phaleṣu", "phala phale phalāni"],
        "ramā": ["ramā rame ramāḥ", "ramām rame ramāḥ", "ramayā ramābhyām ramābhiḥ", "ramāyai ramābhyām ramābhyaḥ",
                 "ramāyāḥ ramābhyām ramābhyaḥ", "ramāyāḥ ramayoḥ ramāṇām", "ramāyām ramayoḥ ramāsu", "rame rame ramāḥ"],
        "hari": ["hariḥ harī harayaḥ", "harim harī harīn", "hariṇā haribhyām haribhiḥ", "haraye haribhyām haribhyaḥ",
                 "hareḥ haribhyām haribhyaḥ", "hareḥ haryoḥ harīṇām", "harau haryoḥ hariṣu", "hare harī harayaḥ"],
        "mati": ["matiḥ matī matayaḥ", "matim matī matīḥ", "matyā matibhyām matibhiḥ", "mataye matibhyām matibhyaḥ",
                 "mateḥ matibhyām matibhyaḥ", "mateḥ matyoḥ matīnām", "matau matyoḥ matiṣu", "mate matī matayaḥ"],
        "nadī": ["nadī nadyau nadyaḥ", "nadīm nadyau nadīḥ", "nadyā nadībhyām nadībhiḥ", "nadyai nadībhyām nadībhyaḥ",
                 "nadyāḥ nadībhyām nadībhyaḥ", "nadyāḥ nadyoḥ nadīnām", "nadyām nadyoḥ nadīṣu", "nadi nadyau nadyaḥ"],
        "guru": ["guruḥ gurū guravaḥ", "gurum gurū gurūn", "guruṇā gurubhyām gurubhiḥ", "gurave gurubhyām gurubhyaḥ",
                 "guroḥ gurubhyām gurubhyaḥ", "guroḥ gurvoḥ gurūṇām", "gurau gurvoḥ guruṣu", "guro gurū guravaḥ"],
        "pitṛ": ["pitā pitarau pitaraḥ", "pitaram pitarau pitṝn", "pitrā pitṛbhyām pitṛbhiḥ", "pitre pitṛbhyām pitṛbhyaḥ",
                 "pituḥ pitṛbhyām pitṛbhyaḥ", "pituḥ pitroḥ pitṝṇām", "pitari pitroḥ pitṛṣu", "pitaḥ pitarau pitaraḥ"],
        "jagat": ["jagat jagatī jaganti", "jagat jagatī jaganti", "jagatā jagadbhyām jagadbhiḥ",
                  "jagate jagadbhyām jagadbhyaḥ", "jagataḥ jagadbhyām jagadbhyaḥ", "jagataḥ jagatoḥ jagatām",
                  "jagati jagatoḥ jagatsu", "jagat jagatī jaganti"],
    }
    for stem, rows in expected_nouns.items():
        check(f"decline {stem}", forms(s.decline(stem)), rows)
    check("dātṛ accusative", forms(s.decline("dātṛ"))[1], "dātāram dātārau dātṝn")
    check("dhenu instrumental", forms(s.decline("dhenu"))[2], "dhenvā dhenubhyām dhenubhiḥ")
    check("devena (no ṇ)", forms(s.decline("deva"))[2].split()[0], "devena")
    check("natva", (s.natva("rāmena"), s.natva("devena"), s.natva("rāmān")), ("rāmeṇa", "devena", "rāmān"))
    check("devanagari stem", s.decline("राम")["cases"][0]["forms"][0]["devanagari"], "रामः")
    check("nominative given", s.decline("rāmaḥ")["stem"], "rāma")
    check("neuter chosen", s.decline("deva", "n")["paradigm"], "a_n")
    check("feminine i chosen", s.decline("kavi", "f")["paradigm"], "i_f")
    raises("irregular noun", s.decline, "pati")
    raises("unknown pattern", s.decline, "vāc")

    # ---------------- Sanskrit verbs ----------------
    check("bhū laṭ", [verb_row("bhū", "laṭ", p) for p in range(3)],
          ["bhavati bhavataḥ bhavanti", "bhavasi bhavathaḥ bhavatha", "bhavāmi bhavāvaḥ bhavāmaḥ"])
    check("bhū laṅ", [verb_row("bhū", "laṅ", p) for p in range(3)],
          ["abhavat abhavatām abhavan", "abhavaḥ abhavatam abhavata", "abhavam abhavāva abhavāma"])
    check("bhū loṭ", [verb_row("bhū", "loṭ", p) for p in range(3)],
          ["bhavatu bhavatām bhavantu", "bhava bhavatam bhavata", "bhavāni bhavāva bhavāma"])
    check("bhū vidhiliṅ", [verb_row("bhū", "vidhiliṅ", p) for p in range(3)],
          ["bhavet bhavetām bhaveyuḥ", "bhaveḥ bhavetam bhaveta", "bhaveyam bhaveva bhavema"])
    check("bhū lṛṭ", verb_row("bhū", "lṛṭ"), "bhaviṣyati bhaviṣyataḥ bhaviṣyanti")
    check("gam laṭ", verb_row("gam", "laṭ"), "gacchati gacchataḥ gacchanti")
    check("likh lṛṭ", verb_row("likh", "lṛṭ"), "lekhiṣyati lekhiṣyataḥ lekhiṣyanti")
    check("iṣ laṅ augment", verb_row("iṣ", "laṅ"), "aicchat aicchatām aicchan")
    check("labh laṭ", [verb_row("labh", "laṭ", p) for p in range(3)],
          ["labhate labhete labhante", "labhase labhethe labhadhve", "labhe labhāvahe labhāmahe"])
    check("labh lṛṭ", verb_row("labh", "lṛṭ"), "lapsyate lapsyete lapsyante")
    check("as laṭ", [verb_row("as", "laṭ", p) for p in range(3)],
          ["asti staḥ santi", "asi sthaḥ stha", "asmi svaḥ smaḥ"])
    check("as laṅ", verb_row("as", "laṅ"), "āsīt āstām āsan")
    check("root in devanagari", s.find_root("गम्"), "gam")
    check("root from present form", s.find_root("गच्छति"), "gam")
    check("lakāra alias", list(s.conjugate("gam", "future")["tables"]), ["lṛṭ"])
    check("all five", list(s.conjugate("vad")["tables"]), ["laṭ", "laṅ", "loṭ", "vidhiliṅ", "lṛṭ"])
    check("pada", (s.conjugate("labh")["pada"], s.conjugate("gam")["pada"]), ("ātmanepada", "parasmaipada"))
    check("devanagari form", s.conjugate("gam", "laṅ")["tables"]["laṅ"]["rows"][2]["forms"][0]["devanagari"], "अगच्छम्")
    raises("unknown root", s.conjugate, "xyz")
    raises("unknown lakāra", s.conjugate, "gam", "aorist")

    # ---------------- Hindi verbs ----------------
    def row(verb, tense, index, gender="masculine"):
        """One Hindi form. Inputs: verb, tense, pronoun index, gender. Returns: str."""
        return h.conjugate(verb)["tenses"][tense]["rows"][index][gender]

    check("present मैं", row("पढ़ना", "present", 0), "पढ़ता हूँ")
    check("present तुम f", row("पढ़ना", "present", 2, "feminine"), "पढ़ती हो")
    check("present वे f", row("पढ़ना", "present", 6, "feminine"), "पढ़ती हैं")
    check("continuous वह", row("खाना", "continuous", 4), "खा रहा है")
    check("past intransitive", (row("जाना", "past", 4), row("जाना", "past", 4, "feminine"), row("जाना", "past", 6)),
          ("गया", "गई", "गए"))
    check("past vowel stem", (row("सोना", "past", 0), row("सोना", "past", 0, "feminine")), ("सोया", "सोई"))
    check("past transitive with ने", (h.conjugate("करना")["tenses"]["past"]["rows"][0]["pronoun"],
                                     row("करना", "past", 0).startswith("किया")), ("मैंने", True))
    check("ergative note", any("ने" in note for note in h.conjugate("लिखना")["notes"]), True)
    check("future", [row("करना", "future", i) for i in range(7)],
          ["करूँगा", "करेगा", "करोगे", "करेंगे", "करेगा", "करेंगे", "करेंगे"])
    check("future irregular", (row("देना", "future", 0), row("लेना", "future", 0), row("खाना", "future", 0),
                               row("पीना", "future", 0)), ("दूँगा", "लूँगा", "खाऊँगा", "पिऊँगा"))
    check("imperative", [r["masculine"] for r in h.conjugate("करना")["tenses"]["imperative"]["rows"]],
          ["कर", "करो", "कीजिए"])
    check("imperative irregular", ([r["masculine"] for r in h.conjugate("देना")["tenses"]["imperative"]["rows"]][1:],
                                   [r["masculine"] for r in h.conjugate("पीना")["tenses"]["imperative"]["rows"]][1]),
          (["दो", "दीजिए"], "पियो"))
    check("stem", (h.stem_of("पढ़ना"), h.stem_of("कर")), ("पढ़", "कर"))
    raises("not hindi", h.conjugate, "read")

    # ---------------- Hindi nouns ----------------
    def four(noun, gender=None):
        """The four forms. Inputs: noun, gender. Returns: tuple."""
        d = h.decline(noun, gender)
        return d["singular_direct"], d["singular_oblique"], d["plural_direct"], d["plural_oblique"]

    check("लड़का", four("लड़का"), ("लड़का", "लड़के", "लड़के", "लड़कों"))
    check("राजा", four("राजा"), ("राजा", "राजा", "राजा", "राजाओं"))
    check("घर", four("घर"), ("घर", "घर", "घर", "घरों"))
    check("आदमी", four("आदमी"), ("आदमी", "आदमी", "आदमी", "आदमियों"))
    check("साधु", four("साधु", "m"), ("साधु", "साधु", "साधु", "साधुओं"))
    check("लड़की", four("लड़की"), ("लड़की", "लड़की", "लड़कियाँ", "लड़कियों"))
    check("चिड़िया", four("चिड़िया"), ("चिड़िया", "चिड़िया", "चिड़ियाँ", "चिड़ियों"))
    check("किताब", four("किताब"), ("किताब", "किताब", "किताबें", "किताबों"))
    check("माता", four("माता"), ("माता", "माता", "माताएँ", "माताओं"))
    check("बहू", four("बहू", "f"), ("बहू", "बहू", "बहुएँ", "बहुओं"))
    check("वस्तु", four("वस्तु", "f"), ("वस्तु", "वस्तु", "वस्तुएँ", "वस्तुओं"))
    check("gender known", h.guess_gender("किताब"), ("f", False))
    check("gender guessed", h.guess_gender("कमरा"), ("m", True))
    raises("not a hindi noun", h.decline, "book")

    # ---------------- Tamil cases and verbs; Tamil and Telugu numbers ----------------
    def case(noun, name):
        """One Tamil case form. Inputs: noun, case name. Returns: str."""
        return next(r["form"] for r in d.tamil_cases(noun)["forms"] if r["case"] == name)

    check("மரம்", (case("மரம்", "accusative"), case("மரம்", "dative"), case("மரம்", "locative")),
          ("மரத்தை", "மரத்துக்கு", "மரத்தில்"))
    check("வீடு doubles", (case("வீடு", "accusative"), case("வீடு", "dative")), ("வீட்டை", "வீட்டுக்கு"))
    check("ஆறு doubles", (case("ஆறு", "accusative"), case("ஆறு", "dative")), ("ஆற்றை", "ஆற்றுக்கு"))
    check("பாட்டு", case("பாட்டு", "accusative"), "பாட்டை")
    check("அம்மா glide", (case("அம்மா", "accusative"), case("அம்மா", "sociative")), ("அம்மாவை", "அம்மாவோடு"))
    check("தம்பி", (case("தம்பி", "accusative"), case("தம்பி", "dative")), ("தம்பியை", "தம்பிக்கு"))
    check("பால்", case("பால்", "accusative"), "பாலை")
    check("eight cases", len(d.tamil_cases("மரம்")["forms"]), 8)
    raises("not tamil", d.tamil_cases, "tree")

    def verb(word, tense, person):
        """One Tamil verb form. Inputs: verb, tense, person index. Returns: str."""
        return d.tamil_verb(word)["tenses"][tense][person]["form"]

    check("படி", (verb("படி", "present", 0), verb("படி", "past", 0), verb("படி", "future", 0)),
          ("படிக்கிறேன்", "படித்தேன்", "படிப்பேன்"))
    check("வா", (verb("வா", "present", 2), verb("வா", "past", 2), verb("வா", "future", 6)),
          ("வருகிறான்", "வந்தான்", "வருவார்கள்"))
    check("போ", verb("போ", "past", 0), "போனேன்")
    raises("unknown tamil verb", d.tamil_verb, "xyz")
    check("tamil numbers", [d.number_words(n, "tamil") for n in (0, 11, 21, 100, 1000, 21000, 100000, 2100000)],
          ["பூஜ்ஜியம்", "பதினொன்று", "இருபத்தொன்று", "நூறு", "ஆயிரம்", "இருபத்தோராயிரம்", "ஒரு லட்சம்",
           "இருபத்தொரு லட்சம்"])
    check("tamil 1234567", d.number_words(1234567, "tamil"),
          "பன்னிரண்டு லட்சத்து முப்பத்துநாலாயிரத்து ஐந்நூற்று அறுபத்தேழு")
    check("telugu 1234567", d.number_words(1234567, "telugu"),
          "పన్నెండు లక్షల ముప్పై నాలుగు వేల ఐదు వందల అరవై ఏడు")
    check("telugu 21000", d.number_words(21000, "telugu"), "ఇరవై ఒక్క వేలు")
    raises("too big", d.number_words, 10 ** 9, "tamil")
    raises("kannada not done", d.number_words, 5, "kannada")
except Exception as error:                                    # an unexpected crash counts as a failure
    import traceback
    traceback.print_exc()
    fails += 1
    print(f"FAIL unexpected error: {type(error).__name__}: {error}")

print(f"FAILURES: {fails}")
sys.exit(1 if fails else 0)
