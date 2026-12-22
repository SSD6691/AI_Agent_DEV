"""
toolbox/languages/grammar/santali.py

The Santali grammar pack (Ol Chiki; also written in Devanagari, Bengali, Odia and Roman letters): a short set of
core topics with Santali-specific rules, examples and exercises. Topics not listed here show the general
explanation.
Review status: needs native-speaker review - kept small on purpose; every page says it should be checked.
Romanised lines follow the Santali convention (ᱚ = o, ñ kept), not the Devanagari short a.
Sources the content follows: Bodding's Materials for a Santali Grammar (1922-29), Ghosh's chapter on Santali in
The Munda Languages (2008), the Constitution (Ninety-second Amendment) Act, 2003.
"""

PACK = {
    "language": "santali",
    "review": "needs review",
    "sources": ["P. O. Bodding, Materials for a Santali Grammar (1922-29)",
                "A. Ghosh, 'Santali', in G. D. S. Anderson (ed.), The Munda Languages (2008)",
                "The Constitution (Ninety-second Amendment) Act, 2003"],
    "topics": {
        "vowels": {"rule": "Ol Chiki writes six vowels as full letters - ᱚ o (open), ᱟ a, ᱤ i, ᱩ u, ᱮ e, ᱳ o (close) - "
                           "and has no vowel signs: every vowel is a letter of its own.",
                   "examples": [("ᱚᱞ ᱪᱤᱠᱤ", "Ol Chiki - the name of the script")],
                   "exercises": [("Does Ol Chiki use vowel signs (matras)?", "no"),
                                 ("How many vowel letters?", "6 | six")]},
        "number_sg_pl": {"rule": "Santali has three numbers: singular, dual (-ᱠᱤᱱ kin, exactly two) and plural "
                                 "(-ᱠᱚ ko, more than two).",
                         "examples": [("ᱦᱚᱲ", "a person"), ("ᱦᱚᱲᱠᱤᱱ", "two persons"), ("ᱦᱚᱲᱠᱚ", "people")],
                         "exercises": [("Santali dual ending?", "-ᱠᱤᱱ | ᱠᱤᱱ | kin | -kin"),
                                       ("Santali plural ending?", "-ᱠᱚ | ᱠᱚ | ko | -ko")]},
        "pronouns": {"rule": "ᱤᱧ (iñ, I), ᱟᱢ (am, you), ᱩᱱᱤ (uni, he / she). 'We' has four forms: ᱟᱞᱟᱝ (alaṅ, "
                             "you and I), ᱟᱞᱤᱧ (aliñ, he / she and I), ᱟᱵᱚ (abo, we all including you), ᱟᱞᱮ (ale, we "
                             "but not you).",
                     "examples": [("ᱤᱧ", "I"), ("ᱟᱢ", "you"), ("ᱟᱞᱟᱝ", "we two (you and I)"),
                                  ("ᱟᱞᱮ", "we (not including you)")],
                     "exercises": [("Santali word for 'I'?", "ᱤᱧ | iñ | in"),
                                   ("'We' that includes the listener (plural)?", "ᱟᱵᱚ | abo")]},
        "gender": {"rule": "Nouns have no masculine / feminine gender; what matters for grammar is whether a noun is "
                           "animate (people, animals) or inanimate.",
                   "examples": [], "exercises": [("Does Santali have grammatical gender?", "no")]},
        "everyday_words": {"rule": "The everyday greeting.",
                           "examples": [("ᱡᱚᱦᱟᱨ", "johar - hello / greetings")],
                           "exercises": [("Santali greeting?", "ᱡᱚᱦᱟᱨ | johar")]},
        "word_order": {"rule": "Santali is verb-final (subject - object - verb); the subject is also marked by a short "
                               "ending that attaches to the verb or an earlier word.",
                       "examples": [], "exercises": [("Where does the verb go?", "end | at the end | last")]},
        "typology": {"rule": "An Austroasiatic language of the Munda branch: agglutinative, with dual number and "
                             "inclusive / exclusive 'we'.",
                     "examples": [], "exercises": [("Language family of Santali?", "austroasiatic | munda")]},
        "script_history": {"rule": "Pandit Raghunath Murmu created Ol Chiki in 1925 for Santali; before it, missionaries "
                                   "used Roman letters (P. O. Bodding), and Bengali, Odia and Devanagari are still used "
                                   "in some areas.",
                           "examples": [],
                           "exercises": [("Who created Ol Chiki?", "raghunath murmu | pandit raghunath murmu"),
                                         ("Year Ol Chiki was created?", "1925")]},
        "literary_history": {"rule": "Raghunath Murmu also wrote plays in Santali, among them Bidu Chandan.",
                             "examples": [], "exercises": []},
        "sociolinguistics": {"rule": "Spoken in Jharkhand, West Bengal, Odisha, Assam and Bihar, and in Bangladesh and "
                                     "Nepal; it joined the Eighth Schedule in 2003 together with Bodo, Dogri and Maithili.",
                             "examples": [],
                             "exercises": [("Year Santali joined the Eighth Schedule?", "2003")]},
    },
}
