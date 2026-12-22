"""
toolbox/languages/grammar/odia.py

The Odia grammar pack: an Odia-specific rule, examples (Odia + English meaning) and exercises (question + answer;
"|" separates accepted answers). Topics not listed here show the general explanation. Romanised lines are made by
the script converter.
Sources the content follows: Odisha Board Odia Byakarana books, Masica's The Indo-Aryan Languages (1991).
Review status: standard.
"""

PACK = {
    "language": "odia",
    "review": "standard",
    "sources": ["Board of Secondary Education Odisha, Odia Byakarana", "C. P. Masica, The Indo-Aryan Languages (1991)"],
    "topics": {
        "consonants": {"rule": "The Odia letters have rounded tops; extra letters: ଳ, ୟ, ଡ଼, ଢ଼, ୱ.",
                       "examples": [("ଘର", "house"), ("ଜଳ", "water (ଳ)")],
                       "exercises": [("Letter for the retroflex l?", "ଳ")]},
        "numbers": {"rule": "Digits ୦ ୧ ୨ ୩ ୪ ୫ ୬ ୭ ୮ ୯; words: ଏକ, ଦୁଇ, ତିନି, ଚାରି, ପାଞ୍ଚ, ଛଅ, ସାତ, ଆଠ, ନଅ, ଦଶ.",
                    "examples": [("ଦୁଇଟି ବହି", "two books")],
                    "exercises": [("Odia word for 2?", "ଦୁଇ")]},
        "gender": {"rule": "Verbs and adjectives do not change for gender (as in Bengali).",
                   "examples": [], "exercises": [("Does the Odia verb change for a female subject?", "no")]},
        "number_sg_pl": {"rule": "Plural markers: -ମାନେ for people (ପିଲାମାନେ, children) and -ଗୁଡ଼ିକ for things (ବହିଗୁଡ଼ିକ).",
                         "examples": [("ପିଲାମାନେ ଖେଳୁଛନ୍ତି।", "The children are playing.")],
                         "exercises": [("Plural marker for people?", "ମାନେ | -ମାନେ")]},
        "pronouns": {"rule": "ମୁଁ (I), ଆମେ (we; also a polite 'I'), ତୁ, ତୁମେ, ଆପଣ (you: familiar to respectful), ସେ (he / she), "
                              "ସେମାନେ (they).",
                     "examples": [("ଆପଣ କେମିତି ଅଛନ୍ତି?", "How are you? (respectful)")],
                     "exercises": [("Respectful 'you'?", "ଆପଣ")]},
        "cases": {"rule": "Case endings: -କୁ (to, object), -ର (of), -ରେ (in, with), -ରୁ (from), -ଦ୍ୱାରା (by).",
                  "examples": [("ମୁଁ ଘରେ ଅଛି।", "I am at home."), ("ରାମର ବହି", "Ram's book")],
                  "exercises": [("Genitive ending?", "ର | -ର")]},
        "past_tense": {"rule": "ମୁଁ କଲି (I did), ସେ କଲା (he / she did); ମୁଁ ଗଲି (I went).",
                       "examples": [("ମୁଁ କାଲି କଟକ ଗଲି।", "I went to Cuttack yesterday.")], "exercises": []},
        "future_tense": {"rule": "ମୁଁ କରିବି (I will do), ସେ କରିବ (he / she will do).",
                         "examples": [("ମୁଁ କାଲି ଆସିବି।", "I will come tomorrow.")], "exercises": []},
        "everyday_words": {"rule": "ନମସ୍କାର, ଧନ୍ୟବାଦ, ଆପଣ କେମିତି ଅଛନ୍ତି? (how are you?).",
                           "examples": [("ଧନ୍ୟବାଦ", "thank you")],
                           "exercises": [("Odia for 'thank you'?", "ଧନ୍ୟବାଦ")]},
        "imperative": {"rule": "ତୁମେ: କର; ଆପଣ: କରନ୍ତୁ (please do).",
                       "examples": [("ବସନ୍ତୁ।", "Please sit.")], "exercises": []},
        "conjunctions": {"rule": "ଏବଂ (and), କିମ୍ବା (or), କିନ୍ତୁ (but), କାରଣ (because), ତେଣୁ (so), ଯଦି ... ତେବେ (if ... then).",
                         "examples": [], "exercises": [("Odia for 'but'?", "କିନ୍ତୁ")]},
        "literary_history": {"rule": "Sarala Das (Mahabharata, 15th century - the ଆଦିକବି), Jagannatha Dasa (Bhagabata), "
                                      "Upendra Bhanja; modern: Fakir Mohan Senapati (ଛମାଣ ଆଠଗୁଣ, 1902), Gopinath Mohanty "
                                      "(Paraja; Jnanpith 1973), Sachidananda Routray (1986), Sitakant Mahapatra (1993), "
                                      "Pratibha Ray (Yajnaseni; Jnanpith 2011).",
                             "examples": [("ଛମାଣ ଆଠଗୁଣ - ଫକୀରମୋହନ ସେନାପତି", "Chha Mana Atha Guntha by Fakir Mohan Senapati")],
                             "exercises": [("Author of Chha Mana Atha Guntha?", "fakir mohan senapati | ଫକୀରମୋହନ ସେନାପତି")]},
        "script_history": {"rule": "Odia letters grew from Brahmi; their rounded tops are often explained by writing on palm "
                                    "leaves with a stylus, where straight lines along the leaf would tear it.",
                           "examples": [], "exercises": [("What writing material is said to explain the rounded letters?", "palm leaf | palm leaves")]},
        "sociolinguistics": {"rule": "Official language of Odisha; declared a classical language of India in 2014.",
                             "examples": [], "exercises": [("Year Odia became a classical language?", "2014")]},
        "typology": {"rule": "Eastern Indo-Aryan: no grammatical gender on verbs, plural markers -ମାନେ / -ଗୁଡ଼ିକ.",
                     "examples": [], "exercises": []},
    },
}
