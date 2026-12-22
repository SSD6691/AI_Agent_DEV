"""
toolbox/literature/catalogue/punjabi.py

Catalogue cards for Punjabi literature (see catalogue/__init__.py for the rules the cards follow).
"""

from toolbox.literature.catalogue import work

NANAK_SINGH = "Nanak Singh"
AMRITA = "Amrita Pritam"

WORKS = [
    work("guru_granth_sahib", "Guru Granth Sahib", "", "ਗੁਰੂ ਗ੍ਰੰਥ ਸਾਹਿਬ",
         "Compiled by Guru Arjan (1604); completed by Guru Gobind Singh", None, "1604-1706", "scripture",
         "The scripture of the Sikhs: hymns of six Sikh Gurus and of saints such as Kabir, Namdev and Sheikh "
         "Farid, written in Gurmukhi and arranged by raga.",
         ("devotion", "equality", "the divine name"), aliases=("Adi Granth",), old=True),
    work("heer_ranjha", "Heer Ranjha", "", "ਹੀਰ ਰਾਂਝਾ", "Waris Shah", 1798, "1766", "poetry",
         "Waris Shah's verse telling of the tragic love of Heer and Ranjha, the most famous Punjabi qissa.",
         ("love", "society"), aliases=("Heer", "Heer Waris Shah")),
    work("mirza_sahiban", "Mirza Sahiban", "", "ਮਿਰਜ਼ਾ ਸਾਹਿਬਾਂ", "Peelu", None, "16th-17th century", "poetry",
         "The love and death of Mirza and Sahiban; Peelu's version is the best-known telling of the qissa.",
         ("love", "tragedy"), old=True),
    work("chitta_lahu", "Chitta Lahu", "White Blood", "ਚਿੱਟਾ ਲਹੂ", NANAK_SINGH, 1971, "1932", "novel",
         "A novel against social hypocrisy and the treatment of women.",
         ("hypocrisy", "women")),
    work("pinjar", "Pinjar", "The Skeleton", "ਪਿੰਜਰ", AMRITA, 2005, "1950", "novel",
         "Puro, a Hindu girl abducted before Partition, makes a life with her abductor; filmed in 2003.",
         ("Partition", "women", "identity")),
    work("pavitar_papi", "Pavitar Papi", "The Sanctified Sinner", "ਪਵਿੱਤਰ ਪਾਪੀ", NANAK_SINGH, 1971, "1942",
         "novel",
         "A watchmaker's apprentice and his hidden love for his master's daughter.",
         ("love", "sacrifice")),
    work("marhi_da_deeva", "Marhi Da Deeva", "The Last Flicker", "ਮੜ੍ਹੀ ਦਾ ਦੀਵਾ", "Gurdial Singh", 2016, "1964",
         "novel",
         "Jagsir, a Dalit farm worker, in a Punjab village; filmed in 1989.",
         ("caste", "village life")),
    work("sunehray", "Sunehray", "Messages", "ਸੁਨੇਹੜੇ", AMRITA, 2005, "1955", "poetry",
         "A poetry collection; it made Amrita Pritam the first woman to win the Sahitya Akademi Award.",
         ("love", "longing"), ("Sahitya Akademi Award (1956)",), aliases=("Sunehre", "Sunehade")),
    work("loona", "Loona", "", "ਲੂਣਾ", "Shiv Kumar Batalvi", 1973, "1965", "epic",
         "The old legend of Puran Bhagat retold as a verse play from the side of Loona, the young queen, as a "
         "woman wronged.",
         ("women", "legend retold"), ("Sahitya Akademi Award (1967)",), aliases=("Luna",)),
    work("rani_tatt", "Rani Tatt", "", "ਰਾਣੀ ਤੱਤ", "Harmanjeet Singh", None, "", "poetry",
         "A collection of poems and prose pieces by a young Punjabi poet, widely read since its publication.",
         ("Punjab", "love", "memory")),
]
