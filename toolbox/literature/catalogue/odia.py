"""
toolbox/literature/catalogue/odia.py

Catalogue cards for Odia literature (see catalogue/__init__.py for the rules the cards follow).
"""

from toolbox.literature.catalogue import work

FAKIR_MOHAN = "Fakir Mohan Senapati"
GOPINATH = "Gopinath Mohanty"

WORKS = [
    work("sarala_mahabharata", "Sarala Mahabharata", "", "ସାରଳା ମହାଭାରତ", "Sarala Das", None, "15th century", "epic",
         "The Mahabharata retold freely in Odia, full of local legends; the first great work of Odia literature.",
         ("Mahabharata", "Odisha"), old=True),
    work("chha_mana_atha_guntha", "Chha Mana Atha Guntha", "Six Acres and a Third", "ଛ ମାଣ ଆଠ ଗୁଣ୍ଠ", FAKIR_MOHAN,
         1918, "1897-1899", "novel",
         "A greedy landlord, Ramachandra Mangaraj, cheats a weaver couple out of their small plot of land; a "
         "comic and bitter classic of Indian realism.",
         ("land", "greed", "satire"), aliases=("Six Acres and a Third",)),
    work("matira_manisha", "Matira Manisha", "Man of the Soil", "ମାଟିର ମଣିଷ", "Kalindi Charan Panigrahi", 1991,
         "1930", "novel",
         "Two brothers and the breaking up of a farming family.",
         ("family", "land")),
    work("paraja", "Paraja", "", "ପରଜା", GOPINATH, 1991, "1945", "novel",
         "A Paraja tribal family in the Koraput hills loses its land and freedom to a moneylender.",
         ("tribal life", "exploitation")),
    work("yajnaseni", "Yajnaseni", "", "ଯାଜ୍ଞସେନୀ", "Pratibha Ray", None, "1984", "novel",
         "Draupadi tells her own story in a letter to Krishna.",
         ("Draupadi", "women", "Mahabharata")),
    work("amrutara_santana", "Amrutara Santana", "Children of Immortality", "ଅମୃତର ସନ୍ତାନ", GOPINATH, 1991, "1947",
         "novel",
         "Life among the Kondh people of the Odisha hills.",
         ("tribal life", "nature"), ("Sahitya Akademi Award (1955)",)),
    work("bhagabata_odia", "Bhagabata", "", "ଭାଗବତ", "Jagannatha Dasa", None, "16th century", "devotional",
         "The Bhagavata Purana in Odia verse of nine syllables, read aloud in village houses (bhagabata tungi).",
         ("Krishna", "devotion"), aliases=("Odia Bhagabata",), old=True),
    work("rebati", "Rebati", "", "ରେବତୀ", FAKIR_MOHAN, 1918, "1898", "story",
         "Often called the first modern Odia short story: a village girl's wish to study ends in tragedy.",
         ("education of girls", "superstition")),
    work("dadi_budha", "Dadi Budha", "The Ancestor", "ଦାଦି ବୁଢ଼ା", GOPINATH, 1991, "1944", "novel",
         "A tribal village and the ancestral spirit that watches over it.",
         ("tribal life", "tradition")),
    work("danapani", "Danapani", "Bread and Water", "ଦାନାପାଣି", GOPINATH, 1991, "1955", "novel",
         "An ambitious clerk climbs the office ladder at any cost.",
         ("ambition", "bureaucracy"), aliases=("Gopinath Mohanty's Danapani",)),
]
