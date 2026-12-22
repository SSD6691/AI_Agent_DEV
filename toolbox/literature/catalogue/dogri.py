"""
toolbox/literature/catalogue/dogri.py

Catalogue cards for Dogri literature (see catalogue/__init__.py for the rules the cards follow).
Correction to the original list: Nami Chetna is a literary magazine, not a book.
"""

from toolbox.literature.catalogue import unverified, work

WORKS = [
    work("nami_chetna", "Nami Chetna", "New Awareness", "", "Edited by Ram Nath Shastri", None,
         "1953 onwards", "magazine",
         "A Dogri literary magazine: its first number was brought out by the Dogra Mandal, Delhi, in 1953; it "
         "later passed to the Dogri Sanstha and ran for 88 issues.",
         ("Dogri revival",), note="A magazine, not a book."),
    work("phull_bina_dali", "Phull Bina Dali", "A Branch without Flowers", "", "Srivats Vikal", None,
         "", "novel",
         "A novel on widow remarriage in Dogra society.",
         ("widow remarriage", "social reform"), ("Sahitya Akademi Award (1972)",)),
    unverified("dharati_mata", "Dharati Mata", "Mother Earth"),
    work("kunju_chanchalo", "Kunju Chanchalo", "", "", "N. D. Jamwal", None, "", "drama",
         "A play based on a folk love story of the Duggar region, about 400 years old: Kunju, a soldier of the "
         "Raja, loves Chanchalo, a maid of the Rani.",
         ("love", "folk tradition")),
    work("bawa_jitto", "Bawa Jitto", "", "", "Ram Nath Shastri", None, "1985", "drama",
         "A play that turned the oral legend of Bawa Jit Mal, an honest farmer who stood up to an oppressive "
         "system, into a structured drama; widely staged.",
         ("justice", "folk hero"),
         note="A verse play on the same hero, in the karak folk-ballad style, is by Gyan Singh."),
    work("meri_kavita_mere_geet", "Meri Kavita Mere Geet", "My Poems, My Songs", "मेरी कविता मेरे गीत",
         "Padma Sachdev", 2021, "", "poetry",
         "The first poetry collection of Padma Sachdev, the best-known modern Dogri poet.",
         ("love", "Duggar life"), ("Sahitya Akademi Award (1971)",)),
    unverified("sone_di_chidi", "Sone Di Chidi", "The Golden Bird"),
    unverified("dudh_lahoo_zehar", "Dudh Lahoo Zehar", "Milk, Blood, Poison"),
    unverified("jangal_de_jeev", "Jangal De Jeev", "Creatures of the Forest"),
    work("nanga_rukh", "Nanga Rukh", "The Naked Tree", "", "O. P. Sharma 'Sarathi'", None, "", "novel",
         "A Dogri novel that won the Sahitya Akademi Award.",
         awards=("Sahitya Akademi Award (1979)",)),
]
