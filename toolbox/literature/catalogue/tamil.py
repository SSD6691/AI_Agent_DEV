"""
toolbox/literature/catalogue/tamil.py

Catalogue cards for Tamil literature (see catalogue/__init__.py for the rules the cards follow).
Correction to the original list: "Kambaramayanam" and "Kamba Ramayanam" are the same work and share one card.
"""

from toolbox.literature.catalogue import work

KALKI = "Kalki (R. Krishnamurthy)"

WORKS = [
    work("tirukkural", "Tirukkural", "Sacred Couplets", "திருக்குறள்", "Thiruvalluvar", None,
         "c. 1st century BCE - 5th century CE (debated)", "poetry",
         "1,330 two-line couplets (kurals) in 133 chapters on virtue (aram), wealth (porul) and love (inbam); "
         "the most widely translated Tamil book.",
         ("ethics", "statecraft", "love"), aliases=("Thirukkural", "Kural"), old=True),
    work("silappatikaram", "Silappatikaram", "The Tale of an Anklet", "சிலப்பதிகாரம்", "Ilango Adigal", None,
         "c. 5th-6th century CE (debated)", "epic",
         "Kannagi's husband Kovalan is wrongly executed in Madurai; she proves his innocence with her anklet and "
         "the city burns.",
         ("justice", "chastity", "kingship"), aliases=("Silappadikaram", "Cilappatikaram"), old=True),
    work("manimekalai", "Manimekalai", "", "மணிமேகலை", "Seethalai Sathanar", None, "c. 6th century CE (debated)",
         "epic",
         "The daughter of Kovalan and Madhavi becomes a Buddhist nun; a sequel to the Silappatikaram.",
         ("Buddhism", "renunciation"), old=True),
    work("tolkappiyam", "Tolkappiyam", "", "தொல்காப்பியம்", "Tolkappiyar", None, "date debated (centuries BCE-CE)",
         "grammar",
         "The oldest surviving Tamil grammar, on letters, words and the subject matter (porul) of poetry.",
         ("grammar", "poetics"), old=True),
    work("kambaramayanam", "Kambaramayanam", "Kamban's Ramayana", "கம்பராமாயணம்", "Kambar", None, "12th century",
         "epic",
         "The Ramayana retold in Tamil, admired for its music and its portraits of Rama, Sita and Ravana.",
         ("Rama", "devotion"),
         note="Listed twice in the original list (also as 'Kamba Ramayanam'); merged into one card.",
         aliases=("Kamba Ramayanam", "Ramavataram"), old=True),
    work("ponniyin_selvan", "Ponniyin Selvan", "The Son of Ponni", "பொன்னியின் செல்வன்", KALKI, 1954, "1950-1954",
         "novel",
         "A historical novel about the early life of the Chola king Rajaraja I, first serialised in Kalki "
         "magazine.",
         ("history", "Chola empire", "intrigue")),
    work("sivagamiyin_sabatham", "Sivagamiyin Sabatham", "Sivagami's Vow", "சிவகாமியின் சபதம்", KALKI, 1954,
         "1944-1946", "novel",
         "Sivagami, a dancer, in the time of the Pallava king Narasimhavarman and his wars with the Chalukyas.",
         ("history", "art", "war")),
    work("thiruppavai", "Thiruppavai", "", "திருப்பாவை", "Andal", None, "8th century", "devotional",
         "Thirty songs by the woman saint Andal, sung in the month of Margazhi.",
         ("devotion to Vishnu", "dawn vows"), aliases=("Tiruppavai",), old=True),
    work("tevaram", "Tevaram", "", "தேவாரம்", "Appar, Sambandar and Sundarar", None, "7th-8th century",
         "devotional",
         "Hymns to Shiva by the three great Nayanar saints, still sung in Tamil temples.",
         ("devotion to Shiva",), aliases=("Thevaram",), old=True),
]
