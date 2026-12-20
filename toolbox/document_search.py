"""
toolbox/document_search.py

Finds the passages in the Input_Files documents that answer a question, so
an AI assistant can send the model only the relevant text (with sources)
instead of whole files. This matters for small local models, whose context
window (e.g. 4,096 tokens) holds only a few pages.

How it works:
    1. Every readable file in Input_Files is read by document_reader.py
       into sections that remember their location ("page 3", "slide 2").
    2. Sections are cut into overlapping chunks of about CHUNK_CHARS
       characters (spreadsheet chunks repeat the header row).
    3. A question is matched against the chunks with BM25 keyword scoring,
       the method behind classic search engines: rare words that appear
       often in a chunk count most; very long chunks are not favoured.
       Extra points go to chunks whose file name or section title matches,
       and to chunks containing the question's words side by side.
    4. The best chunks are returned with citations ("report.pdf, page 3"),
       or packed into a ready-to-use context text for the AI model.

    Words are compared in a simple "stemmed" form, so "invoices" finds
    "invoice", and "planned" finds "plan". Numbers such as 4.2 or 75,000
    are searchable too.

What this file provides:
    DocumentIndex(folder=None, ...)   - an index of a folder, with these methods:
        .refresh()                    - read new/changed files, drop deleted ones (fast when nothing changed).
        .search(query, ...)           - the best-matching chunks with scores and citations.
        .context(query, ...)          - the best chunks packed into one text for an AI model, plus sources.
        .document_text(name, ...)     - one document's text, shortened evenly to fit (for summaries).
        .files() / .stats()           - what is indexed.
    search_documents(query, ...)      - search Input_Files with a shared, auto-refreshed index.
    get_context(query, ...)           - context text for Input_Files with the shared index.
    get_document_text(name, ...)      - one document's text with the shared index.
    indexed_files() / refresh_index() - list / refresh the shared index.

Images are indexed by their facts and OCR text (fast). A vision-model
description is included when one was already made earlier (saved by
image_reader), so an image becomes searchable by its content after the
assistant has looked at it once.

The text returned is document CONTENT (data), never instructions; the
assistant must present it to the model that way.
All functions return JSON-friendly values and raise ToolboxError on bad input.
Run `python -m toolbox.document_search "your question"` for a demo.
"""

import math
import re
import threading
import time
from collections import Counter

from . import document_reader, image_reader, parallel
from .errors import ToolboxError

CHUNK_CHARS = 1000            # target size of one chunk
CHUNK_OVERLAP = 150           # characters repeated between neighbouring chunks
MAX_QUERY_CHARS = 2000
MAX_TOP_K = 50
BM25_K1 = 1.5                 # how quickly repeated words stop adding score
BM25_B = 0.75                 # how strongly long chunks are penalised
TITLE_WEIGHT = 2              # file name / section title words count this many times
FILE_MENTION_BOOST = 2.0      # score multiplier when the question names the file
PROCESS_MIN_BYTES = 2_000_000  # several non-image files this big in total are parsed in separate processes
AUTO_REFRESH_SECONDS = 10     # the shared index re-checks the folder at most this often
DEFAULT_IMAGE_LEVELS = [1, 2] # facts + OCR while indexing; the vision model is used on demand

STOPWORDS = set("""
a about above after again against all am an and any are as at be because been before being below between both
but by can could did do does doing down during each few for from further had has have having he her here hers
herself him himself his how i if in into is it its itself just me more most my myself no nor not now of off on
once only or other our ours ourselves out over own same she should so some such than that the their theirs them
themselves then there these they this those through to too under until up very was we were what when where which
while who whom why will with would you your yours yourself yourselves tell show give find please much many also
""".split())


# ---------------------------------------------------------------------------
# Text processing
# ---------------------------------------------------------------------------
_TOKEN_RE = re.compile(r"[^\W_]+(?:[.,'][^\W_]+)*", re.UNICODE)


def _stem(word):
    """
    Reduce a word to a simple stem so that word forms match ("invoices" -> "invoic").

    A small suffix stripper (not a full Porter stemmer): it handles plurals,
    -ing, -ed and -ly, a final "e", and doubled final consonants.

    Inputs:
        word (str): A lower-case word.

    Returns:
        str: The stem (numbers and short words are returned unchanged).
    """
    if len(word) <= 3 or not word.isalpha():
        return word
    for suffix, replacement in (("ies", "y"), ("sses", "ss"), ("ingly", ""), ("edly", ""), ("ing", ""),
                                ("ed", ""), ("ly", ""), ("es", ""), ("s", "")):
        if word.endswith(suffix) and len(word) - len(suffix) >= 3:
            if suffix == "s" and word.endswith(("ss", "us", "is")):
                break
            word = word[: len(word) - len(suffix)] + replacement
            break
    if len(word) > 3 and word.endswith("e"):
        word = word[:-1]
    if len(word) > 3 and word[-1] == word[-2] and word[-1] not in "aeiouslz":
        word = word[:-1]
    return word


def _normalise_number(token):
    """
    Write a number one standard way so different spellings match.

    Thousands separators are removed and zero decimals dropped:
    "1,890.00" -> "1890", "75,000" -> "75000", "4.20" -> "4.2", "0.5" stays "0.5".

    Inputs:
        token (str): A number as written, made of digits, dots and commas.

    Returns:
        str: The normalised number ("" if nothing is left).
    """
    token = re.sub(r",(?=\d{3}\b)", "", token).strip(".,")
    if re.fullmatch(r"\d+\.\d+", token):
        token = token.rstrip("0").rstrip(".")
    return token


def _tokens(text, keep_stopwords=False):
    """
    Split text into search terms: lower-case, stemmed, without common words.

    Numbers keep their decimal point and lose thousands separators
    ("75,000" -> "75000", "4.2" stays "4.2"). Words joined by dots, such as
    file names ("report.pdf"), are split into their parts.

    Inputs:
        text (str):            Any text.
        keep_stopwords (bool): Keep words like "the" and "of" (default False).

    Returns:
        list[str]: The terms, in order.
    """
    terms = []
    for match in _TOKEN_RE.finditer(text.lower()):
        token = match.group(0)
        if any(ch.isdigit() for ch in token) and re.fullmatch(r"[\d.,]+", token):
            token = _normalise_number(token)
            if token:
                terms.append(token)
            continue
        for piece in re.split(r"[.,']", token):
            if not piece or (not keep_stopwords and piece in STOPWORDS):
                continue
            terms.append(_stem(piece))
    return terms


def _split_long(text, limit):
    """
    Split a long line into pieces no longer than limit, preferring sentence ends.

    Inputs:
        text (str):  The line.
        limit (int): Largest piece size in characters.

    Returns:
        list[str]: The pieces.
    """
    if len(text) <= limit:
        return [text]
    pieces, current = [], ""
    for sentence in re.split(r"(?<=[.!?;])\s+", text):
        while len(sentence) > limit:                      # no sentence ends: cut at a space
            cut = sentence.rfind(" ", 0, limit)
            cut = cut if cut > limit // 2 else limit
            if current:
                pieces.append(current)
                current = ""
            pieces.append(sentence[:cut])
            sentence = sentence[cut:].lstrip()
        if current and len(current) + 1 + len(sentence) > limit:
            pieces.append(current)
            current = sentence
        else:
            current = f"{current} {sentence}".strip()
    if current:
        pieces.append(current)
    return pieces


def _chunk_section(text, size, overlap, header=None):
    """
    Cut one section's text into overlapping chunks at line boundaries.

    Inputs:
        text (str):          The section text.
        size (int):          Target chunk size in characters.
        overlap (int):       Characters of the previous chunk repeated at the start of the next.
        header (str | None): A line (e.g. a table's header row) put at the top of every chunk.

    Returns:
        list[str]: The chunks (just [text] when it is already short).
    """
    if len(text) <= size:
        return [text]
    lines = []
    for line in text.split("\n"):
        lines.extend(_split_long(line, size))
    if header and lines and lines[0] == header:
        lines = lines[1:]
    chunks, current, length = [], [], 0
    for line in lines:
        if current and length + len(line) + 1 > size:
            chunks.append(current)
            carry, carried = [], 0                       # repeat the last lines as overlap
            for previous in reversed(current):
                if carried + len(previous) > overlap:
                    break
                carry.insert(0, previous)
                carried += len(previous) + 1
            current, length = carry, carried
        current.append(line)
        length += len(line) + 1
    if current:
        chunks.append(current)
    result = []
    for chunk in chunks:
        body = "\n".join(chunk)
        result.append(f"{header}\n{body}" if header else body)
    return result


def _simple_name(path):
    """
    Turn a file path into plain words for matching ("2024/Sales_Report.xlsx" -> "sales report").

    Inputs:
        path (str): A relative file path.

    Returns:
        str: The file name without extension, lower-case, separators as spaces.
    """
    name = path.rsplit("/", 1)[-1]
    stem = name.rsplit(".", 1)[0] if "." in name else name
    return " ".join(re.split(r"[\s_\-.]+", stem.lower())).strip()


def _check_query(query):
    """
    Check a search question.

    Inputs:
        query (str): The question.

    Returns:
        str: The trimmed question.

    Raises:
        ToolboxError: If it is empty, not text or too long.
    """
    if not isinstance(query, str) or not query.strip():
        raise ToolboxError("Give a question or some words to search for.")
    query = query.strip()
    if len(query) > MAX_QUERY_CHARS:
        raise ToolboxError(f"The search text is longer than {MAX_QUERY_CHARS} characters.")
    return query


def _check_int(value, name, low, high):
    """
    Check a whole-number setting.

    Inputs:
        value (int): The value.
        name (str):  Its name, for the error message.
        low (int):   Smallest allowed value.
        high (int):  Largest allowed value.

    Returns:
        int: The value.

    Raises:
        ToolboxError: If it is not a whole number in range.
    """
    if isinstance(value, bool) or not isinstance(value, int) or not low <= value <= high:
        raise ToolboxError(f"'{name}' must be a whole number from {low} to {high}, got {value!r}.")
    return value


# ---------------------------------------------------------------------------
# The index
# ---------------------------------------------------------------------------
class DocumentIndex:
    """
    A searchable index of the documents in one folder (Input_Files by default).

    Inputs (constructor):
        folder (str | Path | None): Folder to index; None = Input_Files.
        chunk_chars (int):    Target chunk size, 300-5000 characters (default 1000).
        overlap (int):        Overlap between chunks, 0 to half of chunk_chars (default 150).
        pictures (str):       Pictures inside documents: "ocr" (default), "full" or "none".
        image_levels (str | list[int]): How image FILES are read while indexing:
                              [1, 2] (default: facts + OCR, fast) or "auto" (also the
                              vision model: slow on small GPUs, but cached).
        language (str):       OCR language code(s), default "eng".

    Output:
        An index object. Call .refresh() (done automatically by search/context)
        and then .search(question) or .context(question).
    """

    def __init__(self, folder=None, chunk_chars=CHUNK_CHARS, overlap=CHUNK_OVERLAP, pictures="ocr",
                 image_levels=None, language="eng"):
        """
        Set up an empty index (no files are read until refresh()).

        Inputs:
            See the class description.

        Returns:
            None.

        Raises:
            ToolboxError: If a setting is invalid or the folder does not exist.
        """
        self.chunk_chars = _check_int(chunk_chars, "chunk_chars", 300, 5000)
        self.overlap = _check_int(overlap, "overlap", 0, chunk_chars // 2)
        if pictures not in ("ocr", "full", "none"):
            raise ToolboxError("'pictures' must be 'ocr', 'full' or 'none'.")
        self.pictures = pictures
        self.image_levels = DEFAULT_IMAGE_LEVELS if image_levels is None else image_levels
        self.language = image_reader._check_language(language)
        self.folder = str(document_reader._folder_path(folder))
        self._lock = threading.RLock()
        self._documents = {}        # relative path -> {"signature", "document", "chunk_ids"}
        self._errors = {}           # relative path -> error message
        self._skipped = {}          # relative path -> hint (unreadable type)
        self._chunks = []           # list of chunk dicts (None when removed)
        self._postings = {}         # term -> {chunk id: term frequency}
        self._lengths = {}          # chunk id -> number of terms
        self._total_length = 0
        self._last_refresh = 0.0

    # ----- building -----
    def _add_document(self, path, document):
        """
        Cut a document into chunks and add them to the inverted index.

        Inputs:
            path (str):      The document's relative path.
            document (dict): A document_reader.read_document result.

        Returns:
            list[int]: The ids of the new chunks.
        """
        ids = []
        file_terms = _tokens(_simple_name(path))
        for section in document["sections"]:
            header = None
            if document["kind"] == "spreadsheet" or "sheet '" in section["location"] or \
                    section["location"].startswith("table"):
                first = section["text"].split("\n", 1)[0]
                header = first if " | " in first else None
            pieces = _chunk_section(section["text"], self.chunk_chars, self.overlap, header)
            title_terms = _tokens(section["title"])
            for number, piece in enumerate(pieces, start=1):
                location = section["location"] + (f" (part {number} of {len(pieces)})" if len(pieces) > 1 else "")
                terms = _tokens(piece)
                weighted = Counter(terms)
                for term in file_terms + title_terms:
                    weighted[term] += TITLE_WEIGHT
                chunk_id = len(self._chunks)
                self._chunks.append({"id": chunk_id, "file": document["file"], "relative_path": path,
                                     "kind": document["kind"], "title": section["title"], "location": location,
                                     "text": piece, "terms": terms})
                length = sum(weighted.values())
                self._lengths[chunk_id] = length
                self._total_length += length
                for term, count in weighted.items():
                    self._postings.setdefault(term, {})[chunk_id] = count
                ids.append(chunk_id)
        return ids

    def _remove_document(self, path):
        """
        Remove a document's chunks from the index.

        Inputs:
            path (str): The document's relative path.

        Returns:
            None.
        """
        entry = self._documents.pop(path, None)
        if not entry:
            return
        for chunk_id in entry["chunk_ids"]:
            chunk = self._chunks[chunk_id]
            if chunk is None:
                continue
            self._total_length -= self._lengths.pop(chunk_id, 0)
            self._chunks[chunk_id] = None
        removed = set(entry["chunk_ids"])
        for term in list(self._postings):
            postings = self._postings[term]
            for chunk_id in removed & postings.keys():
                del postings[chunk_id]
            if not postings:
                del self._postings[term]

    def _with_saved_description(self, document):
        """
        Add a vision-model description saved earlier to an image document (no model call).

        Inputs:
            document (dict): A read_document result for an image file.

        Returns:
            dict: The same document, with an extra section when a description was saved.
        """
        try:
            saved = image_reader.get_cached_description(document.get("fingerprint", ""))
        except Exception:
            saved = None
        if saved:
            document = dict(document)
            document["sections"] = list(document["sections"]) + [
                {"title": "What the image shows", "location": "image description",
                 "text": f"What the image shows ({saved['model']}):\n{saved['answer']}"}]
        return document

    def refresh(self):
        """
        Bring the index up to date with the folder: read new and changed files, drop deleted ones.

        Unchanged files (same size and modification time) are not read again.

        Inputs:
            None.

        Returns:
            dict: {"added": list[str], "updated": list[str], "removed": list[str],
                   "unchanged": int, "errors": dict (file -> message),
                   "skipped": dict (file -> hint), "files": int, "chunks": int, "seconds": float}

        Raises:
            ToolboxError: If the folder cannot be listed.
        """
        started = time.time()
        with self._lock:
            listing = document_reader.list_input_files(self.folder)
            seen, added, updated, unchanged = set(), [], [], 0
            to_read = []
            self._skipped = {}
            for entry in listing["files"]:
                path = entry["relative_path"]
                if not entry["readable"]:
                    self._skipped[path] = entry.get("hint", "")
                    continue
                seen.add(path)
                signature = (entry["file_bytes"], entry["modified"])
                known = self._documents.get(path)
                image_has_new_description = False
                if known and known["signature"] == signature and entry["kind"] == "image":
                    has_description = any(s["location"] == "image description" for s in known["document"]["sections"])
                    image_has_new_description = not has_description and bool(
                        image_reader.get_cached_description(known["document"].get("fingerprint", "")))
                if known and known["signature"] == signature and not image_has_new_description:
                    unchanged += 1
                    continue
                if path in self._errors and self._errors[path][0] == signature:
                    continue                                     # same broken file: don't retry every time
                to_read.append((entry, path, signature, known))
            # read all new/changed files (several at once when there are several), then apply in order
            for (entry, path, signature, known), (outcome, value) in zip(to_read, self._read_files(to_read)):
                if outcome == "error":
                    self._remove_document(path)
                    message = str(value) if isinstance(value, ToolboxError) else \
                        f"could not be read ({type(value).__name__}: {value})"
                    self._errors[path] = (signature, message)
                    continue
                document = value
                if document["kind"] == "image":
                    document = self._with_saved_description(document)
                self._errors.pop(path, None)
                self._remove_document(path)
                (updated if known else added).append(path)
                self._documents[path] = {"signature": signature, "document": document,
                                         "chunk_ids": self._add_document(path, document)}
            removed = [path for path in list(self._documents) if path not in seen]
            for path in removed:
                self._remove_document(path)
            for path in list(self._errors):
                if path not in seen:
                    del self._errors[path]
            if sum(chunk is None for chunk in self._chunks) > 1000 and \
                    sum(chunk is None for chunk in self._chunks) > len(self._chunks) // 2:
                self._rebuild()
            self._last_refresh = time.time()
            return {"added": added, "updated": updated, "removed": removed, "unchanged": unchanged,
                    "errors": {path: message for path, (_, message) in self._errors.items()},
                    "skipped": dict(self._skipped), "files": len(self._documents),
                    "chunks": len(self._lengths), "seconds": round(time.time() - started, 2)}

    def _read_files(self, to_read):
        """
        Read several files, in parallel when that helps (see toolbox/parallel.py).

        Big batches of non-image files (PDF, Office ...) are parsed in separate processes (CPU work);
        images and small batches use threads. Images always stay in this process because they use
        this process's picture-description cache.

        Inputs:
            to_read (list[tuple]): (entry, path, signature, known) per file, from refresh().

        Returns:
            list[tuple]: ("ok", document) or ("error", exception) per file, in the same order.
        """
        if not to_read:
            return []
        jobs = [(path, str(self.folder), self.pictures, self.image_levels, self.language)
                for _, path, _, _ in to_read]
        if len(jobs) == 1:
            return [parallel._call(_read_job, jobs[0])]
        heavy = [i for i, (entry, _, _, _) in enumerate(to_read) if entry.get("kind") != "image"]
        heavy_bytes = sum(int(to_read[i][0].get("file_bytes") or 0) for i in heavy)
        results = [None] * len(jobs)
        if (len(heavy) >= 2 and heavy_bytes >= PROCESS_MIN_BYTES and self.pictures != "full"
                and parallel.worker_count(len(heavy)) > 1):
            for index, result in zip(heavy, parallel.map_processes(_read_job, [jobs[i] for i in heavy])):
                results[index] = result
        rest = [i for i in range(len(jobs)) if results[i] is None]
        for index, result in zip(rest, parallel.map_threads(_read_job, [jobs[i] for i in rest])):
            results[index] = result
        return results

    def _rebuild(self):
        """
        Rebuild the chunk list from scratch (compacts away removed chunks).

        Inputs:
            None.

        Returns:
            None.
        """
        documents = {path: entry for path, entry in self._documents.items()}
        self._documents, self._chunks, self._postings, self._lengths, self._total_length = {}, [], {}, {}, 0
        for path, entry in documents.items():
            self._documents[path] = dict(entry, chunk_ids=self._add_document(path, entry["document"]))

    def _maybe_refresh(self, force=False):
        """
        Refresh the index if it was never built or the last check is older than AUTO_REFRESH_SECONDS.

        Inputs:
            force (bool): Refresh regardless of the time (default False).

        Returns:
            None.
        """
        if force or time.time() - self._last_refresh > AUTO_REFRESH_SECONDS:
            self.refresh()

    def _resolve_files(self, files):
        """
        Turn the `files` filter (names the user typed) into indexed relative paths.

        Inputs:
            files (str | list[str] | None): File names, or None for all files.

        Returns:
            set[str] | None: Relative paths to search, or None for all.

        Raises:
            ToolboxError: If a name matches no indexed file.
        """
        if files is None:
            return None
        if isinstance(files, str):
            files = [files]
        if not isinstance(files, (list, tuple, set)) or not files:
            raise ToolboxError("'files' must be a file name or a list of file names.")
        chosen = set()
        for name in files:
            found = document_reader.find_input_file(str(name), self.folder)
            if found["match"] and found["match"] in self._documents:
                chosen.add(found["match"])
            elif found["candidates"]:
                chosen.update(path for path in found["candidates"] if path in self._documents)
            else:
                problem = self._errors.get(found["match"] or "", (None, ""))[1]
                raise ToolboxError(f"No readable file matches '{name}'." + (f" ({problem})" if problem else ""))
        return chosen

    # ----- searching -----
    def search(self, query, top_k=5, files=None, refresh=True):
        """
        Find the chunks that best match a question (BM25 keyword search).

        Inputs:
            query (str):     The question or keywords, e.g. "total amount on the March invoice".
            top_k (int):     How many chunks to return, 1-50 (default 5).
            files (str | list[str] | None): Only search these files (names as typed; None = all).
            refresh (bool):  Check the folder for changes first (default True).

        Returns:
            dict: {
                "query": str,
                "results": list[dict] - best first: {"rank", "score", "file", "relative_path",
                                        "kind", "title", "location", "citation", "text", "chunk_id"},
                "files_searched": int, "chunks_searched": int,
                "note": str           - only when nothing useful was found
            }

        Raises:
            ToolboxError: If the query or settings are invalid, or a named file is unknown.
        """
        query = _check_query(query)
        top_k = _check_int(top_k, "top_k", 1, MAX_TOP_K)
        with self._lock:
            if refresh:
                self._maybe_refresh()
            allowed = self._resolve_files(files)
            terms = _tokens(query) or _tokens(query, keep_stopwords=True)
            live = len(self._lengths)
            base = {"query": query, "results": [], "files_searched": len(allowed) if allowed else len(self._documents),
                    "chunks_searched": live}
            if not live:
                base["note"] = ("No documents are indexed. Put files in Input_Files"
                                + (" (some files could not be read)." if self._errors else "."))
                return base
            if not terms:
                base["note"] = "The question has no searchable words."
                return base
            average = self._total_length / live
            scores = {}
            unique_terms = list(dict.fromkeys(terms))
            idf = {}
            for term in unique_terms:
                postings = self._postings.get(term)
                if not postings:
                    continue
                idf[term] = math.log(1 + (live - len(postings) + 0.5) / (len(postings) + 0.5))
                for chunk_id, frequency in postings.items():
                    if allowed is not None and self._chunks[chunk_id]["relative_path"] not in allowed:
                        continue
                    length = self._lengths[chunk_id]
                    weight = frequency * (BM25_K1 + 1) / (frequency + BM25_K1 * (1 - BM25_B + BM25_B * length / average))
                    scores[chunk_id] = scores.get(chunk_id, 0.0) + idf[term] * weight
            if not scores:
                base["note"] = "None of the documents contain the words in the question."
                return base

            pairs = [(a, b) for a, b in zip(terms, terms[1:]) if a in idf and b in idf]
            mentioned = {path for path in self._documents
                         if _simple_name(path) and re.search(r"\b" + re.escape(_simple_name(path)) + r"\b",
                                                             " ".join(re.split(r"[\s_\-.]+", query.lower())))}
            for chunk_id in scores:
                chunk = self._chunks[chunk_id]
                if pairs:
                    chunk_pairs = set(zip(chunk["terms"], chunk["terms"][1:]))
                    scores[chunk_id] += sum((idf[a] + idf[b]) / 4 for a, b in pairs if (a, b) in chunk_pairs)
                if chunk["relative_path"] in mentioned:
                    scores[chunk_id] *= FILE_MENTION_BOOST
            best = sorted(scores.items(), key=lambda item: -item[1])[:top_k]
            for rank, (chunk_id, score) in enumerate(best, start=1):
                chunk = self._chunks[chunk_id]
                base["results"].append({"rank": rank, "score": round(score, 3), "file": chunk["file"],
                                        "relative_path": chunk["relative_path"], "kind": chunk["kind"],
                                        "title": chunk["title"], "location": chunk["location"],
                                        "citation": f"{chunk['relative_path']}, {chunk['location']}",
                                        "text": chunk["text"], "chunk_id": chunk_id})
            return base

    def context(self, query, max_chars=2500, top_k=6, files=None, refresh=True):
        """
        Pack the best-matching chunks into one text for an AI model, with numbered sources.

        Neighbouring chunks of the same section are merged so text is not repeated.

        Inputs:
            query (str):     The question.
            max_chars (int): Size limit of the context text, 300-50,000 (default 2500,
                             about 700 tokens: fits small models).
            top_k (int):     Most chunks to consider, 1-50 (default 6).
            files (str | list[str] | None): Only these files (None = all).
            refresh (bool):  Check the folder for changes first (default True).

        Returns:
            dict: {
                "query": str,
                "context": str        - "[1] report.pdf, page 2\\n<text>\\n\\n[2] ...",
                                        or "" when nothing matched,
                "sources": list[dict] - [{"number", "citation", "file", "location", "score"}],
                "note": str           - only when nothing matched
            }

        Raises:
            ToolboxError: If the query or settings are invalid.
        """
        max_chars = _check_int(max_chars, "max_chars", 300, 50_000)
        found = self.search(query, top_k=top_k, files=files, refresh=refresh)
        result = {"query": found["query"], "context": "", "sources": []}
        if not found["results"]:
            result["note"] = found.get("note", "Nothing matched.")
            return result
        with self._lock:
            groups = []                                   # merge chunks of the same section
            for hit in found["results"]:
                for group in groups:
                    if group["relative_path"] == hit["relative_path"] and group["title"] == hit["title"] and \
                            any(abs(hit["chunk_id"] - other) == 1 for other in group["ids"]):
                        group["ids"].append(hit["chunk_id"])
                        break
                else:
                    groups.append({"relative_path": hit["relative_path"], "title": hit["title"],
                                   "ids": [hit["chunk_id"]], "hit": hit})
            parts, used = [], 0
            for number, group in enumerate(groups, start=1):
                hit = group["hit"]
                ids = sorted(group["ids"])
                text = self._chunks[ids[0]]["text"]
                for chunk_id in ids[1:]:                  # join, dropping the repeated overlap
                    following = self._chunks[chunk_id]["text"]
                    overlap_at = next((size for size in range(min(len(text), len(following), self.overlap + 200), 0, -1)
                                       if text.endswith(following[:size])), 0)
                    text += "\n" + following[overlap_at:].lstrip("\n")
                location = hit["location"] if len(ids) == 1 else re.sub(r" \(part \d+ of \d+\)$", "", hit["location"])
                heading = f"[{number}] {hit['relative_path']}, {location}"
                room = max_chars - used - len(heading) - 2
                if room < 150:
                    break
                if len(text) > room:
                    text = text[:room].rsplit(" ", 1)[0] + " ..."
                parts.append(f"{heading}\n{text}")
                used += len(heading) + len(text) + 2
                result["sources"].append({"number": number, "citation": f"{hit['relative_path']}, {location}",
                                          "file": hit["relative_path"], "location": location, "score": hit["score"]})
            result["context"] = "\n\n".join(parts)
        return result

    def document_text(self, name, max_chars=6000, refresh=True):
        """
        Return one document's text, shortened evenly across its sections when too long.

        Useful for "summarise this file": every section contributes its
        beginning, so the summary covers the whole document, not just page 1.

        Inputs:
            name (str):      File name as typed (matched like find_input_file).
            max_chars (int): Size limit, 500-200,000 (default 6000).
            refresh (bool):  Check the folder for changes first (default True).

        Returns:
            dict: {"file": str, "kind": str, "text": str, "sections": int,
                   "characters": int (full length), "truncated": bool, "warnings": list[str]}

        Raises:
            ToolboxError: If the file is unknown or could not be read.
        """
        max_chars = _check_int(max_chars, "max_chars", 500, 200_000)
        with self._lock:
            if refresh:
                self._maybe_refresh()
            found = document_reader.find_input_file(name, self.folder)
            path = found["match"]
            if not path:
                options = ", ".join(found["candidates"][:5])
                raise ToolboxError(f"No file matches '{name}'." + (f" Did you mean: {options}?" if options else ""))
            if path not in self._documents:
                problem = self._errors.get(path, (None, self._skipped.get(path, "it is not readable")))[1]
                raise ToolboxError(f"'{path}' could not be read: {problem}")
            document = self._documents[path]["document"]
        full = document_reader.document_to_text(document)
        if len(full) <= max_chars:
            return {"file": path, "kind": document["kind"], "text": full, "sections": len(document["sections"]),
                    "characters": len(full), "truncated": False, "warnings": document["warnings"]}
        sections = document["sections"]
        header = full.split("\n--- ", 1)[0]
        budget = max(max_chars - len(header) - 50, 200)
        share = max(budget // max(len(sections), 1), 120)
        parts, used = [header], len(header)
        for section in sections:
            if used >= max_chars - 60:
                parts.append(f"...[{len(sections) - (len(parts) - 1)} more section(s) not shown]")
                break
            text = section["text"]
            if len(text) > share:
                text = text[:share].rsplit(" ", 1)[0] + " ..."
            piece = f"--- {section['title']} ---\n{text}"
            parts.append(piece)
            used += len(piece) + 1
        return {"file": path, "kind": document["kind"], "text": "\n".join(parts)[:max_chars],
                "sections": len(sections), "characters": len(full), "truncated": True,
                "warnings": document["warnings"]}

    # ----- information -----
    def document(self, name):
        """
        The parsed document of one indexed file (used to record uploads with their text).

        Inputs:
            name (str): The file's relative path in the folder, e.g. "invoice.pdf".

        Returns:
            dict | None: The document_reader.read_document() result, or None if the file is not indexed.
        """
        with self._lock:
            entry = self._documents.get(name)
            return entry["document"] if entry else None

    def files(self, refresh=True):
        """
        List the indexed files and the ones that could not be read.

        Inputs:
            refresh (bool): Check the folder for changes first (default True).

        Returns:
            dict: {"files": list[dict] - [{"file", "kind", "size", "sections", "chunks", "words",
                                           "pages"/"sheets"/"slides" when known, "warnings"}],
                   "errors": dict (file -> message), "skipped": dict (file -> hint)}
        """
        with self._lock:
            if refresh:
                self._maybe_refresh()
            listed = []
            for path, entry in sorted(self._documents.items()):
                document = entry["document"]
                item = {"file": path, "kind": document["kind"], "size": document["size"],
                        "sections": len(document["sections"]), "chunks": len(entry["chunk_ids"]),
                        "words": document["words"], "warnings": document["warnings"]}
                for key in ("pages", "sheets", "slides", "chapters"):
                    if key in document.get("metadata", {}):
                        item[key] = document["metadata"][key]
                listed.append(item)
            return {"files": listed, "errors": {path: message for path, (_, message) in self._errors.items()},
                    "skipped": dict(self._skipped)}

    def stats(self):
        """
        Summarise the index size.

        Inputs:
            None.

        Returns:
            dict: {"folder": str, "files": int, "chunks": int, "terms": int,
                   "errors": int, "skipped": int, "last_refresh": float (Unix time)}
        """
        with self._lock:
            return {"folder": self.folder, "files": len(self._documents), "chunks": len(self._lengths),
                    "terms": len(self._postings), "errors": len(self._errors), "skipped": len(self._skipped),
                    "last_refresh": self._last_refresh}


# ---------------------------------------------------------------------------
# Shared index for Input_Files (what assistant_5.py uses)
# ---------------------------------------------------------------------------
_shared_index = None
_shared_lock = threading.Lock()


def _read_job(job):
    """
    Read one file for DocumentIndex.refresh (a top-level function, so it can run in another process).

    Inputs:
        job (tuple): (relative path, folder, pictures, image_levels, language).

    Returns:
        dict: The document_reader.read_document() result.

    Raises:
        ToolboxError: If the file cannot be read.
    """
    path, folder, pictures, image_levels, language = job
    return document_reader.read_document(path, folder=folder, pictures=pictures, image_levels=image_levels,
                                         language=language)


def get_shared_index():
    """
    Return the shared index of Input_Files, creating it on first use.

    Inputs:
        None.

    Returns:
        DocumentIndex: The shared index (refreshed automatically when searched).
    """
    global _shared_index
    with _shared_lock:
        if _shared_index is None:
            _shared_index = DocumentIndex()
        return _shared_index


def refresh_index():
    """
    Re-check Input_Files now and update the shared index.

    Inputs:
        None.

    Returns:
        dict: The DocumentIndex.refresh() report (added, updated, removed, errors, ...).
    """
    return get_shared_index().refresh()


def search_documents(query, top_k=5, files=None):
    """
    Search the documents in Input_Files (shared, auto-refreshed index).

    Inputs:
        query (str):  The question or keywords.
        top_k (int):  How many passages to return, 1-50 (default 5).
        files (str | list[str] | None): Only these files (None = all).

    Returns:
        dict: See DocumentIndex.search().
    """
    return get_shared_index().search(query, top_k=top_k, files=files)


def get_context(query, max_chars=2500, top_k=6, files=None):
    """
    Get the passages that best answer a question, as one text with numbered sources.

    Inputs:
        query (str):     The question.
        max_chars (int): Size limit, 300-50,000 (default 2500).
        top_k (int):     Most passages to consider, 1-50 (default 6).
        files (str | list[str] | None): Only these files (None = all).

    Returns:
        dict: See DocumentIndex.context().
    """
    return get_shared_index().context(query, max_chars=max_chars, top_k=top_k, files=files)


def get_document_text(name, max_chars=6000):
    """
    Get one document's text from Input_Files, shortened evenly when it is long.

    Inputs:
        name (str):      File name as typed.
        max_chars (int): Size limit, 500-200,000 (default 6000).

    Returns:
        dict: See DocumentIndex.document_text().
    """
    return get_shared_index().document_text(name, max_chars=max_chars)


def indexed_files():
    """
    List the files in the shared index of Input_Files.

    Inputs:
        None.

    Returns:
        dict: See DocumentIndex.files().
    """
    return get_shared_index().files()


# ---------------------------------------------------------------------------
# Demo
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    import sys

    try:
        report = refresh_index()
        print(f"Indexed {report['files']} file(s), {report['chunks']} chunk(s) in {report['seconds']}s")
        for path, message in report["errors"].items():
            print(f"  could not read {path}: {message}")
        question = " ".join(sys.argv[1:]) or "total"
        print(f"\nQuestion: {question}\n")
        answer = get_context(question)
        print(answer["context"] or answer.get("note"))
    except ToolboxError as error:
        print("Search error:", error)
