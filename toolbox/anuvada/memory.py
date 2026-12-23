"""
toolbox/anuvada/memory.py

Layer 2 of the rules-first translator: the phrase memory - texts whose translation is already known, found
the same way every time, without any AI.

Two sources:
  - The project phrase book (toolbox/anuvada/data/phrases.json): famous public-domain verses and mantras with
    their source (Upaniṣads, Bhagavad Gītā, Ṛgveda ...) and a few everyday phrases, with translations written
    for this project.
  - Approved translations (database table translation_memory, toolbox/database.py): a translation a visitor
    marked as correct on the अनुवाद page is used next time for the same text and language pair.

Matching (normalise.match_key): spaces, punctuation, dandas and verse numbers are ignored and nasals are
unified, so "सत्यमेव जयते ॥१॥" finds "सत्यमेव जयते".

Near matches: a famous verse is often typed with a letter wrong or missing. When the text is not found exactly,
it is compared letter by letter with every verse of the same language (difflib's ratio); a verse that is at
least NEAR_RATIO alike (and the only one that close) is recognised, and the result says which letters differ -
nothing is changed silently.

What this file provides:
    phrase_book()                         - the entries of the phrase book.
    find(text, source, target)            - an exact or near match: {"text", "source", "origin", "id", "exact",
                                            "differences"} or None.
    reference(text, source)               - the entry a text matches (any target), for grounding the AI.
    approve(...)                          - store an approved translation (database).
"""

import difflib
import functools
import json
from pathlib import Path

from toolbox.anuvada.normalise import match_key, normalise

PHRASES_FILE = Path(__file__).resolve().parent / "data" / "phrases.json"
NEAR_RATIO = 0.9                    # how alike a text must be to a known verse to be recognised
NEAR_MIN_LETTERS = 8                # texts shorter than this are only matched exactly


@functools.lru_cache(maxsize=1)
def phrase_book():
    """
    The phrase book entries, each with its match key.

    Inputs:
        None.

    Returns:
        tuple[dict]: ({"id", "language", "source", "text", "translations", "key"}, ...) - empty when the file
                     is missing or broken.
    """
    try:
        data = json.loads(PHRASES_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return ()
    entries = []
    for entry in data.get("entries", []):
        if entry.get("text") and isinstance(entry.get("translations"), dict):
            entries.append(dict(entry, key=match_key(entry["text"])))
    return tuple(entries)


def _differences(typed, known):
    """
    The letters where a typed text differs from a known one (for the visitor to see).

    Inputs:
        typed (str): The match key of the typed text.
        known (str): The match key of the known text.

    Returns:
        list[str]: E.g. ["'त' typed where 'ते' is expected", "'' missing: 'े'"] (at most 6).
    """
    notes = []
    for kind, a1, a2, b1, b2 in difflib.SequenceMatcher(None, typed, known, autojunk=False).get_opcodes():
        if kind == "equal":
            continue
        if kind == "replace":
            notes.append(f"'{typed[a1:a2]}' typed where '{known[b1:b2]}' is expected")
        elif kind == "delete":
            notes.append(f"'{typed[a1:a2]}' is extra")
        else:
            notes.append(f"'{known[b1:b2]}' is missing")
    return notes[:6]


def _database_match(key, source, target):
    """
    An approved translation from the database (None when there is none or the database is not available).

    Inputs:
        key (str):    The match key.
        source (str): The source language key.
        target (str): The target language key.

    Returns:
        dict | None: {"text", "origin"} or None.
    """
    try:
        from toolbox import database
        row = database.find_translation_memory(source, target, key)
    except Exception:                                  # no database (terminal without one, tests): skip
        return None
    if row:
        return {"text": row["target_text"], "origin": "approved translation"}
    return None


def find(text, source, target):
    """
    A known translation of a text: an approved one, the phrase book exactly, or a near match of a known verse.

    Inputs:
        text (str):   The text to translate.
        source (str): The source language key ("" when unknown).
        target (str): The target language key.

    Returns:
        dict | None: {"text": the translation, "origin": "approved translation" | "phrase book",
                      "source": where the verse is from, "id", "exact" (bool), "differences" (list[str]),
                      "matched": the known text} or None.
    """
    key = match_key(text)
    if not key or not target:
        return None
    if source:
        approved = _database_match(key, source, target)
        if approved:
            return dict(approved, source="", id="", exact=True, differences=[], matched=normalise(text)["text"])
    candidates = [e for e in phrase_book() if (not source or e["language"] == source) and target in e["translations"]]
    for entry in candidates:
        if entry["key"] == key:
            return {"text": entry["translations"][target], "origin": "phrase book", "source": entry["source"],
                    "id": entry["id"], "exact": True, "differences": [], "matched": entry["text"]}
    if len(key) < NEAR_MIN_LETTERS:
        return None
    scored = sorted(((difflib.SequenceMatcher(None, key, e["key"], autojunk=False).ratio(), e["id"], e)
                     for e in candidates if abs(len(e["key"]) - len(key)) <= max(3, len(key) // 8)), reverse=True)
    if not scored or scored[0][0] < NEAR_RATIO:
        return None
    if len(scored) > 1 and scored[1][0] >= NEAR_RATIO and scored[1][0] > scored[0][0] - 0.02:
        return None                                    # two verses are equally close: do not guess
    entry = scored[0][2]
    return {"text": entry["translations"][target], "origin": "phrase book", "source": entry["source"],
            "id": entry["id"], "exact": False, "differences": _differences(key, entry["key"]),
            "matched": entry["text"]}


def reference(text, source):
    """
    The phrase-book entry a text matches (exactly or nearly), whatever the target - used to give the AI the
    known meaning when the target language has no stored translation.

    Inputs:
        text (str):   The text.
        source (str): The source language key.

    Returns:
        dict | None: {"matched", "english", "source", "exact", "differences"} or None.
    """
    found = find(text, source, "english")
    if not found or found["origin"] != "phrase book":
        return None
    return {"matched": found["matched"], "english": found["text"], "source": found["source"],
            "exact": found["exact"], "differences": found["differences"]}


def approve(user_id, source, target, source_text, target_text):
    """
    Remember a translation a visitor marked as correct (used first next time).

    Inputs:
        user_id (int | None): Who approved it.
        source (str):         Source language key.
        target (str):         Target language key.
        source_text (str):    The original text.
        target_text (str):    The approved translation.

    Returns:
        dict: The stored row.

    Raises:
        ToolboxError: For empty texts or database problems.
    """
    from toolbox import database
    return database.save_translation_memory(user_id, source, target, match_key(source_text), source_text, target_text)
