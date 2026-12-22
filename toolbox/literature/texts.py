"""
toolbox/literature/texts.py

Free, public-domain texts for the literature catalogue: where they come from, downloading them, cutting them
into passages with citations ("Bhagavad Gita (Arnold) · Chapter II · ¶3") and searching them.

Only public-domain texts are offered. Each source records its licence and why it is free. The texts are NOT
part of the repository: they are downloaded on request into data/literature/ (git-ignored), and a user's own
copy of a protected book stays on their computer only (data/literature/own/).

How it works:
    1. SOURCES lists the texts (Project Gutenberg plain-text files) and how to find their headings.
    2. download_texts() fetches them in a thread pool, strips the Project Gutenberg header and licence footer,
       checks the result and saves it (written to a .tmp file first, then renamed - never half a file).
    3. split_passages() cuts a text into passages of about PASSAGE_CHARS characters inside its headings
       (books, cantos, chapters, acts, sections, poem numbers) and gives each passage a citation.
    4. search_texts() matches a question against the passages with BM25 keyword scoring. Words are found with
       the "regex" module so that Indian-script words keep their vowel signs, Latin words lose their accents
       (Rámáyan = ramayan), English words are reduced to simple stems, and Chinese / Japanese text is matched by
       pairs of characters. Big files are cut up in separate processes, indexes are cached per file version.

What this file provides:
    SOURCES                                  - the free texts and their rules.
    literature_folder()                      - where texts are kept (LITERATURE_DIR or data/literature).
    strip_gutenberg(text)                    - the body of a Project Gutenberg file.
    split_passages(text, rules, source_id)   - passages with citations.
    download_texts(ids, folder, fetch, ...)  - fetch texts in parallel.
    text_status(folder)                      - which texts are present.
    add_own_text(work_id, text, folder)      - keep the user's own copy of a work (local only).
    passages_for(ids, folder)                - the passages of the given texts.
    search_texts(query, ...)                 - the best passages with citations and scores.
"""

import math
import os
import re
import unicodedata
import urllib.request
from collections import Counter
from pathlib import Path

import regex

from toolbox import parallel
from toolbox.errors import ToolboxError

GUTENBERG_TXT = "https://www.gutenberg.org/cache/epub/{n}/pg{n}.txt"
GUTENBERG_PAGE = "https://www.gutenberg.org/ebooks/{n}"
PASSAGE_CHARS = 700            # target passage size
MAX_DOWNLOAD_BYTES = 25_000_000
MIN_TEXT_CHARS = 1000          # a downloaded body shorter than this is treated as a failed download
PROCESS_MIN_BYTES = 2_000_000  # this much text (in total) is cut up in separate processes
MAX_QUERY_CHARS = 1000
USER_AGENT = "assistant5-literature/1.0 (educational, public-domain texts)"
GUTENBERG_LICENCE = ("Public domain; distributed by Project Gutenberg - the Project Gutenberg licence "
                     "(www.gutenberg.org/license) applies to their edition.")

_CAPS = {"caps": True}


def _gutenberg(number, title, works, language, creator, year, why, rules, short):
    """
    Describe one Project Gutenberg text.

    Inputs:
        number (int):    Gutenberg ebook number.
        title (str):     The book's title.
        works (list):    Catalogue work ids it belongs to ([] = related reading for the language).
        language (str):  The Indian language whose literature it belongs to.
        creator (str):   Author / translator.
        year (str):      Year of the edition.
        why (str):       Why it is in the public domain.
        rules (dict):    How to find headings (see split_passages).
        short (str):     Short name used in citations.

    Returns:
        dict: The source description.
    """
    return {"title": title, "short": short, "works": list(works), "language": language, "creator": creator,
            "year": year, "text_language": "english", "url": GUTENBERG_TXT.format(n=number),
            "page": GUTENBERG_PAGE.format(n=number), "licence": GUTENBERG_LICENCE, "why_free": why,
            "rules": rules}


SOURCES = {
    "gutenberg_7164": _gutenberg(
        7164, "Gitanjali (Song Offerings)", ["gitanjali"], "bengali", "Rabindranath Tagore (his own English version)",
        "1912", "Tagore died in 1941: public domain in India since 2002; published 1912 (public domain in the USA).",
        {"start": r"^GITANJALI\s*$", "minor": [(r"^(\d+)\.\s*$", "Poem {1}")]}, "Gitanjali"),
    "gutenberg_2388": _gutenberg(
        2388, "The Song Celestial; or, Bhagavad-Gita", ["bhagavad_gita"], "sanskrit", "Sir Edwin Arnold (translator)",
        "1885", "The Gita is ancient; Edwin Arnold's translation (1885) is public domain (he died in 1904).",
        {"start": r"^\s*CHAPTER I\s*$", "minor": [(r"^\s*CHAPTER ([IVXL]+)\s*$", "Chapter {1}")]},
        "Bhagavad Gita (Arnold)"),
    "gutenberg_24869": _gutenberg(
        24869, "The Ramayan of Valmiki, translated into English verse", ["ramayana"], "sanskrit",
        "Ralph T. H. Griffith (translator)", "1870-1874",
        "The Ramayana is ancient; Griffith's translation is public domain (he died in 1906).",
        {"start": r"^BOOK I\.\(", "major": [(r"^BOOK ([IVX]+)\.", "Book {1}")],
         "minor": [(r"^Canto ([IVXLC]+)\.?(?:\s+([^(]+?))?\.?(?:\(\d+\))?\s*$", "Canto {1}")]},
        "Ramayana (Griffith)"),
    "gutenberg_16659": _gutenberg(
        16659, "Kalidasa: Translations of Shakuntala and Other Works", ["abhijnanashakuntalam", "meghaduta"],
        "sanskrit", "Arthur W. Ryder (translator)", "1912",
        "Kalidasa's works are ancient; Ryder's translation (1912) is public domain (he died in 1938).",
        {"start": r"^SHAKUNTALA\s*$", "start_nth": 2,
         "major": [(r"^(SHAKUNTALA|THE TWO MINOR DRAMAS|THE DYNASTY OF RAGHU|THE BIRTH OF THE WAR-GOD|"
                    r"THE CLOUD-MESSENGER|THE SEASONS)\s*$", "{1}")],
         "major_works": {"SHAKUNTALA": "abhijnanashakuntalam", "THE CLOUD-MESSENGER": "meghaduta"},
         "minor": [(r"^ACT ([IVX]+)\s*$", "Act {1}"), (r"^(FORMER|LATTER) CLOUD\s*$", "{1} Cloud")],
         "stop": r"^EVERYMAN'S LIBRARY\s*$"},
        "Kalidasa (Ryder)"),
    "gutenberg_15474": _gutenberg(
        15474, "The Mahabharata, Volume 1 (Adi, Sabha and Vana Parvas)", ["mahabharata"], "sanskrit",
        "Kisari Mohan Ganguli (translator)", "1883-1896",
        "The Mahabharata is ancient; Ganguli's translation is public domain (he died in 1908).",
        {"start": r"^SECTION I\s*$", "initial_major": "Adi Parva",
         "major": [(r"^([A-Z]+ PARVA)\s*$", "{1}")], "minor": [(r"^SECTION ([IVXLC]+)\s*$", "Section {1}")]},
        "Mahabharata (Ganguli)"),
    "gutenberg_11938": _gutenberg(
        11938, "Folklore of the Santal Parganas", [], "santali", "Cecil Henry Bompas (translator)", "1909",
        "Published in 1909; Bompas died long ago - public domain.", _CAPS, "Santal Folklore (Bompas)"),
    "gutenberg_35060": _gutenberg(
        35060, "Santal Folk Tales", [], "santali", "A. Campbell (translator)", "1891",
        "Published in 1891 - public domain.", _CAPS, "Santal Folk Tales (Campbell)"),
    "gutenberg_53506": _gutenberg(
        53506, "A Collection of Kachari Folk-Tales and Rhymes", [], "bodo", "J. D. Anderson (collector)", "1895",
        "Published in 1895 - public domain.", _CAPS, "Kachari Folk-Tales (Anderson)"),
}


# ---------------------------------------------------------------------------
# Folders and status
# ---------------------------------------------------------------------------
def literature_folder(folder=None):
    """
    Where the free texts are kept.

    Inputs:
        folder (str | Path | None): An explicit folder (tests); None = LITERATURE_DIR or <project>/data/literature.

    Returns:
        Path: The folder (not created here).
    """
    if folder:
        return Path(folder)
    if os.environ.get("LITERATURE_DIR"):
        return Path(os.environ["LITERATURE_DIR"])
    return Path(__file__).resolve().parents[2] / "data" / "literature"


def _path(source_id, folder=None):
    """
    The file of one text.

    Inputs:
        source_id (str): A SOURCES id or "own_<work id>".
        folder (str | Path | None): The literature folder.

    Returns:
        Path: The .txt path.
    """
    base = literature_folder(folder)
    if source_id.startswith("own_"):
        return base / "own" / f"{source_id[4:]}.txt"
    return base / f"{source_id}.txt"


def text_status(folder=None):
    """
    Which free texts are present.

    Inputs:
        folder (str | Path | None): The literature folder.

    Returns:
        list[dict]: One row per source and per own copy: {"id", "title", "language", "works", "present",
                    "bytes", "own"}.
    """
    rows = []
    for source_id, source in SOURCES.items():
        path = _path(source_id, folder)
        present = path.is_file()
        rows.append({"id": source_id, "title": source["title"], "language": source["language"],
                     "works": source["works"], "present": present, "bytes": path.stat().st_size if present else 0,
                     "own": False})
    own = literature_folder(folder) / "own"
    if own.is_dir():
        for path in sorted(own.glob("*.txt")):
            rows.append({"id": f"own_{path.stem}", "title": f"Your copy of {path.stem}", "language": "",
                         "works": [path.stem], "present": True, "bytes": path.stat().st_size, "own": True})
    return rows


# ---------------------------------------------------------------------------
# Downloading
# ---------------------------------------------------------------------------
def strip_gutenberg(text):
    """
    The body of a Project Gutenberg plain-text file (without its header and licence footer).

    Inputs:
        text (str): The whole file.

    Returns:
        str: The text between the "*** START OF" and "*** END OF" lines (the whole text when they are missing).
    """
    text = text.replace("\r\n", "\n").lstrip("\ufeff")
    start = re.search(r"^\*\*\* ?START OF (THE|THIS) PROJECT GUTENBERG.*$", text, re.M)
    end = re.search(r"^\*\*\* ?END OF (THE|THIS) PROJECT GUTENBERG.*$", text, re.M)
    body = text[start.end() if start else 0: end.start() if end else len(text)]
    return body.strip("\n") + "\n"


def _fetch(url):
    """
    Download a URL (the default fetcher).

    Inputs:
        url (str): The address.

    Returns:
        bytes: The content.

    Raises:
        ToolboxError: When the file is too big.
        OSError:      Network errors.
    """
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=60) as response:
        data = response.read(MAX_DOWNLOAD_BYTES + 1)
    if len(data) > MAX_DOWNLOAD_BYTES:
        raise ToolboxError(f"The file is larger than {MAX_DOWNLOAD_BYTES // 1_000_000} MB.")
    return data


def _download_one(job):
    """
    Download, check and save one text (runs in a worker thread).

    Inputs:
        job (tuple): (source_id, folder, fetch, force).

    Returns:
        dict: {"id", "status": "ok" | "skipped" | "error", "bytes", "error"}.
    """
    source_id, folder, fetch, force = job
    path = _path(source_id, folder)
    if path.is_file() and not force:
        return {"id": source_id, "status": "skipped", "bytes": path.stat().st_size, "error": ""}
    temporary = path.with_suffix(".tmp")
    try:
        data = fetch(SOURCES[source_id]["url"])
        body = strip_gutenberg(data.decode("utf-8", errors="replace"))
        if len(body) < MIN_TEXT_CHARS:
            raise ToolboxError("The downloaded text is too short - the site may have sent an error page.")
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary.write_text(body, encoding="utf-8")
        os.replace(temporary, path)
        _INDEX_CACHE.clear()
        return {"id": source_id, "status": "ok", "bytes": path.stat().st_size, "error": ""}
    except Exception as error:                         # one failed download must not stop the others
        try:
            temporary.unlink(missing_ok=True)
        except OSError:
            pass
        return {"id": source_id, "status": "error", "bytes": 0, "error": f"{type(error).__name__}: {error}"}


def download_texts(ids=None, folder=None, fetch=None, force=False, workers=None, on_progress=None):
    """
    Download free texts in parallel threads.

    Inputs:
        ids (list[str] | None):       SOURCES ids (None = all).
        folder (str | Path | None):   The literature folder.
        fetch (callable | None):      fetch(url) -> bytes (None = download from the internet; tests pass a fake).
        force (bool):                 Download again even when the file is present.
        workers (int | None):         Most threads (default 4 - polite to the server).
        on_progress (callable|None):  Called with each result dict as it finishes.

    Returns:
        list[dict]: One result per text (see _download_one).

    Raises:
        ToolboxError: For unknown ids.
    """
    chosen = list(SOURCES) if not ids else list(ids)
    unknown = [i for i in chosen if i not in SOURCES]
    if unknown:
        raise ToolboxError(f"Unknown text(s): {', '.join(unknown)}. Known: {', '.join(SOURCES)}")
    jobs = [(source_id, folder, fetch or _fetch, force) for source_id in chosen]

    def run(job):
        """Download one text and report it. Inputs: job tuple. Returns: result dict."""
        result = _download_one(job)
        if on_progress:
            try:
                on_progress(result)
            except Exception:                          # a progress display must not break downloads
                pass
        return result

    results = parallel.map_threads(run, jobs, workers=workers or min(4, len(jobs)))
    return [value if status == "ok" else {"id": job[0], "status": "error", "bytes": 0, "error": str(value)}
            for job, (status, value) in zip(jobs, results)]


def add_own_text(work_id, text, folder=None):
    """
    Keep the user's own copy of a work (for example a protected book they own) for searching. It is saved on
    this computer only, in data/literature/own/, which is never committed or shared.

    Inputs:
        work_id (str): The catalogue work id.
        text (str):    The text.
        folder (str | Path | None): The literature folder.

    Returns:
        dict: {"id": "own_<work id>", "bytes"}.

    Raises:
        ToolboxError: For an empty text or a bad id.
    """
    if not re.fullmatch(r"[a-z0-9_]{2,60}", work_id or ""):
        raise ToolboxError("A work id uses lower-case letters, digits and underscores.")
    if not str(text or "").strip():
        raise ToolboxError("The text is empty.")
    path = _path(f"own_{work_id}", folder)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".tmp")
    temporary.write_text(str(text), encoding="utf-8")
    os.replace(temporary, path)
    _INDEX_CACHE.clear()
    return {"id": f"own_{work_id}", "bytes": path.stat().st_size}


# ---------------------------------------------------------------------------
# Passages and citations
# ---------------------------------------------------------------------------
def _heading(line, patterns):
    """
    Match a line against heading patterns.

    Inputs:
        line (str):      One line.
        patterns (list): [(regex, label format)], where {1} {2} ... are the regex groups.

    Returns:
        tuple | None: (label, raw match text) or None.
    """
    for pattern, label in patterns:
        found = re.match(pattern, line)
        if found:
            groups = [_nice(g.strip()) if g else "" for g in found.groups()]
            return " ".join(label.format("", *groups).split()), found.group(1)
    return None


def _nice(word):
    """
    Title-case a heading word written in capitals, but keep Roman numerals (XVIII) as they are.

    Inputs:
        word (str): A heading part ("FORMER", "XIV", "THE CLOUD-MESSENGER").

    Returns:
        str: "Former", "XIV", "The Cloud-Messenger".
    """
    if word.isupper() and set(word.replace(" ", "")) - set("IVXLCDM."):
        return word.title()
    return word


def _caps_heading(line):
    """
    A line written all in capitals (a tale title in folk-tale books), as a heading.

    Inputs:
        line (str): One line.

    Returns:
        str | None: The heading in title case, or None.
    """
    stripped = line.strip().strip(".")
    cased = [c for c in stripped if c.isupper() or c.islower()]   # scripts without capitals never count
    if 3 <= len(stripped) <= 70 and len(cased) >= 3 and all(c.isupper() for c in cased) and \
            not stripped.startswith(("[", "(")):
        return " ".join(_nice(word) for word in stripped.split())
    return None


def split_passages(text, rules=None, source_id="", short="", works=()):
    """
    Cut a text into passages with citations.

    Inputs:
        text (str):       The body text.
        rules (dict):     {"start": regex where the real text begins, "start_nth": which match (1 = first),
                           "stop": regex of the line where the text ends (publisher's lists after it),
                           "major": [(regex, label)], "major_works": {raw heading: work id},
                           "minor": [(regex, label)], "initial_major": str, "caps": bool (all-caps lines are
                           headings)}.
        source_id (str):  The source id (stored on each passage).
        short (str):      The short source name used in citations.
        works (tuple):    The works of the source (a passage belongs to these unless major_works says otherwise).

    Returns:
        list[dict]: {"source", "work", "citation", "text", "n"} per passage.
    """
    rules = rules or {}
    lines = text.replace("\r\n", "\n").split("\n")
    start = 0
    if rules.get("start"):
        found = [i for i, line in enumerate(lines) if re.match(rules["start"], line)]
        nth = rules.get("start_nth", 1)
        if len(found) >= nth:
            start = found[nth - 1]
    major, minor = rules.get("initial_major", ""), ""
    works = list(works)
    major_works = rules.get("major_works")
    current_works = list(works) if not major_works else []
    passages, buffer, paragraph = [], [], []
    counter = Counter()

    def citation():
        """The citation of the current place. Inputs: none. Returns: str."""
        return " · ".join(part for part in (short, major, minor) if part)

    def flush_paragraph():
        """Move the current paragraph into the passage buffer. Inputs: none. Returns: None."""
        if paragraph:
            buffer.append(" ".join(" ".join(paragraph).split()))
            paragraph.clear()
        if sum(len(p) for p in buffer) >= PASSAGE_CHARS:
            flush_passage()

    def flush_passage():
        """Store the buffered paragraphs as one passage. Inputs: none. Returns: None."""
        body = "\n".join(buffer).strip()
        buffer.clear()
        if sum(c.isalpha() for c in body) < 20:
            return
        place = citation()
        counter[place] += 1
        passages.append({"source": source_id, "work": current_works[0] if len(current_works) == 1 else
                         (",".join(current_works) if current_works else ""), "citation": f"{place} · ¶{counter[place]}",
                         "text": body, "n": len(passages) + 1})

    for line in lines[start:]:
        if rules.get("stop") and re.match(rules["stop"], line):
            break
        found_major = _heading(line, rules.get("major", []))
        found_minor = None if found_major else _heading(line, rules.get("minor", []))
        caps = None
        if not found_major and not found_minor and rules.get("caps"):
            caps = _caps_heading(line)
        if found_major or found_minor or caps:
            flush_paragraph()
            flush_passage()
            if found_major:
                major, minor = found_major[0], ""
                if major_works is not None:
                    work = major_works.get(found_major[1].strip())
                    current_works = [work] if work else []
            elif found_minor:
                minor = found_minor[0]
            else:
                minor = caps
            continue
        if line.strip():
            paragraph.append(line.strip())
        else:
            flush_paragraph()
    flush_paragraph()
    flush_passage()
    return passages


def _parse_job(job):
    """
    Read and cut one text file (top-level so that it can run in a separate process).

    Inputs:
        job (tuple): (source_id, path).

    Returns:
        list[dict]: The passages.
    """
    source_id, path = job
    text = Path(path).read_text(encoding="utf-8", errors="replace")
    if source_id.startswith("own_"):
        return split_passages(text, _CAPS, source_id, "Your copy", (source_id[4:],))
    source = SOURCES[source_id]
    return split_passages(text, source["rules"], source_id, source["short"], tuple(source["works"]))


def passages_for(ids=None, folder=None):
    """
    The passages of the given texts that are present (big files are cut up in separate processes).

    Inputs:
        ids (list[str] | None): Source ids (None = every present text, own copies included).
        folder (str | Path | None): The literature folder.

    Returns:
        list[dict]: Passages of all the texts, in the order of ids.
    """
    present = {row["id"]: _path(row["id"], folder) for row in text_status(folder) if row["present"]}
    chosen = [i for i in (ids or list(present)) if i in present]
    jobs = [(i, str(present[i])) for i in chosen]
    if not jobs:
        return []
    total = sum(present[i].stat().st_size for i in chosen)
    runner = parallel.map_processes if len(jobs) > 1 and total >= PROCESS_MIN_BYTES else parallel.map_threads
    try:
        results = runner(_parse_job, jobs)
    except Exception:                                  # no process pool here (some hosts): use threads
        results = parallel.map_threads(_parse_job, jobs)
    passages = []
    for job, (status, value) in zip(jobs, results):
        if status == "ok":
            passages.extend(value)
    return passages


# ---------------------------------------------------------------------------
# Search (BM25)
# ---------------------------------------------------------------------------
_WORD = regex.compile(r"[\p{L}\p{M}\p{N}]+")
_HAN = regex.compile(r"[\p{Han}\p{Hiragana}\p{Katakana}]")
_INDEX_CACHE = {}


def _stopwords():
    """
    English stop words (shared with the document search).

    Inputs:
        None.

    Returns:
        set[str]: The words.
    """
    try:
        from toolbox.document_search import STOPWORDS
        return STOPWORDS
    except Exception:                                  # the search still works without the list
        return {"the", "a", "an", "and", "of", "to", "in", "is", "it", "that", "what", "who", "how"}


def _stem(word):
    """
    A simple English stem (shared with the document search when available).

    Inputs:
        word (str): A lower-case ASCII word.

    Returns:
        str: The stem.
    """
    try:
        from toolbox.document_search import _stem as stem
        return stem(word)
    except Exception:
        return word


def tokens(text):
    """
    The search words of a text: whole words in every script (vowel signs kept), Latin accents removed, English
    stems, stop words dropped; Chinese / Japanese runs become overlapping character pairs.

    Inputs:
        text (str): Any text.

    Returns:
        list[str]: The words.
    """
    stop = _stopwords()
    out = []
    for word in _WORD.findall(unicodedata.normalize("NFC", text.casefold())):
        if _HAN.search(word):
            chars = [c for c in word if _HAN.match(c)]
            out.extend(chars[i] + chars[i + 1] for i in range(len(chars) - 1)) if len(chars) > 1 else out.extend(chars)
            continue
        plain = "".join(c for c in unicodedata.normalize("NFD", word) if unicodedata.category(c) != "Mn") \
            if word.isascii() or all(ord(c) < 0x250 or unicodedata.category(c) == "Mn"
                                     for c in unicodedata.normalize("NFD", word)) else word
        if plain in stop:
            continue
        out.append(_stem(plain) if plain.isascii() and plain.isalpha() else plain)
    return out


class PassageIndex:
    """
    A BM25 index over passages.

    Attributes:
        passages (list[dict]): The passages.
        postings (dict):       word -> list of (passage index, count).
        lengths (list[int]):   Words per passage.
    """

    K1 = 1.5
    B = 0.75

    def __init__(self, passages):
        """
        Build the index.

        Inputs:
            passages (list[dict]): Passages from split_passages().

        Returns:
            None.
        """
        self.passages = passages
        self.postings = {}
        self.lengths = []
        for index, passage in enumerate(passages):
            words = tokens(f"{passage['citation']} {passage['text']}")
            self.lengths.append(len(words) or 1)
            for word, count in Counter(words).items():
                self.postings.setdefault(word, []).append((index, count))
        self.average = (sum(self.lengths) / len(self.lengths)) if self.lengths else 1.0

    def search(self, query, top_k=5, works=None, sources=None):
        """
        The best passages for a query.

        Inputs:
            query (str):               The question or words.
            top_k (int):               How many results.
            works (set[str] | None):   Only passages of these works (None = all).
            sources (set[str] | None): Only passages of these source ids (None = all).

        Returns:
            list[dict]: Passages with an added "score", best first.
        """
        total = len(self.passages)
        scores = Counter()
        for word in set(tokens(query)):
            posting = self.postings.get(word)
            if not posting:
                continue
            idf = math.log(1 + (total - len(posting) + 0.5) / (len(posting) + 0.5))
            for index, count in posting:
                length = self.lengths[index]
                scores[index] += idf * count * (self.K1 + 1) / (
                    count + self.K1 * (1 - self.B + self.B * length / self.average))
        results = []
        for index, score in scores.most_common():
            passage = self.passages[index]
            if works and not (set(passage["work"].split(",")) & works):
                continue
            if sources is not None and passage["source"] not in sources:
                continue
            results.append({**passage, "score": round(score, 3)})
            if len(results) >= top_k:
                break
        return results


def _index(ids, folder):
    """
    A cached index over the given present texts (rebuilt when a file changes).

    Inputs:
        ids (list[str]): Present source ids.
        folder (str | Path | None): The literature folder.

    Returns:
        PassageIndex: The index.
    """
    key = tuple((i, _path(i, folder).stat().st_mtime_ns) for i in ids) + (str(literature_folder(folder)),)
    if key not in _INDEX_CACHE:
        _INDEX_CACHE.clear()                           # keep one index: the texts can be large
        _INDEX_CACHE[key] = PassageIndex(passages_for(ids, folder))
    return _INDEX_CACHE[key]


def search_texts(query, work=None, sources=None, top_k=5, folder=None):
    """
    Search the free texts (and the user's own copies) for passages that answer a question.

    Inputs:
        query (str):               The question or words (at most MAX_QUERY_CHARS characters).
        work (str | None):         Only passages of this catalogue work id.
        sources (list | None):     Only these source ids.
        top_k (int):               How many passages (1-20).
        folder (str | Path | None): The literature folder.

    Returns:
        list[dict]: {"source", "work", "citation", "text", "n", "score"}, best first ([] when no texts are
                    present or nothing matches).

    Raises:
        ToolboxError: For an empty or too long query.
    """
    query = str(query or "").strip()
    if not query:
        raise ToolboxError("Give some words to search for.")
    if len(query) > MAX_QUERY_CHARS:
        raise ToolboxError(f"The search text is too long (most {MAX_QUERY_CHARS} characters).")
    top_k = max(1, min(int(top_k), 20))
    present = [row["id"] for row in text_status(folder) if row["present"]]
    allowed = [i for i in present if not sources or i in sources]
    if work:
        allowed = [i for i in allowed if (i.startswith("own_") and i[4:] == work) or
                   (i in SOURCES and work in SOURCES[i]["works"])]
    if not allowed:
        return []
    # one index over every present text (built once, cached); the filters apply to its results
    return _index(present, folder).search(query, top_k, {work} if work else None, set(allowed))
