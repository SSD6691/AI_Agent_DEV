"""
toolbox/languages/grammar/bengali.py

The Bengali grammar pack: a Bengali-specific rule, examples (Bengali + English meaning) and exercises (question +
answer; "|" separates accepted answers) for the topics of skeleton.py. Topics not listed here show the general
explanation. Romanised lines are made by the script converter.
Sources the content follows: West Bengal and Bangladesh school grammar books (Bangla Byakaran), Suniti Kumar
Chatterji's Origin and Development of the Bengali Language (1926), Masica's The Indo-Aryan Languages (1991).
Review status: standard.
"""

PACK = {
    "language": "bengali",
    "review": "standard",
    "sources": ["School Bangla Byakaran (West Bengal / Bangladesh boards)",
                "S. K. Chatterji, The Origin and Development of the Bengali Language (1926)",
                "C. P. Masica, The Indo-Aryan Languages (1991)"],
    "topics": {
        "vowels": {"rule": "11 vowel letters: অ আ ই ঈ উ ঊ ঋ এ ঐ ও ঔ. অ is said like the 'o' in 'hot' [ɔ]; in speech ই/ঈ "
                            "and উ/ঊ sound the same length.",
                   "examples": [("অজগর", "python (অ)"), ("আম", "mango (আ)"), ("ইঁদুর", "mouse (ই)"), ("ওষুধ", "medicine (ও)")],
                   "exercises": [("Which vowel letter is said like the 'o' in 'hot'?", "অ")]},
        "consonants": {"rule": "Consonants in the Sanskrit order (ক খ গ ঘ ঙ ...), with Bengali additions: ড় ঢ় য়, the "
                                "final t ৎ (খণ্ড ত), and the signs ং ঃ ঁ. Bengali writes v and b with the same letter ব.",
                       "examples": [("কলম", "pen"), ("জল", "water"), ("বই", "book"), ("হঠাৎ", "suddenly (ৎ)")],
                       "exercises": [("Name of the letter ৎ?", "খণ্ড ত | khanda ta")]},
        "vowel_signs": {"rule": "Vowel signs: া ি ী ু ূ ৃ ে ৈ ো ৌ. ি, ে and ৈ are written before the consonant; ো and ৌ "
                                 "go round it.",
                        "examples": [("দেশ", "country (দ + ে)"), ("বোন", "sister (ব + ো)"), ("কি", "what (ক + ি)")],
                        "exercises": [("Which part of ো is written before the consonant?", "ে")]},
        "numbers": {"rule": "Digits ০ ১ ২ ৩ ৪ ৫ ৬ ৭ ৮ ৯. Words: এক, দুই, তিন, চার, পাঁচ, ছয়, সাত, আট, নয়, দশ; each number "
                             "to 100 has its own word. With a number, nouns take a classifier (টা / টি) and stay singular.",
                    "examples": [("তিনটে বই", "three books"), ("পাঁচটা আম", "five mangoes")],
                    "exercises": [("Bengali digit for 5?", "৫"), ("Bengali word for 2?", "দুই")]},
        "nouns": {"rule": "Nouns take the definite classifiers টা / টি (বইটা - the book) and plural markers: -রা / -এরা "
                           "for people (ছেলেরা), -গুলো / -গুলি for things (বইগুলো).",
                  "examples": [("বইটা টেবিলে আছে।", "The book is on the table."), ("ছেলেরা খেলছে।", "The boys are playing.")],
                  "exercises": [("Plural of ছেলে (boy)?", "ছেলেরা"), ("'The books'?", "বইগুলো | বইগুলি")]},
        "pronouns": {"rule": "আমি (I), আমরা (we), তুই (you, very close), তুমি (you, familiar), আপনি (you, respectful), "
                              "সে / ও (he, she), তিনি / উনি (he, she - respectful), তারা (they). Possessives: আমার, তোমার, "
                              "আপনার, তার.",
                     "examples": [("আমি ছাত্র।", "I am a student. (no 'am' needed)"), ("আপনি কোথায় থাকেন?", "Where do you live? (respectful)")],
                     "exercises": [("Respectful 'you'?", "আপনি"), ("Respectful 'he / she'?", "তিনি | উনি")]},
        "gender": {"rule": "Bengali has no grammatical gender: verbs and adjectives do not change for he / she (সে যায় = "
                            "he / she goes). Only some nouns have male and female forms (ছাত্র / ছাত্রী).",
                   "examples": [("সে বাড়ি যায়।", "He / she goes home."), ("ভালো ছেলে, ভালো মেয়ে", "a good boy, a good girl")],
                   "exercises": [("Does the verb change for a female subject?", "no | না")]},
        "number_sg_pl": {"rule": "Plural: -রা / -এরা for people, -গুলো / -গুলি / -দের (oblique) for others; after a numeral "
                                  "the noun stays singular with a classifier.",
                         "examples": [("মেয়েরা গান গাইছে।", "The girls are singing."), ("দুটো কলম", "two pens")],
                         "exercises": [("Plural of মেয়ে (girl)?", "মেয়েরা")]},
        "present_tense": {"rule": "Simple present: আমি করি, তুমি করো, আপনি করেন, সে করে, তারা করে. Continuous: আমি করছি, "
                                   "তুমি করছ, সে করছে. The verb changes for person and respect, not for gender.",
                          "examples": [("আমি বাংলা বলি।", "I speak Bengali."), ("তুমি কী করছ?", "What are you doing?")],
                          "exercises": [("'He reads' (পড়া)?", "সে পড়ে"), ("'I am doing'?", "আমি করছি | করছি")]},
        "adjectives": {"rule": "Adjectives do not change: ভালো ছেলে, ভালো মেয়ে. Comparison: চেয়ে / থেকে (রাম শ্যামের চেয়ে "
                                "লম্বা); superlative সবচেয়ে.",
                       "examples": [("রাম শ্যামের চেয়ে লম্বা।", "Ram is taller than Shyam."), ("এটা সবচেয়ে বড় বাড়ি।", "This is the biggest house.")],
                       "exercises": [("Bengali for 'the best'?", "সবচেয়ে ভালো")]},
        "simple_sentences": {"rule": "Order SOV; no copula in the present (আমি ছাত্র). Yes/no questions use কি; negation না "
                                      "comes after the verb (আমি যাই না).",
                             "examples": [("তুমি কি খাবে?", "Will you eat?"), ("আমি যাই না।", "I don't go.")],
                             "exercises": [("Where does না go?", "after the verb")]},
        "everyday_words": {"rule": "নমস্কার (greeting), ধন্যবাদ (thank you), কেমন আছেন? (how are you? - respectful), ভালো আছি "
                                    "(I'm well). Days: রবিবার, সোমবার, মঙ্গলবার, বুধবার, বৃহস্পতিবার, শুক্রবার, শনিবার.",
                           "examples": [("কেমন আছেন?", "How are you?"), ("আজ শুক্রবার।", "Today is Friday.")],
                           "exercises": [("Bengali for 'thank you'?", "ধন্যবাদ")]},
        "cases": {"rule": "Case endings: -কে (object, to: রামকে), -র / -এর (of: রামের, আমার), -এ / -তে (in, at: ঘরে, "
                           "বাড়িতে); postpositions দিয়ে (with, by), থেকে (from), জন্য (for).",
                  "examples": [("আমি রামকে বই দিলাম।", "I gave Ram a book."), ("সে বাড়িতে আছে।", "He is at home."),
                               ("কলম দিয়ে লেখো।", "Write with a pen.")],
                  "exercises": [("Genitive of রাম?", "রামের"), ("'At home' (বাড়ি)?", "বাড়িতে")]},
        "past_tense": {"rule": "Simple past: আমি করলাম, তুমি করলে, আপনি করলেন, সে করল. There is no ergative: the verb "
                                "always agrees with the subject. যাওয়া → গেলাম (irregular).",
                       "examples": [("আমি কাল কলকাতা গেলাম।", "I went to Kolkata yesterday."), ("সে ভাত খেল।", "He ate rice.")],
                       "exercises": [("'He ate' (খাওয়া)?", "সে খেল | খেল"), ("'I did'?", "আমি করলাম | করলাম")]},
        "future_tense": {"rule": "আমি করব, তুমি করবে, আপনি করবেন, সে করবে.",
                         "examples": [("আমি কাল আসব।", "I will come tomorrow."), ("তারা খেলবে।", "They will play.")],
                         "exercises": [("'I will read'?", "আমি পড়ব | পড়ব")]},
        "aspect_mood": {"rule": "Perfect: করেছি (I have done), করেছিলাম (I had done); past continuous করছিলাম; habitual past "
                                 "করতাম (I used to do).",
                        "examples": [("আমি খেয়েছি।", "I have eaten."), ("ছোটবেলায় আমি গান গাইতাম।", "As a child I used to sing.")],
                        "exercises": [("Habitual past 'I used to go' (যাওয়া)?", "যেতাম | আমি যেতাম")]},
        "conjuncts": {"rule": "যুক্তাক্ষর: ক্ষ, জ্ঞ, ঙ্গ, ন্ত, স্ত; র before a consonant is a reph (র্), after it a ra-phala "
                               "(্র); the ya-phala (্য) after a consonant doubles it in speech (বিদ্যা = biddā).",
                      "examples": [("বিদ্যালয়", "school"), ("পরীক্ষা", "examination (ক্ষ)")],
                      "exercises": [("Which two letters make ক্ষ?", "ক + ষ | ক ষ")]},
        "imperative": {"rule": "তুই: কর; তুমি: করো; আপনি: করুন. Polite request: দয়া করে ... (please).",
                       "examples": [("দয়া করে বসুন।", "Please sit down."), ("জল খাও।", "Drink water.")],
                       "exercises": [("Respectful imperative of বসা (sit)?", "বসুন")]},
        "conjunctions": {"rule": "এবং / আর (and), কিন্তু (but), অথবা / বা (or), কারণ (because), তাই (so), যদি ... তাহলে "
                                  "(if ... then).",
                         "examples": [("আমি গেলাম কিন্তু সে এল না।", "I went but he did not come.")],
                         "exercises": [("Bengali for 'but'?", "কিন্তু")]},
        "punctuation": {"rule": "The full stop is the দাঁড়ি (।); comma, question mark and exclamation mark as in English.",
                        "examples": [("আমি বাড়ি যাচ্ছি।", "I am going home.")],
                        "exercises": [("Name of the Bengali full stop?", "দাঁড়ি | dari")]},
        "synonyms_antonyms": {"rule": "Synonyms: জল = পানি, বারি; সূর্য = রবি, ভানু, দিবাকর. Opposites: দিন - রাত, ভালো - মন্দ, "
                                       "সুখ - দুঃখ.",
                              "examples": [("দিন আর রাত", "day and night")],
                              "exercises": [("Opposite of ভালো?", "মন্দ | খারাপ")]},
        "letter_writing": {"rule": "To elders: শ্রীচরণেষু; to younger people: কল্যাণীয়েষু; friends: প্রিয় ...; the letter ends "
                                    "with ইতি and the writer's name.",
                           "examples": [("ইতি, তোমার বন্ধু", "Yours, your friend")],
                           "exercises": [("Word before the signature?", "ইতি")]},
        "voice": {"rule": "The passive uses কর্তৃক / দ্বারা + a past participle + হওয়া; everyday Bengali prefers impersonal "
                           "forms (আমার দ্বারা এ কাজ হবে না - this won't be done by me).",
                  "examples": [("বইটি রবীন্দ্রনাথ কর্তৃক রচিত।", "The book was written by Rabindranath.")],
                  "exercises": [("Word for 'by' in formal passives?", "কর্তৃক | দ্বারা")]},
        "complex_sentences": {"rule": "Relative-correlative pairs: যে ... সে, যখন ... তখন, যেখানে ... সেখানে, যদি ... তাহলে.",
                              "examples": [("যে পরিশ্রম করে, সে সফল হয়।", "He who works hard succeeds.")],
                              "exercises": [("Correlative of যখন?", "তখন")]},
        "sandhi": {"rule": "Sanskrit sandhi in tatsama words: বিদ্যা + আলয় = বিদ্যালয়, সূর্য + উদয় = সূর্যোদয়.",
                   "examples": [("হিম + আলয় = হিমালয়", "Himalaya")],
                   "exercises": [("Join: বিদ্যা + আলয়", "বিদ্যালয়")]},
        "compounds": {"rule": "সমাস: দ্বন্দ্ব (মা-বাবা), তৎপুরুষ (রাজপুত্র), কর্মধারয় (নীলপদ্ম), বহুব্রীহি (দশানন), দ্বিগু (ত্রিভুবন).",
                      "examples": [("মা-বাবা", "parents (dvandva)")],
                      "exercises": [("Samāsa of মা-বাবা?", "দ্বন্দ্ব | dvandva")]},
        "affixes": {"rule": "Prefixes অ-, অন-, সু-, কু-, বি-, নি-; suffixes -তা, -ত্ব, -আমি (পাগলামি), -আলি (মিতালি).",
                    "examples": [("পাগল → পাগলামি", "mad → madness")],
                    "exercises": [("Prefix in অসুখ (illness)?", "অ")]},
        "idioms": {"rule": "প্রবাদ: যত গর্জে তত বর্ষে না (the more it thunders, the less it rains - boasters do little); "
                            "নাচতে না জানলে উঠান বাঁকা (a bad dancer blames the yard).",
                   "examples": [("যত গর্জে তত বর্ষে না।", "Those who boast do little.")],
                   "exercises": [("Meaning of 'যত গর্জে তত বর্ষে না'?", "boasters do little | those who boast do little")]},
        "reported_speech": {"rule": "Reported speech uses যে after the verb of saying, or the quotative বলে.",
                            "examples": [("সে বলল যে সে আসবে।", "He said that he would come.")],
                            "exercises": [("Word for 'that' after 'said'?", "যে")]},
        "honorifics": {"rule": "Three levels of 'you' with matching verbs: তুই করিস, তুমি করো, আপনি করেন; third person সে করে / "
                                "তিনি করেন.",
                       "examples": [("তিনি আসবেন।", "He / she will come. (respectful)")],
                       "exercises": [("Verb for আপনি with করা (present)?", "করেন")]},
        "causatives": {"rule": "Causatives in -আনো: করা → করানো, খাওয়া → খাওয়ানো, দেখা → দেখানো.",
                       "examples": [("মা শিশুকে খাওয়ায়।", "The mother feeds the child.")],
                       "exercises": [("Causative of দেখা?", "দেখানো")]},
        "participles": {"rule": "Conjunctive participle in -এ: খেয়ে (having eaten), করে (having done); verbal noun করা / করার.",
                        "examples": [("সে খেয়ে বেরোল।", "Having eaten, he went out.")],
                        "exercises": [("'Having eaten'?", "খেয়ে")]},
        "word_formation": {"rule": "তৎসম (Sanskrit: চন্দ্র), তদ্ভব (changed: চাঁদ), দেশি (native) and বিদেশি (borrowed: টেবিল) words.",
                           "examples": [("চন্দ্র → চাঁদ", "moon"), ("হস্ত → হাত", "hand")],
                           "exercises": [("Tadbhava of হস্ত?", "হাত")]},
        "register": {"rule": "Two styles: সাধু ভাষা (literary, full verb forms: করিতেছি, করিয়াছিলাম) and চলিত ভাষা (standard "
                              "colloquial: করছি, করেছিলাম), now used almost everywhere.",
                     "examples": [("আমি করিয়াছিলাম। / আমি করেছিলাম।", "I had done. (sādhu / calit)")],
                     "exercises": [("Calit form of করিয়াছিলাম?", "করেছিলাম")]},
        "phonetics": {"rule": "অ is [ɔ]; শ ষ স are usually all [ʃ]; vowel harmony changes vowels by the next syllable; "
                               "nasal vowels are written with ঁ.",
                      "examples": [("শিশু", "child (both শ said 'sh')")],
                      "exercises": [("How is শ pronounced?", "sh | ʃ")]},
        "metre": {"rule": "Three systems: অক্ষরবৃত্ত (the 14-syllable পয়ার of the epics), মাত্রাবৃত্ত and স্বরবৃত্ত (folk "
                           "rhythms).",
                  "examples": [], "exercises": [("Syllables in a পয়ার line?", "14 | fourteen")]},
        "literary_history": {"rule": "চর্যাপদ (10th-12th century) is the oldest Bengali; then Baru Chandidas's শ্রীকৃষ্ণকীর্তন, "
                                      "Vaishnava padas, Mangalkavya, Krittibas's Ramayana; modern: Madhusudan Dutt "
                                      "(মেঘনাদবধ কাব্য, 1861), Bankim, Rabindranath Tagore (Nobel Prize 1913), Sarat Chandra, "
                                      "Bibhutibhushan, Nazrul Islam.",
                             "examples": [("গীতাঞ্জলি - রবীন্দ্রনাথ ঠাকুর", "Gitanjali by Rabindranath Tagore")],
                             "exercises": [("Bengali writer who won the 1913 Nobel Prize?", "রবীন্দ্রনাথ ঠাকুর | tagore | rabindranath tagore")]},
        "translation_practice": {"rule": "'I have a book' is আমার একটা বই আছে (my one book is) - possession uses the genitive.",
                                 "examples": [("আমার একটা বই আছে।", "I have a book.")],
                                 "exercises": [("'I have a pen' (কলম)?", "আমার একটা কলম আছে | আমার একটা কলম আছে।")]},
        "dialects": {"rule": "Standard Bengali is based on the western (Rarhi) speech around Kolkata; eastern varieties "
                              "include Dhaka speech, Sylheti and Chittagonian (the last two often counted as languages).",
                     "examples": [], "exercises": []},
        "historical": {"rule": "Magadhi Prakrit → Apabhraṁśa → Old Bengali (চর্যাপদ) → Middle Bengali → modern Bengali.",
                       "examples": [], "exercises": [("Oldest Bengali text?", "চর্যাপদ | charyapada")]},
        "script_history": {"rule": "The Bengali-Assamese script grew from Brahmi through the Siddham / Gauda scripts; Assamese "
                                    "and Manipuri (in Bengali letters) use it too.",
                           "examples": [], "exercises": []},
        "sociolinguistics": {"rule": "The national language of Bangladesh; official in West Bengal, Tripura and the Barak "
                                      "valley of Assam. The Language Movement of 21 February 1952 is remembered as "
                                      "International Mother Language Day.",
                             "examples": [], "exercises": [("Date of International Mother Language Day?", "21 february | 21 feb | february 21")]},
        "typology": {"rule": "Eastern Indo-Aryan: no grammatical gender, classifiers, no copula in the present, no ergative.",
                     "examples": [], "exercises": []},
    },
}
