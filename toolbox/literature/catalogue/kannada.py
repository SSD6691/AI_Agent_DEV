"""
toolbox/literature/catalogue/kannada.py

Catalogue cards for Kannada literature (see catalogue/__init__.py for the rules the cards follow).
"""

from toolbox.literature.catalogue import work

KARANTH = "K. Shivaram Karanth"
KUVEMPU = "Kuvempu (K. V. Puttappa)"

WORKS = [
    work("kavirajamarga", "Kavirajamarga", "The Royal Road of Poets", "ಕವಿರಾಜಮಾರ್ಗ",
         "Attributed to King Amoghavarsha I and his court poet Srivijaya", None, "c. 850", "treatise",
         "The earliest available work in Kannada: a treatise on poetics and language that also praises the "
         "Kannada land between the Kaveri and the Godavari.",
         ("poetics", "Kannada identity"), old=True),
    work("vachana_sahitya", "Vachana Sahitya", "Vachana literature", "ವಚನ ಸಾಹಿತ್ಯ",
         "Basavanna, Akka Mahadevi, Allama Prabhu and other sharanas", None, "12th century", "devotional",
         "Short prose-poems (vachanas) of the Lingayat saints, in plain Kannada, rejecting caste and empty "
         "ritual in favour of work and devotion.",
         ("equality", "devotion to Shiva", "work as worship"),
         note="A body of literature, not one book.", aliases=("Vachanas",), old=True),
    work("vikramarjuna_vijaya", "Vikramarjuna Vijaya", "The Victory of Arjuna", "ವಿಕ್ರಮಾರ್ಜುನ ವಿಜಯ", "Adikavi Pampa",
         None, "941", "epic",
         "Pampa's Mahabharata, with Arjuna as hero and compared to Pampa's patron Arikesari; a classic of the "
         "champu style that mixes verse and prose.",
         ("Mahabharata", "heroism"), aliases=("Pampa Bharata",), old=True),
    work("mookajjiya_kanasugalu", "Mookajjiya Kanasugalu", "Mookajji's Dreams", "ಮೂಕಜ್ಜಿಯ ಕನಸುಗಳು", KARANTH, 1997,
         "1968", "novel",
         "Mookajji, an old widow with visionary insight, talks with her grandson about history, belief and "
         "human nature.",
         ("faith", "history", "human nature"), ("Jnanpith Award (1977)",)),
    work("samskara", "Samskara", "Rite", "ಸಂಸ್ಕಾರ", "U. R. Ananthamurthy", 2014, "1965", "novel",
         "The death of a rebel in a Brahmin settlement forces the learned Praneshacharya to face questions of "
         "rite, desire and identity; filmed in 1970.",
         ("orthodoxy", "desire", "identity")),
    work("malegalalli_madumagalu", "Malegalalli Madumagalu", "The Bride in the Hills", "ಮಲೆಗಳಲ್ಲಿ ಮದುಮಗಳು",
         KUVEMPU, 1994, "1967", "novel",
         "A vast novel of life in the Malnad hills in the 19th century.",
         ("Malnad", "community life")),
    work("parva", "Parva", "", "ಪರ್ವ", "S. L. Bhyrappa", None, "1979", "novel",
         "The Mahabharata retold realistically, without miracles, through the inner thoughts of its characters.",
         ("Mahabharata", "realism")),
    work("chomana_dudi", "Chomana Dudi", "Choma's Drum", "ಚೋಮನ ದುಡಿ", KARANTH, 1997, "1933", "novel",
         "Choma, a Dalit bonded labourer, longs to farm a piece of land of his own; filmed in 1975.",
         ("caste", "land", "bonded labour")),
    work("marali_mannige", "Marali Mannige", "Back to the Soil", "ಮರಳಿ ಮಣ್ಣಿಗೆ", KARANTH, 1997, "1941", "novel",
         "Three generations of a family on the Karnataka coast, and the pull of the land.",
         ("generations", "land")),
    work("sri_ramayana_darshanam", "Sri Ramayana Darshanam", "The Vision of the Ramayana", "ಶ್ರೀ ರಾಮಾಯಣ ದರ್ಶನಂ",
         KUVEMPU, 1994, "1949", "epic",
         "A modern epic retelling of the Ramayana in which even Ravana is redeemed.",
         ("Ramayana", "redemption"), ("Jnanpith Award (1967)",)),
]
