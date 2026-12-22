"""
toolbox/literature/catalogue/konkani.py

Catalogue cards for Konkani literature (see catalogue/__init__.py for the rules the cards follow).
Several titles on the original list could not be confirmed and are kept as title-only cards.
"""

from toolbox.literature.catalogue import unverified, work

WORKS = [
    work("karmelin", "Karmelin", "", "कार्मेलिन", "Damodar Mauzo", None, "1981", "novel",
         "Karmelin, a Goan woman, goes to work in the Gulf and faces exploitation there and at home.",
         ("migration", "women", "exploitation"), ("Sahitya Akademi Award (1983)",)),
    work("acchev", "Acchev", "The Upheaval", "अच्छेव", "Pundalik Naik", None, "1977", "novel",
         "A Goan village is torn apart by open-cast mining; the first Konkani novel translated into English "
         "(The Upheaval, 2002).",
         ("mining", "environment", "village life"), aliases=("Achhev",)),
    unverified("sanvsarantlo_ekalo", "Sanvsarantlo Ekalo", "Alone in the World"),
    unverified("bhangarachem_suknem", "Bhangarachem Suknem", "The Golden Bird"),
    work("krista_purana", "Krista Purana", "The Christian Purana", "", "Thomas Stephens", 1619, "1616", "epic",
         "A long poem on the Bible story and the life of Christ in a Marathi-Konkani literary language, written "
         "in the Purana style by an English Jesuit in Goa and printed in Roman letters.",
         ("Christianity", "Purana form"), aliases=("Kristapurana", "Christian Purana"),
         note="Its language is mainly literary Marathi with Konkani elements."),
    unverified("mog_ani_maypas", "Mog Ani Maypas", "Love and Affection"),
    unverified("vauraddeancho_ixtt", "Vauraddeancho Ixtt", "The Workers' Friend"),
    unverified("darya_gazota", "Darya Gazota", "The Sea Roars"),
    unverified("hanv_konn", "Hanv Konn", "Who Am I"),
    unverified("pisso", "Pisso", "Mad"),
]
