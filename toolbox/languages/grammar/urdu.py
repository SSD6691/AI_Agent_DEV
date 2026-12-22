"""
toolbox/languages/grammar/urdu.py

The Urdu grammar pack: an Urdu-specific rule, examples (Urdu in Nastaliq + English meaning) and exercises
(question + answer; "|" separates accepted answers). Topics not listed here show the general explanation.
Urdu shares its grammar with Hindi (Hindustani); the differences are the script, the Persian-Arabic
vocabulary and constructions such as the izāfat. Romanised lines are not shown for Urdu (its spelling leaves
out short vowels, so they would be a guess).
Sources the content follows: NCERT Urdu Qawaid books, Schmidt's Urdu: An Essential Grammar (1999), Masica's
The Indo-Aryan Languages (1991). Review status: standard.
"""

PACK = {
    "language": "urdu",
    "review": "standard",
    "sources": ["NCERT Urdu Qawaid", "R. L. Schmidt, Urdu: An Essential Grammar (1999)",
                "C. P. Masica, The Indo-Aryan Languages (1991)"],
    "topics": {
        "vowels": {"rule": "Long vowels are letters (ا و ی ے); short vowels are marks that are usually not written: زبر "
                            "(a), زیر (i), پیش (u). Urdu is written right to left in Nastaliq.",
                   "examples": [("آم", "mango"), ("دِل", "heart (with زیر)")],
                   "exercises": [("Name of the mark for short a?", "زبر | zabar")]},
        "consonants": {"rule": "Perso-Arabic letters plus ٹ ڈ ڑ for the retroflex sounds and ھ (دو چشمی ہ) for aspiration: "
                                "کھ, گھ, بھ. Several letters share a sound (س ص ث = s; ز ذ ض ظ = z).",
                       "examples": [("کتاب", "book"), ("گھر", "house (گھ)")],
                       "exercises": [("Letter that marks aspiration?", "ھ | do chashmi he")]},
        "numbers": {"rule": "Digits ۰ ۱ ۲ ۳ ۴ ۵ ۶ ۷ ۸ ۹ (written left to right); words as in Hindi: ایک، دو، تین، چار، پانچ.",
                    "examples": [("تین کتابیں", "three books")],
                    "exercises": [("Urdu word for 3?", "تین")]},
        "gender": {"rule": "Masculine and feminine, as in Hindi: لڑکا / لڑکی; adjectives in -ا agree: اچھا / اچھی.",
                   "examples": [("اچھا لڑکا", "a good boy"), ("اچھی لڑکی", "a good girl")],
                   "exercises": [("Feminine of اچھا?", "اچھی")]},
        "number_sg_pl": {"rule": "لڑکا → لڑکے، لڑکی → لڑکیاں، کتاب → کتابیں; formal Urdu also uses Arabic and Persian plurals "
                                  "(کتب، اخبارات).",
                         "examples": [("دو لڑکیاں", "two girls")],
                         "exercises": [("Plural of کتاب?", "کتابیں")]},
        "pronouns": {"rule": "میں، ہم، تو، تم، آپ (respectful)، وہ، یہ.",
                     "examples": [("آپ کیسے ہیں؟", "How are you? (respectful)")],
                     "exercises": [("Respectful 'you'?", "آپ")]},
        "present_tense": {"rule": "Stem + تا / تی / تے + ہوں / ہے / ہیں / ہو, exactly as in Hindi.",
                          "examples": [("میں اردو بولتا ہوں۔", "I speak Urdu.")],
                          "exercises": [("Complete for a girl: میں جاتی ___", "ہوں")]},
        "past_tense": {"rule": "Perfective forms; with transitive verbs the doer takes نے and the verb agrees with the object: "
                                "میں نے خط لکھا۔",
                       "examples": [("میں نے خط لکھا۔", "I wrote a letter."), ("وہ کل آیا۔", "He came yesterday.")],
                       "exercises": [("Ergative marker?", "نے")]},
        "future_tense": {"rule": "میں کروں گا، تم کرو گے، وہ کرے گا، ہم کریں گے (गा written as a separate word).",
                         "examples": [("میں کل آؤں گا۔", "I will come tomorrow.")], "exercises": []},
        "cases": {"rule": "Postpositions: نے، کو، سے، کا / کی / کے، میں، پر.",
                  "examples": [("میز پر کتاب ہے۔", "There is a book on the table.")],
                  "exercises": [("Urdu 'on'?", "پر")]},
        "compounds": {"rule": "The Persian izāfat joins words with a zer (ـِ) or ئے: وزیرِ اعظم (prime minister), غمِ دل "
                               "(sorrow of the heart); و joins pairs: شب و روز (night and day).",
                      "examples": [("وزیرِ اعظم", "prime minister"), ("شب و روز", "night and day")],
                      "exercises": [("Mark used for the izāfat in وزیرِ اعظم?", "زیر | zer")]},
        "everyday_words": {"rule": "السلام علیکم / آداب (greetings), شکریہ (thank you), خدا حافظ (goodbye).",
                           "examples": [("آداب!", "Greetings!"), ("بہت شکریہ", "Thank you very much")],
                           "exercises": [("Urdu for 'thank you'?", "شکریہ")]},
        "punctuation": {"rule": "The full stop ۔ (ختمہ), the comma ، and the question mark ؟ face right to left.",
                        "examples": [("کیا آپ آئیں گے؟", "Will you come?")],
                        "exercises": [("Urdu question mark?", "؟")]},
        "imperative": {"rule": "تو: کر؛ تم: کرو؛ آپ: کیجیے / کریں.",
                       "examples": [("تشریف رکھیے۔", "Please have a seat.")], "exercises": []},
        "conjunctions": {"rule": "اور (and)، یا (or)، لیکن / مگر (but)، کیونکہ (because)، اس لیے (so)، اگر ... تو.",
                         "examples": [], "exercises": [("Urdu for 'but'?", "لیکن | مگر")]},
        "honorifics": {"rule": "آپ with plural verbs, تشریف (honour) in polite phrases (تشریف لائیے - please come), جی and "
                                "صاحب after names.",
                       "examples": [("تشریف لائیے۔", "Please come in.")], "exercises": []},
        "idioms": {"rule": "Proverbs shared with Hindi: جیسی کرنی ویسی بھرنی; آنکھ کا تارا (very dear).",
                   "examples": [("جیسی کرنی ویسی بھرنی۔", "As you sow, so shall you reap.")], "exercises": []},
        "register": {"rule": "Literary Urdu draws on Persian and Arabic (مُعاملہ، اِستعمال، شُکریہ); everyday speech is the "
                              "Hindustani shared with Hindi.",
                     "examples": [], "exercises": []},
        "metre": {"rule": "The ghazal: couplets (شعر) with a refrain (ردیف) and rhyme (قافیہ) in Arabic-Persian metres "
                           "(بحر); also the nazm and the marsiya.",
                  "examples": [], "exercises": [("Name of a ghazal couplet?", "شعر | sher | shair")]},
        "literary_history": {"rule": "Amir Khusrau, Wali Deccani, Mir Taqi Mir, Mirza Ghalib, Allama Iqbal, Premchand, Faiz "
                                      "Ahmed Faiz; Jnanpith winners Firaq Gorakhpuri (1969), Qurratulain Hyder (1989), Ali "
                                      "Sardar Jafri (1997) and Shahryar (2008).",
                             "examples": [], "exercises": [("19th-century Delhi poet of the famous Diwan?", "ghalib | غالب | mirza ghalib")]},
        "script_history": {"rule": "Urdu uses the Perso-Arabic script in Nastaliq style, with extra letters for Indian "
                                    "sounds (ٹ ڈ ڑ ں ے ھ).",
                           "examples": [], "exercises": []},
        "sociolinguistics": {"rule": "A scheduled language and official in several Indian states (e.g. Jammu and Kashmir, "
                                      "Telangana, as a second language in Uttar Pradesh and Bihar); the national language of "
                                      "Pakistan.",
                             "examples": [], "exercises": []},
        "typology": {"rule": "Indo-Aryan, with the Hindi grammar (SOV, postpositions, split ergativity) and Persian izāfat.",
                     "examples": [], "exercises": []},
    },
}
