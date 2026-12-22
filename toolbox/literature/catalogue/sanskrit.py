"""
toolbox/literature/catalogue/sanskrit.py

Catalogue cards for Sanskrit literature (see catalogue/__init__.py for the rules the cards follow).
Free texts (public-domain English translations on Project Gutenberg): the Gita (Edwin Arnold), the Ramayana
(Ralph T. H. Griffith), the Mahabharata volume 1 (Kisari Mohan Ganguli), Shakuntala and the Cloud-Messenger
(Arthur W. Ryder).
"""

from toolbox.literature.catalogue import work

KALIDASA = "Kalidasa"

WORKS = [
    work("mahabharata", "Mahabharata", "", "महाभारतम्", "Vyasa (by tradition)", None, "c. 400 BCE - 400 CE",
         "epic",
         "The great epic of the war between the Pandavas and the Kauravas, about 100,000 verses in its longest "
         "form; it contains the Bhagavad Gita.",
         ("dharma", "war", "family"), texts=("gutenberg_15474",), old=True),
    work("ramayana", "Ramayana", "", "रामायणम्", "Valmiki", None, "c. 500 BCE - 100 BCE (debated)", "epic",
         "Rama's exile, the abduction of Sita by Ravana and her rescue; honoured as the adikavya, the first "
         "poem.",
         ("dharma", "Rama", "loyalty"), texts=("gutenberg_24869",), aliases=("Valmiki Ramayana",), old=True),
    work("bhagavad_gita", "Bhagavad Gita", "The Song of the Lord", "भगवद्गीता", "Vyasa (part of the Mahabharata)",
         None, "c. 2nd century BCE (debated)", "scripture",
         "700 verses in 18 chapters: Krishna's teaching to Arjuna on the battlefield about duty, devotion and "
         "knowledge.",
         ("duty", "devotion", "knowledge"), texts=("gutenberg_2388",), aliases=("Gita", "Bhagavadgita"),
         old=True),
    work("rigveda", "Rigveda", "", "ऋग्वेद", "Ancient rishis (anonymous)", None, "c. 1500-1200 BCE", "scripture",
         "1,028 hymns in ten books (mandalas) to Agni, Indra, Soma and other deities; the oldest Indian text.",
         ("hymns", "ritual", "cosmos"), aliases=("Rig Veda", "Rgveda"), old=True),
    work("abhijnanashakuntalam", "Abhijnanashakuntalam", "The Recognition of Shakuntala", "अभिज्ञानशाकुन्तलम्",
         KALIDASA, None, "c. 4th-5th century CE", "drama",
         "King Dushyanta marries Shakuntala in a forest hermitage, forgets her under a curse and finds her "
         "again through a ring.",
         ("love", "memory", "nature"), texts=("gutenberg_16659",), aliases=("Shakuntala", "Sakuntala"),
         old=True),
    work("meghaduta", "Meghaduta", "The Cloud-Messenger", "मेघदूतम्", KALIDASA, None, "c. 4th-5th century CE",
         "poetry",
         "An exiled yaksha asks a cloud to carry a message to his wife in the Himalaya, describing India on the "
         "way; written in the mandakranta ('slow-stepping') metre.",
         ("longing", "nature", "journey"), texts=("gutenberg_16659",), aliases=("Cloud Messenger",), old=True),
    work("arthashastra", "Arthashastra", "The Science of Wealth and Statecraft", "अर्थशास्त्रम्",
         "Kautilya (Chanakya, by tradition)", None, "c. 3rd century BCE - 3rd century CE (debated)", "treatise",
         "A treatise on statecraft, economics, law, espionage and war.",
         ("statecraft", "economics"), aliases=("Arthasastra",), old=True),
    work("panchatantra", "Panchatantra", "Five Books", "पञ्चतन्त्रम्", "Vishnu Sharma (by tradition)", None,
         "c. 300 BCE - 300 CE (debated)", "story",
         "Animal fables in five books, told as lessons in wise conduct for three princes; translated across "
         "the world.",
         ("wisdom", "fables"), aliases=("Pancatantra",), old=True),
    work("kadambari", "Kadambari", "", "कादम्बरी", "Banabhatta (completed by his son Bhushanabhatta)", None,
         "7th century", "novel",
         "A prose romance of love across several births; in some Indian languages 'kadambari' has come to mean "
         "'novel'.",
         ("love", "rebirth"), old=True),
    work("natyashastra", "Natyashastra", "The Treatise on Drama", "नाट्यशास्त्रम्", "Bharata Muni", None,
         "c. 200 BCE - 200 CE", "treatise",
         "The ancient treatise on drama, dance and music; it sets out the theory of rasa.",
         ("drama", "rasa", "music"), aliases=("Natya Shastra",), old=True),
]
