"""
toolbox/languages/grammar/maithili.py

The Maithili grammar pack (Devanagari; historically Tirhuta): a short set of core topics with Maithili-specific
rules, examples and exercises. Topics not listed here show the general explanation.
Review status: needs native-speaker review - kept small; every page says it should be checked.
Sources the content follows: Yadava's chapter on Maithili in The Indo-Aryan Languages (2003), Masica's The
Indo-Aryan Languages (1991).
"""

PACK = {
    "language": "maithili",
    "review": "needs review",
    "sources": ["R. Yadava, 'Maithili', in Cardona & Jain (eds.), The Indo-Aryan Languages (2003)",
                "C. P. Masica, The Indo-Aryan Languages (1991)"],
    "topics": {
        "pronouns": {"rule": "हम (I), अहाँ (you, respectful), तों (you, familiar), ओ (he / she), ई (this).",
                     "examples": [("अहाँ केहन छी?", "How are you?")],
                     "exercises": [("Respectful 'you'?", "अहाँ")]},
        "simple_sentences": {"rule": "The copula छी / अछि / छथि (am / is / is - respectful): हम विद्यार्थी छी (I am a student).",
                             "examples": [("हम विद्यार्थी छी।", "I am a student.")],
                             "exercises": [("'I am' copula?", "छी")]},
        "agreement": {"rule": "Maithili verbs are known for agreeing with more than one person - the subject and, for "
                               "respect, also the object or the person spoken about - so endings change with honour levels.",
                      "examples": [], "exercises": []},
        "everyday_words": {"rule": "प्रणाम (greeting), धन्यवाद (thank you), अहाँ केहन छी? (how are you?).",
                           "examples": [("प्रणाम", "greetings (respectful)")],
                           "exercises": [("Maithili respectful greeting?", "प्रणाम")]},
        "literary_history": {"rule": "Jyotirishwar Thakur's वर्णरत्नाकर (14th century, early prose) and the songs of Vidyapati "
                                      "(पदावली, 14th-15th century); modern writers include Harimohan Jha and Nagarjuna "
                                      "(Yatri).",
                             "examples": [], "exercises": [("Poet of the Maithili Padavali?", "विद्यापति | vidyapati")]},
        "script_history": {"rule": "Maithili was written in Tirhuta (Mithilakshar) and Kaithi; today it is written in "
                                    "Devanagari.",
                           "examples": [], "exercises": [("Traditional script of Maithili?", "तिरहुता | tirhuta | mithilakshar")]},
        "sociolinguistics": {"rule": "Spoken in Bihar and the Terai of Nepal; added to the Eighth Schedule in 2003 (with Bodo, "
                                      "Dogri and Santali).",
                             "examples": [], "exercises": [("Year Maithili joined the Eighth Schedule?", "2003")]},
    },
}
