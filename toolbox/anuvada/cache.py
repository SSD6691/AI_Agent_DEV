"""
toolbox/anuvada/cache.py

Makes the last layers of the translator repeatable: an answer from the AI or from IndicTrans2 is kept in the
database (table translation_cache, toolbox/database.py), and exactly the same request gets exactly the same
translation next time - without asking the AI again (no tokens are spent).

What counts as "the same request": the text of the piece, the source language, the target language, the
script, the tone, whether word meanings were asked for, and the rules' reference text given to the AI. A
different tone or an edited text is a new request. The first answer is kept; Admin can clear the cache.

The AI itself is also asked to be repeatable: temperature 0 (models that refuse a temperature have it removed
automatically by toolbox/ai_provider.py). A seed is not sent, because not every model accepts one.

Switch it off with ANUVADA_CACHE=off (for example while comparing AI models on purpose).

What this file provides:
    enabled()                                - whether the cache is on.
    request_key(...)                         - the key of one request.
    get(key) / put(key, ...)                 - read and keep answers (database problems are ignored: the
                                               translator then simply asks the AI).
"""

import hashlib
import json
import os

CACHE_VERSION = 1                      # change when the prompt changes, so old answers are not reused


def enabled():
    """
    Whether answers are kept and reused.

    Inputs:
        None (reads ANUVADA_CACHE).

    Returns:
        bool: False when ANUVADA_CACHE is off / 0 / false / no.
    """
    return str(os.getenv("ANUVADA_CACHE", "on")).strip().lower() not in ("off", "0", "false", "no")


def request_key(piece, source, target, script="", tone="neutral", gloss=False, reference="", engine="ai"):
    """
    The key of one translation request.

    Inputs:
        piece (str):     The (protected) text sent.
        source (str):    The source language name or key.
        target (str):    The target language key or name.
        script (str):    The script asked for.
        tone (str):      The tone.
        gloss (bool):    Whether word meanings were asked for.
        reference (str): The rules' reference text given to the AI.
        engine (str):    "ai" or "indictrans".

    Returns:
        str: A SHA-256 hex digest.
    """
    data = [CACHE_VERSION, engine, piece, source, target, script or "", tone, bool(gloss), reference or ""]
    return hashlib.sha256(json.dumps(data, ensure_ascii=False).encode("utf-8")).hexdigest()


def get(key):
    """
    A kept answer.

    Inputs:
        key (str): From request_key().

    Returns:
        dict | None: {"translation", "notes", "engine"} or None (also when the cache is off or the database is
                     not available).
    """
    if not enabled():
        return None
    try:
        from toolbox import database
        return database.get_cached_translation(key)
    except Exception:                                  # no database: no cache, never an error
        return None


def put(key, source, target, engine_label, translation, notes=""):
    """
    Keep an answer (the first one wins).

    Inputs:
        key (str):          From request_key().
        source (str):       Source language.
        target (str):       Target language.
        engine_label (str): Who answered.
        translation (str):  The translation.
        notes (str):        Notes.

    Returns:
        bool: True when it was stored.
    """
    if not enabled() or not str(translation or "").strip():
        return False
    try:
        from toolbox import database
        return database.put_cached_translation(key, source, target, engine_label, translation, notes)
    except Exception:                                  # no database: nothing kept, never an error
        return False
