"""
toolbox/languages/grammar/telugu.py

The Telugu grammar pack: a Telugu-specific rule, examples (Telugu + English meaning) and exercises (question +
answer; "|" separates accepted answers). Topics not listed here show the general explanation. Numbers in words
come from dravidian_tools.py. Romanised lines are made by the script converter.
Sources the content follows: Andhra Pradesh / Telangana board Telugu Vyakaranam books, Paravastu Chinnaya Suri's
Bala Vyakaranam (19th century), Krishnamurti & Gwynn's A Grammar of Modern Telugu (1985). Review status: standard.
"""

PACK = {
    "language": "telugu",
    "review": "standard",
    "sources": ["AP / Telangana board Telugu Vyakaranam", "Paravastu Chinnaya Suri, Bala Vyakaranam",
                "Bh. Krishnamurti & J. P. L. Gwynn, A Grammar of Modern Telugu (1985)"],
    "topics": {
        "vowels": {"rule": "Vowels అ ఆ ఇ ఈ ఉ ఊ ఋ ఎ ఏ ఐ ఒ ఓ ఔ, with short and long e and o. Telugu words usually end in a "
                            "vowel.",
                   "examples": [("అమ్మ", "mother (అ)"), ("ఇల్లు", "house (ఇ)")],
                   "exercises": [("Long form of ఎ?", "ఏ")]},
        "consonants": {"rule": "The Sanskrit-order consonants plus ళ (retroflex l); letters have the typical rounded 'tick' "
                                "(తలకట్టు).",
                       "examples": [("తెలుగు", "Telugu"), ("పళ్ళు", "fruits / teeth (ళ)")],
                       "exercises": [("Letter for the retroflex l?", "ళ")]},
        "numbers": {"rule": "Words: ఒకటి, రెండు, మూడు, నాలుగు, ఐదు, ఆరు, ఏడు, ఎనిమిది, తొమ్మిది, పది; tens and units are "
                             "separate words (ఇరవై ఒకటి). /numwords writes any number in Telugu.",
                    "examples": [("ఇరవై ఒకటి", "twenty-one"), ("రెండు వందల యాభై", "two hundred and fifty")],
                    "exercises": [("Telugu word for 10?", "పది"), ("Telugu for 20?", "ఇరవై")]},
        "pronouns": {"rule": "నేను (I), మేము (we - not you), మనం (we - including you), నువ్వు (you), మీరు (you - respectful / "
                              "plural), అతను / వాడు (he), ఆమె / ఆవిడ (she), అది (it), వాళ్ళు / వారు (they).",
                     "examples": [("మనం వెళ్దాం.", "Let's go. (including you)"), ("మీరు ఎలా ఉన్నారు?", "How are you?")],
                     "exercises": [("Telugu 'we' that includes the listener?", "మనం")]},
        "gender": {"rule": "Masculine versus non-masculine: in the singular, women share the verb form of things (ఆమె వచ్చింది "
                            "- she came, అది వచ్చింది - it came); men take వచ్చాడు.",
                   "examples": [("అతను వచ్చాడు.", "He came."), ("ఆమె వచ్చింది.", "She came.")],
                   "exercises": [("Verb ending for 'he came'?", "వచ్చాడు")]},
        "number_sg_pl": {"rule": "Plural -లు: పుస్తకం → పుస్తకాలు, ఇల్లు → ఇళ్ళు, పిల్ల → పిల్లలు.",
                         "examples": [("రెండు పుస్తకాలు", "two books")],
                         "exercises": [("Plural of పుస్తకం?", "పుస్తకాలు")]},
        "present_tense": {"rule": "The non-past (present habitual / future): చేస్తాను (I do / will do), చేస్తావు, చేస్తాడు, "
                                   "చేస్తుంది, చేస్తాము, చేస్తారు. Progressive: చేస్తున్నాను (I am doing).",
                          "examples": [("నేను తెలుగు మాట్లాడతాను.", "I speak Telugu."), ("ఆమె పాడుతోంది.", "She is singing.")],
                          "exercises": [("'I am doing'?", "చేస్తున్నాను | నేను చేస్తున్నాను")]},
        "past_tense": {"rule": "చేశాను (I did), చేశావు, చేశాడు, చేసింది, చేశాము, చేశారు; వెళ్ళాను (I went), వచ్చాను (I came).",
                       "examples": [("నేను నిన్న వచ్చాను.", "I came yesterday.")],
                       "exercises": [("'I did'?", "చేశాను | నేను చేశాను")]},
        "cases": {"rule": "Case suffixes: -ని / -ను (object), -కి / -కు (to), -తో (with), -లో (in), -నుంచి (from), -యొక్క "
                           "(of, formal); the genitive is usually the bare oblique noun (రాము పుస్తకం).",
                  "examples": [("ఇంట్లో", "in the house"), ("నాకు తెలుసు.", "I know. (to me it is known)")],
                  "exercises": [("Telugu ending for 'in'?", "లో | -లో")]},
        "simple_sentences": {"rule": "Order SOV; the question ending -ఆ (వస్తావా? - will you come?); negation with a negative "
                                      "verb form (చేయను - I won't do; చేయలేదు - did not do).",
                             "examples": [("నువ్వు వస్తావా?", "Will you come?"), ("నేను చేయలేదు.", "I did not do it.")],
                             "exercises": [("Ending for a yes/no question?", "ఆ | -ఆ")]},
        "everyday_words": {"rule": "నమస్కారం (greeting), ధన్యవాదాలు (thank you), మీరు ఎలా ఉన్నారు? (how are you?), బాగున్నాను "
                                    "(I'm fine).",
                           "examples": [("ధన్యవాదాలు", "thank you")],
                           "exercises": [("Telugu for 'thank you'?", "ధన్యవాదాలు")]},
        "imperative": {"rule": "Familiar: the stem (రా - come); respectful / plural: -ండి (రండి - please come, చేయండి).",
                       "examples": [("లోపలికి రండి.", "Please come in.")],
                       "exercises": [("Respectful 'come'?", "రండి")]},
        "honorifics": {"rule": "మీరు with plural verbs, and the respectful third person వారు / ఆయన / ఆవిడ.",
                       "examples": [], "exercises": []},
        "metre": {"rule": "Telugu poetry uses syllable patterns with ప్రాస (second-syllable rhyme) and యతి (a matching "
                           "syllable within the line), in metres such as ఉత్పలమాల and చంపకమాల; Vemana's శతకం verses are "
                           "folk favourites.",
                  "examples": [], "exercises": [("Rhyme on the second syllable of each line?", "ప్రాస | prasa")]},
        "literary_history": {"rule": "Nannaya's ఆంధ్ర మహాభారతం (11th century - the ఆదికవి), continued by Tikkana and Errana; "
                                      "Pothana's Bhagavatam, Krishnadevaraya's ఆముక్తమాల్యద, Vemana's verses; modern: "
                                      "Gurajada Apparao (కన్యాశుల్కం, 1892), Viswanatha Satyanarayana (వేయిపడగలు - the first "
                                      "Telugu Jnanpith, 1970), C. Narayana Reddy (1988), Ravuri Bharadwaja (2012).",
                             "examples": [("కన్యాశుల్కం - గురజాడ అప్పారావు", "Kanyasulkam by Gurajada Apparao")],
                             "exercises": [("Who is called the ఆదికవి of Telugu?", "నన్నయ | nannaya")]},
        "classical_tradition": {"rule": "Nannaya's ఆంధ్రశబ్దచింతామణి (in Sanskrit) is traditionally the first Telugu grammar; "
                                         "Paravastu Chinnaya Suri's బాలవ్యాకరణం (19th century) is the standard classical grammar.",
                                "examples": [], "exercises": [("Author of the Bala Vyakaranam?", "చిన్నయసూరి | chinnaya suri | paravastu chinnaya suri")]},
        "sociolinguistics": {"rule": "Official in Andhra Pradesh and Telangana; declared a classical language in 2008.",
                             "examples": [], "exercises": [("Year Telugu became a classical language?", "2008")]},
        "typology": {"rule": "South-Central Dravidian, agglutinative, SOV, masculine / non-masculine gender, vowel endings.",
                     "examples": [], "exercises": []},
    },
}
