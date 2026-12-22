"""
toolbox/languages/grammar/malayalam.py

The Malayalam grammar pack: a Malayalam-specific rule, examples (Malayalam + English meaning) and exercises
(question + answer; "|" separates accepted answers). Topics not listed here show the general explanation.
Romanised lines are made by the script converter.
Sources the content follows: Kerala board Malayalam Vyakaranam books, A. R. Raja Raja Varma's Keralapaniniyam
(1896), Asher & Kumari's Malayalam (1997), Krishnamurti's The Dravidian Languages (2003). Review status: standard.
"""

PACK = {
    "language": "malayalam",
    "review": "standard",
    "sources": ["Kerala board Malayalam Vyakaranam", "A. R. Raja Raja Varma, Keralapaniniyam (1896)",
                "R. E. Asher & T. C. Kumari, Malayalam (1997)", "Bh. Krishnamurti, The Dravidian Languages (2003)"],
    "topics": {
        "vowels": {"rule": "Vowels അ ആ ഇ ഈ ഉ ഊ ഋ എ ഏ ഐ ഒ ഓ ഔ, with short and long e and o; the half-u (സംവൃതോകാരം) "
                            "ends many words (ഒന്ന്).",
                   "examples": [("അമ്മ", "mother (അ)"), ("ഒന്ന്", "one")],
                   "exercises": [("Long form of എ?", "ഏ")]},
        "consonants": {"rule": "Malayalam keeps all Sanskrit consonants and adds ള, ഴ (zh, as in വാഴ) and റ; the chillu "
                                "letters ൻ ർ ൽ ൾ ൺ are consonants without a vowel.",
                       "examples": [("വാഴ", "banana plant (ഴ)"), ("അവൻ", "he (chillu ൻ)")],
                       "exercises": [("Name of the vowel-less letters such as ൻ?", "chillu | ചില്ല് | ചില്ലക്ഷരം")]},
        "numbers": {"rule": "Words: ഒന്ന്, രണ്ട്, മൂന്ന്, നാല്, അഞ്ച്, ആറ്, ഏഴ്, എട്ട്, ഒമ്പത്, പത്ത്.",
                    "examples": [("രണ്ട് പുസ്തകങ്ങൾ", "two books")],
                    "exercises": [("Malayalam word for 10?", "പത്ത്")]},
        "pronouns": {"rule": "ഞാൻ (I), ഞങ്ങൾ (we - not you), നമ്മൾ (we - including you), നീ (you), നിങ്ങൾ (you - respectful / "
                              "plural), അവൻ (he), അവൾ (she), അത് (it), അവർ (they).",
                     "examples": [("നമുക്ക് പോകാം.", "Let's go."), ("നിങ്ങൾക്ക് സുഖമാണോ?", "Are you well?")],
                     "exercises": [("Malayalam 'we' that includes the listener?", "നമ്മൾ")]},
        "present_tense": {"rule": "Malayalam verbs do not change for person, number or gender: present -ഉന്നു (ഞാൻ / അവൻ / "
                                   "അവർ വരുന്നു - I / he / they come).",
                          "examples": [("ഞാൻ മലയാളം പഠിക്കുന്നു.", "I am learning Malayalam."), ("അവർ വരുന്നു.", "They are coming.")],
                          "exercises": [("Do Malayalam verbs change for the subject?", "no")]},
        "past_tense": {"rule": "Past forms vary by verb: വന്നു (came), ചെയ്തു (did), പഠിച്ചു (studied), പോയി (went).",
                       "examples": [("അവൻ ഇന്നലെ വന്നു.", "He came yesterday.")],
                       "exercises": [("Past of വരുക (come)?", "വന്നു")]},
        "future_tense": {"rule": "Future -ഉം: വരും (will come), ചെയ്യും (will do).",
                         "examples": [("ഞാൻ നാളെ വരും.", "I will come tomorrow.")],
                         "exercises": [("'Will come'?", "വരും")]},
        "cases": {"rule": "Case suffixes: -എ / -നെ (object: അവനെ), -ക്ക് / -ന് (to: കുട്ടിക്ക്, അവന്), -ആൽ (by), -ഓട് "
                           "(with, to a person), -ഉടെ / -ന്റെ (of: കുട്ടിയുടെ, അവന്റെ), -ഇൽ (in: വീട്ടിൽ), -ഇൽ നിന്ന് "
                           "(from).",
                  "examples": [("ഞാൻ വീട്ടിൽ ആണ്.", "I am at home."), ("അവന്റെ പുസ്തകം", "his book")],
                  "exercises": [("Malayalam for 'at home'?", "വീട്ടിൽ"), ("Genitive of അവൻ?", "അവന്റെ")]},
        "simple_sentences": {"rule": "Order SOV; the copula ആണ് (is) and its negative അല്ല (is not); ഇല്ല denies existence or "
                                      "action (വരില്ല - won't come). The ending -ഓ makes a question (നീ വരുമോ? - will you "
                                      "come?).",
                             "examples": [("ഇത് എന്റെ വീടാണ്.", "This is my house."), ("ഞാൻ വരില്ല.", "I won't come.")],
                             "exercises": [("Malayalam 'is not' (identity)?", "അല്ല")]},
        "everyday_words": {"rule": "നമസ്കാരം (greeting), നന്ദി (thank you), സുഖമാണോ? (are you well?), സുഖം (well).",
                           "examples": [("നന്ദി", "thank you")],
                           "exercises": [("Malayalam for 'thank you'?", "നന്ദി")]},
        "imperative": {"rule": "Familiar: the stem (വാ - come, പോ - go); polite: -ഊ (വരൂ - please come, ഇരിക്കൂ - please sit).",
                       "examples": [("അകത്തേക്ക് വരൂ.", "Please come in.")],
                       "exercises": [("Polite 'come'?", "വരൂ")]},
        "literary_history": {"rule": "Thunchaththu Ezhuthachan (അദ്ധ്യാത്മരാമായണം കിളിപ്പാട്ട്, 16th century - the father of "
                                      "Malayalam); the modern poet triad Kumaran Asan, Vallathol and Ulloor; O. Chandu Menon's "
                                      "ഇന്ദുലേഖ (1889, the first major novel); G. Sankara Kurup (the first Jnanpith of all, "
                                      "1965), Thakazhi (ചെമ്മീൻ; Jnanpith 1984), M. T. Vasudevan Nair (1995), Vaikom Muhammad "
                                      "Basheer.",
                             "examples": [("ഇന്ദുലേഖ - ഒ. ചന്തുമേനോൻ", "Indulekha by O. Chandu Menon")],
                             "exercises": [("Winner of the first Jnanpith Award (1965)?", "g sankara kurup | ജി. ശങ്കരക്കുറുപ്പ് | sankara kurup")]},
        "classical_tradition": {"rule": "Līlātilakam (14th century, in Sanskrit) describes Maṇipravāḷam; A. R. Raja Raja "
                                         "Varma's കേരളപാണിനീയം (1896) is the classical modern grammar.",
                                "examples": [], "exercises": [("Author of Keralapaniniyam?", "a r raja raja varma | raja raja varma | ഏ. ആർ. രാജരാജവർമ്മ")]},
        "script_history": {"rule": "The Malayalam script grew from Grantha (with Vatteluttu used earlier); the 1971 reform "
                                    "simplified many joined letters.",
                           "examples": [], "exercises": []},
        "sociolinguistics": {"rule": "Official in Kerala and Lakshadweep (and Puducherry's Mahe); declared a classical language "
                                      "in 2013.",
                             "examples": [], "exercises": [("Year Malayalam became a classical language?", "2013")]},
        "typology": {"rule": "South Dravidian; unusually, verbs do not agree with the subject; agglutinative, SOV.",
                     "examples": [], "exercises": []},
    },
}
