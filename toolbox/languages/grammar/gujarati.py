"""
toolbox/languages/grammar/gujarati.py

The Gujarati grammar pack: a Gujarati-specific rule, examples (Gujarati + English meaning) and exercises
(question + answer; "|" separates accepted answers). Topics not listed here show the general explanation.
Romanised lines are made by the script converter.
Sources the content follows: Gujarat State Board Gujarati Vyakaran books, Masica's The Indo-Aryan Languages (1991),
Cardona & Suthar's chapter on Gujarati in The Indo-Aryan Languages (2003). Review status: standard.
"""

PACK = {
    "language": "gujarati",
    "review": "standard",
    "sources": ["Gujarat State Board Gujarati Vyakaran", "C. P. Masica, The Indo-Aryan Languages (1991)",
                "G. Cardona & B. Suthar, 'Gujarati', in Cardona & Jain (eds.), The Indo-Aryan Languages (2003)"],
    "topics": {
        "vowels": {"rule": "Vowels અ આ ઇ ઈ ઉ ઊ ઋ એ ઐ ઓ ઔ. The script has no top line (શિરોરેખા).",
                   "examples": [("આમ", "mango (આ)"), ("ઈશ્વર", "God (ઈ)")],
                   "exercises": [("What does Gujarati script lack compared with Devanagari?", "the top line | headline | shirorekha")]},
        "consonants": {"rule": "The usual consonants plus ળ (retroflex l: કમળ, lotus).",
                       "examples": [("કમળ", "lotus (ળ)"), ("ઘર", "house")],
                       "exercises": [("Letter for the retroflex l?", "ળ")]},
        "numbers": {"rule": "Digits ૦ ૧ ૨ ૩ ૪ ૫ ૬ ૭ ૮ ૯; words: એક, બે, ત્રણ, ચાર, પાંચ, છ, સાત, આઠ, નવ, દસ.",
                    "examples": [("બે પુસ્તકો", "two books")],
                    "exercises": [("Gujarati word for 2?", "બે"), ("Gujarati word for 3?", "ત્રણ")]},
        "gender": {"rule": "Three genders: masculine (છોકરો, boy), feminine (છોકરી, girl), neuter (છોકરું, child; ઘર). "
                            "Adjectives in -ઓ agree: સારો છોકરો, સારી છોકરી, સારું છોકરું.",
                   "examples": [("સારો છોકરો", "a good boy"), ("સારું ઘર", "a good house")],
                   "exercises": [("Neuter form of સારો?", "સારું")]},
        "number_sg_pl": {"rule": "The plural ending -ઓ: છોકરાઓ, છોકરીઓ, પુસ્તકો.",
                         "examples": [("છોકરીઓ રમે છે.", "The girls are playing.")],
                         "exercises": [("Plural of પુસ્તક?", "પુસ્તકો")]},
        "pronouns": {"rule": "હું (I), અમે (we, not you), આપણે (we including you), તું, તમે (you), તે / એ (he, she), "
                              "તેઓ (they).",
                     "examples": [("હું વિદ્યાર્થી છું.", "I am a student."), ("આપણે જઈએ.", "Let's go.")],
                     "exercises": [("Gujarati 'we' that includes the listener?", "આપણે")]},
        "present_tense": {"rule": "હું કરું છું, તું કરે છે, તે કરે છે, અમે કરીએ છીએ, તમે કરો છો, તેઓ કરે છે.",
                          "examples": [("હું ગુજરાતી બોલું છું.", "I speak Gujarati.")],
                          "exercises": [("'You (plural) do'?", "તમે કરો છો | કરો છો")]},
        "past_tense": {"rule": "Perfective forms agree with the subject for intransitive verbs (હું ગયો / ગઈ); with transitive "
                                "verbs the doer takes -એ (મેં, તેણે) and the verb agrees with the object: મેં પત્ર લખ્યો.",
                       "examples": [("મેં પત્ર લખ્યો.", "I wrote a letter."), ("તે ગઈ.", "She went.")],
                       "exercises": [("'I' with -એ (ergative)?", "મેં")]},
        "future_tense": {"rule": "હું કરીશ, તું કરીશ, તે કરશે, અમે કરીશું, તમે કરશો, તેઓ કરશે.",
                         "examples": [("હું કાલે આવીશ.", "I will come tomorrow.")],
                         "exercises": [("'He will do'?", "તે કરશે | કરશે")]},
        "cases": {"rule": "Postpositions: -ને (to, object), -થી (from, by), -નો / -ની / -નું / -ના (of, agreeing), -માં "
                           "(in), -પર (on).",
                  "examples": [("હું ઘરમાં છું.", "I am in the house."), ("રામનું ઘર", "Ram's house")],
                  "exercises": [("'In the house'?", "ઘરમાં")]},
        "simple_sentences": {"rule": "Order SOV with the copula છે; the negative copula is નથી (is not); શું at the start "
                                      "makes a yes/no question.",
                             "examples": [("હું ડૉક્ટર નથી.", "I am not a doctor."), ("શું તમે આવશો?", "Will you come?")],
                             "exercises": [("Gujarati 'is not'?", "નથી")]},
        "everyday_words": {"rule": "કેમ છો? (how are you?), મજામાં (fine), આભાર (thank you), આવજો (goodbye - 'come again').",
                           "examples": [("કેમ છો?", "How are you?"), ("આવજો!", "Goodbye!")],
                           "exercises": [("Gujarati for 'thank you'?", "આભાર")]},
        "imperative": {"rule": "તું: કર; તમે: કરો; the polite future-imperative કરજો (please do).",
                       "examples": [("બેસો.", "Sit down. (plural / polite)")],
                       "exercises": [("Polite request form of કરવું?", "કરજો")]},
        "conjunctions": {"rule": "અને (and), કે / અથવા (or), પણ (but), કારણ કે (because), એટલે (so), જો ... તો (if ... then).",
                         "examples": [("જો વરસાદ આવશે તો અમે ઘરે રહીશું.", "If it rains, we will stay home.")],
                         "exercises": [("Gujarati for 'and'?", "અને")]},
        "honorifics": {"rule": "તમે and the very formal આપ show respect; -જી after names: ગાંધીજી.",
                       "examples": [("આપ ક્યાં જાઓ છો?", "Where are you going? (formal)")],
                       "exercises": []},
        "causatives": {"rule": "Causatives in -આવ-: કરવું → કરાવવું, લખવું → લખાવવું.",
                       "examples": [], "exercises": [("Causative of કરવું?", "કરાવવું")]},
        "idioms": {"rule": "કહેવતો: ઉતાવળે આંબા ન પાકે (mangoes do not ripen in a hurry - be patient).",
                   "examples": [("ઉતાવળે આંબા ન પાકે.", "Mangoes don't ripen in a hurry.")],
                   "exercises": [("Lesson of 'ઉતાવળે આંબા ન પાકે'?", "patience | be patient")]},
        "translation_practice": {"rule": "'I like it' is મને ગમે છે (to me it is pleasing).",
                                 "examples": [("મને ચા ગમે છે.", "I like tea.")], "exercises": []},
        "literary_history": {"rule": "Narsinh Mehta (15th century, 'Vaishnav Jan To'), Premanand, Dayaram; modern: Narmad, "
                                      "Govardhanram Tripathi (સરસ્વતીચંદ્ર), K. M. Munshi, Zaverchand Meghani, Umashankar Joshi "
                                      "(Jnanpith 1967), Pannalal Patel (માનવીની ભવાઈ, Jnanpith 1985).",
                             "examples": [("સરસ્વતીચંદ્ર - ગોવર્ધનરામ ત્રિપાઠી", "Saraswatichandra by Govardhanram Tripathi")],
                             "exercises": [("Poet of 'Vaishnav Jan To'?", "નરસિંહ મહેતા | narsinh mehta")]},
        "script_history": {"rule": "Gujarati script comes from the same family as Devanagari and is written without the top "
                                    "line; it was long used for trade and accounts.",
                           "examples": [], "exercises": []},
        "dialects": {"rule": "Kathiyawadi, Surti and Charotari are well-known varieties; Kachchhi is often counted as a "
                              "separate language.",
                     "examples": [], "exercises": []},
        "sociolinguistics": {"rule": "Official in Gujarat and in Dadra and Nagar Haveli and Daman and Diu; Mahatma Gandhi "
                                      "wrote his autobiography (સત્યના પ્રયોગો) in Gujarati.",
                             "examples": [], "exercises": []},
        "typology": {"rule": "Western Indo-Aryan: three genders, split ergativity, breathy-voiced vowels.",
                     "examples": [], "exercises": []},
    },
}
