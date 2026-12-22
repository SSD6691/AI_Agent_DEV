"""
toolbox/literature/catalogue/sindhi.py

Catalogue cards for Sindhi literature (see catalogue/__init__.py for the rules the cards follow).
Suhni Mehar, Sasui Punhun and Umar Marui are folk romances; Shah Abdul Latif retold them in Shah Jo Risalo.
"""

from toolbox.literature.catalogue import unverified, work

LATIF = "Shah Abdul Latif Bhittai"

WORKS = [
    work("shah_jo_risalo", "Shah Jo Risalo", "The Message of Shah", "شاھ جو رسالو", LATIF, 1752, "18th century",
         "poetry",
         "Poems arranged in surs (musical chapters), many retelling folk romances such as Sasui-Punhun, "
         "Suhni-Mehar and Umar-Marui; the best-loved book in Sindhi.",
         ("Sufi love", "folk heroines", "the divine")),
    work("sami_ja_sloka", "Sami Ja Sloka", "The Verses of Sami", "", "Sami (Chainrai Bachomal)", 1850,
         "18th-19th century", "poetry",
         "Vedantic verses (sloks) by the Hindu mystic poet Sami.",
         ("Vedanta", "inner truth"), aliases=("Sami Ja Shloka",)),
    work("sachal_jo_kalam", "Sachal Jo Kalam", "The Poetry of Sachal", "", "Sachal Sarmast", 1827,
         "18th-19th century", "poetry",
         "Ecstatic Sufi poetry in Sindhi, Siraiki, Persian and Urdu by the poet of Daraza near Khairpur.",
         ("Sufism", "unity of being")),
    work("zeenat", "Zeenat", "", "زينت", "Mirza Kalich Beg", 1929, "1890", "novel",
         "Counted as the first original Sindhi novel; it argues for the education of Muslim women.",
         ("education of women", "reform"), aliases=("Zinat",)),
    unverified("pakhiara_valar_khan_vichhria", "Pakhiara Valar Khan Vichhria", "Birds Separated from the Flock"),
    work("suhni_mehar", "Suhni Mehar", "", "سهڻي ميھار", "Folk romance (retold in Shah Jo Risalo)", None,
         "folk tradition", "folk",
         "Suhni swims across the Indus each night to meet Mehar, a herdsman, and drowns when her baked clay pot "
         "is swapped for an unbaked one.",
         ("love", "devotion"), aliases=("Sohni Mahiwal",), old=True),
    work("sasui_punhun", "Sasui Punhun", "", "سسئي پنھون", "Folk romance (retold in Shah Jo Risalo)", None,
         "folk tradition", "folk",
         "Sasui searches the desert for her husband Punhun after his brothers carry him away.",
         ("love", "search"), aliases=("Sassui Punnhun",), old=True),
    work("umar_marui", "Umar Marui", "", "عمر مارئي", "Folk romance (retold in Shah Jo Risalo)", None,
         "folk tradition", "folk",
         "Marui, a village girl held captive by King Umar of Umarkot, refuses his riches and stays loyal to her "
         "people.",
         ("loyalty", "homeland"), old=True),
    work("dodo_chanesar", "Dodo Chanesar", "", "دودو چنيسر", "Folk epic", None, "folk tradition", "folk",
         "A folk epic of the Soomra age about the rival brothers Dodo and Chanesar and the war that follows.",
         ("heroism", "rivalry"), old=True),
    unverified("pirh_phuti", "Pirh Phuti"),
]
