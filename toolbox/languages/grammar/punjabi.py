"""
toolbox/languages/grammar/punjabi.py

The Punjabi grammar pack (Gurmukhi script): a Punjabi-specific rule, examples (Punjabi + English meaning) and
exercises (question + answer; "|" separates accepted answers). Topics not listed here show the general
explanation. Romanised lines are made by the script converter.
Sources the content follows: Punjab School Education Board Punjabi Viakaran books, Bhatia's Punjabi: A Cognitive-
Descriptive Grammar (1993), Masica's The Indo-Aryan Languages (1991). Review status: standard.
"""

PACK = {
    "language": "punjabi",
    "review": "standard",
    "sources": ["Punjab School Education Board, Punjabi Viakaran", "T. K. Bhatia, Punjabi (1993)",
                "C. P. Masica, The Indo-Aryan Languages (1991)"],
    "topics": {
        "vowels": {"rule": "Three vowel bearers ੳ ਅ ੲ carry the vowel signs (ਲਗਾਂ): ਅ ਆ ਇ ਈ ਉ ਊ ਏ ਐ ਓ ਔ.",
                   "examples": [("ਅੰਬ", "mango (ਅ)"), ("ਇੱਟ", "brick (ਇ)"), ("ਉੱਲੂ", "owl (ਉ)")],
                   "exercises": [("The three vowel bearers?", "ੳ ਅ ੲ")]},
        "consonants": {"rule": "The 35 letters of the alphabet (ਪੈਂਤੀ) start ੳ ਅ ੲ ਸ ਹ and end with ੜ; letters with a dot "
                                "(ਪੈਰ ਬਿੰਦੀ) add sounds: ਸ਼ ਖ਼ ਗ਼ ਜ਼ ਫ਼ ਲ਼.",
                       "examples": [("ਸ਼ਹਿਰ", "city (ਸ਼)"), ("ਘਰ", "house")],
                       "exercises": [("Name of the 35-letter alphabet?", "ਪੈਂਤੀ | painti")]},
        "vowel_signs": {"rule": "Besides the vowel signs: ਟਿੱਪੀ (ੰ) and ਬਿੰਦੀ (ਂ) for nasals, and ਅੱਧਕ (ੱ) to double the next "
                                 "consonant (ਅੱਜ, today).",
                        "examples": [("ਅੱਜ", "today (ਅੱਧਕ)"), ("ਮੈਂ", "I (ਬਿੰਦੀ)")],
                        "exercises": [("Sign that doubles a consonant?", "ਅੱਧਕ | addak | ੱ")]},
        "phonetics": {"rule": "Punjabi has tones: ਘ ਝ ਢ ਧ ਭ and ਹ inside words give a falling or rising tone instead of a "
                               "breathy sound (ਘਰ is said kə̀r, with a low tone).",
                      "examples": [("ਘੋੜਾ", "horse (low tone, k-sound)")],
                      "exercises": [("Is Punjabi a tonal language?", "yes | ਹਾਂ")]},
        "numbers": {"rule": "Digits ੦ ੧ ੨ ੩ ੪ ੫ ੬ ੭ ੮ ੯; words: ਇੱਕ, ਦੋ, ਤਿੰਨ, ਚਾਰ, ਪੰਜ, ਛੇ, ਸੱਤ, ਅੱਠ, ਨੌਂ, ਦਸ.",
                    "examples": [("ਪੰਜ ਦਰਿਆ", "five rivers (Punjab)")],
                    "exercises": [("Punjabi word for 5?", "ਪੰਜ")]},
        "gender": {"rule": "Masculine and feminine, as in Hindi: ਮੁੰਡਾ (boy), ਕੁੜੀ (girl); adjectives in -ਆ agree: ਚੰਗਾ / "
                            "ਚੰਗੀ.",
                   "examples": [("ਚੰਗਾ ਮੁੰਡਾ", "a good boy"), ("ਚੰਗੀ ਕੁੜੀ", "a good girl")],
                   "exercises": [("Feminine of ਚੰਗਾ?", "ਚੰਗੀ")]},
        "number_sg_pl": {"rule": "ਮੁੰਡਾ → ਮੁੰਡੇ, ਕੁੜੀ → ਕੁੜੀਆਂ, ਕਿਤਾਬ → ਕਿਤਾਬਾਂ.",
                         "examples": [("ਦੋ ਕੁੜੀਆਂ", "two girls")],
                         "exercises": [("Plural of ਕਿਤਾਬ?", "ਕਿਤਾਬਾਂ")]},
        "pronouns": {"rule": "ਮੈਂ (I), ਅਸੀਂ (we), ਤੂੰ (you, familiar), ਤੁਸੀਂ (you, respectful / plural), ਉਹ (he, she, they), "
                              "ਇਹ (this).",
                     "examples": [("ਤੁਸੀਂ ਕਿਵੇਂ ਹੋ?", "How are you?")],
                     "exercises": [("Respectful 'you'?", "ਤੁਸੀਂ")]},
        "present_tense": {"rule": "ਮੈਂ ਕਰਦਾ / ਕਰਦੀ ਹਾਂ, ਤੂੰ ਕਰਦਾ ਹੈਂ, ਉਹ ਕਰਦਾ ਹੈ, ਅਸੀਂ ਕਰਦੇ ਹਾਂ, ਤੁਸੀਂ ਕਰਦੇ ਹੋ, ਉਹ ਕਰਦੇ ਹਨ.",
                          "examples": [("ਮੈਂ ਪੰਜਾਬੀ ਬੋਲਦਾ ਹਾਂ।", "I speak Punjabi.")],
                          "exercises": [("'We do'?", "ਅਸੀਂ ਕਰਦੇ ਹਾਂ | ਕਰਦੇ ਹਾਂ")]},
        "past_tense": {"rule": "Intransitive: ਮੈਂ ਗਿਆ / ਗਈ. With transitive verbs the verb agrees with the object and a third-"
                                "person doer takes ਨੇ: ਉਸ ਨੇ ਰੋਟੀ ਖਾਧੀ (he ate the bread); ਮੈਂ / ਤੂੰ need no ਨੇ: ਮੈਂ ਰੋਟੀ "
                                "ਖਾਧੀ.",
                       "examples": [("ਉਸ ਨੇ ਚਿੱਠੀ ਲਿਖੀ।", "He wrote a letter."), ("ਮੈਂ ਘਰ ਗਿਆ।", "I went home.")],
                       "exercises": [("'She went'?", "ਉਹ ਗਈ | ਗਈ")]},
        "future_tense": {"rule": "ਮੈਂ ਕਰਾਂਗਾ / ਕਰਾਂਗੀ, ਤੂੰ ਕਰੇਂਗਾ, ਉਹ ਕਰੇਗਾ, ਅਸੀਂ ਕਰਾਂਗੇ, ਤੁਸੀਂ ਕਰੋਗੇ, ਉਹ ਕਰਨਗੇ.",
                         "examples": [("ਮੈਂ ਕੱਲ੍ਹ ਆਵਾਂਗਾ।", "I will come tomorrow.")],
                         "exercises": [("'You (respectful) will do'?", "ਤੁਸੀਂ ਕਰੋਗੇ | ਕਰੋਗੇ")]},
        "cases": {"rule": "Postpositions: ਨੂੰ (to, object), ਦਾ / ਦੀ / ਦੇ (of), ਵਿੱਚ (in), ਉੱਤੇ / ਤੇ (on), ਤੋਂ (from), ਨਾਲ (with).",
                  "examples": [("ਘਰ ਵਿੱਚ", "in the house"), ("ਰਾਮ ਦਾ ਘਰ", "Ram's house")],
                  "exercises": [("Punjabi postposition for 'from'?", "ਤੋਂ")]},
        "simple_sentences": {"rule": "Order SOV; ਕੀ starts a yes/no question; ਨਹੀਂ negates.",
                             "examples": [("ਕੀ ਤੁਸੀਂ ਚਾਹ ਪੀਓਗੇ?", "Will you drink tea?")],
                             "exercises": [("Word starting a yes/no question?", "ਕੀ")]},
        "everyday_words": {"rule": "ਸਤ ਸ੍ਰੀ ਅਕਾਲ (greeting), ਧੰਨਵਾਦ / ਸ਼ੁਕਰੀਆ (thank you), ਜੀ ਆਇਆਂ ਨੂੰ (welcome).",
                           "examples": [("ਜੀ ਆਇਆਂ ਨੂੰ!", "Welcome!")],
                           "exercises": [("Punjabi for 'thank you'?", "ਧੰਨਵਾਦ | ਸ਼ੁਕਰੀਆ")]},
        "imperative": {"rule": "ਤੂੰ: ਕਰ; ਤੁਸੀਂ: ਕਰੋ; polite: ਕਰੋ ਜੀ.",
                       "examples": [("ਬੈਠੋ ਜੀ।", "Please sit.")], "exercises": []},
        "conjunctions": {"rule": "ਅਤੇ / ਤੇ (and), ਜਾਂ (or), ਪਰ (but), ਕਿਉਂਕਿ (because), ਇਸ ਲਈ (so), ਜੇ ... ਤਾਂ (if ... then).",
                         "examples": [], "exercises": [("Punjabi for 'but'?", "ਪਰ")]},
        "honorifics": {"rule": "ਤੁਸੀਂ with plural verbs and ਜੀ after names and answers (ਹਾਂ ਜੀ).",
                       "examples": [("ਹਾਂ ਜੀ।", "Yes. (respectful)")], "exercises": []},
        "metre": {"rule": "Folk and Sufi forms: ਬੈਂਤ (Waris Shah's Heer), ਦੋਹਿਰਾ, ਕਾਫ਼ੀ (Bulleh Shah).",
                  "examples": [], "exercises": [("Verse form of Bulleh Shah?", "ਕਾਫ਼ੀ | kafi")]},
        "literary_history": {"rule": "Baba Farid (12th-13th century), Guru Nanak, the Adi Granth (compiled 1604 by Guru Arjan), "
                                      "Waris Shah's Heer (1766), Bulleh Shah; modern: Bhai Vir Singh, Amrita Pritam (ਪਿੰਜਰ; "
                                      "Jnanpith 1981), Shiv Kumar Batalvi (ਲੂਣਾ), Gurdial Singh (Jnanpith 1999).",
                             "examples": [("ਪਿੰਜਰ - ਅੰਮ੍ਰਿਤਾ ਪ੍ਰੀਤਮ", "Pinjar by Amrita Pritam")],
                             "exercises": [("Who compiled the Adi Granth in 1604?", "guru arjan | ਗੁਰੂ ਅਰਜਨ")]},
        "script_history": {"rule": "Gurmukhi was standardised by Guru Angad in the 16th century; Punjabi in Pakistan is written "
                                    "in Shahmukhi (Perso-Arabic).",
                           "examples": [], "exercises": [("Guru who standardised Gurmukhi?", "guru angad | ਗੁਰੂ ਅੰਗਦ")]},
        "dialects": {"rule": "Majhi (the standard), Doabi, Malwai and Puadhi in India; Lahnda / Saraiki varieties in Pakistan.",
                     "examples": [], "exercises": []},
        "sociolinguistics": {"rule": "Official in Punjab (India); the most spoken language of Pakistan, in Shahmukhi.",
                             "examples": [], "exercises": []},
        "typology": {"rule": "Indo-Aryan with lexical tones, split ergativity and gemination.",
                     "examples": [], "exercises": []},
    },
}
