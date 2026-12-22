"""
toolbox/literature/catalogue/marathi.py

Catalogue cards for Marathi literature (see catalogue/__init__.py for the rules the cards follow).
The Marathi Mrityunjay (Shivaji Sawant) is a different book from the Assamese Mrityunjay.
"""

from toolbox.literature.catalogue import work

WORKS = [
    work("dnyaneshwari", "Dnyaneshwari", "", "ज्ञानेश्वरी", "Sant Dnyaneshwar", 1296, "1290", "scripture",
         "A commentary on the Bhagavad Gita in about 9,000 ovi verses of Old Marathi; a foundation of the "
         "Varkari devotional tradition.",
         ("Bhagavad Gita", "devotion", "philosophy"), aliases=("Jnaneshwari", "Bhavartha Deepika")),
    work("tukaram_gatha", "Tukaram Gatha", "The Songs of Tukaram", "तुकाराम गाथा", "Sant Tukaram", 1650,
         "17th century", "devotional",
         "Thousands of abhangas (devotional songs) to Vitthal of Pandharpur, in the plain speech of the people.",
         ("devotion", "Vitthal", "equality")),
    work("yayati", "Yayati", "", "ययाति", "V. S. Khandekar", 1976, "1959", "novel",
         "The myth of King Yayati, who borrowed his son's youth, retold as a novel about endless desire.",
         ("desire", "myth"), ("Sahitya Akademi Award (1960)", "Jnanpith Award (1974)")),
    work("mrityunjay_marathi", "Mrityunjay", "Conqueror of Death", "मृत्युंजय", "Shivaji Sawant", 2002, "1967",
         "novel",
         "The life of Karna told in the voices of Karna, Kunti, Duryodhana, Krishna and others.",
         ("Karna", "Mahabharata"), note="Not the same book as the Assamese Mrityunjay."),
    work("shriman_yogi", "Shriman Yogi", "", "श्रीमान योगी", "Ranjit Desai", 1992, "1968", "novel",
         "A biographical novel of Chhatrapati Shivaji.",
         ("Shivaji", "history")),
    work("shyamchi_aai", "Shyamchi Aai", "Shyam's Mother", "श्यामची आई", "Sane Guruji", 1950, "1935", "story",
         "Shyam tells his friends, night after night, of his mother and the values she taught him.",
         ("mother", "values", "childhood")),
    work("kosala", "Kosala", "The Cocoon", "कोसला", "Bhalchandra Nemade", None, "1963", "novel",
         "Pandurang Sangvikar, a student in Pune, narrates his aimless college years; a landmark of modern "
         "Marathi fiction.",
         ("youth", "alienation")),
    work("banagarwadi", "Banagarwadi", "", "बनगरवाडी", "Vyankatesh Madgulkar", 2001, "1955", "novel",
         "A young teacher's year in a remote village of shepherds.",
         ("village life", "shepherds")),
    work("natasamrat", "Natasamrat", "The Emperor of Actors", "नटसम्राट", "V. V. Shirwadkar 'Kusumagraj'", 1999,
         "1970", "drama",
         "An aging Shakespearean actor, Ganpatrao Belwalkar, hands his property to his children and is pushed "
         "out of their homes.",
         ("old age", "family", "theatre"), ("Sahitya Akademi Award (1974)",)),
    work("batatyachi_chawl", "Batatyachi Chawl", "", "बटाट्याची चाळ", "P. L. Deshpande", 2000, "1958", "humour",
         "Humorous sketches of the residents of a Bombay chawl.",
         ("humour", "city life")),
]
