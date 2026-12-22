"""
toolbox/languages/registry.py

The 22 languages of the Eighth Schedule of India's Constitution, with everything the assistant needs
to know about each: names (English and its own script), codes, scripts, family, how far its grammar
pack is reviewed, and the names people use for it.

What happens in this file:
  - INDIAN: key -> details for Assamese, Bengali, Bodo, Dogri, Gujarati, Hindi, Kannada, Kashmiri,
    Konkani, Maithili, Malayalam, Manipuri (Meitei), Marathi, Nepali, Odia, Punjabi, Sanskrit,
    Santali, Sindhi, Tamil, Telugu and Urdu.
  - Each entry has:
        name / native   - "Tamil" / "தமிழ்"
        iso1 / iso3     - ISO 639-1 and 639-3 codes ("ta", "tam"; "" when there is no 639-1 code)
        flores          - the codes the IndicTrans2 / FLORES models use, one per script ("tam_Taml")
        scripts         - script keys (toolbox/languages/scripts.py), the main script first
        family          - Indo-Aryan, Dravidian, Tibeto-Burman or Austroasiatic
        review          - "standard" (well documented) or "needs review" (fewer references: the grammar
                          pack should be checked by a native speaker)
        aliases         - other names ("bangla", "oriya", "meitei", "panjabi" ...)
        digits          - the script whose digits the language uses natively
  - The world and neighbouring languages live in toolbox/languages/world.py; toolbox/languages/__init__.py
    joins both lists and offers find_language() and friends.
"""

INDIAN = {
    "assamese": {"name": "Assamese", "native": "অসমীয়া", "iso1": "as", "iso3": "asm", "flores": ["asm_Beng"],
                 "scripts": ["assamese"], "family": "Indo-Aryan", "review": "standard",
                 "aliases": ["asamiya", "axomiya"], "digits": "assamese"},
    "bengali": {"name": "Bengali", "native": "বাংলা", "iso1": "bn", "iso3": "ben", "flores": ["ben_Beng"],
                "scripts": ["bengali"], "family": "Indo-Aryan", "review": "standard",
                "aliases": ["bangla"], "digits": "bengali"},
    "bodo": {"name": "Bodo", "native": "बड़ो", "iso1": "", "iso3": "brx", "flores": ["brx_Deva"],
             "scripts": ["devanagari", "latin"], "family": "Tibeto-Burman", "review": "needs review",
             "aliases": ["boro"], "digits": "devanagari"},
    "dogri": {"name": "Dogri", "native": "डोगरी", "iso1": "", "iso3": "doi", "flores": ["doi_Deva"],
              "scripts": ["devanagari"], "family": "Indo-Aryan", "review": "needs review",
              "aliases": ["dogra"], "digits": "devanagari"},
    "gujarati": {"name": "Gujarati", "native": "ગુજરાતી", "iso1": "gu", "iso3": "guj", "flores": ["guj_Gujr"],
                 "scripts": ["gujarati"], "family": "Indo-Aryan", "review": "standard",
                 "aliases": ["gujrati"], "digits": "gujarati"},
    "hindi": {"name": "Hindi", "native": "हिन्दी", "iso1": "hi", "iso3": "hin", "flores": ["hin_Deva"],
              "scripts": ["devanagari"], "family": "Indo-Aryan", "review": "standard",
              "aliases": ["hindustani"], "digits": "devanagari"},
    "kannada": {"name": "Kannada", "native": "ಕನ್ನಡ", "iso1": "kn", "iso3": "kan", "flores": ["kan_Knda"],
                "scripts": ["kannada"], "family": "Dravidian", "review": "standard",
                "aliases": ["kanarese", "canarese"], "digits": "kannada"},
    "kashmiri": {"name": "Kashmiri", "native": "کٲشُر", "iso1": "ks", "iso3": "kas",
                 "flores": ["kas_Arab", "kas_Deva"], "scripts": ["perso_arabic", "devanagari"],
                 "family": "Indo-Aryan (Dardic)", "review": "needs review", "aliases": ["koshur", "kashur"],
                 "digits": "perso_arabic"},
    "konkani": {"name": "Konkani", "native": "कोंकणी", "iso1": "", "iso3": "kok", "flores": ["gom_Deva"],
                "scripts": ["devanagari", "latin", "kannada"], "family": "Indo-Aryan", "review": "needs review",
                "aliases": ["goan konkani", "amchi"], "digits": "devanagari"},
    "maithili": {"name": "Maithili", "native": "मैथिली", "iso1": "", "iso3": "mai", "flores": ["mai_Deva"],
                 "scripts": ["devanagari", "tirhuta"], "family": "Indo-Aryan", "review": "needs review",
                 "aliases": ["mithila"], "digits": "devanagari"},
    "malayalam": {"name": "Malayalam", "native": "മലയാളം", "iso1": "ml", "iso3": "mal", "flores": ["mal_Mlym"],
                  "scripts": ["malayalam"], "family": "Dravidian", "review": "standard",
                  "aliases": [], "digits": "malayalam"},
    "manipuri": {"name": "Manipuri (Meitei)", "native": "ꯃꯤꯇꯩꯂꯣꯟ", "iso1": "", "iso3": "mni",
                 "flores": ["mni_Mtei", "mni_Beng"], "scripts": ["meetei_mayek", "bengali"],
                 "family": "Tibeto-Burman", "review": "needs review",
                 "aliases": ["meitei", "meetei", "meiteilon", "meeteilon"], "digits": "meetei_mayek"},
    "marathi": {"name": "Marathi", "native": "मराठी", "iso1": "mr", "iso3": "mar", "flores": ["mar_Deva"],
                "scripts": ["devanagari"], "family": "Indo-Aryan", "review": "standard",
                "aliases": [], "digits": "devanagari"},
    "nepali": {"name": "Nepali", "native": "नेपाली", "iso1": "ne", "iso3": "npi", "flores": ["npi_Deva"],
               "scripts": ["devanagari"], "family": "Indo-Aryan", "review": "standard",
               "aliases": ["gorkhali", "khas"], "digits": "devanagari"},
    "odia": {"name": "Odia", "native": "ଓଡ଼ିଆ", "iso1": "or", "iso3": "ory", "flores": ["ory_Orya"],
             "scripts": ["odia"], "family": "Indo-Aryan", "review": "standard",
             "aliases": ["oriya", "odiya"], "digits": "odia"},
    "punjabi": {"name": "Punjabi", "native": "ਪੰਜਾਬੀ", "iso1": "pa", "iso3": "pan", "flores": ["pan_Guru"],
                "scripts": ["gurmukhi", "perso_arabic"], "family": "Indo-Aryan", "review": "standard",
                "aliases": ["panjabi", "shahmukhi"], "digits": "gurmukhi"},
    "sanskrit": {"name": "Sanskrit", "native": "संस्कृतम्", "iso1": "sa", "iso3": "san", "flores": ["san_Deva"],
                 "scripts": ["devanagari", "latin"], "family": "Indo-Aryan (classical)", "review": "standard",
                 "aliases": ["samskrit", "samskritam", "sanskritam"], "digits": "devanagari"},
    "santali": {"name": "Santali", "native": "ᱥᱟᱱᱛᱟᱲᱤ", "iso1": "", "iso3": "sat", "flores": ["sat_Olck"],
                "scripts": ["ol_chiki", "devanagari", "latin"], "family": "Austroasiatic",
                "review": "needs review", "aliases": ["santhali", "santal"], "digits": "ol_chiki"},
    "sindhi": {"name": "Sindhi", "native": "سنڌي", "iso1": "sd", "iso3": "snd", "flores": ["snd_Arab", "snd_Deva"],
               "scripts": ["perso_arabic", "devanagari"], "family": "Indo-Aryan", "review": "needs review",
               "aliases": [], "digits": "perso_arabic"},
    "tamil": {"name": "Tamil", "native": "தமிழ்", "iso1": "ta", "iso3": "tam", "flores": ["tam_Taml"],
              "scripts": ["tamil"], "family": "Dravidian", "review": "standard", "aliases": [], "digits": "tamil"},
    "telugu": {"name": "Telugu", "native": "తెలుగు", "iso1": "te", "iso3": "tel", "flores": ["tel_Telu"],
               "scripts": ["telugu"], "family": "Dravidian", "review": "standard", "aliases": [],
               "digits": "telugu"},
    "urdu": {"name": "Urdu", "native": "اردو", "iso1": "ur", "iso3": "urd", "flores": ["urd_Arab"],
             "scripts": ["perso_arabic"], "family": "Indo-Aryan", "review": "standard", "aliases": [],
             "digits": "perso_arabic"},
}

for _key, _data in INDIAN.items():                       # fields every entry shares
    _data.setdefault("group", "indian")
    _data.setdefault("lingua", None)
INDIAN["urdu"]["lingua"] = "URDU"
