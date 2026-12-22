"""
toolbox/literature/catalogue/urdu.py

Catalogue cards for Urdu literature (see catalogue/__init__.py for the rules the cards follow). Urdu was not on
the original list; these ten works were added with the language (approved plan).
"""

from toolbox.literature.catalogue import work

WORKS = [
    work("diwan_e_ghalib", "Diwan-e-Ghalib", "The Collected Ghazals of Ghalib", "دیوانِ غالب", "Mirza Ghalib", 1869,
         "1841", "poetry",
         "Ghalib's Urdu ghazals, famous for wit, doubt and depth of feeling.",
         ("love", "doubt", "the human condition"), aliases=("Ghalib",)),
    work("bang_e_dra", "Bang-e-Dra", "The Call of the Marching Bell", "بانگِ درا", "Muhammad Iqbal", 1938, "1924",
         "poetry",
         "Iqbal's first Urdu collection; it includes 'Saare Jahan Se Achchha'.",
         ("selfhood", "nation", "faith")),
    work("umrao_jaan_ada", "Umrao Jaan Ada", "", "امراؤ جان ادا", "Mirza Hadi Ruswa", 1931, "1899", "novel",
         "A Lucknow courtesan tells the story of her life; often called the first true Urdu novel.",
         ("Lucknow", "women", "fate")),
    work("mirat_ul_uroos", "Mirat-ul-Uroos", "The Bride's Mirror", "مرآۃ العروس", "Deputy Nazir Ahmad", 1912, "1869",
         "novel",
         "Two sisters, Akbari and Asghari, show the value of good sense and education for women; an early Urdu "
         "novel.",
         ("education of women", "household")),
    work("aag_ka_darya", "Aag Ka Darya", "River of Fire", "آگ کا دریا", "Qurratulain Hyder", 2007, "1959", "novel",
         "A river of fire through 2,500 years of Indian history, with characters who return in each age.",
         ("history", "time", "Partition")),
    work("kulliyat_e_mir", "Kulliyat-e-Mir", "The Collected Poems of Mir", "کلیاتِ میر", "Mir Taqi Mir", 1810,
         "18th century", "poetry",
         "The collected poetry of Mir, master of the Urdu ghazal of grief and love.",
         ("love", "grief")),
    work("toba_tek_singh", "Toba Tek Singh", "", "ٹوبہ ٹیک سنگھ", "Saadat Hasan Manto", 1955, "1955", "story",
         "After Partition, the inmates of a Lahore asylum are exchanged between India and Pakistan.",
         ("Partition", "madness", "belonging")),
    work("musaddas_e_hali", "Musaddas-e-Hali", "The Ebb and Flow of Islam", "مسدسِ حالی", "Altaf Hussain Hali", 1914,
         "1879", "poetry",
         "A long poem in six-line stanzas on the rise and decline of Muslim civilisation.",
         ("history", "reform")),
    work("kafan", "Kafan", "The Shroud", "کفن", "Premchand", 1936, "1936", "story",
         "A father and son spend the money collected for a shroud on food and drink; Premchand's last great "
         "story, written in both Hindi and Urdu.",
         ("poverty", "dehumanisation")),
    work("udaas_naslain", "Udaas Naslain", "The Weary Generations", "اداس نسلیں", "Abdullah Hussain", 2015, "1963",
         "novel",
         "A sweeping novel of the First World War, the freedom movement and Partition.",
         ("history", "Partition")),
]
