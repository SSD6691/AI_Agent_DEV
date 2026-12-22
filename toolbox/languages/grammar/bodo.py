"""
toolbox/languages/grammar/bodo.py

The Bodo (Boro) grammar pack (Devanagari): a short set of core topics with Bodo-specific rules, examples and
exercises. Topics not listed here show the general explanation.
Review status: needs native-speaker review - kept small on purpose; every page says it should be checked.
No romanised lines are generated for Bodo (see grammar.NO_ROMANISATION): its Devanagari spelling does not follow
Hindi sound rules, so a Hindi-style reading would be wrong.
Sources the content follows: Bhattacharya's A Descriptive Analysis of the Boro Language (1977), Bodo Sahitya
Sabha publications, the Constitution (Ninety-second Amendment) Act, 2003.
"""

PACK = {
    "language": "bodo",
    "review": "needs review",
    "sources": ["P. C. Bhattacharya, A Descriptive Analysis of the Boro Language (1977)",
                "Bodo Sahitya Sabha publications",
                "The Constitution (Ninety-second Amendment) Act, 2003"],
    "topics": {
        "vowels": {"rule": "Bodo has six vowels: a, e, i, o, u and a high back unrounded vowel [ɯ], usually romanised "
                           "'w' (as in nwng, 'you').",
                   "examples": [],
                   "exercises": [("How many vowels does Bodo have?", "6 | six")]},
        "pronouns": {"rule": "The personal pronouns are आं (ang, I), नों (nwng, you) and बि (bi, he / she); case "
                             "endings join them directly: आंनि (angni, my).",
                     "examples": [("आं", "I"), ("नों", "you"), ("बि", "he / she"), ("आंनि", "my (आं + genitive -नि)")],
                     "exercises": [("Bodo word for 'I'?", "आं | ang"), ("Bodo word for 'he / she'?", "बि | bi")]},
        "cases": {"rule": "Cases are endings added to the noun: -आ (subject), -खौ (object), -नि (of), -आव (in / at), "
                          "-निफ्राय (from), -जों (with).",
                  "examples": [("आंनि", "my - the genitive ending -नि")],
                  "exercises": [("Bodo genitive ('of') ending?", "-नि | नि | ni"),
                                ("Bodo object ending?", "-खौ | खौ | khou")]},
        "everyday_words": {"rule": "A common first question when meeting someone.",
                           "examples": [("नोंनि मुंआ मा?", "What is your name?")],
                           "exercises": [("Which word in नोंनि मुंआ मा? means 'name'?", "मुं | मुंआ | mung")]},
        "word_order": {"rule": "Bodo is verb-final (subject - object - verb) and uses endings and postpositions "
                               "rather than prepositions.",
                       "examples": [], "exercises": [("Where does the verb go in a Bodo sentence?", "end | at the end | last")]},
        "phonetics": {"rule": "Bodo is tonal: words with the same consonants and vowels can differ by a high or low tone.",
                      "examples": [], "exercises": [("Is Bodo tonal?", "yes")]},
        "typology": {"rule": "Bodo is a Tibeto-Burman language of the Boro-Garo group: agglutinative (endings pile up "
                             "one after another) and with classifiers after numbers.",
                     "examples": [], "exercises": [("Language family of Bodo?", "tibeto-burman | sino-tibetan")]},
        "script_history": {"rule": "Bodo was written in the Bengali-Assamese and Roman scripts; after a long debate the "
                                   "Bodo Sahitya Sabha (founded 1952) adopted Devanagari in the 1970s, and it is the "
                                   "official script today.",
                           "examples": [],
                           "exercises": [("Script used for Bodo today?", "devanagari | देवनागरी"),
                                         ("Year the Bodo Sahitya Sabha was founded?", "1952")]},
        "sociolinguistics": {"rule": "Spoken mainly in Assam (especially the Bodoland region), where it is an official "
                                     "language; it joined the Eighth Schedule in 2003 together with Dogri, Maithili and "
                                     "Santali.",
                             "examples": [],
                             "exercises": [("Year Bodo joined the Eighth Schedule?", "2003")]},
    },
}
