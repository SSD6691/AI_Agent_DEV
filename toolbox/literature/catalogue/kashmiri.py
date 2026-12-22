"""
toolbox/literature/catalogue/kashmiri.py

Catalogue cards for Kashmiri literature (see catalogue/__init__.py for the rules the cards follow).
Himal and Nagrai and Akanandun are folk tales with several verse versions; the cards describe the tales.
"""

from toolbox.literature.catalogue import unverified, work

WORKS = [
    work("lal_vakh", "Lal Vakh", "The Sayings of Lal Ded", "", "Lalleshwari (Lal Ded)", None, "14th century",
         "poetry",
         "Short mystic verses (vakhs) of the Shaiva yogini Lal Ded, among the earliest poetry in Kashmiri and "
         "still quoted by Kashmiri Hindus and Muslims alike.",
         ("mysticism", "Shaivism", "inner search"), aliases=("Lal Vakhs", "Lalla Vakyani", "Lalleshwari"),
         old=True),
    work("shruks", "Shruks", "Verses of Nund Rishi", "", "Nund Rishi (Sheikh Noor-ud-din)", 1438,
         "14th-15th century", "poetry",
         "Mystic verses (shruks) of the founder of the Rishi order of Kashmiri Sufis, teaching simplicity, "
         "compassion and devotion.",
         ("Sufism", "compassion"), aliases=("Shrukhs", "Shruk", "Nund Rishi")),
    work("gulrez", "Gulrez", "", "", "Maqbool Shah Kralawari", 1877, "19th century", "poetry",
         "A masnavi (narrative poem in rhyming couplets), praised as among the finest descriptive poetry of "
         "19th-century Kashmiri.",
         ("love", "spiritual longing")),
    work("himal_nagrai", "Himal Ta Nagrai", "Himal and Nagrai", "", "Folk tale; verse version by Wali Ullah Mattu",
         None, "folk tradition", "folk",
         "A Kashmiri folk romance between Princess Himal and Nagrai, a serpent king in human form; it was set "
         "in verse as a masnavi by Wali Ullah Mattu and has been retold many times.",
         ("love", "Naga legends"), aliases=("Himal and Nagrai", "Himal Nagrai", "Heemal Nagrai"), old=True),
    work("aka_nandun", "Aka Nandun", "", "", "Folk tale; many verse versions", None, "folk tradition", "folk",
         "A Kashmiri folk tale of a couple who, after years of longing, are granted a son, Akanandun, on a hard "
         "condition; at least eleven verse renderings exist.",
         ("sacrifice", "faith"), aliases=("Akanandun", "Aku Nandun"), old=True),
    unverified("zoon", "Zoon",
               note="Zoon is also the birth name of the 16th-century poet Habba Khatoon; which work is meant is "
                    "not clear."),
    unverified("harud", "Harud", "Autumn"),
    unverified("suhan", "Suhan"),
    unverified("mechtul", "Mechtul"),
    unverified("samnama", "Samnama"),
]
