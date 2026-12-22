"""
toolbox/literature/catalogue/hindi.py

Catalogue cards for Hindi literature (see catalogue/__init__.py for the rules the cards follow).
"""

from toolbox.literature.catalogue import work

PREMCHAND = "Premchand"

WORKS = [
    work("ramcharitmanas", "Ramcharitmanas", "The Lake of the Deeds of Rama", "रामचरितमानस", "Tulsidas", 1623,
         "begun 1574", "epic",
         "The story of Rama retold in Awadhi in chaupai and doha verses; recited across north India and the "
         "source of the Ramlila tradition.",
         ("devotion", "Rama", "dharma"), aliases=("Ramacharitamanasa", "Ram Charit Manas")),
    work("godaan", "Godaan", "The Gift of a Cow", "गोदान", PREMCHAND, 1936, "1936", "novel",
         "Hori, a poor peasant who longs to own a cow, is crushed by debt and village power; Premchand's last "
         "completed novel.",
         ("peasant life", "debt", "exploitation"), aliases=("Godan",)),
    work("kamayani", "Kamayani", "", "कामायनी", "Jaishankar Prasad", 1937, "1936", "epic",
         "An epic poem of the Chhayavad movement: after the great flood, Manu, Shraddha and Ida stand for the "
         "mind, faith and reason.",
         ("human nature", "philosophy")),
    work("madhushala", "Madhushala", "The Tavern", "मधुशाला", "Harivansh Rai Bachchan", 2003, "1935", "poetry",
         "135 quatrains in the style of rubaiyat, using the tavern, the wine and the cup as images of life.",
         ("life", "joy", "unity")),
    work("rashmirathi", "Rashmirathi", "The Charioteer of the Sun's Rays", "रश्मिरथी", "Ramdhari Singh 'Dinkar'",
         1974, "1952", "epic",
         "A narrative poem about Karna of the Mahabharata, honouring merit over birth.",
         ("Karna", "merit", "friendship")),
    work("gunahon_ka_devta", "Gunahon Ka Devta", "The God of Sins", "गुनाहों का देवता", "Dharamvir Bharati", 1997,
         "1949", "novel",
         "A love story between Chandar and Sudha set in Allahabad, about idealism and sacrifice.",
         ("love", "sacrifice")),
    work("maila_anchal", "Maila Anchal", "The Soiled Border", "मैला आँचल", "Phanishwar Nath 'Renu'", 1977, "1954",
         "novel",
         "A young doctor in a village of Purnia, Bihar; the founding work of the 'regional' (anchalik) novel in "
         "Hindi.",
         ("village life", "politics")),
    work("tamas", "Tamas", "Darkness", "तमस", "Bhisham Sahni", 2003, "1974", "novel",
         "Riots in a Punjab town at the time of Partition (1947); adapted for television by Govind Nihalani.",
         ("Partition", "communal violence"), ("Sahitya Akademi Award (1975)",)),
    work("raag_darbari", "Raag Darbari", "", "राग दरबारी", "Shrilal Shukla", 2011, "1968", "novel",
         "A satire on the corruption of politics and institutions in the village of Shivpalganj.",
         ("satire", "corruption"), ("Sahitya Akademi Award",)),
    work("nirmala", "Nirmala", "", "निर्मला", PREMCHAND, 1936, "1927", "novel",
         "A young woman is married to a much older widower because her family cannot pay a dowry; a novel "
         "against dowry and unequal marriage.",
         ("dowry", "women")),
]
