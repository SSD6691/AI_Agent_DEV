"""
toolbox/languages/grammar/hindi.py

The Hindi grammar pack: a Hindi-specific rule, examples (Hindi + English meaning) and exercises (question +
answer; "|" separates accepted answers) for the 60 topics of skeleton.py, from primary school to university.

Romanised lines are not stored here: they are made by the script converter when the pack is shown.
Sources the content follows: NCERT Hindi grammar (Vyakaran) books for classes 6-10, Kamta Prasad Guru's
Hindi Vyakaran (1920), the Central Hindi Directorate's standard spelling (Manak Hindi), and general
references on Hindi linguistics. Review status: standard (written carefully; corrections welcome).
"""

PACK = {
    "language": "hindi",
    "review": "standard",
    "sources": ["NCERT Hindi Vyakaran (classes 6-10)", "Kamta Prasad Guru, Hindi Vyakaran (1920)",
                "Central Hindi Directorate, Manak Hindi spelling", "Shapiro, A Primer of Modern Standard Hindi"],
    "topics": {
        "vowels": {"rule": "Hindi has 11 vowel letters: अ आ इ ई उ ऊ ऋ ए ऐ ओ औ. ऋ is used only in Sanskrit words "
                            "(ऋषि). अं and अः are written with signs.",
                   "examples": [("अनार", "pomegranate (अ)"), ("इमली", "tamarind (इ)"), ("उल्लू", "owl (उ)"),
                                ("ऐनक", "spectacles (ऐ)")],
                   "exercises": [("Which vowel begins the word ईख (sugarcane)?", "ई"),
                                 ("How many vowel letters does Hindi have (without अं and अः)?", "11 | eleven")]},
        "consonants": {"rule": "33 basic consonants: five rows of five (क-वर्ग, च-वर्ग, ट-वर्ग, त-वर्ग, प-वर्ग), "
                                "then य र ल व and श ष स ह. Hindi also uses ड़ ढ़ and the joined letters क्ष त्र ज्ञ श्र.",
                       "examples": [("कमल", "lotus"), ("घर", "house"), ("झंडा", "flag"), ("पेड़", "tree (ड़)")],
                       "exercises": [("Which row (वर्ग) does ट belong to?", "ट-वर्ग | ट वर्ग | tavarga"),
                                     ("Write the nasal of the प row.", "म")]},
        "vowel_signs": {"rule": "Every vowel except अ has a sign (मात्रा): ा ि ी ु ू ृ े ै ो ौ. The sign ि is written "
                                 "before the consonant but said after it.",
                        "examples": [("कितना", "how much (क + ि)"), ("माला", "garland (म + ा)"),
                                     ("बूँद", "drop (ब + ू)")],
                        "exercises": [("Add the ई sign to न.", "नी"),
                                      ("Which vowel sign is written before the consonant?", "ि")]},
        "numbers": {"rule": "Digits ० १ २ ३ ४ ५ ६ ७ ८ ९ (Western digits are common too). Every number from 1 to 99 "
                             "has its own word (उन्नीस 19, उनतीस 29, निन्यानवे 99); सौ 100, हज़ार 1,000, लाख 1,00,000, "
                             "करोड़ 1,00,00,000. /numwords writes any number in Hindi words.",
                    "examples": [("तीन किताबें", "three books"), ("पच्चीस", "twenty-five"),
                                 ("एक लाख रुपये", "one lakh rupees (₹1,00,000)")],
                    "exercises": [("Write 49 in Hindi words.", "उनचास"),
                                  ("How many zeros does एक करोड़ have?", "7 | seven")]},
        "nouns": {"rule": "Nouns (संज्ञा) are proper (व्यक्तिवाचक: राम, दिल्ली), common (जातिवाचक: लड़का, नदी) and "
                           "abstract (भाववाचक: प्रेम, बचपन). They have a direct and an oblique form (see Cases).",
                  "examples": [("गंगा एक नदी है।", "The Ganga is a river."), ("बचपन सुंदर होता है।", "Childhood is beautiful.")],
                  "exercises": [("What kind of noun is मिठास (sweetness)?", "भाववाचक | abstract")]},
        "pronouns": {"rule": "मैं (I), तू (you, very close), तुम (you, familiar), आप (you, respectful), यह / वह "
                              "(this / that, he / she), हम (we), ये / वे (these / those, they). Possessives: मेरा, तेरा, "
                              "तुम्हारा, आपका, उसका, हमारा, उनका.",
                     "examples": [("मैं छात्र हूँ।", "I am a student."), ("आप कहाँ रहते हैं?", "Where do you live? (respectful)"),
                                  ("यह मेरा घर है।", "This is my house.")],
                     "exercises": [("Which 'you' is respectful?", "आप"), ("Possessive of हम?", "हमारा")]},
        "gender": {"rule": "Every noun is masculine or feminine (no neuter). Many -आ nouns are masculine (लड़का), many "
                            "-ई nouns feminine (लड़की), with exceptions (पानी m., किताब f.). Adjectives in -आ and verbs agree.",
                   "examples": [("अच्छा लड़का", "a good boy"), ("अच्छी लड़की", "a good girl"),
                                ("पानी ठंडा है।", "The water is cold. (पानी is masculine)")],
                   "exercises": [("Is किताब masculine or feminine?", "feminine | स्त्रीलिंग | f"),
                                 ("Feminine of घोड़ा (horse)?", "घोड़ी")]},
        "number_sg_pl": {"rule": "Masculine -आ nouns change -आ to -ए (लड़का → लड़के); other masculine nouns do not change "
                                  "(घर → घर). Feminine -ई nouns take -इयाँ (लड़की → लड़कियाँ), other feminine nouns -एँ "
                                  "(किताब → किताबें). /decline shows every form.",
                         "examples": [("दो लड़के", "two boys"), ("तीन लड़कियाँ", "three girls"), ("चार किताबें", "four books")],
                         "exercises": [("Plural of कमरा (room)?", "कमरे"), ("Plural of रात (night)?", "रातें"),
                                       ("Plural of नदी?", "नदियाँ")]},
        "present_tense": {"rule": "Present habitual: stem + ता / ती / ते + है / हैं / हूँ / हो. Present continuous: "
                                   "stem + रहा / रही / रहे + the same auxiliary. /conjugate shows every form.",
                          "examples": [("मैं रोज़ पढ़ता हूँ।", "I study every day."), ("वह गाना गा रही है।", "She is singing a song."),
                                       ("हम हिंदी बोलते हैं।", "We speak Hindi.")],
                          "exercises": [("Complete for a girl: मैं स्कूल जा___ हूँ।", "ती"),
                                        ("Fill in: तुम क्या कर रहे ___?", "हो")]},
        "adjectives": {"rule": "Adjectives in -आ agree with the noun: अच्छा लड़का, अच्छी लड़की, अच्छे लड़के. Others do not "
                                "change: सुंदर लड़का, सुंदर लड़की. Comparison uses से (राम श्याम से लंबा है), the superlative "
                                "सबसे (सबसे लंबा).",
                       "examples": [("बड़ा घर", "a big house"), ("बड़ी गाड़ी", "a big car"),
                                    ("यह सबसे ऊँचा पहाड़ है।", "This is the highest mountain.")],
                       "exercises": [("Correct form: (काला) बिल्ली", "काली बिल्ली | काली"),
                                     ("Say 'taller than Ravi': रवि ___ लंबा", "से")]},
        "simple_sentences": {"rule": "Order: subject - object - verb. Yes/no questions start with क्या; question words "
                                      "(कौन, क्या, कहाँ, कब, क्यों, कैसे) usually come before the verb. नहीं comes before the verb.",
                             "examples": [("राम फल खाता है।", "Ram eats fruit."), ("क्या तुम चाय पीते हो?", "Do you drink tea?"),
                                          ("मैं आज नहीं आऊँगा।", "I will not come today.")],
                             "exercises": [("Make it a yes/no question: वह पढ़ता है।", "क्या वह पढ़ता है? | क्या वह पढ़ता है"),
                                           ("Hindi word for 'not' used before the verb?", "नहीं")]},
        "everyday_words": {"rule": "Greetings: नमस्ते / नमस्कार; thanks: धन्यवाद / शुक्रिया; days: सोमवार ... रविवार; colours: "
                                    "लाल, नीला, हरा, पीला, सफ़ेद, काला; family: माँ, पिता, भाई, बहन.",
                           "examples": [("नमस्ते, आप कैसे हैं?", "Hello, how are you?"), ("आज सोमवार है।", "Today is Monday."),
                                        ("आसमान नीला है।", "The sky is blue.")],
                           "exercises": [("Hindi word for 'thank you'?", "धन्यवाद | शुक्रिया"),
                                         ("The day after रविवार?", "सोमवार")]},
        "cases": {"rule": "Postpositions follow the noun in its oblique form: ने (agent, past), को (to / object), से "
                           "(with, from, by), का / की / के (of), में (in), पर (on), तक (up to), के लिए (for).",
                  "examples": [("लड़के ने खाना खाया।", "The boy ate the food."), ("मैं कलम से लिखता हूँ।", "I write with a pen."),
                               ("मेज़ पर किताब है।", "There is a book on the table."), ("राम का घर", "Ram's house")],
                  "exercises": [("Fill in (in): मैं दिल्ली ___ रहता हूँ।", "में"), ("Oblique of लड़का before में?", "लड़के")]},
        "past_tense": {"rule": "The simple past uses the perfect participle (गया, आया, पढ़ा). Intransitive verbs agree "
                                "with the subject (लड़की गई). With transitive verbs the subject takes ने and the verb agrees "
                                "with the object (मैंने रोटी खाई - रोटी is feminine). Irregular: करना → किया, जाना → गया, "
                                "लेना → लिया, देना → दिया, होना → हुआ.",
                       "examples": [("वह कल आया।", "He came yesterday."), ("सीता ने पत्र लिखा।", "Sita wrote a letter."),
                                    ("हमने फ़िल्म देखी।", "We watched a film.")],
                       "exercises": [("Past of जाना for a girl: वह बाज़ार ___।", "गई"), ("Fill in: मैं___ खाना खाया।", "ने")]},
        "future_tense": {"rule": "Stem + ऊँगा / ऊँगी (मैं), एगा / एगी (तू, वह), ओगे / ओगी (तुम), एँगे / एँगी (आप, हम, वे); "
                                  "after a consonant they become signs: करूँगा, करेंगे. Irregular: देना → दूँगा, लेना → लूँगा.",
                         "examples": [("मैं कल आऊँगा।", "I will come tomorrow."), ("वे खेलेंगे।", "They will play."),
                                      ("तुम क्या करोगी?", "What will you do? (to a girl)")],
                         "exercises": [("Future of पढ़ना for हम (masculine)?", "पढ़ेंगे"),
                                       ("Future of देना for मैं (masculine)?", "दूँगा")]},
        "conjuncts": {"rule": "A consonant without a vowel takes its half form before the next (क्य, स्त). Special joined "
                               "letters: क्ष, त्र, ज्ञ, श्र. र before a consonant becomes a hook on top (धर्म); after a "
                               "consonant a stroke below (प्र, ट्र).",
                      "examples": [("विद्यालय", "school"), ("धर्म", "duty, religion (र्म)"), ("प्रेम", "love (प्र)"),
                                   ("क्षमा", "forgiveness (क्ष)")],
                      "exercises": [("Which two sounds make क्ष?", "क् + ष | क ष | k ṣ"), ("Write त् + र", "त्र")]},
        "imperative": {"rule": "तू: the stem (बैठ!); तुम: stem + ओ (बैठो); आप: stem + इए (बैठिए). Irregular polite forms: "
                                "कीजिए, दीजिए, लीजिए, पीजिए. Negative commands use मत or न.",
                       "examples": [("कृपया बैठिए।", "Please sit down."), ("पानी पियो।", "Drink water."),
                                    ("शोर मत करो।", "Don't make noise.")],
                       "exercises": [("Polite (आप) form of करना?", "कीजिए"), ("Familiar (तुम) form of आना?", "आओ")]},
        "adverbs": {"rule": "Adverbs (क्रियाविशेषण) of time (आज, कल, अभी), place (यहाँ, वहाँ, ऊपर), manner (धीरे, जल्दी, "
                             "ध्यान से) and quantity (बहुत, थोड़ा).",
                    "examples": [("वह धीरे-धीरे चलता है।", "He walks slowly."), ("मैं अभी आता हूँ।", "I'm coming right now."),
                                 ("यहाँ आओ।", "Come here.")],
                    "exercises": [("Is अभी an adverb of time, place or manner?", "time | काल | कालवाचक")]},
        "conjunctions": {"rule": "और (and), या (or), लेकिन / पर / परंतु (but), क्योंकि (because), इसलिए (so), "
                                  "अगर / यदि ... तो (if ... then), कि (that).",
                         "examples": [("राम और श्याम भाई हैं।", "Ram and Shyam are brothers."),
                                      ("मैं नहीं आया क्योंकि मैं बीमार था।", "I did not come because I was ill."),
                                      ("अगर बारिश हुई तो हम घर रहेंगे।", "If it rains, we will stay home.")],
                         "exercises": [("Hindi for 'because'?", "क्योंकि"), ("Complete: अगर तुम पढ़ोगे ___ पास होगे।", "तो")]},
        "interjections": {"rule": "अरे!, वाह!, अहा!, हाय!, शाबाश!, छी! - followed by an exclamation mark.",
                          "examples": [("वाह! कितना सुंदर दृश्य है!", "Wow! What a beautiful sight!"),
                                       ("शाबाश! तुमने अच्छा किया।", "Well done! You did well.")],
                          "exercises": [("Which interjection praises someone?", "शाबाश")]},
        "sentence_types": {"rule": "Statement (विधानवाचक), negative (निषेधवाचक), question (प्रश्नवाचक), command "
                                    "(आज्ञावाचक), wish (इच्छावाचक), exclamation (विस्मयादिबोधक), condition (संकेतवाचक) and "
                                    "doubt (संदेहवाचक, with शायद).",
                           "examples": [("शायद वह आज आए।", "Perhaps he will come today. (doubt)"),
                                        ("भगवान तुम्हें सुखी रखे!", "May God keep you happy! (wish)")],
                           "exercises": [("Type of sentence: क्या तुमने खाना खाया?", "प्रश्नवाचक | question")]},
        "punctuation": {"rule": "The full stop is the पूर्ण विराम (।); also the comma (अल्प विराम), question mark, "
                                 "exclamation mark, quotation marks and the hyphen (योजक चिह्न) as in धीरे-धीरे.",
                        "examples": [("मैं घर जा रहा हूँ।", "I am going home."), ("माँ ने कहा, \"जल्दी आओ।\"", "Mother said, \"Come quickly.\"")],
                        "exercises": [("Name of the Hindi full stop?", "पूर्ण विराम | purn viram")]},
        "synonyms_antonyms": {"rule": "पर्यायवाची (synonyms): पानी - जल, नीर; सूर्य - सूरज, रवि, दिनकर. विलोम (opposites): "
                                       "दिन - रात, सुख - दुख, अमीर - ग़रीब, आना - जाना.",
                              "examples": [("जल ही जीवन है।", "Water is life."),
                                           ("सुख और दुख जीवन के भाग हैं।", "Joy and sorrow are parts of life.")],
                              "exercises": [("Opposite of सच?", "झूठ"), ("A synonym of सूर्य?", "सूरज | रवि | दिनकर | भानु")]},
        "letter_writing": {"rule": "Informal letter: place and date, प्रिय ... / पूज्य पिताजी, greeting (सप्रेम नमस्ते), "
                                    "body, closing (तुम्हारा / आपका ...). Formal letter: सेवा में, the addressee, विषय "
                                    "(subject), महोदय / महोदया, body, भवदीय / भवदीया and the name.",
                           "examples": [("पूज्य पिताजी, सादर प्रणाम।", "Respected father, respectful greetings."),
                                        ("विषय: अवकाश हेतु प्रार्थना-पत्र", "Subject: application for leave")],
                           "exercises": [("Formal closing in a letter to an officer?", "भवदीय | भवदीया")]},
        "voice": {"rule": "Active (कर्तृवाच्य): राम पत्र लिखता है। Passive (कर्मवाच्य): past participle + जाना, the doer "
                           "with द्वारा or से: पत्र राम द्वारा लिखा गया। Impersonal (भाववाच्य), often for ability: "
                           "मुझसे चला नहीं जाता।",
                  "examples": [("यह पुल 1950 में बनाया गया।", "This bridge was built in 1950."),
                               ("मुझसे बैठा नहीं जाता।", "I cannot sit any longer.")],
                  "exercises": [("Passive of: सरकार ने स्कूल खोला।", "सरकार द्वारा स्कूल खोला गया। | सरकार द्वारा स्कूल खोला गया")]},
        "aspect_mood": {"rule": "Aspect: perfective (गया), habitual (जाता है), progressive (जा रहा है). Mood: "
                                 "subjunctive for wishes and possibility (शायद वह आए), presumptive (वह घर पर होगा - he must "
                                 "be at home), conditional (अगर वह आता तो ...).",
                        "examples": [("वह घर पर होगा।", "He must be at home."), ("काश मैं पक्षी होता!", "If only I were a bird!")],
                        "exercises": [("Mood of: अगर तुम आते तो अच्छा होता।", "conditional | संकेतार्थ")]},
        "complex_sentences": {"rule": "Compound (संयुक्त वाक्य): main clauses joined by और, पर, या. Complex (मिश्र वाक्य): "
                                       "a main and a dependent clause, often with relative-correlative pairs: जो ... वह, "
                                       "जब ... तब, जहाँ ... वहाँ, जैसा ... वैसा.",
                              "examples": [("जो मेहनत करता है, वह सफल होता है।", "He who works hard succeeds."),
                                           ("जब बारिश रुकी, तब हम निकले।", "When the rain stopped, we set out.")],
                              "exercises": [("Correlative of जहाँ?", "वहाँ"),
                                            ("Is 'मैं आया और वह गया' compound or complex?", "compound | संयुक्त")]},
        "sandhi": {"rule": "Hindi keeps Sanskrit sandhi in Sanskrit words: vowel sandhi (विद्या + आलय = विद्यालय, सूर्य + "
                            "उदय = सूर्योदय), consonant sandhi (जगत् + ईश = जगदीश), visarga sandhi (मनः + रथ = मनोरथ).",
                   "examples": [("हिम + आलय = हिमालय", "Himalaya (dīrgha sandhi)"), ("महा + उत्सव = महोत्सव", "great festival (guṇa sandhi)"),
                                ("सत् + जन = सज्जन", "a good person (consonant sandhi)")],
                   "exercises": [("Join: देव + इंद्र", "देवेंद्र | देवेन्द्र"), ("Split: पुस्तकालय", "पुस्तक + आलय")]},
        "compounds": {"rule": "समास: तत्पुरुष (राजपुत्र - son of a king), कर्मधारय (नीलकमल - blue lotus), द्वंद्व (माता-पिता), "
                               "बहुव्रीहि (दशानन - the ten-headed one: Ravana), द्विगु (चौराहा - crossroads), "
                               "अव्ययीभाव (प्रतिदिन - every day).",
                      "examples": [("माता-पिता", "parents (dvandva)"), ("चौराहा", "crossroads (dvigu)"), ("प्रतिदिन", "every day (avyayībhāva)")],
                      "exercises": [("Which samāsa is नीलकंठ when it means Shiva?", "बहुव्रीहि | bahuvrihi"),
                                    ("Expand राजमहल.", "राजा का महल")]},
        "affixes": {"rule": "उपसर्ग (prefixes): अ- (असफल), सु- (सुगंध), प्र- (प्रगति), अन- (अनपढ़), बे- (बेईमान). प्रत्यय "
                             "(suffixes): -ता (सुंदरता), -पन (बचपन), -वाला (दूधवाला), -इक (धार्मिक), -आई (पढ़ाई).",
                    "examples": [("अ + सफल = असफल", "unsuccessful"), ("मीठा → मिठास", "sweetness"), ("दूध + वाला = दूधवाला", "milkman")],
                    "exercises": [("Prefix in अनपढ़?", "अन"), ("Make an abstract noun from बच्चा.", "बचपन")]},
        "idioms": {"rule": "मुहावरे are phrases: आँख का तारा (very dear), नौ दो ग्यारह होना (to run away), दाल में काला होना "
                            "(something is fishy). लोकोक्तियाँ are proverbs: नाच न जाने आँगन टेढ़ा (a bad workman blames his "
                            "tools), जैसी करनी वैसी भरनी (as you sow, so shall you reap).",
                   "examples": [("चोर पुलिस को देखकर नौ दो ग्यारह हो गया।", "Seeing the police, the thief ran away."),
                                ("वह अपनी माँ की आँखों का तारा है।", "He is the apple of his mother's eye.")],
                   "exercises": [("Meaning of 'दाल में काला होना'?", "something is fishy | something suspicious | something wrong"),
                                 ("Complete: जैसी करनी ___", "वैसी भरनी")]},
        "reported_speech": {"rule": "Hindi usually keeps the speaker's words after कि: उसने कहा कि मैं आऊँगा (literally 'he "
                                     "said that I will come'). In careful writing the pronoun can change: उसने कहा कि वह आएगा।",
                            "examples": [("राम ने कहा, \"मैं थका हूँ।\"", "Ram said, \"I am tired.\""),
                                         ("राम ने कहा कि वह थका है।", "Ram said that he was tired.")],
                            "exercises": [("Which word introduces reported speech?", "कि")]},
        "honorifics": {"rule": "Respect: आप with plural verbs (आप कहाँ जा रहे हैं?), जी after names and words (गांधी जी, "
                                "हाँ जी), plural forms for respected people (पिताजी आए हैं) and polite imperatives (बैठिए).",
                       "examples": [("गुरु जी पढ़ा रहे हैं।", "The teacher is teaching. (respectful)"),
                                    ("आप चाय लेंगे?", "Will you have tea? (respectful)")],
                       "exercises": [("Make polite: बैठो", "बैठिए")]},
        "agreement": {"rule": "The verb agrees with the subject in gender and number - unless the subject has ने or को; "
                               "then it agrees with the object, or stays masculine singular. Adjectives in -आ agree "
                               "with their noun.",
                      "examples": [("लड़कियाँ खेल रही हैं।", "The girls are playing."),
                                   ("राम ने किताबें पढ़ीं।", "Ram read the books. (agrees with किताबें)"),
                                   ("सीता ने राम को देखा।", "Sita saw Ram. (को: masculine singular by default)")],
                      "exercises": [("Correct verb: लड़कों ने रोटी (खाया / खाई)?", "खाई")]},
        "word_order": {"rule": "The basic order is SOV, and particles move the focus: ही (only, indeed), भी (also), तो "
                                "(as for). मैं ही गया (only I went), मैं भी गया (I went too).",
                       "examples": [("मैं भी आऊँगा।", "I too will come."), ("वह तो आया ही नहीं।", "As for him, he didn't come at all.")],
                       "exercises": [("Which particle means 'also'?", "भी")]},
        "composition": {"rule": "A निबंध has an introduction (भूमिका / प्रस्तावना), a body (विस्तार) and a conclusion "
                                 "(उपसंहार), one idea per paragraph, in formal vocabulary.",
                        "examples": [("पर्यावरण हमारे जीवन का आधार है।", "The environment is the basis of our life.")],
                        "exercises": [("Hindi word for the conclusion of an essay?", "उपसंहार")]},
        "sentence_analysis": {"rule": "वाक्य विश्लेषण splits a sentence into the subject part (उद्देश्य) and the predicate "
                                       "part (विधेय), then their extensions: मेरा छोटा भाई (उद्देश्य) रोज़ स्कूल जाता है (विधेय).",
                              "examples": [("मेरा छोटा भाई रोज़ स्कूल जाता है।", "My younger brother goes to school every day.")],
                              "exercises": [("Subject part of 'मेहनती छात्र सफल होते हैं।'", "मेहनती छात्र")]},
        "causatives": {"rule": "Verbs form two causatives: करना → कराना → करवाना; पढ़ना → पढ़ाना → पढ़वाना; बनना → बनाना "
                                "→ बनवाना; खाना → खिलाना → खिलवाना.",
                       "examples": [("शिक्षक बच्चों को पढ़ाते हैं।", "The teacher teaches the children."),
                                    ("मैंने दर्ज़ी से कुर्ता सिलवाया।", "I had a kurta stitched by the tailor.")],
                       "exercises": [("First causative of सोना (to sleep)?", "सुलाना"), ("Second causative of लिखना?", "लिखवाना")]},
        "participles": {"rule": "कृदंत: present participle (बहता पानी - flowing water), past participle (टूटा खिलौना - a "
                                 "broken toy), conjunctive participle with -कर (खाकर, having eaten), infinitive as a noun "
                                 "(तैरना अच्छा है - swimming is good).",
                        "examples": [("वह खाना खाकर सो गया।", "Having eaten, he went to sleep."), ("दौड़ता घोड़ा", "a running horse")],
                        "exercises": [("Conjunctive participle of देखना?", "देखकर")]},
        "word_formation": {"rule": "Hindi words are तत्सम (Sanskrit, unchanged: सूर्य, अग्नि), तद्भव (changed from Sanskrit: "
                                    "सूरज, आग), देशज (native: पगड़ी, लोटा) and विदेशी (borrowed: किताब from Arabic, स्कूल from "
                                    "English).",
                           "examples": [("अग्नि → आग", "fire (tatsama → tadbhava)"), ("हस्त → हाथ", "hand"), ("कर्म → काम", "work")],
                           "exercises": [("Tadbhava of दुग्ध (milk)?", "दूध"), ("Is किताब tatsama or videshi?", "विदेशी | videshi | foreign")]},
        "phonetics": {"rule": "Hindi contrasts aspiration (कल / खल), voicing (काल / गाल), dental and retroflex (तल / टल) "
                               "and has nasal vowels (हाँ). ड़ and ढ़ are flaps; the final अ is usually silent (कमल = kamal).",
                      "examples": [("कल - खल", "yesterday - wicked (aspiration)"), ("ताल - टाल", "rhythm - postpone (dental / retroflex)")],
                      "exercises": [("What is the difference between पल and फल?", "aspiration | p vs ph | महाप्राण")]},
        "metre": {"rule": "Hindi verse uses मात्रिक छंद (short syllable = 1 mātrā, long = 2): दोहा (13 + 11 mātrās in each "
                           "half), चौपाई (16 mātrās per quarter), सोरठा (11 + 13); and वर्णिक छंद counted in syllables.",
                  "examples": [("बुरा जो देखन मैं चला, बुरा न मिलिया कोय।", "I went looking for the bad, I found no one bad. (Kabir, a dohā)"),
                               ("जय हनुमान ज्ञान गुन सागर।", "Victory to Hanuman, ocean of wisdom and virtue. (Tulsidas, a caupāī)")],
                  "exercises": [("How many mātrās in each half of a दोहा?", "24 | 13 + 11 | 13+11")]},
        "figures_of_speech": {"rule": "शब्दालंकार: अनुप्रास (alliteration), यमक (one word, two meanings), श्लेष (pun). "
                                       "अर्थालंकार: उपमा (simile, with सा / जैसा: चाँद-सा मुख), रूपक (metaphor: चरण-कमल), "
                                       "उत्प्रेक्षा (fancy, with मानो), अतिशयोक्ति (hyperbole).",
                              "examples": [("चारु चंद्र की चंचल किरणें", "The lovely moon's playful rays (anuprāsa)"),
                                           ("पीपर पात सरिस मन डोला", "The mind trembled like a peepal leaf (upamā)")],
                              "exercises": [("Alaṅkāra of 'मुख चंद्रमा है' (the face is the moon)?", "रूपक | metaphor | rupak")]},
        "rasa": {"rule": "Nine rasas (with वात्सल्य and भक्ति often added): शृंगार, हास्य, करुण, रौद्र, वीर, भयानक, वीभत्स, "
                          "अद्भुत, शांत. Each grows from a lasting emotion (स्थायी भाव): शृंगार from रति, करुण from शोक, वीर "
                          "from उत्साह.",
                 "examples": [("मैया मोरी मैं नहिं माखन खायो।", "Mother, I did not eat the butter. (Surdas - vātsalya rasa)")],
                 "exercises": [("Lasting emotion (sthāyī bhāva) of वीर rasa?", "उत्साह")]},
        "register": {"rule": "Formal Hindi prefers Sanskrit words (आरंभ, धन्यवाद, प्रयोग); everyday Hindustani uses common "
                              "and Persian-origin words (शुरू, शुक्रिया, इस्तेमाल).",
                     "examples": [("कृपया आरंभ कीजिए।", "Please begin. (formal)"), ("ज़रा शुरू करो।", "Go on, start. (casual)")],
                     "exercises": [("Casual word for धन्यवाद?", "शुक्रिया | थैंक यू")]},
        "literary_history": {"rule": "Four periods (Ramchandra Shukla): आदिकाल (c. 1000-1350), भक्तिकाल (1350-1650: Kabir, "
                                      "Surdas, Tulsidas, Mirabai), रीतिकाल (1650-1850: Bihari), आधुनिक काल (from 1850: "
                                      "Bharatendu, Premchand, Prasad, Nirala, Mahadevi Varma).",
                             "examples": [("रामचरितमानस - तुलसीदास", "the Ramcharitmanas by Tulsidas (16th century)"),
                                          ("गोदान - प्रेमचंद", "Godaan by Premchand (1936)")],
                             "exercises": [("Period of Kabir and Tulsidas?", "भक्तिकाल | bhakti | bhaktikal")]},
        "translation_practice": {"rule": "Translate the meaning: 'I am feeling cold' is मुझे ठंड लग रही है (the experiencer "
                                          "takes को / मुझे), not a word-for-word sentence.",
                                 "examples": [("मुझे भूख लगी है।", "I am hungry."), ("उसे हिंदी आती है।", "He / she knows Hindi.")],
                                 "exercises": [("Natural Hindi for 'I like tea'.", "मुझे चाय पसंद है | मुझे चाय पसंद है।")]},
        "dialects": {"rule": "The Hindi belt has many varieties: खड़ी बोली (base of standard Hindi), ब्रज, अवधी (language of "
                              "the Ramcharitmanas), भोजपुरी, बुंदेली, हरियाणवी, छत्तीसगढ़ी. Maithili, once grouped with them, is "
                              "now a separate scheduled language.",
                     "examples": [("अवधी - रामचरितमानस", "Awadhi"), ("ब्रज - सूरसागर", "Braj (Surdas)")],
                     "exercises": [("Which variety is the base of standard Hindi?", "खड़ी बोली | khari boli")]},
        "phonology": {"rule": "About 11 vowels with nasal counterparts and a four-way stop contrast (p pʰ b bʱ); schwa "
                               "deletion (कमला = kamlā); Persian sounds (क़ ख़ ग़ ज़ फ़) partly merge in everyday speech.",
                      "examples": [("कमला", "kamlā (schwa deletion)"), ("ज़रूर / जरूर", "z often becomes j in casual speech")],
                      "exercises": [("Romanise कमला with schwa deletion.", "kamlā | kamla")]},
        "morphology": {"rule": "Verbs are built from stem + aspect participle + auxiliary (पढ़ + ता + है); light verbs "
                                "(compound verbs) add nuance: खा लेना, बैठ जाना, लिख देना.",
                       "examples": [("वह खाना खा चुका है।", "He has already eaten."), ("बैठ जाइए।", "Please sit down. (compound verb)")],
                       "exercises": [("Light verb in 'सो गया'?", "जाना | गया")]},
        "syntax": {"rule": "Head-final (SOV, postpositions, relative-correlative clauses), split ergativity (ने only with "
                            "transitive verbs in the perfective), dative subjects for experience (मुझे बुखार है).",
                   "examples": [("मुझे यह गाना पसंद है।", "I like this song. (dative subject)"),
                                ("राम ने सीता को देखा।", "Ram saw Sita. (ergative + object marker)")],
                   "exercises": [("Case of the experiencer in 'मुझे डर लगता है'?", "dative | को")]},
        "semantics": {"rule": "Politeness is grammatical (तू / तुम / आप); echo words generalise (चाय-वाय 'tea and such'); "
                               "repetition intensifies or distributes (धीरे-धीरे, घर-घर).",
                      "examples": [("चाय-वाय पी लीजिए।", "Have some tea or something."), ("घर-घर में दीये जले।", "Lamps were lit in every house.")],
                      "exercises": [("Meaning of 'पानी-वानी'?", "water and such | water etc | water and so on")]},
        "historical": {"rule": "Sanskrit → Prakrit (Shauraseni) → Apabhraṁśa → Old Hindi (c. 1000) → Khadi Boli, "
                                "standardised in Devanagari in the 19th century. Hindi and Urdu share their grammar and "
                                "core words (Hindustani).",
                       "examples": [("कर्म → कम्म → काम", "work (Sanskrit → Prakrit → Hindi)"), ("सप्त → सत्त → सात", "seven")],
                       "exercises": [("Prakrit traditionally behind Hindi?", "शौरसेनी | shauraseni")]},
        "classical_tradition": {"rule": "Hindi grammar uses Pāṇini's categories; the first major modern grammar is Kamta "
                                         "Prasad Guru's हिंदी व्याकरण (1920); the Central Hindi Directorate standardised "
                                         "spelling (मानक हिंदी).",
                                "examples": [("कामताप्रसाद गुरु - हिंदी व्याकरण", "Kamta Prasad Guru, Hindi Vyakaran (1920)")],
                                "exercises": [("Who wrote the first major modern Hindi grammar?", "कामताप्रसाद गुरु | kamta prasad guru")]},
        "script_history": {"rule": "Devanagari grew from Brahmi through the Gupta and Nagari scripts (by about the 10th "
                                    "century). Standard spelling now prefers the anusvāra for nasals (हिंदी) and a dot (nuqta) "
                                    "for Persian sounds (ज़).",
                           "examples": [("हिन्दी / हिंदी", "two accepted spellings")],
                           "exercises": [("Ancient script behind Devanagari?", "ब्राह्मी | brahmi")]},
        "sociolinguistics": {"rule": "Hindi in Devanagari is an official language of the Union (Article 343) and of several "
                                      "states; Hindi-English mixing (Hinglish) is common in cities; Hindi and Urdu are one "
                                      "spoken language with two literary standards and scripts.",
                             "examples": [("मैं office जा रहा हूँ।", "I am going to the office. (code-mixing)")],
                             "exercises": [("Article of the Constitution on the official language of the Union?", "343")]},
        "typology": {"rule": "Indo-Aryan (Indo-European family) with the South Asian features: retroflex sounds, SOV, "
                              "compound verbs, echo words, dative subjects.",
                     "examples": [("बैठ जाओ", "sit down (compound verb)")],
                     "exercises": [("Language family of Hindi?", "indo-aryan | indo-european | इंडो-आर्यन")]},
        "dialectology": {"rule": "Grierson's Linguistic Survey of India (1903-1928) first mapped the Hindi belt: Western "
                                  "Hindi (Khadi Boli, Braj, Bundeli, Haryanvi, Kannauji) and Eastern Hindi (Awadhi, Bagheli, "
                                  "Chhattisgarhi).",
                         "examples": [],
                         "exercises": [("Who led the Linguistic Survey of India?", "grierson | george grierson | ग्रियर्सन")]},
        "translation_theory": {"rule": "Retelling as translation (Tulsidas's Ramcharitmanas from Valmiki), 19th-century "
                                        "translations from Bengali and English, and modern ideas of equivalence and "
                                        "transcreation taught in Hindi translation courses.",
                               "examples": [], "exercises": []},
        "lexicography": {"rule": "Hindi Shabdsagar (Nagari Pracharini Sabha, 1916-1928), Brihat Hindi Kosh and the "
                                  "Government of India's e-Mahashabdkosh.",
                         "examples": [],
                         "exercises": [("Institution that produced the Hindi Shabdsagar?", "नागरी प्रचारिणी सभा | nagari pracharini sabha")]},
    },
}
