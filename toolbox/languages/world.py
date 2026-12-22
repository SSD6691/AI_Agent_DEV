"""
toolbox/languages/world.py

The languages outside India that the assistant can detect and translate to and from: English, Russian,
Chinese (Simplified and Traditional), Japanese and French (asked for by name), the major world
languages, and India's neighbours.

What happens in this file:
  - WORLD: key -> the same fields as toolbox/languages/registry.py INDIAN (name, native, codes, scripts,
    family), plus:
        group   - "world" or "neighbour"
        lingua  - the name of the language in the lingua detector (None when lingua does not know it)
        words   - a handful of very common words, used by the built-in detector when lingua is not
                  installed (lingua is optional; see toolbox/languages/detect.py)
  - Any language not listed can still be a translation target by name (OpenAI, best effort - Phase 2).
"""

WORLD = {
    "english": {"name": "English", "native": "English", "iso1": "en", "iso3": "eng", "flores": ["eng_Latn"],
                "scripts": ["latin"], "family": "Germanic", "lingua": "ENGLISH",
                "words": ["the", "and", "is", "are", "to", "of", "in", "will", "you", "it", "this", "that",
                          "with", "for", "was", "have", "home", "today"]},
    "french": {"name": "French", "native": "Français", "iso1": "fr", "iso3": "fra", "flores": ["fra_Latn"],
               "scripts": ["latin"], "family": "Romance", "lingua": "FRENCH",
               "words": ["le", "la", "les", "et", "est", "je", "vais", "au", "de", "des", "une", "un", "à",
                         "ce", "soir", "pas", "nous", "vous", "maison", "aujourd'hui", "rentrerai"]},
    "spanish": {"name": "Spanish", "native": "Español", "iso1": "es", "iso3": "spa", "flores": ["spa_Latn"],
                "scripts": ["latin"], "family": "Romance", "lingua": "SPANISH",
                "words": ["el", "la", "los", "las", "y", "es", "voy", "al", "de", "que", "por", "una", "hoy",
                          "casa", "volveré", "tarde", "muy", "pero", "está"]},
    "german": {"name": "German", "native": "Deutsch", "iso1": "de", "iso3": "deu", "flores": ["deu_Latn"],
               "scripts": ["latin"], "family": "Germanic", "lingua": "GERMAN",
               "words": ["der", "die", "das", "und", "ist", "ich", "nicht", "auf", "den", "heute", "nach",
                         "hause", "zurück", "am", "abend", "gehe", "komme", "mit"]},
    "portuguese": {"name": "Portuguese", "native": "Português", "iso1": "pt", "iso3": "por",
                   "flores": ["por_Latn"], "scripts": ["latin"], "family": "Romance", "lingua": "PORTUGUESE",
                   "words": ["o", "os", "as", "e", "é", "vou", "ao", "de", "que", "não", "para", "hoje",
                             "volto", "casa", "à", "noite", "uma", "um"]},
    "italian": {"name": "Italian", "native": "Italiano", "iso1": "it", "iso3": "ita", "flores": ["ita_Latn"],
                "scripts": ["latin"], "family": "Romance", "lingua": "ITALIAN",
                "words": ["il", "lo", "gli", "e", "è", "vado", "al", "di", "che", "non", "per", "oggi",
                          "torno", "casa", "sera", "mercato", "una"]},
    "dutch": {"name": "Dutch", "native": "Nederlands", "iso1": "nl", "iso3": "nld", "flores": ["nld_Latn"],
              "scripts": ["latin"], "family": "Germanic", "lingua": "DUTCH",
              "words": ["de", "het", "een", "en", "is", "ik", "niet", "vandaag", "naar", "markt", "huis",
                        "avond", "ga", "kom", "terug", "van"]},
    "turkish": {"name": "Turkish", "native": "Türkçe", "iso1": "tr", "iso3": "tur", "flores": ["tur_Latn"],
                "scripts": ["latin"], "family": "Turkic", "lingua": "TURKISH",
                "words": ["bir", "ve", "bu", "ben", "bugün", "çarşıya", "gidiyorum", "akşam", "eve", "döneceğim",
                          "değil", "için", "çok"]},
    "indonesian": {"name": "Indonesian", "native": "Bahasa Indonesia", "iso1": "id", "iso3": "ind",
                   "flores": ["ind_Latn"], "scripts": ["latin"], "family": "Austronesian", "lingua": "INDONESIAN",
                   "words": ["saya", "dan", "yang", "ini", "itu", "hari", "pergi", "ke", "pasar", "pulang",
                             "rumah", "sore", "tidak", "akan", "nanti"]},
    "malay": {"name": "Malay", "native": "Bahasa Melayu", "iso1": "ms", "iso3": "zsm", "flores": ["zsm_Latn"],
              "scripts": ["latin"], "family": "Austronesian", "lingua": "MALAY",
              "words": ["saya", "dan", "yang", "ini", "hari", "pergi", "ke", "pasar", "balik", "rumah",
                        "petang", "tidak", "akan"]},
    "vietnamese": {"name": "Vietnamese", "native": "Tiếng Việt", "iso1": "vi", "iso3": "vie",
                   "flores": ["vie_Latn"], "scripts": ["latin"], "family": "Austroasiatic", "lingua": "VIETNAMESE",
                   "words": ["tôi", "và", "là", "của", "hôm", "nay", "đi", "chợ", "về", "nhà", "buổi", "tối",
                             "không", "có"]},
    "swahili": {"name": "Swahili", "native": "Kiswahili", "iso1": "sw", "iso3": "swh", "flores": ["swh_Latn"],
                "scripts": ["latin"], "family": "Bantu", "lingua": "SWAHILI",
                "words": ["mimi", "na", "ni", "leo", "naenda", "sokoni", "nitarudi", "nyumbani", "jioni",
                          "kwa", "wa", "ya"]},
    "polish": {"name": "Polish", "native": "Polski", "iso1": "pl", "iso3": "pol", "flores": ["pol_Latn"],
               "scripts": ["latin"], "family": "Slavic", "lingua": "POLISH",
               "words": ["i", "jest", "nie", "się", "dzisiaj", "idę", "na", "targ", "wieczorem", "wrócę",
                         "do", "domu", "że"]},
    "russian": {"name": "Russian", "native": "Русский", "iso1": "ru", "iso3": "rus", "flores": ["rus_Cyrl"],
                "scripts": ["cyrillic"], "family": "Slavic", "lingua": "RUSSIAN",
                "words": ["и", "в", "не", "на", "я", "что", "сегодня", "иду", "рынок", "вечером", "вернусь",
                          "домой", "это", "он", "она"]},
    "ukrainian": {"name": "Ukrainian", "native": "Українська", "iso1": "uk", "iso3": "ukr", "flores": ["ukr_Cyrl"],
                  "scripts": ["cyrillic"], "family": "Slavic", "lingua": "UKRAINIAN",
                  "words": ["і", "в", "не", "на", "я", "що", "сьогодні", "йду", "ринок", "ввечері",
                            "повернуся", "додому", "це"]},
    "greek": {"name": "Greek", "native": "Ελληνικά", "iso1": "el", "iso3": "ell", "flores": ["ell_Grek"],
              "scripts": ["greek"], "family": "Hellenic", "lingua": "GREEK", "words": []},
    "hebrew": {"name": "Hebrew", "native": "עברית", "iso1": "he", "iso3": "heb", "flores": ["heb_Hebr"],
               "scripts": ["hebrew"], "family": "Semitic", "lingua": "HEBREW", "words": []},
    "arabic": {"name": "Arabic", "native": "العربية", "iso1": "ar", "iso3": "arb", "flores": ["arb_Arab"],
               "scripts": ["perso_arabic"], "family": "Semitic", "lingua": "ARABIC",
               "words": ["في", "من", "إلى", "على", "أنا", "اليوم", "السوق", "المنزل", "المساء", "و"],
               "digits_zero": 0x0660},
    "persian": {"name": "Persian", "native": "فارسی", "iso1": "fa", "iso3": "pes", "flores": ["pes_Arab"],
                "scripts": ["perso_arabic"], "family": "Iranian", "lingua": "PERSIAN", "aliases": ["farsi"],
                "words": ["من", "امروز", "به", "بازار", "می\u200cروم", "و", "عصر", "خانه", "است", "را", "این"]},
    "chinese_simplified": {"name": "Chinese (Simplified)", "native": "中文（简体）", "iso1": "zh", "iso3": "zho",
                           "flores": ["zho_Hans"], "scripts": ["han"], "family": "Sinitic", "lingua": "CHINESE",
                           "aliases": ["chinese", "mandarin", "simplified chinese", "zh-cn"], "words": []},
    "chinese_traditional": {"name": "Chinese (Traditional)", "native": "中文（繁體）", "iso1": "zh", "iso3": "zho",
                            "flores": ["zho_Hant"], "scripts": ["han"], "family": "Sinitic", "lingua": "CHINESE",
                            "aliases": ["traditional chinese", "zh-tw", "cantonese script"], "words": []},
    "japanese": {"name": "Japanese", "native": "日本語", "iso1": "ja", "iso3": "jpn", "flores": ["jpn_Jpan"],
                 "scripts": ["kana", "han"], "family": "Japonic", "lingua": "JAPANESE", "words": []},
    "korean": {"name": "Korean", "native": "한국어", "iso1": "ko", "iso3": "kor", "flores": ["kor_Hang"],
               "scripts": ["hangul"], "family": "Koreanic", "lingua": "KOREAN", "words": []},
    "thai": {"name": "Thai", "native": "ไทย", "iso1": "th", "iso3": "tha", "flores": ["tha_Thai"],
             "scripts": ["thai"], "family": "Kra-Dai", "lingua": "THAI", "words": []},
    # India's neighbours
    "sinhala": {"name": "Sinhala", "native": "සිංහල", "iso1": "si", "iso3": "sin", "flores": ["sin_Sinh"],
                "scripts": ["sinhala"], "family": "Indo-Aryan", "lingua": None, "group": "neighbour",
                "aliases": ["sinhalese"], "words": []},
    "burmese": {"name": "Burmese", "native": "မြန်မာ", "iso1": "my", "iso3": "mya", "flores": ["mya_Mymr"],
                "scripts": ["myanmar"], "family": "Tibeto-Burman", "lingua": None, "group": "neighbour",
                "aliases": ["myanmar"], "words": []},
    "tibetan": {"name": "Tibetan", "native": "བོད་ཡིག", "iso1": "bo", "iso3": "bod", "flores": ["bod_Tibt"],
                "scripts": ["tibetan"], "family": "Tibeto-Burman", "lingua": None, "group": "neighbour",
                "words": []},
    "dzongkha": {"name": "Dzongkha", "native": "རྫོང་ཁ", "iso1": "dz", "iso3": "dzo", "flores": ["dzo_Tibt"],
                 "scripts": ["tibetan"], "family": "Tibeto-Burman", "lingua": None, "group": "neighbour",
                 "aliases": ["bhutanese"], "words": []},
    "pashto": {"name": "Pashto", "native": "پښتو", "iso1": "ps", "iso3": "pbt", "flores": ["pbt_Arab"],
               "scripts": ["perso_arabic"], "family": "Iranian", "lingua": None, "group": "neighbour",
               "aliases": ["pushto", "pakhto"], "words": []},
}

for _key, _data in WORLD.items():                        # fields every entry shares
    _data.setdefault("group", "world")
    _data.setdefault("aliases", [])
    _data.setdefault("review", "standard")
    _data.setdefault("digits", "latin")
