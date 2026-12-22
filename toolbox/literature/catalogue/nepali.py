"""
toolbox/literature/catalogue/nepali.py

Catalogue cards for Nepali literature (see catalogue/__init__.py for the rules the cards follow).
"""

from toolbox.literature.catalogue import work

CHETTRI = "Lil Bahadur Chettri"

WORKS = [
    work("bhanubhakta_ramayana", "Bhanubhakta Ramayana", "", "भानुभक्तको रामायण", "Bhanubhakta Acharya", 1868,
         "19th century", "epic",
         "The Ramayana in simple Nepali verse; Bhanubhakta is honoured as the Adikavi (first poet) of Nepali.",
         ("Rama", "devotion")),
    work("muna_madan", "Muna Madan", "", "मुनामदन", "Laxmi Prasad Devkota", 1959, "1930", "poetry",
         "Madan leaves his wife Muna to trade in Lhasa; written in the jhyaure folk metre and one of the "
         "best-selling Nepali books.",
         ("love", "separation", "migration")),
    work("shirishko_phool", "Shirishko Phool", "The Blue Mimosa", "शिरीषको फूल", "Parijat", 1993, "1965", "novel",
         "Suyogbir, a former soldier, and the frail Sakambari; an existentialist novel.",
         ("existentialism", "love"), ("Madan Puraskar (1965)",)),
    work("basain", "Basain", "Migration", "बसाइँ", CHETTRI, None, "1957", "novel",
         "A poor farming family is forced by debt to leave its village in Nepal.",
         ("migration", "debt")),
    work("seto_bagh", "Seto Bagh", "The White Tiger", "सेतो बाघ", "Diamond Shumsher Rana", 2011, "1973", "novel",
         "A historical novel of intrigue at the Rana court of 19th-century Nepal.",
         ("history", "power")),
    work("brahmaputraka_chheuchhau", "Brahmaputraka Chheuchhau", "On the Banks of the Brahmaputra",
         "ब्रह्मपुत्रका छेउछाउ", CHETTRI, None, "1986", "novel",
         "Nepali-speaking settlers on the banks of the Brahmaputra in Assam.",
         ("Nepali diaspora", "Assam")),
    work("ghumne_mechmathi", "Ghumne Mechmathi Andho Manche", "A Blind Man on a Revolving Chair",
         "घुम्ने मेचमाथि अन्धो मान्छे", "Bhupi Sherchan", 1989, "1969", "poetry",
         "Satirical modern poems on politics and society.",
         ("satire", "politics")),
    work("tarun_tapasi", "Tarun Tapasi", "The Young Ascetic", "तरुण तपसी", "Lekhnath Paudyal", 1965, "1953",
         "poetry",
         "A long philosophical poem in classical metres.",
         ("philosophy", "life")),
    work("bhramar", "Bhramar", "The Bee", "भ्रमर", "Rupnarayan Singh", 1964, "1936", "novel",
         "An early romantic novel in Nepali.",
         ("love",)),
    work("palpasa_cafe", "Palpasa Cafe", "", "पल्पसा क्याफे", "Narayan Wagle", None, "2005", "novel",
         "An artist's love story set during Nepal's Maoist civil war.",
         ("war", "love", "art"), ("Madan Puraskar (2005)",)),
]
