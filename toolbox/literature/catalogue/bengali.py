"""
toolbox/literature/catalogue/bengali.py

Catalogue cards for Bengali literature (see catalogue/__init__.py for the rules the cards follow).
Gitanjali links to Tagore's own English version on Project Gutenberg (public domain).
"""

from toolbox.literature.catalogue import work

TAGORE = "Rabindranath Tagore"

WORKS = [
    work("gitanjali", "Gitanjali", "Song Offerings", "গীতাঞ্জলি", TAGORE, 1941, "1910 (English version 1912)",
         "poetry",
         "Devotional songs addressed to a personal God, full of images of nature and everyday life. Tagore's "
         "own English prose versions (1912) made him the first non-European Nobel laureate in literature.",
         ("devotion", "nature", "the divine in daily life"), ("Nobel Prize in Literature (1913)",),
         texts=("gutenberg_7164",)),
    work("pather_panchali", "Pather Panchali", "Song of the Road", "পথের পাঁচালী", "Bibhutibhushan Bandyopadhyay",
         1950, "1929", "novel",
         "The childhood of Apu and his sister Durga in a poor Brahmin family in a Bengal village; Satyajit "
         "Ray's 1955 film made the story known worldwide.",
         ("childhood", "poverty", "village life")),
    work("devdas", "Devdas", "", "দেবদাস", "Sarat Chandra Chattopadhyay", 1938, "1917", "novel",
         "Kept from marrying his childhood love Paro by family pride and caste, Devdas destroys himself with "
         "drink; one of the most filmed Indian novels.",
         ("love", "caste", "self-destruction")),
    work("anandamath", "Anandamath", "The Abbey of Bliss", "আনন্দমঠ", "Bankim Chandra Chattopadhyay", 1894, "1882",
         "novel",
         "A novel set against the Bengal famine of 1770 and the Sannyasi rebellion; its song 'Vande Mataram' "
         "became India's national song.",
         ("patriotism", "famine", "rebellion")),
    work("choker_bali", "Choker Bali", "Sand in the Eye", "চোখের বালি", TAGORE, 1941, "1903", "novel",
         "Binodini, a young widow, enters a Calcutta household and unsettles every life in it; an early "
         "psychological novel about desire and the lot of widows.",
         ("widowhood", "desire", "jealousy")),
    work("aranyak", "Aranyak", "Of the Forest", "আরণ্যক", "Bibhutibhushan Bandyopadhyay", 1950, "1939", "novel",
         "A young manager sent to clear the forests of Bihar for farming records the land and people he comes "
         "to love - and helps to destroy.",
         ("forest", "nature", "loss")),
    work("gora", "Gora", "", "গোরা", TAGORE, 1941, "1910", "novel",
         "Gora, a fierce Hindu nationalist, learns that he was born to Irish parents; a novel about religion, "
         "caste and what it means to be Indian.",
         ("identity", "religion", "nationalism")),
    work("shesher_kobita", "Shesher Kobita", "The Last Poem", "শেষের কবিতা", TAGORE, 1941, "1929", "novel",
         "A witty love story between Amit and Labanya set in Shillong, mixing prose and verse.",
         ("love", "modernity")),
    work("meghnad_badh_kavya", "Meghnad Badh Kavya", "The Slaying of Meghnad", "মেঘনাদবধ কাব্য",
         "Michael Madhusudan Dutt", 1873, "1861", "epic",
         "An epic in Bengali blank verse (amitrakshar chhanda) on the death of Ravana's son Meghnad, told with "
         "sympathy for the defeated side.",
         ("Ramayana retold", "heroism", "tragedy")),
    work("srikrishna_kirtan", "Srikrishna Kirtan", "", "শ্রীকৃষ্ণকীর্তন", "Baru Chandidas", None,
         "14th century (date debated)", "poetry",
         "The earliest known narrative poem in Middle Bengali, on the love of Krishna and Radha; its manuscript "
         "was found in 1909 and published in 1916.",
         ("Radha and Krishna", "love"), aliases=("Srikrishna Kirtana", "Shreekrishna Kirtan"), old=True),
]
