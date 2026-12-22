"""
toolbox/literature/catalogue/santali.py

Catalogue cards for Santali literature (see catalogue/__init__.py for the rules the cards follow).
Correction to the original list: "Mare Hapramko Reak Katha" and "Horkoren Mare Hapramko Reak Katha" are the same
work and share one card. Related public-domain books - C. H. Bompas, Folklore of the Santal Parganas (1909) and
A. Campbell, Santal Folk Tales (1891) - are offered as free texts for the language.
"""

from toolbox.literature.catalogue import unverified, work

WORKS = [
    unverified("hor_kahniko", "Hor Kahniko", "Santal Stories",
               note="The free folk-tale collections by Bompas and Campbell (see Free texts) are related reading."),
    work("mare_hapramko_reak_katha", "Horkoren Mare Hapramko Reak Katha", "The Traditions of the Santal Ancestors",
         "", "Told by the guru Kolean; written down by L. O. Skrefsrud", 1910, "1887", "chronicle",
         "The traditions, origin story and customs of the Santals as told by an elder, Kolean, and written down "
         "by the Norwegian missionary Lars Olsen Skrefsrud.",
         ("origins", "customs", "oral tradition"),
         note="Listed twice in the original list (with and without 'Horkoren'); merged into one card.",
         aliases=("Mare Hapramko Reak Katha", "Horkoren Mare Hapramko Reak Katha")),
    work("kherwal_bonso_dhorom_puthi", "Kherwal Bonso Dhorom Puthi", "The Religious Book of the Kherwal Race", "",
         "Majhi Ramdas Tudu 'Reska'", 1951, "1894", "treatise",
         "A book on the religion, rituals and traditions of the Kherwal (Santal) people by an early recorder of "
         "Santal religious practice.",
         ("religion", "ritual", "identity")),
    unverified("chando_bonga", "Chando Bonga",
               note="Chando is the name of the supreme being in Santal belief; the book meant is not clear."),
    work("binti", "Binti", "Recitations", "", "Oral tradition", None, "traditional", "folk",
         "The traditional recitation of the Santal creation story and the ancestors' wanderings, chanted by a "
         "guru at ceremonies.",
         ("creation story", "ritual"), note="A genre of oral recitation, not a single book.", old=True),
    unverified("sagen_sakam", "Sagen Sakam", "The Fresh Leaf"),
    work("bhurka_ipil", "Bhurka Ipil", "The Morning Star", "", "Shyam Sundar Hembrom", None, "", "poetry",
         "A work by Shyam Sundar Hembrom, a Santali writer and social reformer from Odisha who spoke out "
         "against witch-hunting.",
         ("reform",)),
    unverified("atu_orak", "Atu Orak", "Village Home"),
    unverified("champa_baha", "Champa Baha", "The Champa Flower"),
]
