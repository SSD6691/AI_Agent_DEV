"""
toolbox/literature/catalogue/telugu.py

Catalogue cards for Telugu literature (see catalogue/__init__.py for the rules the cards follow).
"""

from toolbox.literature.catalogue import work

WORKS = [
    work("andhra_mahabharatam", "Andhra Mahabharatam", "The Telugu Mahabharata", "ఆంధ్ర మహాభారతము",
         "Nannaya, Tikkana and Errana (the Kavitrayam)", None, "11th-14th century", "epic",
         "The Mahabharata in Telugu by the 'poet-trio'; Nannaya's part marks the start of Telugu literature.",
         ("Mahabharata", "dharma"), old=True),
    work("amuktamalyada", "Amuktamalyada", "She Who Gave the Garland She Had Worn", "ఆముక్తమాల్యద",
         "Krishnadevaraya", 1529, "16th century", "epic",
         "The story of Andal (Goda) and her marriage to Vishnu, written by the Vijayanagara emperor.",
         ("devotion", "kingship")),
    work("manu_charitra", "Manu Charitra", "The Story of Manu", "మనుచరిత్ర", "Allasani Peddana", None,
         "16th century", "epic",
         "The story of the birth of Svarochisha Manu; a model of the Telugu prabandha.",
         ("love", "prabandha"), aliases=("Manucharitramu",), old=True),
    work("sumati_satakam", "Sumathi Shatakamu", "A Hundred Verses to the Wise", "సుమతీ శతకము",
         "Attributed to Baddena", None, "13th century", "poetry",
         "Moral verses, each ending with 'sumatee' (O wise one); learned by children for generations.",
         ("ethics", "proverbs"), aliases=("Sumati Satakam",), old=True),
    work("vemana_padyalu", "Vemana Padyalu", "Verses of Vemana", "వేమన పద్యాలు", "Vemana", None,
         "17th-18th century (debated)", "poetry",
         "Short, sharp verses ending 'Vishwadabhirama vinura vema', criticising caste and hypocrisy.",
         ("social criticism", "wisdom"), old=True),
    work("kanyasulkam", "Kanyasulkam", "Bride Price", "కన్యాశుల్కం", "Gurajada Apparao", 1915, "1892", "drama",
         "A satirical play against the custom of selling young girls in marriage (bride-price), written in "
         "spoken Telugu.",
         ("social reform", "satire")),
    work("veyipadagalu", "Veyipadagalu", "The Thousand Hoods", "వేయిపడగలు", "Viswanatha Satyanarayana", 1976,
         "1934", "novel",
         "A large novel on the decline of traditional village life under modern change.",
         ("tradition", "change")),
    work("barrister_parvateesam", "Barrister Parvateesam", "", "బారిష్టరు పార్వతీశం", "Mokkapati Narasimha Sastry",
         1973, "1924", "humour",
         "A comic novel about a village man's journey to England to become a barrister.",
         ("humour", "travel")),
    work("maha_prasthanam", "Maha Prasthanam", "The Great Journey", "మహాప్రస్థానం", "Sri Sri (Srirangam Srinivasa "
         "Rao)", 1983, "1950", "poetry",
         "Revolutionary poems for workers and the poor that changed modern Telugu poetry.",
         ("revolution", "the working class")),
    work("alpajeevi", "Alpajeevi", "A Small Life", "అల్పజీవి", "Rachakonda Viswanatha Sastry", 1993, "1953", "novel",
         "Subbayya, a timid clerk; an early stream-of-consciousness novel in Telugu.",
         ("fear", "inner life")),
]
