"""
toolbox/literature/catalogue/__init__.py

The literature catalogue: one card per work for the 22 Indian languages, stored in one small module per
language (assamese.py, bengali.py, ...). This file holds the card builder used by those modules and loads
them all.

Rules the cards follow:
    - Only details that are well established (standard histories, award lists) or were checked against
      published sources are filled in. A title that could not be confirmed is kept with verified=False and
      NO author, year or summary - nothing is invented.
    - Summaries are short and written for this project (not copied from anywhere).
    - Duplicates in the original list are merged into one card; the other spellings become aliases and
      the merge is noted on the card.

What this file provides:
    work(...)          - build one card (a dict) with every field present.
    LANGUAGE_MODULES   - the language keys that have a catalogue module.
    load_all()         - every card of every language, in language order (modules are read in parallel).
"""

import importlib

from toolbox import parallel

KINDS = ("epic", "scripture", "devotional", "poetry", "novel", "story", "drama", "chronicle", "treatise",
         "grammar", "folk", "autobiography", "humour", "magazine")

LANGUAGE_MODULES = ("assamese", "bengali", "bodo", "dogri", "gujarati", "hindi", "kannada", "kashmiri", "konkani",
                    "maithili", "malayalam", "manipuri", "marathi", "nepali", "odia", "punjabi", "sanskrit",
                    "santali", "sindhi", "tamil", "telugu", "urdu")


def work(work_id, roman, english="", native="", author=None, died=None, year="", kind="", summary="", themes=(),
         awards=(), verified=True, note="", aliases=(), texts=(), old=False):
    """
    Build one catalogue card.

    Inputs:
        work_id (str):        Unique id (lower case, underscores), e.g. "pather_panchali".
        roman (str):          The title in Latin letters as usually written (Pather Panchali).
        english (str):        An English rendering of the title ("" when none is usual).
        native (str):         The title in the language's own script ("" when not given).
        author (str | None):  The author or authors (None when unknown or not confirmed).
        died (int | None):    The author's year of death, used for the copyright status (None = not known).
        year (str):           Year or period of composition / first publication ("1929", "c. 850").
        kind (str):           One of KINDS.
        summary (str):        A short summary written for this project ("" for unverified titles).
        themes (tuple):       Main themes.
        awards (tuple):       Major awards ("Jnanpith Award (1979)").
        verified (bool):      True when the details are well established or were checked.
        note (str):           A correction or caution (merged duplicates, a magazine rather than a book ...).
        aliases (tuple):      Other spellings or titles that should find this card.
        texts (tuple):        Ids of free public-domain texts (see literature.texts.SOURCES).
        old (bool):           True for ancient, anonymous or pre-modern works whose copyright has long expired
                              even though no exact death year is recorded.

    Returns:
        dict: The card with every field present (the language is added by load_all()).
    """
    return {"id": work_id, "roman": roman, "english": english, "native": native, "author": author, "died": died,
            "year": year, "kind": kind, "summary": summary, "themes": list(themes), "awards": list(awards),
            "verified": verified, "note": note, "aliases": list(aliases), "texts": list(texts), "old": old}


def unverified(work_id, roman, english="", note=""):
    """
    Build the card of a title that could not be confirmed: title only, nothing invented.

    Inputs:
        work_id (str): Unique id.
        roman (str):   The title as given in the original list.
        english (str): An English meaning of the title when it is obvious from the words ("" otherwise).
        note (str):    Extra caution, if any.

    Returns:
        dict: A card with verified=False and no author, year or summary.
    """
    caution = "Could not be confirmed in published sources - no author, year or summary is given."
    return work(work_id, roman, english, verified=False, note=f"{caution} {note}".strip())


def _load(language):
    """
    Read one language module's cards.

    Inputs:
        language (str): A key from LANGUAGE_MODULES.

    Returns:
        list[dict]: The cards with "language" added.
    """
    module = importlib.import_module(f"toolbox.literature.catalogue.{language}")
    return [{**card, "language": language} for card in module.WORKS]


def load_all():
    """
    Load every language module (in parallel threads - each is a separate import).

    Inputs:
        None.

    Returns:
        list[dict]: All cards, in LANGUAGE_MODULES order. A module that fails to load is skipped and its
                    error is attached as a pseudo-card {"error": ..., "language": ...} so tests notice it.
    """
    cards = []
    for language, (status, value) in zip(LANGUAGE_MODULES, parallel.map_threads(_load, LANGUAGE_MODULES)):
        if status == "ok":
            cards.extend(value)
        else:
            cards.append({"error": f"{type(value).__name__}: {value}", "language": language})
    return cards
