"""
toolbox/languages/grammar/nepali.py

The Nepali grammar pack: a Nepali-specific rule, examples (Nepali + English meaning) and exercises (question +
answer; "|" separates accepted answers). Topics not listed here show the general explanation. Romanised lines
are made by the script converter.
Sources the content follows: Nepali school grammar (Nepali Vyakaran) books, Masica's The Indo-Aryan Languages
(1991), Manders' Nepali: A Comprehensive Grammar (2007). Review status: standard.
"""

PACK = {
    "language": "nepali",
    "review": "standard",
    "sources": ["Nepali Vyakaran (school books)", "C. P. Masica, The Indo-Aryan Languages (1991)",
                "J. Manders, Nepali: A Comprehensive Grammar (2007)"],
    "topics": {
        "numbers": {"rule": "Words: एक, दुई, तीन, चार, पाँच, छ, सात, आठ, नौ, दस.",
                    "examples": [("दुई किताब", "two books")],
                    "exercises": [("Nepali word for 2?", "दुई")]},
        "pronouns": {"rule": "म (I), हामी (we), तँ (you, very close), तिमी (you, familiar), तपाईं (you, respectful), हजुर "
                              "(very respectful), ऊ (he / she), उनी (respectful), उनीहरू (they).",
                     "examples": [("तपाईंलाई कस्तो छ?", "How are you? (respectful)")],
                     "exercises": [("Respectful 'you'?", "तपाईं | हजुर")]},
        "number_sg_pl": {"rule": "The plural marker -हरू: केटाहरू (boys), किताबहरू (books); it is often left out when the number "
                                  "is clear.",
                         "examples": [("केटाहरू खेल्दैछन्।", "The boys are playing.")],
                         "exercises": [("Plural marker?", "हरू | -हरू")]},
        "simple_sentences": {"rule": "Two copulas: हो for identity (म विद्यार्थी हुँ - I am a student) and छ for existence or "
                                      "location (घरमा मान्छे छ - there is someone at home).",
                             "examples": [("म विद्यार्थी हुँ।", "I am a student."), ("घरमा को छ?", "Who is at home?")],
                             "exercises": [("Copula for identity?", "हो | हुँ")]},
        "present_tense": {"rule": "म गर्छु, तिमी गर्छौ, तपाईं गर्नुहुन्छ, ऊ गर्छ, हामी गर्छौं, उनीहरू गर्छन्. Negative: म गर्दिनँ, "
                                   "ऊ गर्दैन.",
                          "examples": [("म नेपाली बोल्छु।", "I speak Nepali.")],
                          "exercises": [("'He does'?", "ऊ गर्छ | गर्छ"), ("'He does not do'?", "ऊ गर्दैन | गर्दैन")]},
        "past_tense": {"rule": "म गएँ, ऊ गयो. With transitive verbs the doer takes ले, but the verb still agrees with the doer: "
                                "मैले खाना खाएँ (I ate the food).",
                       "examples": [("म हिजो बजार गएँ।", "I went to the market yesterday."), ("मैले खाना खाएँ।", "I ate the food.")],
                       "exercises": [("Ergative marker?", "ले")]},
        "future_tense": {"rule": "म गर्नेछु, ऊ गर्नेछ; the probable future ऊ गर्ला (he will probably do).",
                         "examples": [("म भोलि आउनेछु।", "I will come tomorrow.")], "exercises": []},
        "cases": {"rule": "Postpositions: -लाई (to, object), -ले (by, doer), -को / -की / -का (of), -मा (in), -बाट (from), "
                           "-सँग (with).",
                  "examples": [("घरमा", "at home"), ("रामको किताब", "Ram's book")],
                  "exercises": [("Nepali 'from'?", "बाट | -बाट")]},
        "imperative": {"rule": "तँ: गर्; तिमी: गर; तपाईं: गर्नुहोस्.",
                       "examples": [("बस्नुहोस्।", "Please sit down.")],
                       "exercises": [("Respectful imperative of बस्नु?", "बस्नुहोस्")]},
        "honorifics": {"rule": "Several levels of 'you' with matching verbs: तँ / तिमी / तपाईं / हजुर (and royal forms in the "
                                "past).",
                       "examples": [], "exercises": []},
        "conjunctions": {"rule": "र (and), वा / अथवा (or), तर (but), किनभने (because), त्यसैले (so), यदि ... भने (if).",
                         "examples": [], "exercises": [("Nepali for 'and'?", "र")]},
        "everyday_words": {"rule": "नमस्ते, धन्यवाद, तपाईंलाई कस्तो छ? (how are you?), सन्चै छ (I'm fine).",
                           "examples": [("सन्चै छ।", "I'm fine.")],
                           "exercises": [("Nepali for 'thank you'?", "धन्यवाद")]},
        "literary_history": {"rule": "Bhanubhakta Acharya (Nepali Ramayana, 19th century - the आदिकवि), Lekhnath Paudyal, "
                                      "Laxmi Prasad Devkota (मुनामदन), Parijat (शिरीषको फूल); in India, writers of Darjeeling "
                                      "and Sikkim such as Indra Bahadur Rai.",
                             "examples": [("मुनामदन - लक्ष्मीप्रसाद देवकोटा", "Muna Madan by Laxmi Prasad Devkota")],
                             "exercises": [("Who is called the आदिकवि of Nepali?", "भानुभक्त | bhanubhakta | bhanubhakta acharya")]},
        "sociolinguistics": {"rule": "The national language of Nepal; in India official in Sikkim and used in the Darjeeling "
                                      "hills; added to the Eighth Schedule in 1992 (with Konkani and Manipuri).",
                             "examples": [], "exercises": [("Year Nepali joined the Eighth Schedule?", "1992")]},
        "typology": {"rule": "Northern (Pahari) Indo-Aryan: ergative ले with subject agreement, many honorific levels.",
                     "examples": [], "exercises": []},
    },
}
