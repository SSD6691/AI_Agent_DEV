"""
toolbox/literature/catalogue/gujarati.py

Catalogue cards for Gujarati literature (see catalogue/__init__.py for the rules the cards follow).
Correction to the original list: "Zer To Pidhan Chhe Jani Jani" and "Jher To Pidhan Chhe" are the same novel by
Darshak and share one card.
"""

from toolbox.literature.catalogue import work

MUNSHI = "K. M. Munshi"

WORKS = [
    work("saraswatichandra", "Saraswatichandra", "", "સરસ્વતીચંદ્ર", "Govardhanram Tripathi", 1907, "1887-1901",
         "novel",
         "A four-part novel about the idealistic Saraswatichandra and Kumud, exploring family, society and "
         "reform in 19th-century Gujarat.",
         ("reform", "duty", "love")),
    work("manvini_bhavai", "Manvini Bhavai", "The Comedy of Human Life", "માનવીની ભવાઈ", "Pannalal Patel", 1989,
         "1947", "novel",
         "Village life and a terrible famine in north Gujarat, seen through the love of Kalu and Raju.",
         ("famine", "village life", "love"), ("Jnanpith Award (1985)",)),
    work("karan_ghelo", "Karan Ghelo", "Karan the Mad", "કરણ ઘેલો", "Nandshankar Mehta", 1905, "1866", "novel",
         "The first original Gujarati novel: the story of Karan Vaghela, the last Rajput king of Gujarat, "
         "defeated by the army of Alauddin Khalji.",
         ("history", "downfall")),
    work("satyana_prayogo", "Satyana Prayogo", "The Story of My Experiments with Truth", "સત્યના પ્રયોગો",
         "Mohandas Karamchand Gandhi", 1948, "1925-1929", "autobiography",
         "Gandhi's autobiography, first serialised in Navajivan; it follows his life to 1921 as a series of "
         "experiments with truth and non-violence.",
         ("truth", "non-violence", "self-discipline"),
         aliases=("The Story of My Experiments with Truth", "Satya na Prayogo")),
    work("jher_to_pidhan_chhe", "Zer To Pidhan Chhe Jani Jani", "Knowingly I Drank the Poison",
         "ઝેર તો પીધાં છે જાણી જાણી", "Darshak (Manubhai Pancholi)", 2001, "", "novel",
         "A long novel in several parts about love, sacrifice and ideals.",
         ("love", "sacrifice", "ideals"),
         note="Listed twice in the original list (also as 'Jher To Pidhan Chhe'); merged into one card.",
         aliases=("Jher To Pidhan Chhe", "Jher To Pidhan Chhe Jani Jani", "Zer To Pidhan Chhe")),
    work("patan_ni_prabhuta", "Patan Ni Prabhuta", "The Glory of Patan", "પાટણની પ્રભુતા", MUNSHI, 1971, "1916",
         "novel",
         "The first of Munshi's historical novels about the Solanki kingdom of Patan.",
         ("history", "power")),
    work("gujarat_no_nath", "Gujarat No Nath", "The Lord of Gujarat", "ગુજરાતનો નાથ", MUNSHI, 1971, "1917", "novel",
         "The second novel of Munshi's Patan series, set in the age of King Jayasimha Siddharaja.",
         ("history", "statecraft")),
    work("bhadrambhadra", "Bhadrambhadra", "", "ભદ્રંભદ્ર", "Ramanbhai Nilkanth", 1928, "1900", "humour",
         "A comic novel mocking a pompous orthodox pedant who speaks an over-Sanskritised Gujarati; a classic "
         "of Gujarati humour.",
         ("satire", "orthodoxy")),
    work("dariyalal", "Dariyalal", "", "દરિયાલાલ", "Gunvantrai Acharya", 1965, "1938", "novel",
         "A sea-adventure novel about Gujarati seafarers and traders.",
         ("the sea", "adventure", "trade")),
]
