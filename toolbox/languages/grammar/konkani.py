"""
toolbox/languages/grammar/konkani.py

The Konkani grammar pack (Devanagari, the official script in Goa): a short set of core topics with
Konkani-specific rules, examples and exercises. Topics not listed here show the general explanation.
Review status: needs native-speaker review - fewer references were available, so this pack is kept small and
every page says it should be checked.
Sources the content follows: Goa Konkani Akademi materials, Miranda's chapter on Konkani in The Indo-Aryan
Languages (2003).
"""

PACK = {
    "language": "konkani",
    "review": "needs review",
    "sources": ["Goa Konkani Akademi learning materials",
                "R. V. Miranda, 'Konkani', in Cardona & Jain (eds.), The Indo-Aryan Languages (2003)"],
    "topics": {
        "numbers": {"rule": "Words: एक, दोन, तीन, चार, पांच, स, सात, आठ, णव, धा.",
                    "examples": [("दोन पुस्तकां", "two books")],
                    "exercises": [("Konkani word for 10?", "धा")]},
        "gender": {"rule": "Three genders, as in Marathi: masculine, feminine and neuter (तो / ती / तें).",
                   "examples": [], "exercises": [("How many genders does Konkani have?", "3 | three")]},
        "pronouns": {"rule": "हांव (I), आमी (we), तूं (you), तुमी (you, plural / respectful), तो / ती / तें (he / she / it).",
                     "examples": [("हांव गोंयचो।", "I am from Goa.")],
                     "exercises": [("Konkani 'I'?", "हांव")]},
        "simple_sentences": {"rule": "The copula आसा (is) and its negative ना (is not); order SOV.",
                             "examples": [("तो घरांत आसा।", "He is in the house.")],
                             "exercises": [("Konkani 'is'?", "आसा")]},
        "everyday_words": {"rule": "देव बरें करूं (thank you - 'may God do good'); नमस्कार.",
                           "examples": [("देव बरें करूं।", "Thank you.")],
                           "exercises": [("Konkani phrase for 'thank you'?", "देव बरें करूं")]},
        "literary_history": {"rule": "Shenoi Goembab is called the father of modern Konkani literature; Jnanpith winners "
                                      "Ravindra Kelekar (2006) and Damodar Mauzo (2021, author of कार्मेलीन).",
                             "examples": [], "exercises": [("Konkani writer who won the Jnanpith in 2021?", "damodar mauzo | दामोदर मावजो")]},
        "script_history": {"rule": "Konkani is written in Devanagari (official in Goa), the Roman script (Romi, used by Goan "
                                    "Catholics), Kannada (in Karnataka), Malayalam (in Kerala) and formerly Perso-Arabic.",
                           "examples": [], "exercises": [("Name of Konkani in the Roman script?", "romi | romi konkani")]},
        "sociolinguistics": {"rule": "Official language of Goa (1987); added to the Eighth Schedule in 1992.",
                             "examples": [], "exercises": [("Year Konkani joined the Eighth Schedule?", "1992")]},
    },
}
