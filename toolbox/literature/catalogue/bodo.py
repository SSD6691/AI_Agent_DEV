"""
toolbox/literature/catalogue/bodo.py

Catalogue cards for Bodo literature (see catalogue/__init__.py for the rules the cards follow).
Most titles on the original list could not be confirmed in published sources and are kept as title-only cards.
A related public-domain book, J. D. Anderson's A Collection of Kachári Folk-Tales and Rhymes (1895), is offered
as a free text for the language (see literature.texts.SOURCES).
"""

from toolbox.literature.catalogue import unverified, work

WORKS = [
    unverified("hathorkhi_hala", "Hathorkhi-Hala"),
    work("gibi_bithai", "Gibi Bithai (Aida Nwi)", "", "", "Bihuram Boro", None, "", "epic",
         "A long poem by Bihuram Boro, described by scholars as his only epic work.",
         aliases=("Gibi Bithai",)),
    unverified("boroni_thunlai", "Boroni Thunlai Arw Sansri"),
    unverified("mwihur", "Mwihur"),
    unverified("jujaini_or", "Jujaini Or"),
    unverified("daokha", "Daokha"),
    unverified("sanjarangni_khontha", "Sanjarangni Khontha"),
    unverified("phwimal_mijing", "Phwimal Mijing"),
    unverified("bidinthani_gab", "Bidinthani Gab"),
    work("khonthai_methai", "Khonthai-Methai", "Poems and Songs", "", "Madaram Brahma (with Rupnath Brahma)", None,
         "1923", "poetry",
         "An early collection of Bodo poems and songs, counted among the first printed works of modern Bodo "
         "literature.",
         ("songs", "Bodo identity"),
         note="Sources differ on whether Rupnath Brahma was co-author or co-editor.",
         aliases=("Khonthai Methai",)),
]
