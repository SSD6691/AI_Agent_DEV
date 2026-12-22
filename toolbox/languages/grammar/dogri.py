"""
toolbox/languages/grammar/dogri.py

The Dogri grammar pack (Devanagari; historically the Dogra script): a short set of core topics with
Dogri-specific rules, examples and exercises. Topics not listed here show the general explanation.
Review status: needs native-speaker review - kept small; every page says it should be checked.
Sources the content follows: Masica's The Indo-Aryan Languages (1991), J&K Academy of Art, Culture and Languages
publications.
"""

PACK = {
    "language": "dogri",
    "review": "needs review",
    "sources": ["C. P. Masica, The Indo-Aryan Languages (1991)",
                "Jammu & Kashmir Academy of Art, Culture and Languages (Dogri publications)"],
    "topics": {
        "simple_sentences": {"rule": "The copula ऐ (is) and its past हा (was): एह् मेरा घर ऐ (this is my house).",
                             "examples": [("एह् मेरा घर ऐ।", "This is my house.")],
                             "exercises": [("Dogri 'is'?", "ऐ")]},
        "phonetics": {"rule": "Like Punjabi, Dogri has tones: words differ by a rising or falling pitch where older "
                               "breathy sounds were.",
                      "examples": [], "exercises": [("Is Dogri tonal?", "yes")]},
        "literary_history": {"rule": "Modern Dogri literature grew in the 20th century; Padma Sachdev (मेरी कविता मेरे गीत) "
                                      "is among its best-known poets.",
                             "examples": [], "exercises": []},
        "script_history": {"rule": "Dogri was written in the Dogra (Takri-based) script, made official for Jammu under "
                                    "Maharaja Ranbir Singh in the 19th century; today Devanagari is used.",
                           "examples": [], "exercises": [("Script family of the old Dogra script?", "takri | टाकरी")]},
        "sociolinguistics": {"rule": "Spoken mainly in the Jammu region; added to the Eighth Schedule in 2003.",
                             "examples": [], "exercises": [("Year Dogri joined the Eighth Schedule?", "2003")]},
    },
}
