"""
toolbox/languages/grammar/tamil.py

The Tamil grammar pack: a Tamil-specific rule, examples (Tamil + English meaning) and exercises (question +
answer; "|" separates accepted answers). Topics not listed here show the general explanation. The exact tables
in dravidian_tools.py (noun cases, verb tenses, numbers in words) go with it. Romanised lines are made by the
script converter.
Sources the content follows: Tamil Nadu Textbook Corporation Tamil Ilakkanam books, the Tolkāppiyam and Naṉṉūl as
the classical references, Lehmann's A Grammar of Modern Tamil (1989), Krishnamurti's The Dravidian Languages (2003).
Review status: standard.
"""

PACK = {
    "language": "tamil",
    "review": "standard",
    "sources": ["Tamil Nadu Textbook Corporation, Tamil Ilakkanam", "Tolkāppiyam; Naṉṉūl (Pavaṇanti)",
                "T. Lehmann, A Grammar of Modern Tamil (1989)", "Bh. Krishnamurti, The Dravidian Languages (2003)"],
    "topics": {
        "vowels": {"rule": "12 vowels (உயிர் எழுத்து): அ ஆ இ ஈ உ ஊ எ ஏ ஐ ஒ ஓ ஔ - with short and long e and o - and the "
                            "special sign ஃ (ஆய்தம்).",
                   "examples": [("அம்மா", "mother (அ)"), ("ஈ", "fly (ஈ)"), ("ஒன்று", "one (short ஒ)")],
                   "exercises": [("How many vowels (உயிர் எழுத்துகள்) does Tamil have?", "12 | twelve")]},
        "consonants": {"rule": "18 consonants (மெய் எழுத்து) in three groups: வல்லினம் (hard: க ச ட த ப ற), மெல்லினம் (soft "
                                "/ nasal: ங ஞ ண ந ம ன) and இடையினம் (medial: ய ர ல வ ழ ள). Grantha letters ஜ ஷ ஸ ஹ க்ஷ "
                                "write Sanskrit and other borrowed sounds.",
                       "examples": [("தமிழ்", "Tamil (ழ)"), ("பழம்", "fruit (ழ)")],
                       "exercises": [("How many consonants (மெய் எழுத்துகள்)?", "18 | eighteen"),
                                     ("Name of the hard consonant group?", "வல்லினம் | vallinam")]},
        "vowel_signs": {"rule": "Vowel + consonant letters (உயிர்மெய்): 18 × 12 = 216, written with vowel signs (கா, கி, கெ, "
                                 "கொ ...). With the 12 vowels, 18 consonants and ஆய்தம் the alphabet has 247 letters.",
                        "examples": [("கா கி கீ கு கூ", "kā ki kī ku kū"), ("கொடு", "give (கொ)")],
                        "exercises": [("How many letters does the Tamil alphabet have in all?", "247")]},
        "numbers": {"rule": "Words: ஒன்று, இரண்டு, மூன்று, நான்கு, ஐந்து, ஆறு, ஏழு, எட்டு, ஒன்பது, பத்து; tens join with the "
                             "units (இருபத்தொன்று 21, இருபத்துமூன்று 23). /numwords writes any number in Tamil words.",
                    "examples": [("இருபத்தைந்து", "twenty-five"), ("மூவாயிரம்", "three thousand")],
                    "exercises": [("Tamil word for 10?", "பத்து"), ("Tamil for 21?", "இருபத்தொன்று")]},
        "pronouns": {"rule": "நான் (I), நாங்கள் (we - not you), நாம் (we - including you), நீ (you), நீங்கள் (you - "
                              "respectful / plural), அவன் (he), அவள் (she), அவர் (he / she - respectful), அது (it), "
                              "அவர்கள் (they).",
                     "examples": [("நாம் போவோம்.", "Let's go. (we, including you)"), ("நீங்கள் எப்படி இருக்கிறீர்கள்?", "How are you?")],
                     "exercises": [("Tamil 'we' that includes the listener?", "நாம்")]},
        "gender": {"rule": "Nouns are rational (உயர்திணை: people, gods) or non-rational (அஃறிணை: animals, things). Verbs "
                            "show masculine, feminine, respectful and neuter in the third person: வந்தான் (he came), "
                            "வந்தாள் (she came), வந்தார் (respectful), வந்தது (it came).",
                   "examples": [("அவன் வந்தான்.", "He came."), ("அவள் வந்தாள்.", "She came."), ("அது வந்தது.", "It came.")],
                   "exercises": [("Class name for people (rational)?", "உயர்திணை | uyartinai")]},
        "number_sg_pl": {"rule": "The plural ending -கள்: மரம் → மரங்கள் (ம் becomes ங்), பூ → பூக்கள் (the k doubles), "
                                  "பையன் → பையன்கள்.",
                         "examples": [("மரங்கள்", "trees"), ("பூக்கள்", "flowers")],
                         "exercises": [("Plural of மரம்?", "மரங்கள்"), ("Plural of பூ?", "பூக்கள்")]},
        "present_tense": {"rule": "Tense marker -கிற- / -க்கிற- + person ending: நான் செய்கிறேன், நீ செய்கிறாய், அவன் "
                                   "செய்கிறான், அவள் செய்கிறாள், நாங்கள் செய்கிறோம், நீங்கள் செய்கிறீர்கள், அவர்கள் "
                                   "செய்கிறார்கள். /conjugate tamil shows eight common verbs.",
                          "examples": [("நான் தமிழ் படிக்கிறேன்.", "I study Tamil."), ("அவள் பாடுகிறாள்.", "She sings.")],
                          "exercises": [("'I read / study' (படி)?", "நான் படிக்கிறேன் | படிக்கிறேன்")]},
        "past_tense": {"rule": "Past stems take -த்-, -ந்த்-, -ட்- or -இன்- by verb class: செய்தேன் (I did), வந்தேன் (I came), "
                                "படித்தேன் (I studied), சாப்பிட்டேன் (I ate), போனேன் (I went).",
                       "examples": [("நான் நேற்று வந்தேன்.", "I came yesterday."), ("அவன் சாப்பிட்டான்.", "He ate.")],
                       "exercises": [("'I came'?", "நான் வந்தேன் | வந்தேன்")]},
        "future_tense": {"rule": "Future -வ- or -ப்ப-: செய்வேன் (I will do), வருவேன் (I will come), படிப்பேன் (I will study).",
                         "examples": [("நான் நாளை வருவேன்.", "I will come tomorrow.")],
                         "exercises": [("'I will study'?", "நான் படிப்பேன் | படிப்பேன்")]},
        "cases": {"rule": "Case endings join the noun (வேற்றுமை உருபுகள்): -ஐ (object), -ஆல் (by), -ஓடு / -உடன் (with), "
                           "-க்கு / -உக்கு (to), -இலிருந்து (from), -இன் / -உடைய (of), -இல் (in); people take -இடம் "
                           "(with, at). /decline tamil shows a noun's forms.",
                  "examples": [("நான் வீட்டுக்குப் போகிறேன்.", "I am going home."), ("மரத்தில் பறவை இருக்கிறது.", "There is a bird in the tree.")],
                  "exercises": [("Dative of வீடு?", "வீட்டுக்கு"), ("Accusative of மரம்?", "மரத்தை")]},
        "simple_sentences": {"rule": "Order SOV; no copula in the present (அவன் ஆசிரியர் - he is a teacher). The question "
                                      "ending -ஆ makes a yes/no question; இல்லை and -மாட்டு- negate.",
                             "examples": [("நீ வருவாயா?", "Will you come?"), ("நான் போகவில்லை.", "I did not go.")],
                             "exercises": [("Ending for a yes/no question?", "ஆ | -ஆ")]},
        "everyday_words": {"rule": "வணக்கம் (greeting), நன்றி (thank you), எப்படி இருக்கிறீர்கள்? (how are you?), நலம் (well).",
                           "examples": [("வணக்கம்!", "Hello!"), ("மிக்க நன்றி.", "Thank you very much.")],
                           "exercises": [("Tamil for 'thank you'?", "நன்றி")]},
        "imperative": {"rule": "Familiar: the verb root (வா - come, போ - go); respectful: -உங்கள் (வாருங்கள், போங்கள்).",
                       "examples": [("உள்ளே வாருங்கள்.", "Please come in.")],
                       "exercises": [("Respectful 'come'?", "வாருங்கள்")]},
        "conjunctions": {"rule": "Tamil often joins with endings: -உம் ... -உம் (and: நானும் அவனும்), ஆனால் (but), அல்லது (or), "
                                  "ஏனென்றால் (because), அதனால் (so), -ஆல் (if: வந்தால் - if (he) comes).",
                         "examples": [("நானும் அவனும்", "he and I")],
                         "exercises": [("Tamil for 'but'?", "ஆனால்")]},
        "sandhi": {"rule": "புணர்ச்சி (sound joining): final ம் becomes ங் before க (மரம் + கள் = மரங்கள்); hard consonants "
                            "double after many words (பூ + கள் = பூக்கள்; வீட்டு + கு = வீட்டுக்கு).",
                   "examples": [("மரம் + கள் = மரங்கள்", "trees"), ("பூ + கள் = பூக்கள்", "flowers")],
                   "exercises": [("Join: பூ + கள்", "பூக்கள்")]},
        "honorifics": {"rule": "நீங்கள் and the respectful third person அவர் with -ஆர் verbs (அவர் வந்தார்); spoken Tamil adds "
                                "-ங்க (வாங்க).",
                       "examples": [("அவர் வந்தார்.", "He / she came. (respectful)")], "exercises": []},
        "register": {"rule": "Tamil is diglossic: written / formal செந்தமிழ் and spoken கொடுந்தமிழ் differ (formal "
                              "இருக்கிறது - spoken இருக்கு).",
                     "examples": [("இருக்கிறது / இருக்கு", "(it) is - formal / spoken")], "exercises": []},
        "metre": {"rule": "Classical metres (பா): வெண்பா, ஆசிரியப்பா, கலிப்பா, வஞ்சிப்பா; the Tirukkural is written in குறள் "
                           "வெண்பா (two-line couplets).",
                  "examples": [("அகர முதல எழுத்தெல்லாம் ஆதி பகவன் முதற்றே உலகு.", "As A is first of all letters, the world has "
                                                                             "the Primal Lord first. (Kural 1)")],
                  "exercises": [("Metre of the Tirukkural?", "குறள் வெண்பா | kural venba | venba")]},
        "literary_history": {"rule": "Sangam poetry (early centuries CE), the Tirukkural (Tiruvalluvar, 1,330 couplets in 133 "
                                      "chapters), the epics Silappatikaram (Ilango Adigal) and Manimekalai, the bhakti "
                                      "hymns (Tevaram, Thiruppavai), Kambar's Ramayana (12th century); modern: Subramania "
                                      "Bharati, Kalki (பொன்னியின் செல்வன்), Akilan (Jnanpith 1975), Jayakanthan (2002).",
                             "examples": [("திருக்குறள் - திருவள்ளுவர்", "the Tirukkural by Tiruvalluvar")],
                             "exercises": [("Number of couplets in the Tirukkural?", "1330"), ("Author of Silappatikaram?", "இளங்கோ அடிகள் | ilango adigal | ilango")]},
        "classical_tradition": {"rule": "The Tolkāppiyam - the oldest Tamil grammar - has three books: எழுத்து (letters), சொல் "
                                         "(words) and பொருள் (subject matter, poetics); Pavaṇanti's Naṉṉūl (13th century) is the "
                                         "standard school grammar.",
                                "examples": [("தொல்காப்பியம்", "the Tolkāppiyam")],
                                "exercises": [("The three books of the Tolkāppiyam?", "எழுத்து சொல் பொருள் | eluttu col porul")]},
        "script_history": {"rule": "Tamil-Brahmi inscriptions (from about the 3rd century BCE), then Vatteluttu and the "
                                    "Pallava-Grantha style led to the modern Tamil script; Grantha letters were kept for "
                                    "Sanskrit sounds.",
                           "examples": [], "exercises": []},
        "sociolinguistics": {"rule": "Official in Tamil Nadu and Puducherry, and in Sri Lanka and Singapore; the first "
                                      "language declared a classical language of India (2004).",
                             "examples": [], "exercises": [("Year Tamil was declared a classical language?", "2004")]},
        "typology": {"rule": "Dravidian, agglutinative (one suffix per meaning: வீடு-கள்-இல் 'in the houses'), SOV, "
                              "inclusive / exclusive 'we'.",
                     "examples": [("வீடுகளில்", "in the houses (வீடு + கள் + இல்)")], "exercises": []},
        "morphology": {"rule": "Words are built by adding suffixes in order: root + tense + person (படி-த்த்-ஏன் = I studied); "
                                "nouns: stem + plural + case.",
                       "examples": [], "exercises": []},
    },
}
