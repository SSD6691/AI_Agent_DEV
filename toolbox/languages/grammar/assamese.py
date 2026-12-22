"""
toolbox/languages/grammar/assamese.py

The Assamese grammar pack: an Assamese-specific rule, examples (Assamese + English meaning) and exercises (question
+ answer; "|" separates accepted answers). Topics not listed here show the general explanation. Romanised lines are
made by the script converter.
Sources the content follows: Assam board Asamiya Byakaran books, Goswami & Tamuli's chapter on Asamiya in The Indo-
Aryan Languages (2003), Masica's The Indo-Aryan Languages (1991). Review status: standard.
"""

PACK = {
    "language": "assamese",
    "review": "standard",
    "sources": ["SEBA Asamiya Byakaran (school books)",
                "G. C. Goswami & J. Tamuli, 'Asamiya', in Cardona & Jain (eds.), The Indo-Aryan Languages (2003)",
                "C. P. Masica, The Indo-Aryan Languages (1991)"],
    "topics": {
        "consonants": {"rule": "The Bengali-Assamese script with two letters of its own: ৰ (ra) and ৱ (wa). Assamese has no "
                                "separate retroflex sounds; শ ষ স are said as a velar fricative [x].",
                       "examples": [("ঘৰ", "house (ৰ)"), ("পানী", "water")],
                       "exercises": [("Assamese letter for 'ra'?", "ৰ")]},
        "phonetics": {"rule": "শ / ষ / স are pronounced [x] (like the 'ch' of Scottish 'loch'): অসম is said ɔxɔm.",
                      "examples": [("অসম", "Assam (said ɔxɔm)")],
                      "exercises": [("How is স pronounced in Assamese?", "x | velar fricative")]},
        "numbers": {"rule": "Words: এক, দুই, তিনি, চাৰি, পাঁচ, ছয়, সাত, আঠ, ন, দহ.",
                    "examples": [("দুখন কিতাপ", "two books")],
                    "exercises": [("Assamese word for 10?", "দহ")]},
        "nouns": {"rule": "Classifiers show definiteness and kind: -টো (things, men - informal), -জন (a man, respectful), "
                           "-জনী (a woman), -খন (flat or large things): কিতাপখন (the book), ল'ৰাটো (the boy).",
                  "examples": [("কিতাপখন", "the book"), ("ছোৱালীজনী", "the girl")],
                  "exercises": [("Classifier for a woman?", "জনী | -জনী")]},
        "number_sg_pl": {"rule": "Plural markers: -বোৰ (general), -হঁত (people, informal), -সকল (respectful).",
                         "examples": [("কিতাপবোৰ", "the books")],
                         "exercises": [("General plural marker?", "বোৰ | -বোৰ")]},
        "pronouns": {"rule": "মই (I), আমি (we), তই / তুমি / আপুনি (you, familiar to respectful), সি (he), তাই (she), "
                              "তেওঁ (he / she, respectful), সিহঁত / তেওঁলোক (they).",
                     "examples": [("আপুনি কেনে আছে?", "How are you? (respectful)")],
                     "exercises": [("Assamese 'she'?", "তাই")]},
        "present_tense": {"rule": "মই কৰোঁ, তুমি কৰা, আপুনি কৰে, সি কৰে. Negation is a prefix ন-: নকৰোঁ (I do not do).",
                          "examples": [("মই অসমীয়া কওঁ।", "I speak Assamese."), ("মই নাযাওঁ।", "I don't go.")],
                          "exercises": [("How is negation shown?", "prefix ন | ন- | prefix")]},
        "past_tense": {"rule": "মই কৰিলোঁ (I did), সি কৰিলে (he did); মই গ'লোঁ (I went).",
                       "examples": [("মই কালি গুৱাহাটী গ'লোঁ।", "I went to Guwahati yesterday.")], "exercises": []},
        "future_tense": {"rule": "মই কৰিম (I will do), সি কৰিব (he will do).",
                         "examples": [("মই কাইলৈ আহিম।", "I will come tomorrow.")], "exercises": []},
        "cases": {"rule": "Case endings: -ক (object, to), -ৰ (of), -ত (in), -ৰ পৰা (from); a transitive subject often takes "
                           "-এ: ৰামে ভাত খালে (Ram ate rice).",
                  "examples": [("ৰামে ভাত খালে।", "Ram ate rice."), ("ঘৰত", "at home")],
                  "exercises": [("Locative ending ('in')?", "ত | -ত")]},
        "everyday_words": {"rule": "নমস্কাৰ, ধন্যবাদ, আপুনি কেনে আছে? (how are you?).",
                           "examples": [("ধন্যবাদ", "thank you")],
                           "exercises": [("Assamese for 'thank you'?", "ধন্যবাদ")]},
        "literary_history": {"rule": "Srimanta Sankardev (কীৰ্তন ঘোষা, Ankiya Naat, 15th-16th century), Madhavdev, the Ahom "
                                      "chronicles (বুৰঞ্জী); modern: Lakshminath Bezbaroa, Birendra Kumar Bhattacharya "
                                      "(মৃত্যুঞ্জয়; Jnanpith 1979), Mamoni Raisom Goswami (Jnanpith 2000), Nilmani Phookan "
                                      "(Jnanpith 2020).",
                             "examples": [("কীৰ্তন ঘোষা - শংকৰদেৱ", "Kirtan Ghosha by Sankardev")],
                             "exercises": [("Author of the Kirtan Ghosha?", "sankardev | শংকৰদেৱ | srimanta sankardev")]},
        "sociolinguistics": {"rule": "The official language of Assam.", "examples": [], "exercises": []},
        "typology": {"rule": "Eastern Indo-Aryan with rich classifiers, prefixed negation and the velar fricative [x].",
                     "examples": [], "exercises": []},
    },
}
