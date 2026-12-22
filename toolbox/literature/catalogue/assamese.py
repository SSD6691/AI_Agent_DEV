"""
toolbox/literature/catalogue/assamese.py

Catalogue cards for Assamese literature (see catalogue/__init__.py for the rules the cards follow).
The two books called Mrityunjay (this Assamese novel and the Marathi novel by Shivaji Sawant) are different
works and both are kept.
"""

from toolbox.literature.catalogue import work

WORKS = [
    work("kirtan_ghosha", "Kirtan Ghosha", "Songs of Praise", "কীৰ্তন ঘোষা", "Srimanta Sankardeva", 1568,
         "15th-16th century", "devotional",
         "The central book of Assamese Vaishnavism: devotional songs retelling stories of Krishna from the "
         "Bhagavata Purana, written in Assamese so that whole congregations could sing them in the namghar.",
         ("bhakti", "Krishna", "Ekasarana Dharma")),
    work("namghosha", "Namghosha", "Proclamation of the Name", "নামঘোষা", "Madhavdev", 1596, "16th century",
         "devotional",
         "About a thousand verses (it is also called Hazari Ghosha) by Sankardeva's chief disciple, praising "
         "the name of God; with the Kirtan Ghosha it is the most revered book of Assamese Vaishnavism.",
         ("bhakti", "the divine name")),
    work("buranji", "Buranji", "Chronicles", "বুৰঞ্জী", "Court chroniclers of the Ahom kingdom", None,
         "13th-19th century", "chronicle",
         "Historical chronicles kept at the Ahom court, first in the Tai Ahom language and later in Assamese "
         "prose; they record kings, wars and embassies and are an early model of Assamese prose.",
         ("history", "Ahom kingdom"), note="A family of chronicles, not a single book.", old=True),
    work("miri_jiyori", "Miri Jiyori", "The Miri Girl", "মিৰি জীয়ৰী", "Rajanikanta Bordoloi", 1939, "1895", "novel",
         "A tragic love story set among the Mising (Miri) people of Assam, by the writer remembered as the "
         "master of the early Assamese novel.",
         ("love", "Mising life")),
    work("haladhiya_charaye", "Haladhiya Charaye Baodhan Khai", "The Yellow Birds Eat the Paddy",
         "হালধীয়া চৰায়ে বাওধান খায়", "Homen Borgohain", 2021, "", "novel",
         "A poor farmer loses his land to the powerful in rural Assam; Jahnu Barua's film of the novel (1988) "
         "won India's National Film Award for Best Feature Film.",
         ("land", "injustice", "rural Assam")),
    work("asimat_jar_heral_seema", "Asimat Jar Heral Seema", "", "অসীমত যাৰ হেৰাল সীমা",
         "Kanchan Baruah (pen name of Bhubanmohan Baruah)", None, "1945", "novel",
         "A popular Assamese novel first published in 1945 and still reprinted; an English translation was "
         "announced in 2020.",
         aliases=("Aseemat Jar Heral Seema", "Asimot Jar Heral Sima", "Ashimat Jar Heral Seema")),
    work("mamare_dhara_tarowal", "Mamare Dhara Tarowal", "The Rusted Sword", "মামৰে ধৰা তৰোৱাল",
         "Indira Goswami (Mamoni Raisom Goswami)", 2011, "1980", "novel",
         "A novel about the exploitation of labourers building a canal in northern India, drawn from the "
         "author's own years there.",
         ("labour", "exploitation"), ("Sahitya Akademi Award (1983)",)),
    work("pita_putra", "Pita Putra", "Father and Son", "পিতা পুত্ৰ", "Homen Borgohain", 2021, "", "novel",
         "A novel of change between two generations, a father and his sons, in an Assamese village.",
         ("generations", "social change"), ("Sahitya Akademi Award (1978)",)),
    work("jangam", "Jangam", "", "জংগম", "Debendranath Acharya", 1981, "", "novel",
         "A novel by an engineer-writer who died young; it received the Sahitya Akademi Award after his death.",
         awards=("Sahitya Akademi Award (1984, posthumous)",)),
    work("mrityunjay_assamese", "Mrityunjay", "Conqueror of Death", "মৃত্যুঞ্জয়", "Birendra Kumar Bhattacharya",
         1997, "1970", "novel",
         "Villagers in Assam join the underground struggle of the 1942 Quit India movement; a novel about "
         "courage, violence and ordinary people in a freedom movement.",
         ("freedom movement", "1942"), ("Jnanpith Award (1979)",),
         note="Not the same book as the Marathi Mrityunjay by Shivaji Sawant."),
]
