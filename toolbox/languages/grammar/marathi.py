"""
toolbox/languages/grammar/marathi.py

The Marathi grammar pack: a Marathi-specific rule, examples (Marathi + English meaning) and exercises (question
+ answer; "|" separates accepted answers) for the topics of skeleton.py. Topics not listed here show the
general explanation. Romanised lines are made by the script converter.
Sources the content follows: Maharashtra State Board Marathi grammar (Marathi Vyakaran) books, Dadoba Pandurang's
Maharashtra Bhashecha Vyakaran (1836) as the classical reference, Masica's The Indo-Aryan Languages (1991).
Review status: standard.
"""

PACK = {
    "language": "marathi",
    "review": "standard",
    "sources": ["Maharashtra State Board Marathi Vyakaran", "Dadoba Pandurang, Maharashtra Bhashecha Vyakaran (1836)",
                "C. P. Masica, The Indo-Aryan Languages (1991)"],
    "topics": {
        "vowels": {"rule": "Devanagari vowels अ आ इ ई उ ऊ ऋ ए ऐ ओ औ, plus ॲ and ऑ for English sounds (बॅट, बॉल).",
                   "examples": [("आई", "mother (आ)"), ("ऊस", "sugarcane (ऊ)"), ("औषध", "medicine (औ)")],
                   "exercises": [("Letter for the 'a' of English 'bat'?", "ॲ")]},
        "consonants": {"rule": "The Devanagari consonants plus ळ (retroflex l: बाळ, child). च and ज are said ts / dz before "
                                "a, o, u in many words (चमचा = tsamtsā).",
                       "examples": [("बाळ", "baby (ळ)"), ("कमळ", "lotus")],
                       "exercises": [("Letter in बाळ that Hindi does not use?", "ळ")]},
        "numbers": {"rule": "Digits as in Devanagari; words: एक, दोन, तीन, चार, पाच, सहा, सात, आठ, नऊ, दहा.",
                    "examples": [("दोन पुस्तके", "two books"), ("दहा रुपये", "ten rupees")],
                    "exercises": [("Marathi word for 2?", "दोन"), ("Marathi word for 6?", "सहा")]},
        "gender": {"rule": "Three genders: masculine (मुलगा), feminine (मुलगी) and neuter (मूल - child, घर - house, पुस्तक). "
                            "Adjectives in -आ and verbs agree: चांगला मुलगा, चांगली मुलगी, चांगले घर.",
                   "examples": [("ते घर मोठे आहे।", "That house is big. (neuter)"), ("चांगली मुलगी", "a good girl")],
                   "exercises": [("Gender of घर?", "neuter | नपुंसकलिंग"), ("चांगला + घर = ?", "चांगले घर")]},
        "number_sg_pl": {"rule": "Plurals depend on gender and ending: मुलगा → मुलगे, मुलगी → मुली, घर → घरे, पुस्तक → "
                                  "पुस्तके, भिंत → भिंती.",
                         "examples": [("दोन मुली", "two girls"), ("अनेक घरे", "many houses")],
                         "exercises": [("Plural of पुस्तक?", "पुस्तके"), ("Plural of मुलगा?", "मुलगे")]},
        "pronouns": {"rule": "मी (I), आम्ही (we, not you), आपण (we including you; also respectful 'you'), तू, तुम्ही (you), "
                              "तो / ती / ते (he / she / it), ते / त्या / ती (they).",
                     "examples": [("मी शिक्षक आहे।", "I am a teacher."), ("आपण जाऊ या।", "Let's go. (we, including you)")],
                     "exercises": [("Marathi 'we' that includes the listener?", "आपण")]},
        "present_tense": {"rule": "मी करतो / करते, तू करतोस / करतेस, तो करतो, ती करते, आम्ही करतो, तुम्ही करता, ते करतात. "
                                   "Continuous: मी करत आहे.",
                          "examples": [("मी मराठी बोलतो।", "I speak Marathi."), ("ती गाणे गात आहे।", "She is singing a song.")],
                          "exercises": [("'They do'?", "ते करतात | करतात")]},
        "past_tense": {"rule": "Intransitive verbs agree with the subject (मी गेलो / गेले). With transitive verbs the doer takes "
                                "-ने in the third person (त्याने, तिने) and the verb agrees with the object: त्याने पत्र "
                                "लिहिले.",
                       "examples": [("मी काल पुण्याला गेलो।", "I went to Pune yesterday."), ("त्याने पत्र लिहिले।", "He wrote a letter.")],
                       "exercises": [("'She went'?", "ती गेली | गेली")]},
        "future_tense": {"rule": "मी करीन, तू करशील, तो करेल, आम्ही करू, तुम्ही कराल, ते करतील.",
                         "examples": [("मी उद्या येईन।", "I will come tomorrow."), ("ते खेळतील।", "They will play.")],
                         "exercises": [("'He will come' (येणे)?", "तो येईल | येईल")]},
        "cases": {"rule": "Case suffixes are joined to the oblique noun: -ला (to: रामाला), -ने (by), -चा / -ची / -चे (of, "
                           "agreeing: रामाचा), -त (in: घरात), -वर (on), -हून / -ऊन (from).",
                  "examples": [("मी घरात आहे।", "I am in the house."), ("रामाचे पुस्तक", "Ram's book")],
                  "exercises": [("'In the house'?", "घरात"), ("'To Ram'?", "रामाला")]},
        "adjectives": {"rule": "Adjectives in -आ agree in three genders (चांगला / चांगली / चांगले); others do not change "
                                "(सुंदर). Comparison: पेक्षा (रामपेक्षा उंच - taller than Ram).",
                       "examples": [("हा रामपेक्षा उंच आहे।", "He is taller than Ram.")],
                       "exercises": [("Marathi word for 'than'?", "पेक्षा")]},
        "simple_sentences": {"rule": "Order SOV with the copula आहे; yes/no questions end with का; नाही negates.",
                             "examples": [("तू येणार का?", "Will you come?"), ("मला माहीत नाही।", "I don't know.")],
                             "exercises": [("Question particle at the end of a yes/no question?", "का")]},
        "everyday_words": {"rule": "नमस्कार, धन्यवाद, कसे आहात? (how are you?), ठीक आहे (all right). Days: सोमवार, मंगळवार, "
                                    "बुधवार, गुरुवार, शुक्रवार, शनिवार, रविवार.",
                           "examples": [("तुम्ही कसे आहात?", "How are you?")],
                           "exercises": [("Marathi for 'thank you'?", "धन्यवाद")]},
        "imperative": {"rule": "तू: कर; तुम्ही: करा; polite request: कृपया ... करा. बसा = please sit.",
                       "examples": [("कृपया बसा।", "Please sit down."), ("पाणी पी।", "Drink water.")],
                       "exercises": [("Polite imperative of बसणे?", "बसा")]},
        "conjunctions": {"rule": "आणि (and), किंवा (or), पण (but), कारण (because), म्हणून (so), जर ... तर (if ... then).",
                         "examples": [("जर पाऊस आला तर आम्ही घरी राहू।", "If it rains, we will stay home.")],
                         "exercises": [("Marathi for 'and'?", "आणि")]},
        "aspect_mood": {"rule": "Habitual past: मी जात असे / जायचो (I used to go); perfect: मी केले आहे (I have done).",
                        "examples": [("लहानपणी मी गाणी गायचो।", "As a child I used to sing songs.")],
                        "exercises": []},
        "causatives": {"rule": "Causatives in -व-: करणे → करवणे, शिकणे → शिकवणे (to teach), बसणे → बसवणे.",
                       "examples": [("शिक्षक मुलांना शिकवतात।", "The teacher teaches the children.")],
                       "exercises": [("Causative of शिकणे?", "शिकवणे")]},
        "compounds": {"rule": "समास as in Sanskrit: द्वंद्व (आईवडील - parents), तत्पुरुष (राजवाडा - palace), बहुव्रीहि.",
                      "examples": [("आईवडील", "parents (dvandva)")],
                      "exercises": [("Samāsa of आईवडील?", "द्वंद्व | dvandva")]},
        "idioms": {"rule": "म्हणी: अति तेथे माती (too much spoils everything); नाचता येईना अंगण वाकडे (a bad dancer blames "
                            "the yard).",
                   "examples": [("अति तेथे माती।", "Excess spoils everything.")],
                   "exercises": [("Meaning of 'अति तेथे माती'?", "excess spoils everything | too much spoils | excess spoils")]},
        "reported_speech": {"rule": "Reported speech uses की or the quotative असे: तो म्हणाला की मी येईन.",
                            "examples": [("तो म्हणाला की मी उद्या येईन।", "He said that he would come tomorrow.")],
                            "exercises": []},
        "honorifics": {"rule": "Respect: तुम्ही / आपण with plural verbs; elders are spoken of in the plural (बाबा आले).",
                       "examples": [("आपण कुठे जात आहात?", "Where are you going? (respectful)")],
                       "exercises": [("Very respectful 'you'?", "आपण")]},
        "letter_writing": {"rule": "Letters to elders open with तीर्थरूप and the formula स.न.वि.वि. (सविनय नमस्कार विनंती "
                                    "विशेष); friends: प्रिय ...",
                           "examples": [("तीर्थरूप बाबांना स.न.वि.वि.", "To respected father, respectful greetings.")],
                           "exercises": [("Meaning of स.न.वि.वि.?", "सविनय नमस्कार विनंती विशेष")]},
        "translation_practice": {"rule": "'I like tea' is मला चहा आवडतो (to me tea is liked) - the experiencer takes -ला.",
                                 "examples": [("मला चहा आवडतो।", "I like tea.")],
                                 "exercises": [("Case ending on the person in 'मला आवडतो'?", "ला | -ला")]},
        "metre": {"rule": "Traditional forms: ओवी (the Dnyaneshwari) and अभंग (Tukaram's devotional verses).",
                  "examples": [], "exercises": [("Verse form of Tukaram?", "अभंग | abhang")]},
        "literary_history": {"rule": "Dnyaneshwar (ज्ञानेश्वरी, 1290), Namdev, Eknath, Tukaram, Ramdas; modern: Keshavsut, "
                                      "Hari Narayan Apte, V. S. Khandekar (Yayati, Jnanpith 1974), Kusumagraj (Jnanpith "
                                      "1987), Vinda Karandikar (2003), Bhalchandra Nemade (2014).",
                             "examples": [("ज्ञानेश्वरी - संत ज्ञानेश्वर", "Dnyaneshwari by Sant Dnyaneshwar")],
                             "exercises": [("Who wrote the Dnyaneshwari?", "ज्ञानेश्वर | dnyaneshwar | संत ज्ञानेश्वर")]},
        "script_history": {"rule": "Marathi is written in Devanagari (बाळबोध); the cursive मोडी script was used for records "
                                    "until the 20th century.",
                           "examples": [], "exercises": [("Cursive script once used for Marathi?", "मोडी | modi")]},
        "classical_tradition": {"rule": "Dadoba Pandurang's Maharashtra Bhashecha Vyakaran (1836) began modern Marathi grammar "
                                         "writing; school grammar follows Sanskrit categories.",
                                "examples": [], "exercises": []},
        "dialects": {"rule": "Standard Marathi follows Pune speech; varieties include Varhadi, Ahirani, Malvani and Deshi.",
                     "examples": [], "exercises": []},
        "sociolinguistics": {"rule": "Official language of Maharashtra (and co-official in Goa); Marathi Language Day is 27 "
                                      "February, Kusumagraj's birthday.",
                             "examples": [], "exercises": [("Date of Marathi Language Day?", "27 february | 27 feb | february 27")]},
        "phonology": {"rule": "Dental affricates ts / dz beside palatal ch / j (written alike), the retroflex lateral ळ, "
                               "and schwa deletion.",
                      "examples": [], "exercises": []},
        "typology": {"rule": "Southern Indo-Aryan: three genders, split ergativity, rich case suffixes.",
                     "examples": [], "exercises": []},
        "word_formation": {"rule": "तत्सम (Sanskrit) and तद्भव (changed) words, Persian loans from the Maratha courts and many "
                                    "Kannada borrowings.",
                           "examples": [("हस्त → हात", "hand")], "exercises": []},
    },
}
