"""
toolbox/literature/catalogue/manipuri.py

Catalogue cards for Manipuri (Meitei) literature (see catalogue/__init__.py for the rules the cards follow).
Titles are given in Latin letters only; Meetei Mayek spellings are left out rather than guessed.
"""

from toolbox.literature.catalogue import unverified, work

ANGANGHAL = "Hijam Anganghal"
BINODINI = "M. K. Binodini Devi"

WORKS = [
    work("cheitharol_kumbaba", "Cheitharol Kumbaba", "The Royal Chronicle of Manipur", "",
         "Court chroniclers of Manipur", None, "kept over many centuries", "chronicle",
         "The royal chronicle of Manipur, recording kings and events year by year; a basic source for Manipuri "
         "history.",
         ("history", "kingship"), aliases=("Cheitharon Kumpapa",), old=True),
    work("numit_kappa", "Numit Kappa", "Shooting the Sun", "", "Anonymous (ancient Meitei text)", None, "ancient",
         "scripture",
         "An old Meitei text about shooting down one of two suns that once burned the world.",
         ("myth", "creation"), old=True),
    work("khamba_thoibi_sheireng", "Khamba Thoibi Sheireng", "The Epic of Khamba and Thoibi", "", ANGANGHAL, 1943,
         "1940", "epic",
         "An epic retelling the old Moirang love story of Khamba, a poor orphan, and Princess Thoibi, in the "
         "metres of folk song.",
         ("love", "Moirang legends")),
    unverified("jahera", "Jahera"),
    work("madhabi", "Madhabi", "", "", "Lamabam Kamal", 1935, "1930", "novel",
         "Among the first Manipuri novels.",
         ("love", "early fiction")),
    unverified("leipaklei", "Leipaklei", note="Leipaklei is also the name of a flower in Manipuri."),
    unverified("imphal_amasung_magi_ishing", "Imphal Amasung Magi Ishing Nungsitki Phibam",
               "Imphal and Its Water, Air and Life"),
    work("bor_saheb_ongbi_sanatombi", "Bor Saheb Ongbi Sanatombi", "The Maharaja's Daughter and the British "
         "Officer", "", BINODINI, 2011, "1976", "novel",
         "A novel based on the love between Sanatombi, a Manipuri princess, and a British officer.",
         ("love", "colonial history"), ("Sahitya Akademi Award (1979)",)),
    unverified("nongallamdaisida", "Nongallamdaisida"),
    work("asangba_nongjabi", "Asangba Nongjabi", "", "", BINODINI, 2011, "1966", "drama",
         "A collection of plays by M. K. Binodini Devi, whose radio plays are among All India Radio's best "
         "loved Manipuri broadcasts.",
         aliases=("Ashangba Nongjabi",)),
]
