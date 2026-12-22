"""
toolbox/literature/catalogue/malayalam.py

Catalogue cards for Malayalam literature (see catalogue/__init__.py for the rules the cards follow).
"""

from toolbox.literature.catalogue import work

THAKAZHI = "Thakazhi Sivasankara Pillai"
MT = "M. T. Vasudevan Nair"

WORKS = [
    work("adhyathma_ramayanam", "Adhyathmaramayanam Kilippattu", "The Spiritual Ramayana, sung by a parrot",
         "അധ്യാത്മരാമായണം കിളിപ്പാട്ട്", "Thunchaththu Ezhuthachan", None, "16th century", "epic",
         "The Ramayana retold as a song sung by a parrot (the kilippattu form); read aloud in Kerala homes "
         "during the month of Karkidakam.",
         ("Rama", "devotion"), aliases=("Adhyatma Ramayanam",), old=True),
    work("chemmeen", "Chemmeen", "Prawns", "ചെമ്മീൻ", THAKAZHI, 1999, "1956", "novel",
         "Karuthamma, a fisherman's daughter, loves a Muslim trader; a tragedy built on the coastal belief that "
         "the sea punishes a fisherman's wife who is unfaithful.",
         ("love", "fishing community", "belief"), ("Sahitya Akademi Award (1957)",)),
    work("randamoozham", "Randamoozham", "The Second Turn", "രണ്ടാമൂഴം", MT, 2024, "1984", "novel",
         "The Mahabharata through the eyes of Bhima, always second in line.",
         ("Mahabharata", "Bhima"), aliases=("Second Turn",)),
    work("khasakkinte_itihasam", "Khasakkinte Itihasam", "The Legends of Khasak", "ഖസാക്കിന്റെ ഇതിഹാസം",
         "O. V. Vijayan", 2005, "1969", "novel",
         "Ravi, a young teacher, comes to the remote village of Khasak; a landmark of modernist Malayalam "
         "fiction.",
         ("guilt", "myth", "village life")),
    work("balyakalasakhi", "Balyakalasakhi", "Childhood Friend", "ബാല്യകാലസഖി", "Vaikom Muhammad Basheer", 1994,
         "1944", "novel",
         "The childhood love of Majeed and Suhara, broken by poverty.",
         ("love", "poverty")),
    work("indulekha", "Indulekha", "", "ഇന്ദുലേഖ", "O. Chandu Menon", 1899, "1889", "novel",
         "Often called the first major Malayalam novel: the educated Indulekha chooses her own husband in a "
         "Nair joint family.",
         ("women's choice", "modern education")),
    work("kayar", "Kayar", "Coir", "കയർ", THAKAZHI, 1999, "1978", "novel",
         "A very long novel following the people of Kuttanad through generations of social change.",
         ("land", "social change")),
    work("nalukettu", "Nalukettu", "The Ancestral Home", "നാലുകെട്ട്", MT, 2024, "1958", "novel",
         "Appunni grows up amid the decline of a matrilineal Nair joint family.",
         ("family", "decline")),
    work("aadujeevitham", "Aadujeevitham", "Goat Days", "ആടുജീവിതം", "Benyamin", None, "2008", "novel",
         "Najeeb, a migrant worker, is forced into slave-like labour herding goats in the Saudi desert; filmed "
         "in 2024 as The Goat Life.",
         ("migration", "survival"), aliases=("Goat Days", "The Goat Life")),
    work("oru_desathinte_katha", "Oru Desathinte Katha", "The Story of a Locale", "ഒരു ദേശത്തിന്റെ കഥ",
         "S. K. Pottekkatt", 1982, "1971", "novel",
         "Life in Athiranippadam, a neighbourhood of Kozhikode, told through many characters.",
         ("community", "memory"), ("Jnanpith Award (1980)",)),
]
