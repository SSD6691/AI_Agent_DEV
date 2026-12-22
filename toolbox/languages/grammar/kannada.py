"""
toolbox/languages/grammar/kannada.py

The Kannada grammar pack: a Kannada-specific rule, examples (Kannada + English meaning) and exercises (question +
answer; "|" separates accepted answers). Topics not listed here show the general explanation. Romanised lines
are made by the script converter.
Sources the content follows: Karnataka board Kannada Vyakarana books, Keshiraja's Shabdamanidarpana (13th century)
as the classical reference, Sridhar's Kannada (1990), Krishnamurti's The Dravidian Languages (2003).
Review status: standard.
"""

PACK = {
    "language": "kannada",
    "review": "standard",
    "sources": ["Karnataka board Kannada Vyakarana", "Keshiraja, Shabdamanidarpana", "S. N. Sridhar, Kannada (1990)",
                "Bh. Krishnamurti, The Dravidian Languages (2003)"],
    "topics": {
        "vowels": {"rule": "Vowels ಅ ಆ ಇ ಈ ಉ ಊ ಋ ಎ ಏ ಐ ಒ ಓ ಔ, with short and long e and o.",
                   "examples": [("ಅಮ್ಮ", "mother (ಅ)"), ("ಎಲೆ", "leaf (short ಎ)")],
                   "exercises": [("Long form of ಒ?", "ಓ")]},
        "consonants": {"rule": "The Sanskrit-order consonants plus ಳ (retroflex l).",
                       "examples": [("ಕನ್ನಡ", "Kannada"), ("ಬಾಳೆ", "banana (ಳ)")],
                       "exercises": [("Letter for the retroflex l?", "ಳ")]},
        "numbers": {"rule": "Words: ಒಂದು, ಎರಡು, ಮೂರು, ನಾಲ್ಕು, ಐದು, ಆರು, ಏಳು, ಎಂಟು, ಒಂಬತ್ತು, ಹತ್ತು.",
                    "examples": [("ಎರಡು ಪುಸ್ತಕಗಳು", "two books")],
                    "exercises": [("Kannada word for 10?", "ಹತ್ತು")]},
        "pronouns": {"rule": "ನಾನು (I), ನಾವು (we), ನೀನು (you), ನೀವು (you - respectful / plural), ಅವನು (he), ಅವಳು (she), ಅದು "
                              "(it), ಅವರು (they; he / she - respectful).",
                     "examples": [("ನೀವು ಹೇಗಿದ್ದೀರಿ?", "How are you?")],
                     "exercises": [("Respectful 'you'?", "ನೀವು")]},
        "gender": {"rule": "Masculine, feminine and neuter show in third-person verbs: ಅವನು ಬಂದನು (he came), ಅವಳು ಬಂದಳು (she "
                            "came), ಅದು ಬಂತು (it came).",
                   "examples": [("ಅವಳು ಬಂದಳು.", "She came.")],
                   "exercises": [("'He came'?", "ಅವನು ಬಂದನು | ಬಂದನು")]},
        "number_sg_pl": {"rule": "Plural -ಗಳು (ಮನೆ → ಮನೆಗಳು, ಪುಸ್ತಕ → ಪುಸ್ತಕಗಳು) and -ಅರು for people (ಹುಡುಗ → ಹುಡುಗರು).",
                         "examples": [("ಮನೆಗಳು", "houses")],
                         "exercises": [("Plural of ಮನೆ?", "ಮನೆಗಳು")]},
        "present_tense": {"rule": "ಮಾಡುತ್ತೇನೆ (I do), ಮಾಡುತ್ತೀಯೆ, ಮಾಡುತ್ತಾನೆ (he), ಮಾಡುತ್ತಾಳೆ (she), ಮಾಡುತ್ತದೆ (it), "
                                   "ಮಾಡುತ್ತೇವೆ, ಮಾಡುತ್ತೀರಿ, ಮಾಡುತ್ತಾರೆ; in modern Kannada these forms also cover the future.",
                          "examples": [("ನಾನು ಕನ್ನಡ ಮಾತನಾಡುತ್ತೇನೆ.", "I speak Kannada.")],
                          "exercises": [("'She does'?", "ಮಾಡುತ್ತಾಳೆ | ಅವಳು ಮಾಡುತ್ತಾಳೆ")]},
        "past_tense": {"rule": "Past with -ದ- / -ತ-: ಮಾಡಿದೆನು / ಮಾಡಿದೆ (I did), ಮಾಡಿದನು (he did), ಮಾಡಿದಳು (she did), ಬಂದೆ (I came).",
                       "examples": [("ನಾನು ನಿನ್ನೆ ಬಂದೆ.", "I came yesterday.")], "exercises": []},
        "cases": {"rule": "Case suffixes: -ಅನ್ನು (object: ಮನೆಯನ್ನು), -ಗೆ / -ಕ್ಕೆ (to: ಮನೆಗೆ, ಮರಕ್ಕೆ), -ಇಂದ (from, by: ಮನೆಯಿಂದ), "
                           "-ಅ (of: ಮನೆಯ), -ಅಲ್ಲಿ (in: ಮನೆಯಲ್ಲಿ).",
                  "examples": [("ನಾನು ಮನೆಗೆ ಹೋಗುತ್ತೇನೆ.", "I am going home."), ("ಮನೆಯಲ್ಲಿ", "in the house")],
                  "exercises": [("Kannada for 'in the house'?", "ಮನೆಯಲ್ಲಿ"), ("Kannada for 'to the house'?", "ಮನೆಗೆ")]},
        "simple_sentences": {"rule": "Order SOV; question ending -ಆ (ಬರುತ್ತೀಯಾ? - will you come?); negation ಇಲ್ಲ "
                                      "(ಮಾಡುವುದಿಲ್ಲ - (I) don't do; ಮಾಡಲಿಲ್ಲ - didn't do).",
                             "examples": [("ನಾನು ಮಾಡಲಿಲ್ಲ.", "I didn't do it.")],
                             "exercises": [("Kannada word for 'no / not'?", "ಇಲ್ಲ")]},
        "everyday_words": {"rule": "ನಮಸ್ಕಾರ (greeting), ಧನ್ಯವಾದಗಳು (thank you), ಹೇಗಿದ್ದೀರಿ? (how are you?), ಚೆನ್ನಾಗಿದ್ದೇನೆ "
                                    "(I'm fine).",
                           "examples": [("ಧನ್ಯವಾದಗಳು", "thank you")],
                           "exercises": [("Kannada for 'thank you'?", "ಧನ್ಯವಾದಗಳು | ಧನ್ಯವಾದ")]},
        "imperative": {"rule": "Familiar: the stem (ಬಾ - come); respectful / plural: -ಇ (ಬನ್ನಿ - please come, ಕುಳಿತುಕೊಳ್ಳಿ - "
                                "please sit).",
                       "examples": [("ಒಳಗೆ ಬನ್ನಿ.", "Please come in.")],
                       "exercises": [("Respectful 'come'?", "ಬನ್ನಿ")]},
        "register": {"rule": "Three historical stages: ಹಳಗನ್ನಡ (Old Kannada), ನಡುಗನ್ನಡ (Middle) and ಹೊಸಗನ್ನಡ (Modern); "
                              "spoken Kannada also differs from the written standard.",
                     "examples": [], "exercises": [("Kannada name for Old Kannada?", "ಹಳಗನ್ನಡ | halegannada")]},
        "literary_history": {"rule": "Kavirajamarga (c. 850, the earliest extant work, on poetics), Pampa (ವಿಕ್ರಮಾರ್ಜುನ ವಿಜಯ, "
                                      "10th century - the ಆದಿಕವಿ), the Vachanas of Basavanna (12th century), Kumaravyasa; "
                                      "modern: Kuvempu (ಶ್ರೀ ರಾಮಾಯಣ ದರ್ಶನಂ - the first Kannada Jnanpith, 1967), Shivarama "
                                      "Karanth, U. R. Ananthamurthy (ಸಂಸ್ಕಾರ). Kannada writers have won eight Jnanpith awards.",
                             "examples": [("ಸಂಸ್ಕಾರ - ಯು. ಆರ್. ಅನಂತಮೂರ್ತಿ", "Samskara by U. R. Ananthamurthy")],
                             "exercises": [("Earliest extant Kannada literary work?", "ಕವಿರಾಜಮಾರ್ಗ | kavirajamarga")]},
        "classical_tradition": {"rule": "Keshiraja's ಶಬ್ದಮಣಿದರ್ಪಣ (13th century) is the classical Kannada grammar.",
                                "examples": [], "exercises": [("Author of the Shabdamanidarpana?", "ಕೇಶಿರಾಜ | keshiraja")]},
        "sociolinguistics": {"rule": "Official language of Karnataka; declared a classical language in 2008.",
                             "examples": [], "exercises": [("Year Kannada became a classical language?", "2008")]},
        "typology": {"rule": "South Dravidian, agglutinative, SOV, three genders in third-person verbs.",
                     "examples": [], "exercises": []},
    },
}
