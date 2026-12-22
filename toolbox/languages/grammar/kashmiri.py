"""
toolbox/languages/grammar/kashmiri.py

The Kashmiri grammar pack (Perso-Arabic, the official script; also Devanagari and, historically, Sharada): a short
set of core topics with Kashmiri-specific rules. Topics not listed here show the general explanation.
Review status: needs native-speaker review - kept small; every page says it should be checked.
Sources the content follows: Koul & Wali, Modern Kashmiri Grammar (2006), Masica's The Indo-Aryan Languages (1991).
"""

PACK = {
    "language": "kashmiri",
    "review": "needs review",
    "sources": ["O. N. Koul & K. Wali, Modern Kashmiri Grammar (2006)", "C. P. Masica, The Indo-Aryan Languages (1991)"],
    "topics": {
        "vowels": {"rule": "Kashmiri has many vowels, including central vowels, written in the Perso-Arabic script with "
                            "extra marks and letters such as ٲ and ۄ.",
                   "examples": [("کٲشُر", "Kashmiri (the language)")],
                   "exercises": []},
        "word_order": {"rule": "Unusually for an Indian language, Kashmiri puts the finite verb in second place in main "
                                "clauses (a 'verb-second' language, like German), not at the end.",
                       "examples": [], "exercises": [("Where does the finite verb go in a Kashmiri main clause?", "second | second place | v2")]},
        "literary_history": {"rule": "Lal Ded (Lalleshwari, 14th century, the वाख / وٲکھ sayings), Nund Rishi (Sheikh ul-Alam, "
                                      "the shruks), Habba Khatoon (16th century), Mahjoor; Rahman Rahi won the Jnanpith in "
                                      "2004.",
                             "examples": [], "exercises": [("14th-century mystic poet of the vakhs?", "lal ded | lalleshwari | lalla")]},
        "script_history": {"rule": "Kashmiri was written in Sharada; today it is written in Perso-Arabic (official) and also "
                                    "in Devanagari.",
                           "examples": [], "exercises": [("Old script of Kashmir?", "sharada | शारदा")]},
        "typology": {"rule": "Dardic branch of Indo-Aryan, with verb-second order and a rich vowel system.",
                     "examples": [], "exercises": []},
    },
}
