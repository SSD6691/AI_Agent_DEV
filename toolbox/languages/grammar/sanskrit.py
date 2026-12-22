"""
toolbox/languages/grammar/sanskrit.py

The Sanskrit grammar pack: a Sanskrit-specific rule, examples (Sanskrit + English meaning) and exercises
(question + answer; "|" separates accepted answers) for the 60 topics of skeleton.py.

The exact tools in sanskrit_tools.py (sandhi, noun forms, verb forms) go with it - the rules below point to
/sandhi, /decline and /conjugate. Romanised (IAST) lines are made by the script converter, not stored here.
Sources the content follows: Pāṇini's Aṣṭādhyāyī (via the Siddhāntakaumudī), NCERT Sanskrit books (classes
6-12), M. R. Kale's A Higher Sanskrit Grammar, Macdonell's Sanskrit Grammar for Students. Review status:
standard.
"""

PACK = {
    "language": "sanskrit",
    "review": "standard",
    "sources": ["Pāṇini, Aṣṭādhyāyī (Siddhāntakaumudī)", "NCERT Sanskrit (classes 6-12)",
                "M. R. Kale, A Higher Sanskrit Grammar", "A. A. Macdonell, A Sanskrit Grammar for Students"],
    "topics": {
        "vowels": {"rule": "Vowels: अ आ इ ई उ ऊ ऋ ॠ ऌ ए ऐ ओ औ. Each can be short (ह्रस्व), long (दीर्घ) or prolonged "
                            "(प्लुत, three mātrās, used in calling and in the Veda).",
                   "examples": [("अग्निः", "fire"), ("ऋषिः", "sage"), ("ओषधिः", "herb")],
                   "exercises": [("How many vowel lengths are there?", "3 | three"), ("Long form of इ?", "ई")]},
        "consonants": {"rule": "Five rows (vargas): क ख ग घ ङ, च छ ज झ ञ, ट ठ ड ढ ण, त थ द ध न, प फ ब भ म; the "
                                "semivowels (अन्तःस्थ) य र ल व; the sibilants and h (ऊष्म) श ष स ह; plus anusvāra ं and "
                                "visarga ः.",
                       "examples": [("कवर्गः - क ख ग घ ङ", "the guttural row"), ("शशः", "hare")],
                       "exercises": [("Group name of य र ल व?", "अन्तःस्थ | antahstha | semivowels"),
                                     ("Nasal of the त row?", "न")]},
        "vowel_signs": {"rule": "Vowel signs as in Hindi (ा ि ी ु ू ृ ॄ े ै ो ौ); a word ending in a consonant keeps "
                                 "the virāma (्): वाक्, मरुत्, जगत्.",
                        "examples": [("रामः", "Rama"), ("वाक्", "speech (final consonant with virāma)"), ("कृषिः", "farming (क + ृ)")],
                        "exercises": [("Write k + ṛ.", "कृ")]},
        "numbers": {"rule": "एक (1), द्वि (2), त्रि (3), चतुर् (4), पञ्च (5), षष् (6), सप्त (7), अष्ट (8), नव (9), दश "
                             "(10), विंशतिः (20), शतम् (100), सहस्रम् (1,000). The numbers 1-4 change with gender and case: "
                             "एकः बालकः, एका बालिका, एकं फलम्.",
                    "examples": [("एकः बालकः", "one boy"), ("पञ्च पाण्डवाः", "the five Pandavas"), ("शतं वर्षाणि", "a hundred years")],
                    "exercises": [("Sanskrit for 10?", "दश | dasha | daśa"), ("Feminine of एकः?", "एका")]},
        "nouns": {"rule": "Nouns are learnt as stems (प्रातिपदिक: राम, फल, लता) and take case endings for 8 cases and 3 "
                           "numbers. /decline shows all 24 forms of a stem.",
                  "examples": [("रामः वनं गच्छति।", "Rama goes to the forest."), ("बालकाः क्रीडन्ति।", "The boys play.")],
                  "exercises": [("Nominative singular of the stem देव?", "देवः")]},
        "pronouns": {"rule": "अहम् (I), आवाम् (we two), वयम् (we); त्वम् (you), युवाम्, यूयम्; सः / सा / तत् (he / she / it), "
                              "plural ते / ताः / तानि. Genitive: मम (my), तव (your), तस्य (his).",
                     "examples": [("अहं छात्रः अस्मि।", "I am a student."), ("सा पठति।", "She reads."), ("मम नाम रामः।", "My name is Rama.")],
                     "exercises": [("Sanskrit for 'we' (three or more)?", "वयम्"), ("Feminine of सः?", "सा")]},
        "gender": {"rule": "Three genders: masculine (पुंलिङ्ग: देवः), feminine (स्त्रीलिङ्ग: लता), neuter (नपुंसकलिङ्ग: "
                            "फलम्). Gender is grammatical: दाराः (wife) is masculine plural, मित्रम् (friend) neuter.",
                   "examples": [("बालकः, बालिका, पुस्तकम्", "boy, girl, book")],
                   "exercises": [("Gender of फलम्?", "neuter | नपुंसकलिङ्ग")]},
        "number_sg_pl": {"rule": "Three numbers: एकवचन (one), द्विवचन (exactly two), बहुवचन (three or more): बालकः, बालकौ, "
                                  "बालकाः. Verbs have all three too: पठति, पठतः, पठन्ति.",
                         "examples": [("द्वौ बालकौ पठतः।", "The two boys read."), ("बालकाः पठन्ति।", "The boys read.")],
                         "exercises": [("Dual of रामः?", "रामौ"), ("Plural of पठति?", "पठन्ति")]},
        "present_tense": {"rule": "Present (लट्): पठति, पठतः, पठन्ति / पठसि, पठथः, पठथ / पठामि, पठावः, पठामः. /conjugate "
                                   "shows any of the built-in roots.",
                          "examples": [("अहं पठामि।", "I read."), ("त्वं कुत्र गच्छसि?", "Where are you going?"),
                                       ("ते जलं पिबन्ति।", "They drink water.")],
                          "exercises": [("'I write' (root likh)?", "लिखामि | अहं लिखामि"),
                                        ("Present 3rd person plural of gam?", "गच्छन्ति")]},
        "adjectives": {"rule": "Adjectives agree with the noun in gender, number and case: सुन्दरः बालकः, सुन्दरी बालिका, "
                                "सुन्दरं फलम्.",
                       "examples": [("मधुरं फलम्", "a sweet fruit"), ("श्वेतः अश्वः", "a white horse")],
                       "exercises": [("Feminine of सुन्दरः?", "सुन्दरी")]},
        "simple_sentences": {"rule": "Endings show the roles, so word order is free; the usual order is SOV: रामः फलं "
                                      "खादति। Question words: किम्, कः, कुत्र, कदा, कथम्; अपि can mark a yes/no question.",
                             "examples": [("बालकः विद्यालयं गच्छति।", "The boy goes to school."), ("त्वं किं पठसि?", "What are you reading?")],
                             "exercises": [("Question word for 'where'?", "कुत्र")]},
        "everyday_words": {"rule": "नमः / नमस्ते, धन्यवादः (thanks), स्वागतम् (welcome), सुप्रभातम् (good morning), "
                                    "शुभरात्रिः (good night); days: रविवासरः, सोमवासरः, मङ्गलवासरः, बुधवासरः, गुरुवासरः, "
                                    "शुक्रवासरः, शनिवासरः.",
                           "examples": [("भवतः नाम किम्?", "What is your name? (to a man, respectful)"), ("सुप्रभातम्!", "Good morning!")],
                           "exercises": [("Sanskrit for 'welcome'?", "स्वागतम्")]},
        "cases": {"rule": "Eight vibhaktis express the kārakas: कर्ता (nominative), कर्म (accusative), करण (instrumental), "
                           "सम्प्रदान (dative), अपादान (ablative), सम्बन्ध (genitive), अधिकरण (locative), सम्बोधन (vocative).",
                  "examples": [("रामः बाणेन रावणं हन्ति।", "Rama kills Ravana with an arrow. (instrumental)"),
                               ("वृक्षात् पत्रं पतति।", "A leaf falls from the tree. (ablative)"),
                               ("गृहे माता अस्ति।", "Mother is at home. (locative)")],
                  "exercises": [("Case of 'from the tree' (वृक्षात्)?", "पञ्चमी | ablative"), ("Locative singular of राम?", "रामे")]},
        "past_tense": {"rule": "Imperfect (लङ्) takes the augment अ-: अपठत् (he read), अगच्छत् (he went). Very common is "
                                "the past participle: गतः (gone), पठितवान् (he read).",
                       "examples": [("रामः वनम् अगच्छत्।", "Rama went to the forest."), ("सः पुस्तकम् अपठत्।", "He read the book."),
                                    ("बालकः गृहं गतः।", "The boy went home.")],
                       "exercises": [("Imperfect 3rd person singular of paṭh?", "अपठत्")]},
        "future_tense": {"rule": "Future (लृट्): -स्य- or -इष्य- + present endings: पठिष्यति (will read), गमिष्यति "
                                  "(will go), भविष्यति (will be).",
                         "examples": [("श्वः अहं गमिष्यामि।", "Tomorrow I will go."), ("ते पठिष्यन्ति।", "They will read.")],
                         "exercises": [("Future 3rd person singular of bhū?", "भविष्यति")]},
        "conjuncts": {"rule": "Many joined letters: क्ष, त्र, ज्ञ, द्य (विद्या), द्ध (बुद्धः), श्र, ह्म (ब्रह्म), त्त्व (तत्त्वम्).",
                      "examples": [("ज्ञानम्", "knowledge"), ("बुद्धः", "the Buddha"), ("ब्रह्म", "Brahman")],
                      "exercises": [("Which two letters make ज्ञ?", "ज् + ञ | ज ञ")]},
        "imperative": {"rule": "Imperative (लोट्): पठतु (let him read), पठ (read!), पठत (read! - all of you), पठानि (let "
                                "me read). Politely: भवान् / भवती with the 3rd person: भवान् उपविशतु (please sit, sir).",
                       "examples": [("सत्यं वद।", "Speak the truth."), ("धर्मं चर।", "Practise dharma."),
                                    ("भवान् आगच्छतु।", "Please come, sir.")],
                       "exercises": [("Imperative 2nd person singular of vad?", "वद")]},
        "adverbs": {"rule": "Indeclinable adverbs (अव्यय): अत्र (here), तत्र (there), कुत्र (where), अद्य (today), श्वः "
                             "(tomorrow), ह्यः (yesterday), शनैः (slowly), शीघ्रम् (quickly), सदा (always).",
                    "examples": [("अद्य अवकाशः अस्ति।", "Today is a holiday."), ("शनैः शनैः चल।", "Walk slowly.")],
                    "exercises": [("Sanskrit for 'tomorrow'?", "श्वः")]},
        "conjunctions": {"rule": "च (and - after the words it joins), वा (or), परन्तु / किन्तु (but), यतः (because), अतः "
                                  "(therefore), यदि ... तर्हि (if ... then), इति (closes a quotation).",
                         "examples": [("रामः सीता च वनं गतौ।", "Rama and Sita went to the forest."),
                                      ("यदि पठसि तर्हि जानासि।", "If you study, you know.")],
                         "exercises": [("Sanskrit for 'therefore'?", "अतः")]},
        "interjections": {"rule": "अहो (wonder), हा (sorrow), भोः (hey!), धिक् (shame), साधु (well done).",
                          "examples": [("अहो! सुन्दरं दृश्यम्।", "Oh! A beautiful sight."), ("साधु! साधु!", "Well done!")],
                          "exercises": [("Interjection for praise?", "साधु")]},
        "sentence_types": {"rule": "Statements, questions (with किम् or interrogatives), commands (लोट्), wishes (लोट् or "
                                    "विधिलिङ्) and negatives with न before the verb.",
                           "examples": [("सर्वे भवन्तु सुखिनः।", "May all be happy. (wish)"), ("न गच्छामि।", "I do not go.")],
                           "exercises": [("Word for 'not'?", "न")]},
        "punctuation": {"rule": "Only the daṇḍa । (end of a sentence or half verse) and the double daṇḍa ॥ (end of a "
                                 "verse); the avagraha ऽ marks a lost a after e or o (तेऽपि).",
                        "examples": [("तेऽपि गच्छन्ति।", "They too go. (avagraha)")],
                        "exercises": [("Mark at the end of a verse?", "॥ | double danda")]},
        "synonyms_antonyms": {"rule": "The Amarakośa lists synonyms: जलम् = वारि, अम्बु, नीरम्, तोयम्; सूर्यः = रविः, भानुः, "
                                       "दिवाकरः. Opposites often take अ- / अन्-: सत्यम् - असत्यम्, सुखम् - दुःखम्.",
                              "examples": [("वारि", "water"), ("दिवाकरः", "the sun (maker of day)")],
                              "exercises": [("A synonym of सूर्यः?", "रविः | भानुः | दिवाकरः | आदित्यः | दिनकरः"),
                                            ("Opposite of ज्ञानम्?", "अज्ञानम्")]},
        "letter_writing": {"rule": "Sanskrit letters open with a blessing word (स्वस्ति / श्रीः), the place and date and a "
                                    "respectful address (पूज्यपितृचरणेषु), and close with भवदीयः / भवदीया.",
                           "examples": [("पूज्याः पितृचरणाः, सादरं प्रणामाः।", "Respected father, respectful greetings.")],
                           "exercises": [("A common opening blessing word?", "स्वस्ति | श्रीः")]},
        "voice": {"rule": "Active (कर्तरि): रामः ग्रन्थं पठति। Passive (कर्मणि): रामेण ग्रन्थः पठ्यते - the doer in the "
                           "instrumental, the -य- passive stem, middle endings. Impersonal (भावे): मया सुप्यते.",
                  "examples": [("बालकेन पुस्तकं पठ्यते।", "The book is read by the boy.")],
                  "exercises": [("Passive of 'रामः रावणं हन्ति'?", "रामेण रावणः हन्यते")]},
        "aspect_mood": {"rule": "Moods: indicative (लट्), imperative (लोट्), optative (विधिलिङ्) for 'should / may': नरः "
                                 "सत्यं वदेत् (a person should speak the truth), conditional (लृङ्).",
                        "examples": [("नरः सत्यं वदेत्।", "A person should speak the truth.")],
                        "exercises": [("Optative 3rd person singular of paṭh?", "पठेत्")]},
        "complex_sentences": {"rule": "Relative-correlative pairs: यः ... सः (who ... he), यदा ... तदा (when ... then), "
                                       "यत्र ... तत्र (where ... there), यथा ... तथा (as ... so).",
                              "examples": [("यः परिश्रमं करोति सः सफलः भवति।", "He who works hard succeeds."),
                                           ("यथा राजा तथा प्रजा।", "As the king, so the people.")],
                              "exercises": [("Correlative of यदा?", "तदा")]},
        "sandhi": {"rule": "Vowel, visarga and consonant sandhi are compulsory inside words and compounds and usual "
                            "between words in classical texts. /sandhi joins words and names the rule.",
                   "examples": [("देव + इन्द्रः = देवेन्द्रः", "guṇa sandhi"), ("सदा + एव = सदैव", "vṛddhi sandhi"),
                                ("इति + आदि = इत्यादि", "yaṇ sandhi"), ("रामः + गच्छति = रामो गच्छति", "visarga sandhi")],
                   "exercises": [("Join: महा + ऋषिः", "महर्षिः"), ("Join: सु + आगतम्", "स्वागतम्")]},
        "compounds": {"rule": "Main samāsas: तत्पुरुष (राजपुरुषः - the king's man), कर्मधारय (नीलोत्पलम् - blue lotus), "
                               "द्वन्द्व (रामलक्ष्मणौ), बहुव्रीहि (पीताम्बरः - he whose garment is yellow: Krishna), द्विगु "
                               "(त्रिलोकी - the three worlds), अव्ययीभाव (यथाशक्ति - as far as possible).",
                      "examples": [("यथाशक्ति", "as far as one can"), ("रामलक्ष्मणौ", "Rama and Lakshmana")],
                      "exercises": [("Samāsa of पीताम्बरः meaning Krishna?", "बहुव्रीहि | bahuvrihi")]},
        "affixes": {"rule": "22 upasargas (प्र, परा, अप, सम्, अनु, अव, निस्, दुस्, वि, आ, नि, अधि, अपि, अति, सु, उत्, अभि, "
                             "प्रति, परि, उप ...) change a root's meaning: हरति (takes) → आहरति (brings), विहरति (roams), "
                             "संहरति (destroys). Kṛt and taddhita suffixes make new words (कर्तृ, गुरुत्वम्).",
                    "examples": [("आ + गम् → आगच्छति", "comes"), ("प्र + नम् → प्रणमति", "bows")],
                    "exercises": [("How many upasargas are traditionally counted?", "22 | twenty-two")]},
        "idioms": {"rule": "Subhāṣitas (well-said verses) and sayings: अति सर्वत्र वर्जयेत्, विद्या ददाति विनयम्, सत्यमेव जयते, "
                            "अहिंसा परमो धर्मः.",
                   "examples": [("अति सर्वत्र वर्जयेत्।", "Avoid excess in everything."), ("विद्या ददाति विनयम्।", "Knowledge gives humility.")],
                   "exercises": [("Complete: सत्यमेव ___", "जयते")]},
        "reported_speech": {"rule": "Direct speech is closed with इति: रामः 'अहं गच्छामि' इति अवदत् (Rama said, 'I am going').",
                            "examples": [("सः 'अहं श्रान्तः' इति अवदत्।", "He said, 'I am tired.'")],
                            "exercises": [("Word that closes a quotation?", "इति")]},
        "honorifics": {"rule": "भवान् (m.) / भवती (f.) - 'your honour' - take 3rd person verbs: भवान् कुत्र गच्छति? (Where are "
                                "you going, sir?)",
                       "examples": [("भवती किं पठति?", "What are you reading, madam?")],
                       "exercises": [("Respectful 'you' for a woman?", "भवती")]},
        "agreement": {"rule": "The verb agrees with the subject in person and number; adjectives and participles agree in "
                               "gender, number and case: गतः बालकः, गता बालिका, गतं फलम्.",
                      "examples": [("बालिका गृहं गता।", "The girl went home.")],
                      "exercises": [("Past participle of gam with a feminine subject?", "गता")]},
        "word_order": {"rule": "Word order is free, so it carries emphasis: the first word is stressed; verse orders "
                                "words for metre. Prose prefers SOV.",
                       "examples": [("गच्छति रामः वनम्।", "Rama GOES to the forest. (verb first for emphasis)")],
                       "exercises": [("Usual prose order?", "sov | subject object verb")]},
        "composition": {"rule": "A Sanskrit essay (निबन्धः) uses short sentences, sandhi where natural, and often a "
                                 "subhāṣita at the start or end.",
                        "examples": [("विद्या सर्वधनप्रधानम्।", "Knowledge is the chief of all wealth.")],
                        "exercises": []},
        "sentence_analysis": {"rule": "Traditional analysis (anvaya) rearranges a verse into prose order and names each "
                                       "word's kāraka: कर्ता, कर्म, क्रिया ...",
                              "examples": [("रामः (कर्ता) फलम् (कर्म) खादति (क्रिया)।", "Rama eats fruit.")],
                              "exercises": [("Kāraka of फलम् in 'रामः फलं खादति'?", "कर्म | object | karma")]},
        "causatives": {"rule": "Causative (णिच्): the -अय- stem: पठति → पाठयति (teaches = makes read), गच्छति → गमयति "
                                "(sends), भवति → भावयति.",
                       "examples": [("गुरुः शिष्यं पाठयति।", "The teacher teaches the pupil.")],
                       "exercises": [("Causative of पठति?", "पाठयति")]},
        "participles": {"rule": "कृदन्त: क्त (गतः, gone), क्तवतु (गतवान्, has gone), शतृ (गच्छन्, going), शानच् "
                                 "(वर्धमानः, growing), क्त्वा (गत्वा, having gone), ल्यप् after a prefix (आगत्य, having "
                                 "come), तुमुन् (गन्तुम्, to go).",
                        "examples": [("सः भोजनं कृत्वा गच्छति।", "Having eaten, he goes."), ("अहं पठितुम् इच्छामि।", "I want to read.")],
                        "exercises": [("Absolutive (क्त्वा) of gam?", "गत्वा"), ("Infinitive of paṭh?", "पठितुम्")]},
        "word_formation": {"rule": "Words grow from about 2,000 roots (the Dhātupāṭha) with kṛt suffixes (कृ → कर्तृ, "
                                    "कार्यम्, करणम्) and from nouns with taddhita suffixes (दशरथ → दाशरथिः, 'son of "
                                    "Dasharatha').",
                           "examples": [("दाशरथिः", "son of Dasharatha (Rama)"), ("वासुदेवः", "son of Vasudeva (Krishna)")],
                           "exercises": [("Taddhita word for 'son of Vasudeva'?", "वासुदेवः")]},
        "phonetics": {"rule": "Śikṣā sorts sounds by place: कण्ठ्य (throat: क, अ), तालव्य (palate: च, इ, य, श), मूर्धन्य "
                               "(roof: ट, ऋ, र, ष), दन्त्य (teeth: त, ल, स), ओष्ठ्य (lips: प, उ); and by effort (stops, "
                               "semivowels, sibilants).",
                      "examples": [("तालव्याः - च छ ज झ ञ य श इ", "the palatal sounds")],
                      "exercises": [("Place of articulation of ष?", "मूर्धन्य | retroflex | cerebral")]},
        "metre": {"rule": "Classical metres count syllables (laghu / guru): अनुष्टुभ् (4 × 8, the śloka of the epics), "
                           "इन्द्रवज्रा (11), वसन्ततिलका (14), मन्दाक्रान्ता (17, the Meghadūta), शार्दूलविक्रीडित (19).",
                  "examples": [("धर्मक्षेत्रे कुरुक्षेत्रे समवेता युयुत्सवः।", "On the field of dharma, at Kurukshetra, gathered "
                                                                       "eager for battle ... (Gītā 1.1, anuṣṭubh)")],
                  "exercises": [("Syllables in each quarter of the anuṣṭubh?", "8 | eight"),
                                ("Metre of the Meghadūta?", "मन्दाक्रान्ता | mandakranta")]},
        "figures_of_speech": {"rule": "Alaṅkāras of sound (अनुप्रास, यमक, श्लेष) and of meaning (उपमा: मुखं चन्द्र इव, "
                                       "रूपक, उत्प्रेक्षा, दृष्टान्त, अर्थान्तरन्यास ...).",
                              "examples": [("उपमा कालिदासस्य।", "For similes, Kalidasa (is the master).")],
                              "exercises": [("Alaṅkāra in 'मुखं चन्द्र इव'?", "उपमा | simile | upama")]},
        "rasa": {"rule": "Bharata's Nāṭyaśāstra names 8 rasas (śṛṅgāra, hāsya, karuṇa, raudra, vīra, bhayānaka, bībhatsa, "
                          "adbhuta); śānta was added later (Abhinavagupta). Rasa arises from determinants, consequents "
                          "and passing states (the rasa-sūtra).",
                 "examples": [("विभावानुभावव्यभिचारिसंयोगाद्रसनिष्पत्तिः।", "Rasa arises from the union of determinants, "
                                                                     "consequents and transitory states. (Nāṭyaśāstra 6)")],
                 "exercises": [("Which text first lists the rasas?", "नाट्यशास्त्रम् | natyashastra | natya shastra")]},
        "register": {"rule": "Vedic, epic (looser grammar, 'ārṣa' forms), classical kāvya (dense compounds) and śāstra "
                              "prose (technical, nominal style) are different registers.",
                     "examples": [], "exercises": []},
        "literary_history": {"rule": "Vedic texts (Ṛgveda, Upaniṣads), the epics (Rāmāyaṇa, Mahābhārata), classical kāvya "
                                      "and drama (Kālidāsa, Bhāravi, Māgha, Bāṇabhaṭṭa), śāstra (Arthaśāstra, Nāṭyaśāstra) "
                                      "and modern Sanskrit writing.",
                             "examples": [("अभिज्ञानशाकुन्तलम् - कालिदासः", "Abhijnanashakuntalam by Kalidasa")],
                             "exercises": [("Author of the Meghadūta?", "कालिदासः | kalidasa")]},
        "translation_practice": {"rule": "Keep the case roles: English 'I like the book' is मह्यं पुस्तकं रोचते (the book "
                                          "pleases to me - dative of the person).",
                                 "examples": [("मह्यं पुस्तकं रोचते।", "I like the book.")],
                                 "exercises": [("Case of the person in 'मह्यं रोचते'?", "चतुर्थी | dative")]},
        "dialects": {"rule": "Sanskrit has regional pronunciations (e.g. व as v or b, the reading of ज्ञ) rather than "
                              "dialects; the Prakrits were the spoken sister languages.",
                     "examples": [], "exercises": []},
        "phonology": {"rule": "Vedic has a pitch accent (udātta, anudātta, svarita), lost in Classical Sanskrit; "
                               "syllable weight (laghu / guru) matters for metre; ऌ is rare (कॢप्).",
                      "examples": [], "exercises": [("The raised accent of Vedic?", "उदात्त | udatta")]},
        "morphology": {"rule": "Fusional: one ending carries case, number and gender together (-ena = instrumental "
                                "singular); verbs mark person, number, tense / mood and voice; ten verb classes (gaṇas) "
                                "form present stems differently.",
                       "examples": [], "exercises": [("How many verb classes (gaṇas)?", "10 | ten")]},
        "syntax": {"rule": "Case-driven syntax, free word order, rich participial and compound constructions, the "
                            "absolute constructions (locative absolute: सूर्ये उदिते - when the sun has risen).",
                   "examples": [("सूर्ये उदिते सः अगच्छत्।", "When the sun had risen, he went. (locative absolute)")],
                   "exercises": [("Case of the locative absolute?", "सप्तमी | locative")]},
        "semantics": {"rule": "The śābdabodha tradition (Mīmāṃsā, Nyāya, the grammarians) discusses how sentences "
                               "convey meaning; meaning by abhidhā (literal), lakṣaṇā (figurative) and vyañjanā (suggested).",
                      "examples": [("गङ्गायां घोषः।", "A hamlet on the Ganga (lakṣaṇā: on its bank)")],
                      "exercises": [("Name of the figurative power of words?", "लक्षणा | lakshana")]},
        "historical": {"rule": "Indo-Aryan branch of Indo-European: पितृ ~ Latin pater ~ English father. Vedic → Classical "
                                "Sanskrit (fixed by Pāṇini) → the Prakrits → the modern Indo-Aryan languages.",
                       "examples": [("पितृ ~ pater ~ father", "related words"), ("मातृ ~ mater ~ mother", "related words")],
                       "exercises": [("Latin relative of मातृ?", "mater")]},
        "classical_tradition": {"rule": "Pāṇini's Aṣṭādhyāyī (about 4,000 sūtras in 8 chapters), Kātyāyana's vārttikas and "
                                         "Patañjali's Mahābhāṣya (the three sages); later Bhaṭṭoji Dīkṣita's "
                                         "Siddhāntakaumudī.",
                                "examples": [("वृद्धिरादैच्", "The first sūtra: ā, ai and au are called vṛddhi.")],
                                "exercises": [("Chapters in the Aṣṭādhyāyī?", "8 | eight"),
                                              ("Who wrote the Mahābhāṣya?", "पतञ्जलिः | patanjali")]},
        "script_history": {"rule": "Sanskrit has no script of its own: Brahmi, Grantha, Sharada, Siddham, Nandinagari and "
                                    "others were used; Devanagari became the standard in print in the 19th century.",
                           "examples": [], "exercises": [("Script used for Sanskrit in the Tamil country?", "ग्रन्थ | grantha")]},
        "sociolinguistics": {"rule": "A classical and scheduled language with few mother-tongue speakers (about 25,000 in "
                                      "the 2011 census) but wide study; villages such as Mattur (Karnataka) promote spoken "
                                      "Sanskrit.",
                             "examples": [], "exercises": [("A village known for spoken Sanskrit?", "mattur | मत्तूर")]},
        "typology": {"rule": "Highly inflected, free word order, rich compounding; Indo-European.",
                     "examples": [], "exercises": []},
        "dialectology": {"rule": "Variation is seen between Vedic schools (śākhās) and in epic versus classical usage.",
                         "examples": [], "exercises": []},
        "translation_theory": {"rule": "Sanskrit texts were rendered into most Indian languages (the Rāmāyaṇa by Kamban, "
                                        "Tulsidas, Krittivas ...) as creative retellings rather than literal translations.",
                               "examples": [], "exercises": []},
        "lexicography": {"rule": "Amarakośa (Amarasiṁha), Monier-Williams' Sanskrit-English Dictionary (1899) and Apte's "
                                  "Practical Sanskrit-English Dictionary.",
                         "examples": [], "exercises": [("Author of the Amarakośa?", "अमरसिंहः | amarasimha | amarsingh")]},
    },
}
