"""
toolbox/languages/grammar/manipuri.py

The Manipuri (Meitei / Meiteilon) grammar pack (Meetei Mayek; also written in the Bengali script): a short set of
core topics with Manipuri-specific rules, examples and exercises. Topics not listed here show the general
explanation.
Review status: needs native-speaker review - kept small on purpose; every page says it should be checked.
Sources the content follows: Chelliah's A Grammar of Meithei (1997), Government of Manipur Meetei Mayek
publications, the Constitution (Seventy-first Amendment) Act, 1992.
"""

PACK = {
    "language": "manipuri",
    "review": "needs review",
    "sources": ["S. L. Chelliah, A Grammar of Meithei (1997)",
                "Government of Manipur, Meetei Mayek school publications",
                "The Constitution (Seventy-first Amendment) Act, 1992"],
    "topics": {
        "consonants": {"rule": "Meetei Mayek has 18 original letters (Iyek Ipee), each named after a part of the body - "
                               "ꯀ kok (head), ꯁ sam (hair), ꯂ lai (forehead), ꯃ mit (eye), ꯄ pa (eyelash), ꯅ na (ear) "
                               "... - plus 9 added letters (Lom Iyek) for the sounds of borrowed words.",
                       "examples": [("ꯀ", "kok - head (the first letter)"), ("ꯃ", "mit - eye")],
                       "exercises": [("Body part that gives the letter ꯀ its name?", "head | kok"),
                                     ("How many original letters (Iyek Ipee)?", "18 | eighteen")]},
        "vowel_signs": {"rule": "Vowel signs (Cheitap Iyek) join a consonant: ꯥ a, ꯤ i, ꯨ u, ꯦ e, ꯩ ei, ꯣ o, ꯧ ou, and ꯪ "
                                "for a final ng. Eight final letters (Lonsum Iyek: ꯛ ꯜ ꯝ ꯞ ꯟ ꯠ ꯡ ꯢ) end a syllable "
                                "without a vowel.",
                        "examples": [("ꯅꯪ", "nang - you (ꯅ + the final ng sign ꯪ)")],
                        "exercises": [("What is a Lonsum letter used for?", "end of syllable | final consonant | syllable end")]},
        "pronouns": {"rule": "The personal pronouns are ꯑꯩ (ei, I), ꯅꯪ (nang, you) and ꯃꯍꯥꯛ (mahak, he / she); "
                             "there is no grammatical gender.",
                     "examples": [("ꯑꯩ", "I"), ("ꯅꯪ", "you"), ("ꯃꯍꯥꯛ", "he / she")],
                     "exercises": [("Manipuri word for 'I'?", "ꯑꯩ | ei"), ("Manipuri word for 'you'?", "ꯅꯪ | nang")]},
        "cases": {"rule": "Case endings follow the noun: -ꯅ na (doer, 'by'), -ꯕꯨ bu (object), -ꯒꯤ gi (of), -ꯗ da "
                          "(in / at), -ꯗꯒꯤ dagi (from), -ꯒ ga (with).",
                  "examples": [("ꯑꯩꯒꯤ", "my (ꯑꯩ + -ꯒꯤ 'of')")],
                  "exercises": [("Manipuri genitive ('of') ending?", "-ꯒꯤ | ꯒꯤ | gi | -gi")]},
        "everyday_words": {"rule": "Greetings and thanks.",
                           "examples": [("ꯈꯨꯔꯨꯝꯖꯔꯤ", "khurumjari - a respectful greeting"),
                                        ("ꯊꯥꯒꯠꯆꯔꯤ", "thagatchari - thank you")],
                           "exercises": [("Manipuri for 'thank you'?", "ꯊꯥꯒꯠꯆꯔꯤ | thagatchari")]},
        "word_order": {"rule": "Manipuri is verb-final (subject - object - verb); meaning is built with suffixes on "
                               "the verb.",
                       "examples": [], "exercises": [("Where does the verb go?", "end | at the end | last")]},
        "phonetics": {"rule": "Manipuri is tonal: a level and a falling tone can tell words apart.",
                      "examples": [], "exercises": [("Is Manipuri tonal?", "yes")]},
        "typology": {"rule": "A Tibeto-Burman language: agglutinative, with no grammatical gender and many verb "
                             "suffixes for mood and aspect.",
                     "examples": [], "exercises": [("Language family of Manipuri?", "tibeto-burman | sino-tibetan")]},
        "literary_history": {"rule": "Hijam Anganghal's epic Khamba Thoibi Sheireng retells the old Moirang love story "
                                     "of Khamba and Thoibi; Lamabam Kamal's Madhabi is among the first Manipuri novels.",
                             "examples": [],
                             "exercises": [("Who wrote Khamba Thoibi Sheireng?", "hijam anganghal | anganghal")]},
        "script_history": {"rule": "Meetei Mayek is the old script of Manipur; the Bengali script replaced it from the "
                                   "18th century. The Government of Manipur approved the revived Meetei Mayek in 1980, "
                                   "and schools teach it again; both scripts are in use.",
                           "examples": [],
                           "exercises": [("Year the revived Meetei Mayek was approved?", "1980"),
                                         ("Other script used for Manipuri?", "bengali | bangla")]},
        "sociolinguistics": {"rule": "The official language of Manipur, also spoken in Assam and Tripura; it joined the "
                                     "Eighth Schedule in 1992 together with Konkani and Nepali.",
                             "examples": [],
                             "exercises": [("Year Manipuri joined the Eighth Schedule?", "1992")]},
    },
}
