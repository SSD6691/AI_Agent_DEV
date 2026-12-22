"""
toolbox/languages/grammar/sindhi.py

The Sindhi grammar pack (Perso-Arabic with 52 letters; Devanagari is also used in India): a short set of core
topics with Sindhi-specific rules, examples and exercises. Topics not listed here show the general explanation.
Review status: needs native-speaker review - kept small; every page says it should be checked.
Sources the content follows: Khubchandani's chapter on Sindhi in The Indo-Aryan Languages (2003), Masica's The
Indo-Aryan Languages (1991).
"""

PACK = {
    "language": "sindhi",
    "review": "needs review",
    "sources": ["L. M. Khubchandani, 'Sindhi', in Cardona & Jain (eds.), The Indo-Aryan Languages (2003)",
                "C. P. Masica, The Indo-Aryan Languages (1991)"],
    "topics": {
        "consonants": {"rule": "The Sindhi Perso-Arabic alphabet has 52 letters, including four implosive sounds rare in "
                                "India: ٻ ڄ ڳ ڏ.",
                       "examples": [("ٻار", "child (ٻ)")],
                       "exercises": [("Letters in the Sindhi Perso-Arabic alphabet?", "52 | fifty-two")]},
        "nouns": {"rule": "Almost every Sindhi word ends in a vowel.", "examples": [], "exercises": []},
        "simple_sentences": {"rule": "The copula آهي (is): هو گهر ۾ آهي (he is at home); ۾ means 'in'.",
                             "examples": [("هو گهر ۾ آهي.", "He is at home.")],
                             "exercises": [("Sindhi 'is'?", "آهي")]},
        "everyday_words": {"rule": "ڀلي ڪري آيا (welcome), مهرباني (thank you).",
                           "examples": [("مهرباني", "thank you")],
                           "exercises": [("Sindhi for 'thank you'?", "مهرباني")]},
        "literary_history": {"rule": "Shah Abdul Latif Bhittai (شاھ جو رسالو, 18th century), Sachal Sarmast and Sami; in "
                                      "India, writers such as Narayan Shyam continued Sindhi literature after 1947.",
                             "examples": [], "exercises": [("Poet of the Shah Jo Risalo?", "shah abdul latif | shah abdul latif bhittai | bhittai")]},
        "sociolinguistics": {"rule": "In India spoken by Sindhi families who came after Partition (1947), mainly in Gujarat, "
                                      "Maharashtra and Rajasthan, in both scripts; added to the Eighth Schedule in 1967.",
                             "examples": [], "exercises": [("Year Sindhi joined the Eighth Schedule?", "1967")]},
    },
}
