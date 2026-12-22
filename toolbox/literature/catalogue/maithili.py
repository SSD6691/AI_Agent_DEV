"""
toolbox/literature/catalogue/maithili.py

Catalogue cards for Maithili literature (see catalogue/__init__.py for the rules the cards follow).
Note: Purush Pariksha is by the Maithili poet Vidyapati but written in Sanskrit, and Kirtilata in Avahattha.
"""

from toolbox.literature.catalogue import unverified, work

VIDYAPATI = "Vidyapati"

WORKS = [
    work("vidyapati_padavali", "Padavali", "Songs of Vidyapati", "पदावली", VIDYAPATI, None, "14th-15th century",
         "poetry",
         "Love songs of Radha and Krishna and devotional songs to Shiva and Shakti; Vidyapati's padas shaped the "
         "devotional poetry of Bengal, Odisha and Assam.",
         ("Radha and Krishna", "love", "devotion"), aliases=("Vidyapati Padavali",), old=True),
    work("kirtilata", "Kirtilata", "The Creeper of Glory", "कीर्तिलता", VIDYAPATI, None, "14th-15th century",
         "poetry",
         "A historical poem in Avahattha praising King Kirti Singh of Mithila.",
         ("kingship", "history"), old=True),
    work("varna_ratnakara", "Varna Ratnakara", "The Ocean of Descriptions", "वर्णरत्नाकर", "Jyotirishwar Thakur",
         None, "early 14th century", "treatise",
         "A prose handbook of set descriptions - courts, cities, seasons, people - for poets and storytellers; "
         "the oldest known Maithili prose work.",
         ("description", "prose"), aliases=("Varnaratnakara",), old=True),
    work("purush_pariksha", "Purush Pariksha", "The Test of a Man", "पुरुषपरीक्षा", VIDYAPATI, None,
         "14th-15th century", "story",
         "A collection of moral stories about the qualities that make a true man.",
         ("virtue", "conduct"), note="Written in Sanskrit by the Maithili poet Vidyapati.",
         aliases=("Purusha Pariksha",), old=True),
    work("kanyadan", "Kanyadan", "Giving Away a Daughter", "कन्यादान", "Harimohan Jha", 1984, "1933", "novel",
         "A satirical novel about the marriage of an English-educated young man and a village girl with no "
         "schooling.",
         ("marriage", "education", "satire")),
    work("prithviputra", "Prithviputra", "Son of the Soil", "पृथ्वीपुत्र", "Lalit", None, "1965", "novel",
         "Serialised in the magazine Mithila Mihir (1960-64) and published as a book in 1965; translated into "
         "English as Son of the Soil.",
         ("land", "rural life")),
    unverified("navturiya", "Navturiya", "The Young Ones"),
    unverified("parichay", "Parichay", "Introduction"),
    work("patrahin_nagna_gachh", "Patrahin Nagna Gachh", "The Leafless Naked Tree", "पत्रहीन नग्न गाछ",
         "Yatri (Nagarjuna)", 1998, "", "poetry",
         "A collection of poems by Yatri, the Maithili pen name of the Hindi poet Nagarjuna.",
         ("poverty", "protest"), ("Sahitya Akademi Award (1969)",)),
    unverified("marichika", "Marichika", "Mirage"),
]
