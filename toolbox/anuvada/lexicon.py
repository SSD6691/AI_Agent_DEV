"""
toolbox/anuvada/lexicon.py

Layer 4 of the rules-first translator: word meanings from dictionaries, looked up the same way every time.

Where the meanings come from (the project word list first for the few words it has, then the dictionaries):
  1. data/lexicon/lexicon.sqlite - built on this computer, never committed (data/ is git-ignored):
       - Sanskrit -> English: the Monier-Williams Sanskrit-English Dictionary (1899), digitised by the Cologne
         Digital Sanskrit Dictionaries (csl-orig, © The Sanskrit Library and Thomas Malten, licence
         CC BY-NC-SA 3.0: free for non-commercial use with credit; the data stays on this computer).
         build_monier_williams() downloads mw.txt once (about 50 MB) and keeps the first senses of every
         headword (about 190,000 headwords).
       - Any language -> English: a Wiktionary extract from kaikki.org (one JSONL file per language, Wiktionary
         text is CC BY-SA) can be imported from a file you downloaded: import_wiktionary(language, path).
  2. toolbox/anuvada/data/seed_lexicon.json - a small word list written for this project (common Sanskrit
     stems and roots), committed, so the analyser works on a fresh copy and the tests run offline.

Keys: Sanskrit words are looked up in SLP1 (the ASCII spelling used by vidyut and Monier-Williams: धर्म =
"Darma"); other languages by the word in NFC, lower-cased.

What this file provides:
    lookup(language, key)                  - meanings, best first: [{"meaning", "grammar", "source"}].
    best_meaning(language, key, root)      - the first real meaning, shortened, for the word table.
    status()                               - what is installed (counts per language and source).
    build_monier_williams(raw_path, ...)   - download (when needed) and import Monier-Williams.
    import_wiktionary(language, path)      - import a kaikki.org JSONL file.
    clean_mw(body)                         - one Monier-Williams entry as plain English (used by the builder).
    short_meaning(text, root)              - the first few words of a meaning, for the word table ("to go, move").

Every reader uses its own SQLite connection per thread, so lookups from the translator's thread pool are safe.
"""

import functools
import json
import os
import re
import sqlite3
import threading
import unicodedata
import urllib.request
from pathlib import Path

from toolbox.errors import ToolboxError

PROJECT_ROOT = Path(__file__).resolve().parents[2]
LEXICON_DIR = Path(os.getenv("ANUVADA_LEXICON_DIR") or PROJECT_ROOT / "data" / "lexicon")
SEED_FILE = Path(__file__).resolve().parent / "data" / "seed_lexicon.json"
MW_URL = "https://github.com/sanskrit-lexicon/csl-orig/raw/refs/heads/main/v02/mw/mw.txt"
MW_SOURCE = "Monier-Williams"
SEED_SOURCE = "project word list"
MAX_SENSES = 4                       # senses kept per headword
MAX_MEANING = 220                    # characters kept per sense
_local = threading.local()


def database_path():
    """
    Where the built dictionary lives.

    Inputs:
        None.

    Returns:
        Path: data/lexicon/lexicon.sqlite (or ANUVADA_LEXICON_DIR/lexicon.sqlite).
    """
    return LEXICON_DIR / "lexicon.sqlite"


def _connection():
    """
    This thread's read connection to the built dictionary (None when it is not built).

    Inputs:
        None.

    Returns:
        sqlite3.Connection | None: The connection.
    """
    path = database_path()
    current = getattr(_local, "connection", None)
    if current is not None and getattr(_local, "path", None) == str(path):
        return current
    if not path.is_file():
        return None
    try:
        connection = sqlite3.connect(f"file:{path.as_posix()}?mode=ro", uri=True, check_same_thread=False)
    except sqlite3.Error:                              # a broken file: behave as if not built
        return None
    _local.connection, _local.path = connection, str(path)
    return connection


def reset_connections():
    """
    Forget this thread's connection (after the dictionary was rebuilt, or in tests).

    Inputs:
        None.

    Returns:
        None.
    """
    connection = getattr(_local, "connection", None)
    if connection is not None:
        try:
            connection.close()
        except sqlite3.Error:
            pass
    _local.connection, _local.path = None, None
    _seed.cache_clear()
    lookup.cache_clear()


@functools.lru_cache(maxsize=1)
def _seed():
    """
    The committed word list.

    Inputs:
        None.

    Returns:
        dict: {language: {key: [meaning, grammar]}} (empty when the file is missing or broken).
    """
    try:
        return json.loads(SEED_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def word_key(language, word):
    """
    The form a word is looked up by.

    Inputs:
        language (str): A language key.
        word (str):     The word (SLP1 for Sanskrit, otherwise as written).

    Returns:
        str: The key.
    """
    text = unicodedata.normalize("NFC", str(word or "")).strip()
    return text if language == "sanskrit" else text.casefold()


@functools.lru_cache(maxsize=50_000)
def lookup(language, key):
    """
    The meanings of one word, best first (the project word list for the commonest words, then the built
    dictionary).

    Inputs:
        language (str): A language key, e.g. "sanskrit".
        key (str):      The word in its lookup form (see word_key).

    Returns:
        tuple[dict]: ({"meaning", "grammar", "source"}, ...); empty when the word is not found.
    """
    key = word_key(language, key)
    found = []
    connection = _connection()
    if connection is not None:
        try:
            rows = connection.execute("SELECT meaning, grammar, source FROM entries WHERE language = ? AND key = ? "
                                      "ORDER BY rank LIMIT ?", (language, key, MAX_SENSES)).fetchall()
            found += [{"meaning": m, "grammar": g or "", "source": s} for m, g, s in rows]
        except sqlite3.Error:                          # a damaged dictionary must not stop the translator
            pass
    seed = _seed().get(language, {}).get(key)
    if seed:                                           # the project list is written for the commonest words: first
        found.insert(0, {"meaning": seed[0], "grammar": seed[1] if len(seed) > 1 else "", "source": SEED_SOURCE})
    return tuple(found)


def status():
    """
    What the dictionaries hold.

    Inputs:
        None.

    Returns:
        dict: {"built": bool, "path": str, "counts": {(language, source): headwords}, "seed": {language: words}}.
    """
    counts = {}
    connection = _connection()
    if connection is not None:
        try:
            for language, source, number in connection.execute(
                    "SELECT language, source, COUNT(DISTINCT key) FROM entries GROUP BY language, source"):
                counts[f"{language} · {source}"] = number
        except sqlite3.Error:
            pass
    return {"built": bool(counts), "path": str(database_path()), "counts": counts,
            "seed": {language: len(words) for language, words in _seed().items() if isinstance(words, dict)}}


# ---------------------------------------------------------------------------
# Building
# ---------------------------------------------------------------------------
def _write(rows, language, source):
    """
    Replace one (language, source) part of the built dictionary with new rows, safely (a temporary file).

    Inputs:
        rows (iterable): (key, rank, meaning, grammar) tuples.
        language (str):  The language key.
        source (str):    The source name.

    Returns:
        int: The number of rows written.

    Raises:
        ToolboxError: When the file cannot be written.
    """
    LEXICON_DIR.mkdir(parents=True, exist_ok=True)
    path = database_path()
    try:
        connection = sqlite3.connect(path)
        with connection:
            connection.execute("CREATE TABLE IF NOT EXISTS entries (language TEXT NOT NULL, key TEXT NOT NULL, "
                               "rank INTEGER NOT NULL, meaning TEXT NOT NULL, grammar TEXT, source TEXT NOT NULL)")
            connection.execute("CREATE INDEX IF NOT EXISTS entries_key ON entries (language, key, rank)")
            connection.execute("DELETE FROM entries WHERE language = ? AND source = ?", (language, source))
            count = 0
            batch = []
            for key, rank, meaning, grammar in rows:
                batch.append((language, key, rank, meaning, grammar, source))
                if len(batch) >= 5000:
                    connection.executemany("INSERT INTO entries VALUES (?, ?, ?, ?, ?, ?)", batch)
                    count += len(batch)
                    batch = []
            if batch:
                connection.executemany("INSERT INTO entries VALUES (?, ?, ?, ?, ?, ?)", batch)
                count += len(batch)
        connection.close()
    except sqlite3.Error as error:
        raise ToolboxError(f"The dictionary could not be written ({type(error).__name__}: {error}).") from None
    reset_connections()
    return count


_TAG_DROP = re.compile(r"<(ls|info|pc|hom|lang|bot|bio|etym|gk)\b[^>]*?(/>|>.*?</\1>)", re.S)
_TAG_S = re.compile(r"<s>(.*?)</s>", re.S)
_TAG_ANY = re.compile(r"<[^>]+>")
_LEX = re.compile(r"<lex>(.*?)</lex>")


@functools.lru_cache(maxsize=1)
def _slp_to_iast():
    """
    A converter from SLP1 to IAST (indic-transliteration), or None when the library is missing.

    Inputs:
        None.

    Returns:
        callable | None: f(text) -> IAST text.
    """
    try:
        from indic_transliteration import sanscript
        return lambda text: sanscript.transliterate(text, sanscript.SLP1, sanscript.IAST)
    except Exception:                                  # the library is optional
        return None


def clean_mw(body):
    """
    One Monier-Williams entry body as plain English: references, accents and markup removed, Sanskrit in IAST.

    Inputs:
        body (str): The text of one entry (between the <L> line and <LEND>).

    Returns:
        tuple[str, str]: (meaning, grammar such as "m." or "n."); the meaning is "" when nothing is left.
    """
    text = body.split("¦", 1)[1] if "¦" in body else body
    grammar = ", ".join(dict.fromkeys(m.strip() for m in _LEX.findall(text)))
    text = _TAG_DROP.sub("", text)
    convert = _slp_to_iast()
    text = _TAG_S.sub(lambda m: convert(m.group(1).replace("/", "").replace("^", "").replace("\\", ""))
                      if convert else m.group(1), text)
    text = _TAG_ANY.sub("", text)
    text = re.sub(r"\[[^\]]*\]|\bL\.\b|&c\.?|\bib\.", "", text)
    text = re.sub(r"\s+", " ", text)
    text = re.sub(r"\s+([;,.])", r"\1", text).strip(" ;,.")
    text = re.sub(r"^(m|f|n|mfn|ind|cl\. ?\d+\.? ?P\.?|cl\. ?\d+\.? ?Ā\.?)\.\s*", "", text)
    verb = _TO_PHRASE.search(text)
    if len(text) > MAX_MEANING:
        cut = text.rfind(";", 0, MAX_MEANING)
        text = text[:cut if cut > 40 else MAX_MEANING].rstrip(" ;,") + " …"
        if verb and verb.group(0) not in text:          # a root's meaning comes after its verb forms: keep it
            text += " — " + verb.group(0).strip(" ,")
    return text, _TAG_ANY.sub("", grammar)


_TO_PHRASE = re.compile(r"\bto (?:be |make |go |give |)[a-z][a-z ,'-]{1,70}")
_LEADING = re.compile(r"^(?:\([^()]*\)\s*|(?:mf\([^)]*\)n|mfn|m|f|n|ind|cl\. ?\d+|[PĀ])\.\s*|[,;˚]\s*)+")


def short_meaning(text, root=False, limit=90):
    """
    The first few words of a dictionary meaning, for the word table.

    Inputs:
        text (str):   A meaning from lookup().
        root (bool):  The word is a verb root: take its "to ..." meaning (Monier-Williams lists the verb forms
                      first).
        limit (int):  Most characters.

    Returns:
        str: E.g. "act, action, performance, business" or "to go, move, go away"; "" when the sense is only a
             grammar note (such as "Nom. P. ˚yati") or nothing is left.
    """
    text = str(text or "")
    if root:
        match = _TO_PHRASE.search(text)
        if match:
            text = match.group(0)
    previous = None
    while previous != text:                            # brackets inside brackets: "(ifc. f(ā or ī).) fruit"
        previous, text = text, re.sub(r"\([^()]*\)", "", text)
    text = _LEADING.sub("", text).strip()
    text = re.split(r";| — ", text, maxsplit=1)[0].strip(" ,.")
    text = re.sub(r"\s{2,}", " ", text)
    if not re.search(r"[^\W\d_]{2,}", text) or re.match(r"(?:Nom|N|cf|See|w\.r)\b|=|q\.v", text):
        return ""
    if len(text) > limit:
        cut = text.rfind(",", 0, limit)
        text = text[:cut if cut > 20 else limit].rstrip(" ,")
    return text


def best_meaning(language, key, root=False):
    """
    The best short meaning of a word: the first sense that is a real meaning, not a grammar note.

    Inputs:
        language (str): A language key.
        key (str):      The lookup form (SLP1 for Sanskrit).
        root (bool):    The word is a verb root (the project list keeps roots as "root:gam").

    Returns:
        dict | None: {"meaning": short text, "full": the whole sense, "grammar", "source"}, or None.
    """
    entries = list(lookup(f"{language}", f"root:{key}") if root else ()) + list(lookup(language, key))
    if root:                                           # a root's "to ..." sense beats a noun spelt the same way
        entries.sort(key=lambda e: 0 if e["source"] == SEED_SOURCE or _TO_PHRASE.search(e["meaning"]) else 1)
    for entry in entries:
        short = short_meaning(entry["meaning"], root=root)
        if short:
            return {"meaning": short, "full": entry["meaning"], "grammar": entry["grammar"], "source": entry["source"]}
    return None


def _mw_rows(raw_path):
    """
    Read mw.txt and give the first senses of every headword.

    Inputs:
        raw_path (Path): The downloaded mw.txt.

    Returns:
        generator: (key in SLP1, rank, meaning, grammar) tuples.
    """
    seen = {}
    key, body = None, []
    with open(raw_path, encoding="utf-8") as handle:
        for line in handle:
            if line.startswith("<L>"):
                match = re.search(r"<k1>([^<]+)", line)
                key, body = (match.group(1) if match else None), []
            elif line.startswith("<LEND>"):
                if key and seen.get(key, 0) < MAX_SENSES:
                    meaning, grammar = clean_mw("".join(body))
                    if len(re.findall(r"[A-Za-z]", meaning)) >= 3:
                        seen[key] = seen.get(key, 0) + 1
                        yield key, seen[key], meaning, grammar
                key, body = None, []
            elif key:
                body.append(line)


def build_monier_williams(raw_path=None, download=True, opener=None):
    """
    Build the Sanskrit -> English part of the dictionary from Monier-Williams (download mw.txt when needed).

    Inputs:
        raw_path (str | Path | None): mw.txt (None = data/lexicon/raw/mw.txt).
        download (bool):              Download the file when it is missing.
        opener (callable | None):     urlopen-like function (tests use a stand-in; None = urllib).

    Returns:
        dict: {"headwords": int, "rows": int, "path": str}.

    Raises:
        ToolboxError: When the file is missing and cannot be downloaded, or cannot be read.
    """
    raw = Path(raw_path) if raw_path else LEXICON_DIR / "raw" / "mw.txt"
    if not raw.is_file():
        if not download:
            raise ToolboxError(f"{raw} is missing. Download it from {MW_URL}.")
        raw.parent.mkdir(parents=True, exist_ok=True)
        temporary = raw.with_suffix(".tmp")
        try:
            with (opener or urllib.request.urlopen)(MW_URL, timeout=120) as response, open(temporary, "wb") as out:
                while True:
                    block = response.read(1 << 20)
                    if not block:
                        break
                    out.write(block)
            temporary.replace(raw)
        except Exception as error:                     # network problems become a clear message
            temporary.unlink(missing_ok=True)
            raise ToolboxError(f"Monier-Williams could not be downloaded ({type(error).__name__}: {error}).") from None
    try:
        rows = _write(_mw_rows(raw), "sanskrit", MW_SOURCE)
    except OSError as error:
        raise ToolboxError(f"{raw} could not be read ({error}).") from None
    headwords = status()["counts"].get(f"sanskrit · {MW_SOURCE}", 0)
    return {"headwords": headwords, "rows": rows, "path": str(database_path())}


def import_wiktionary(language, path, source="Wiktionary"):
    """
    Import a kaikki.org Wiktionary extract (one JSON object per line: "word", "pos", "senses" with "glosses").

    Inputs:
        language (str):     The language key the words belong to, e.g. "hindi".
        path (str | Path):  The JSONL file you downloaded (https://kaikki.org/dictionary/<Language>/...).
        source (str):       The name shown next to the meanings.

    Returns:
        dict: {"rows": int, "path": str}.

    Raises:
        ToolboxError: When the file cannot be read.
    """
    file = Path(path)

    def rows():
        """Read the file. Inputs: None. Returns: generator of (key, rank, meaning, grammar)."""
        seen = {}
        with open(file, encoding="utf-8") as handle:
            for line in handle:
                try:
                    item = json.loads(line)
                except ValueError:
                    continue
                key = word_key(language, item.get("word", ""))
                for sense in item.get("senses") or []:
                    glosses = sense.get("glosses") or []
                    if not key or not glosses or seen.get(key, 0) >= MAX_SENSES:
                        continue
                    seen[key] = seen.get(key, 0) + 1
                    yield key, seen[key], "; ".join(glosses)[:MAX_MEANING], str(item.get("pos", ""))

    try:
        count = _write(rows(), language, source)
    except OSError as error:
        raise ToolboxError(f"{file} could not be read ({error}).") from None
    return {"rows": count, "path": str(database_path())}
