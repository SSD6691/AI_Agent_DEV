"""
toolbox/languages/grammar/skeleton.py

The shared plan of the grammar course: 5 levels (Indian school classes to university) and 60 topics. Every
topic has a general explanation that holds for the Indian languages; each language pack (hindi.py,
sanskrit.py ...) adds its own rule, examples and exercises for the topics it covers.

What happens in this file:
  - LEVELS: primary (classes 1-5), upper primary (6-8), secondary (9-10), higher secondary (11-12),
    university (BA / MA).
  - TOPICS: topic id -> {"level", "title", "term" (the traditional name, often Sanskrit-based),
    "about" (the general explanation, in English)}. 12 topics per level, in teaching order.
Nothing here is language-specific; it only describes WHAT is taught at each level.
"""

LEVELS = [
    {"key": "primary", "name": "Primary", "classes": "Classes 1–5"},
    {"key": "upper_primary", "name": "Upper primary", "classes": "Classes 6–8"},
    {"key": "secondary", "name": "Secondary", "classes": "Classes 9–10"},
    {"key": "higher_secondary", "name": "Higher secondary", "classes": "Classes 11–12"},
    {"key": "university", "name": "University", "classes": "BA / MA"},
]


def _t(level, title, term, about):
    """
    One topic entry.

    Inputs:
        level (str): A LEVELS key.
        title (str): The English title.
        term (str):  The traditional name (e.g. "varṇamālā"), or "".
        about (str): The general explanation.

    Returns:
        dict: The topic.
    """
    return {"level": level, "title": title, "term": term, "about": about}


TOPICS = {
    # ---------------- primary (classes 1-5) ----------------
    "vowels": _t("primary", "Vowels", "svara",
                 "Vowels are sounds made without stopping the breath. Indian scripts list them first, in pairs of "
                 "short and long (a/ā, i/ī, u/ū), then e, ai, o, au. Each vowel has a full letter, used at the start "
                 "of a word."),
    "consonants": _t("primary", "Consonants", "vyañjana",
                     "Consonants are arranged by where the mouth makes them: from the throat (k), palate (c), "
                     "roof of the mouth (ṭ), teeth (t) to the lips (p), then y r l v, the hissing sounds and h. Each row "
                     "has unaspirated and aspirated, voiceless and voiced sounds and a nasal."),
    "vowel_signs": _t("primary", "Vowel signs", "mātrā",
                      "After a consonant, a vowel is written as a small sign (mātrā) attached to it. A consonant "
                      "letter alone already carries the short 'a' (or 'ɔ' in some languages); a virama/halant sign "
                      "removes it."),
    "numbers": _t("primary", "Numbers", "saṅkhyā",
                  "Counting words and the language's own digits. Indian numbering groups large numbers in "
                  "thousands, lakhs (1,00,000) and crores (1,00,00,000)."),
    "nouns": _t("primary", "Nouns", "saṁjñā",
                "Words for people, places, things and ideas. In most Indian languages nouns change their ending "
                "for number and case (the 'oblique' form before postpositions)."),
    "pronouns": _t("primary", "Pronouns", "sarvanāma",
                   "Words that stand for nouns: I, you, he/she, we, they. Many Indian languages have several "
                   "'you' forms by closeness and respect, and different words for near and far (this/that)."),
    "gender": _t("primary", "Gender", "liṅga",
                 "Nouns have grammatical gender (masculine and feminine, sometimes neuter). Gender decides the "
                 "endings of adjectives and verbs in many Indo-Aryan languages; Dravidian languages mark gender "
                 "mainly on verbs for people."),
    "number_sg_pl": _t("primary", "Singular and plural", "vacana",
                       "Number: one (singular) or more (plural); Sanskrit also has a dual for exactly two. "
                       "Plural endings depend on the noun's gender and ending."),
    "present_tense": _t("primary", "Present tense", "vartamāna kāla",
                        "Actions happening now or habitually. The verb usually comes at the end of the sentence and "
                        "agrees with the subject."),
    "adjectives": _t("primary", "Adjectives", "viśeṣaṇa",
                     "Words that describe nouns. They come before the noun; in some languages they change to agree "
                     "with the noun's gender and number."),
    "simple_sentences": _t("primary", "Simple sentences", "vākya",
                           "The usual word order is Subject - Object - Verb (SOV): 'Ram fruit eats'. Questions keep "
                           "the order and add a question word."),
    "everyday_words": _t("primary", "Everyday words", "śabda",
                         "Greetings, family words, days of the week, months, colours and opposites - the first "
                         "vocabulary of a learner."),
    # ---------------- upper primary (classes 6-8) ----------------
    "cases": _t("upper_primary", "Cases and postpositions", "kāraka / vibhakti",
                "How a noun's role is shown: by endings (Sanskrit, Dravidian languages) or by postpositions after the "
                "noun (Hindi 'ko, se, mẽ'). Traditional grammar names eight roles: subject, object, instrument, "
                "recipient, source, possession, place and the person addressed."),
    "past_tense": _t("upper_primary", "Past tense", "bhūta kāla",
                     "Completed actions. Several Indo-Aryan languages (Hindi, Marathi, Gujarati, Punjabi) use the "
                     "ergative pattern: with transitive verbs in the past, the subject takes a marker and the verb "
                     "agrees with the object."),
    "future_tense": _t("upper_primary", "Future tense", "bhaviṣyat kāla", "Actions that will happen."),
    "conjuncts": _t("upper_primary", "Joined letters", "saṁyuktākṣara",
                    "Consonants without a vowel between them are written joined (k + ṣ = kṣ). Scripts join them by "
                    "half forms, stacking, or a visible virama."),
    "imperative": _t("upper_primary", "Commands and requests", "ājñārtha",
                     "Verb forms for orders and polite requests; the form depends on how respectfully 'you' is "
                     "addressed."),
    "adverbs": _t("upper_primary", "Adverbs", "kriyā-viśeṣaṇa",
                  "Words that tell how, when, where or how much an action happens."),
    "conjunctions": _t("upper_primary", "Conjunctions", "samuccaya-bodhaka",
                       "Joining words: and, but, or, because, so, if."),
    "interjections": _t("upper_primary", "Interjections", "vismayādi-bodhaka",
                        "Words that show feelings: wow, oh, alas, hurray."),
    "sentence_types": _t("upper_primary", "Kinds of sentences", "vākya bheda",
                         "Statements, questions, commands, wishes and exclamations; positive and negative."),
    "punctuation": _t("upper_primary", "Punctuation", "virāma cihna",
                      "Full stop (। daṇḍa in many Indian scripts, ۔ in Urdu), comma, question mark, exclamation mark, "
                      "quotation marks."),
    "synonyms_antonyms": _t("upper_primary", "Synonyms and opposites", "paryāyavācī / vilom",
                            "Words with the same and with opposite meanings."),
    "letter_writing": _t("upper_primary", "Letter writing", "patra lekhana",
                         "Formal and informal letters: address, date, greeting, body, closing."),
    # ---------------- secondary (classes 9-10) ----------------
    "voice": _t("secondary", "Active and passive voice", "vācya",
                "Active (the doer is the subject), passive (the thing done is the subject) and impersonal "
                "constructions."),
    "aspect_mood": _t("secondary", "Aspect and mood", "pakṣa / artha",
                      "Aspect tells whether an action is complete, ongoing or habitual; mood tells whether it is a "
                      "fact, a wish, a possibility or a condition."),
    "complex_sentences": _t("secondary", "Compound and complex sentences", "saṁyukta / miśra vākya",
                            "Joining clauses with 'and/but' (compound) or with 'who/which/that/when/if' (complex). "
                            "Indian languages often use relative-correlative pairs (jo ... vah)."),
    "sandhi": _t("secondary", "Sandhi (sound joining)", "sandhi",
                 "When words or parts of words meet, their sounds change: deva + indra = devendra. Vowel, visarga "
                 "and consonant sandhi are taught separately."),
    "compounds": _t("secondary", "Compound words", "samāsa",
                    "Two or more words joined into one: tatpuruṣa (determinative), karmadhāraya (descriptive), "
                    "dvandva (pairs), bahuvrīhi (possessive), dvigu (numeral) and avyayībhāva (adverbial)."),
    "affixes": _t("secondary", "Prefixes and suffixes", "upasarga / pratyaya",
                  "Prefixes change a word's meaning from the front; suffixes make new words or grammatical forms."),
    "idioms": _t("secondary", "Idioms and proverbs", "muhāvarā / lokokti",
                 "Fixed phrases with a meaning beyond their words, and short sayings of popular wisdom."),
    "reported_speech": _t("secondary", "Direct and reported speech", "pratyakṣa / parokṣa kathana",
                          "Quoting words exactly or reporting them; Indian languages often keep the quote and add "
                          "'that' (ki) or a quotative word."),
    "honorifics": _t("secondary", "Respectful language", "ādarasūcaka",
                     "Respect is shown by plural forms, special pronouns ('āp'), honorific verb endings and words."),
    "agreement": _t("secondary", "Agreement", "anvaya",
                    "How verbs and adjectives match nouns in gender, number and person."),
    "word_order": _t("secondary", "Word order and emphasis", "pada-krama",
                     "SOV is the basic order; moving words and using particles (hī, bhī, to) changes the emphasis."),
    "composition": _t("secondary", "Essay and composition", "nibandha",
                      "Planning and writing paragraphs and essays: introduction, body, conclusion."),
    # ---------------- higher secondary (classes 11-12) ----------------
    "sentence_analysis": _t("higher_secondary", "Sentence analysis", "vākya viśleṣaṇa",
                            "Breaking a sentence into subject, predicate, objects, complements and clauses."),
    "causatives": _t("higher_secondary", "Causative verbs", "preraṇārthaka kriyā",
                     "Verbs meaning 'make someone do': Hindi karnā -> karānā -> karvānā; Sanskrit -aya- stems."),
    "participles": _t("higher_secondary", "Participles and verbal nouns", "kṛdanta",
                      "Verb forms used as adjectives or nouns: present and past participles, conjunctive "
                      "participles ('having done')."),
    "word_formation": _t("higher_secondary", "Word formation", "śabda racanā",
                         "How words are built: roots, derivation, compounding, borrowing (tatsama, tadbhava, deśaja, "
                         "videśī words)."),
    "phonetics": _t("higher_secondary", "Phonetics", "uccāraṇa",
                    "Where and how sounds are made (place and manner of articulation), aspiration, voicing, "
                    "retroflex and dental sounds, nasal vowels."),
    "metre": _t("higher_secondary", "Metre", "chandas",
                "Patterns of long and short syllables (or syllable counts) in verse: Sanskrit anuṣṭubh, dohā and "
                "caupāī in Hindi, veṇpā in Tamil ..."),
    "figures_of_speech": _t("higher_secondary", "Figures of speech", "alaṅkāra",
                            "Ornaments of sound (alliteration, pun) and of meaning (simile, metaphor, hyperbole)."),
    "rasa": _t("higher_secondary", "Rasa (aesthetic flavour)", "rasa",
               "The theory of the emotional flavour a work creates in its audience: śṛṅgāra (love), karuṇa (pity), "
               "vīra (heroism), hāsya (humour) and others, from the Nāṭyaśāstra."),
    "register": _t("higher_secondary", "Style and register", "śailī",
                   "Formal, informal, literary and spoken styles; Sanskrit-based versus everyday vocabulary."),
    "literary_history": _t("higher_secondary", "Literary history (overview)", "sāhitya itihāsa",
                           "The main periods, movements, poets and writers of the language."),
    "translation_practice": _t("higher_secondary", "Translation practice", "anuvāda",
                               "Translating meaning, not words: idioms, register, word order and culture."),
    "dialects": _t("higher_secondary", "Dialects (introduction)", "boliyā̃",
                   "Regional varieties of the language and how the standard language developed."),
    # ---------------- university (BA / MA) ----------------
    "phonology": _t("university", "Phonology", "dhvani-vijñāna",
                    "The sound system: phonemes, allophones, syllable structure, stress or length, nasalisation, "
                    "with IPA."),
    "morphology": _t("university", "Morphology", "rūpa-vijñāna",
                     "Word structure: roots, stems, inflection and derivation; agglutinative (Dravidian) versus "
                     "fusional (Sanskrit) patterns."),
    "syntax": _t("university", "Syntax", "vākya-vijñāna",
                 "Sentence structure: SOV order, postpositions, case marking, ergativity, light verbs, relative "
                 "clauses, serial verbs."),
    "semantics": _t("university", "Semantics and pragmatics", "artha-vijñāna",
                    "Meaning of words and sentences, and meaning in context (politeness, implicature)."),
    "historical": _t("university", "Historical linguistics", "aitihāsika bhāṣā-vijñāna",
                     "How the language developed: from Proto-Indo-European, Proto-Dravidian, Proto-Tibeto-Burman or "
                     "Proto-Munda through older stages to today."),
    "classical_tradition": _t("university", "The classical grammar tradition", "vyākaraṇa paramparā",
                              "The language's own traditional grammars: Pāṇini's Aṣṭādhyāyī (Sanskrit), Tolkāppiyam "
                              "and Naṉṉūl (Tamil), Āndhra Śabda Cintāmaṇi (Telugu), Śabdamaṇidarpaṇa (Kannada), "
                              "Līlātilakam (Malayalam) and the modern standard grammars."),
    "script_history": _t("university", "History of the script", "lipi itihāsa",
                         "How the script grew from Brahmi (or Perso-Arabic, or was created as Ol Chiki was in 1925) "
                         "and its reforms."),
    "sociolinguistics": _t("university", "Sociolinguistics", "samāja-bhāṣā-vijñāna",
                           "Language in society: standard and varieties, bilingualism, code-switching, language policy "
                           "(the Eighth Schedule), endangerment."),
    "typology": _t("university", "Language family and typology", "bhāṣā parivāra",
                   "The language's family (Indo-Aryan, Dravidian, Tibeto-Burman, Austroasiatic) and the shared "
                   "features of South Asia as a language area (retroflex sounds, SOV, echo words, compound verbs)."),
    "dialectology": _t("university", "Dialectology", "boli-vijñāna",
                       "Systematic study of regional and social varieties and their boundaries."),
    "translation_theory": _t("university", "Translation theory", "anuvāda siddhānta",
                             "Equivalence, transcreation, the Indian tradition of rendering (e.g. the Rāmāyaṇa in "
                             "many languages) and modern theory."),
    "lexicography": _t("university", "Lexicography", "kośa-vijñāna",
                       "Dictionaries: from the Sanskrit Amarakośa to modern bilingual and corpus-based "
                       "dictionaries."),
}


def topic_ids(level=None):
    """
    Topic ids in teaching order.

    Inputs:
        level (str | None): A LEVELS key, or None for all.

    Returns:
        list[str]: The ids.
    """
    return [key for key, data in TOPICS.items() if level is None or data["level"] == level]


def level_name(level):
    """
    The readable name of a level.

    Inputs:
        level (str): A LEVELS key.

    Returns:
        str: E.g. "Secondary (Classes 9–10)", or the key itself when unknown.
    """
    for row in LEVELS:
        if row["key"] == level:
            return f"{row['name']} ({row['classes']})"
    return str(level)
