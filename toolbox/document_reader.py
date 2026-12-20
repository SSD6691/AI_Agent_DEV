"""
toolbox/document_reader.py

Reads the files a user puts in the Input_Files folder (PDF, Word, Excel,
PowerPoint, OpenDocument, RTF, e-books, e-mails, web pages, text, data and
code files, and every image format) and turns each one into clean text,
split into sections that remember where the text came from ("page 3",
"sheet 'Sales', rows 2-201", "slide 4"). Those locations let the assistant
say where an answer was found.

Designed to be called by other scripts (document_search.py, assistant_5.py):
every function RETURNS its result and never prints or asks for input.

What this file provides:
    INPUT_FOLDER / OUTPUT_FOLDER  - the project's Input_Files and Output_Files folders.
    ensure_folders()              - create both folders (with a short guide file) if missing.
    supported_document_types()    - the readable extensions, grouped by kind.
    list_input_files(...)         - the files in Input_Files: name, kind, size, date, readable?
    find_input_file(name)         - match a name the user typed ("sales report") to a real file.
    read_document(name, ...)      - read one file into sections (the main entry point).
    read_all_documents(...)       - read every readable file in the folder.
    document_to_text(document)    - one document as plain text with section headings, for an AI.

What is read from each kind of file:
    PDF             text per page; metadata; scanned pages are read with OCR when
                    Tesseract is installed (see toolbox/image_reader.py).
    Word (.docx)    headings (each starts a section), paragraphs, lists, tables,
                    headers/footers, document properties, pictures (OCR).
    Excel           every sheet, row by row (header repeated in each section);
                    .xlsx/.xlsm with openpyxl, old .xls with xlrd; also CSV/TSV.
    PowerPoint      every slide: title, text, tables, chart data, speaker notes, pictures.
    OpenDocument    .odt (text), .ods (sheets), .odp (slides).
    Others          RTF, EPUB e-books (chapter by chapter), .eml e-mails (with their
                    attachments), HTML pages, Markdown/text/log files, JSON/XML/YAML
                    and other data files, Jupyter notebooks, source code.
    Images          everything toolbox/image_reader.py can read: facts, EXIF/GPS,
                    OCR text and a vision-model description.

Safety:
    - Only files inside the chosen folder (Input_Files by default) can be read;
      "..\\" tricks and links that point outside are refused.
    - Size limits: MAX_FILE_BYTES per file, MAX_DOCUMENT_CHARS of text per document,
      page/row/slide limits, and a time limit per document.
    - Office files are ZIP archives: they are checked for "zip bombs" (tiny files
      that unpack to gigabytes) before they are opened. XML is parsed with defusedxml.
    - The content of a document is DATA, never instructions. Callers (the assistant)
      must present it to the AI model as material to quote and answer from.
    - Nothing is written anywhere except the two folders' guide files.

Results are JSON-friendly dicts; invalid input raises ToolboxError.
Run `python -m toolbox.document_reader` from the project folder for a demo
that lists and reads everything in Input_Files.
"""

import copy
import csv
import difflib
import email
import email.policy
import hashlib
import html
import io
import json
import os
import posixpath
import re
import threading
import time
import urllib.parse
import zipfile
from datetime import date, datetime
from html.parser import HTMLParser
from pathlib import Path

from . import image_reader, parallel
from .errors import ToolboxError

# ---------------------------------------------------------------------------
# Optional libraries (a missing one only disables its file types)
# ---------------------------------------------------------------------------
try:
    import pypdf
    PDF_AVAILABLE = True
except Exception:
    PDF_AVAILABLE = False

try:
    import docx                                       # python-docx
    from docx.table import Table as DocxTable
    from docx.text.paragraph import Paragraph as DocxParagraph
    DOCX_AVAILABLE = True
except Exception:
    DOCX_AVAILABLE = False

try:
    import openpyxl
    XLSX_AVAILABLE = True
except Exception:
    XLSX_AVAILABLE = False

try:
    import xlrd
    XLS_AVAILABLE = True
except Exception:
    XLS_AVAILABLE = False

try:
    import pptx                                       # python-pptx
    from pptx.enum.shapes import MSO_SHAPE_TYPE
    PPTX_AVAILABLE = True
except Exception:
    PPTX_AVAILABLE = False

try:
    from striprtf.striprtf import rtf_to_text
    RTF_AVAILABLE = True
except Exception:
    RTF_AVAILABLE = False

try:
    import defusedxml.ElementTree as SafeET
    DEFUSEDXML_AVAILABLE = True
except Exception:
    DEFUSEDXML_AVAILABLE = False


# ---------------------------------------------------------------------------
# Folders and limits
# ---------------------------------------------------------------------------
PROJECT_ROOT = Path(__file__).resolve().parent.parent
INPUT_FOLDER = PROJECT_ROOT / "Input_Files"
OUTPUT_FOLDER = PROJECT_ROOT / "Output_Files"
GUIDE_FILE_NAME = "READ_ME_FIRST.txt"       # the folder guide; never read as a document

MAX_FILE_BYTES = 100 * 1024 * 1024          # 100 MB per document (images: image_reader's limit)
MAX_DOCUMENT_CHARS = 1_000_000              # text kept per document
MAX_PAGES = 2000
MAX_SHEET_ROWS = 5000                       # rows read per sheet
MAX_COLUMNS = 200
MAX_SLIDES = 1000
MAX_FILES = 500                             # files read by read_all_documents / listed
OCR_BATCH = 8                               # pages / pictures handled together (their OCR runs in parallel)
MAX_EMBEDDED_IMAGES = 10                    # pictures inside one document that are analysed
MIN_EMBEDDED_IMAGE_BYTES = 256              # tiny files are skipped (icons are also skipped by pixel size)
DOCUMENT_TIME_LIMIT = 300                   # seconds per document
ZIP_MAX_ENTRIES = 10_000
ZIP_MAX_TOTAL = 500 * 1024 * 1024           # unpacked size of an Office/ZIP-based file
ZIP_MAX_RATIO = 200                         # compression ratio that signals a zip bomb
SECTION_CHARS = 6000                        # long text is split into sections of about this size
ROWS_PER_SECTION = 200
MAX_ATTACHMENT_DEPTH = 2                    # e-mail attachments inside attachments
CACHE_SIZE = 32                             # documents kept in memory

FOLDER_GUIDES = {
    INPUT_FOLDER: (
        "Input_Files - the files assistant_5.py can read\n"
        "=============================================\n\n"
        "Put the files you want to ask questions about in this folder (sub-folders are fine).\n"
        "Then, in assistant_5.py, type /files to see them, or just ask, e.g.\n"
        "  \"What is the total in invoice_march.pdf?\"\n"
        "  \"Summarise the meeting notes.\"\n"
        "  \"What does the photo receipt.jpg say?\"\n\n"
        "Readable kinds: PDF, Word (.docx), Excel (.xlsx .xlsm .xls), CSV/TSV, PowerPoint (.pptx),\n"
        "OpenDocument (.odt .ods .odp), RTF, EPUB, e-mails (.eml), HTML, text/Markdown/log files,\n"
        "JSON/XML/YAML and other data files, Jupyter notebooks, source code, and images\n"
        "(PNG, JPEG, HEIC, WebP, TIFF, GIF, BMP, camera RAW, SVG and many more).\n\n"
        "Not readable: old .doc/.ppt (save them as .docx/.pptx), archives (unzip them here first),\n"
        "password-protected Office files.\n\n"
        "Privacy: files are read on this computer. Their text is sent only to the AI model set in\n"
        ".env (a local Ollama model by default). Nothing in this folder is changed or deleted.\n"
        "This guide file itself is never read as a document.\n"),
    OUTPUT_FOLDER: (
        "Output_Files - files created by the assistant\n"
        "=============================================\n\n"
        "Files the assistant makes are saved here, for example password QR codes (PNG/SVG).\n"
        "Existing files are never overwritten (a number is added to the new name).\n\n"
        "A QR code of a password is as secret as the password itself:\n"
        "delete it once you have used it.\n"),
}

CATEGORIES = {
    "pdf": {".pdf"},
    "word": {".docx", ".docm", ".dotx", ".dotm"},
    "spreadsheet": {".xlsx", ".xlsm", ".xltx", ".xltm", ".xls", ".csv", ".tsv"},
    "presentation": {".pptx", ".pptm", ".potx", ".potm", ".ppsx", ".ppsm"},
    "opendocument": {".odt", ".ods", ".odp"},
    "rtf": {".rtf"},
    "ebook": {".epub"},
    "email": {".eml"},
    "web": {".html", ".htm", ".xhtml"},
    "notebook": {".ipynb"},
    "data": {".json", ".jsonl", ".ndjson", ".xml", ".yaml", ".yml", ".toml", ".ini", ".cfg", ".conf",
             ".properties"},
    "text": {".txt", ".text", ".md", ".markdown", ".rst", ".log", ".tex", ".srt", ".vtt"},
    "code": {".py", ".pyw", ".js", ".mjs", ".cjs", ".ts", ".tsx", ".jsx", ".java", ".c", ".h", ".cpp", ".hpp",
             ".cc", ".cs", ".go", ".rs", ".rb", ".php", ".swift", ".kt", ".kts", ".scala", ".r", ".m", ".sql",
             ".sh", ".bash", ".zsh", ".ps1", ".bat", ".cmd", ".css", ".scss", ".less", ".lua", ".pl", ".dart",
             ".vb", ".vue", ".svelte", ".gradle", ".cmake", ".dockerfile"},
}

UNSUPPORTED_HINTS = {
    ".doc": "This is the old Word format. Open it in Word and use 'Save As' -> .docx.",
    ".ppt": "This is the old PowerPoint format. Open it in PowerPoint and use 'Save As' -> .pptx.",
    ".pages": "Apple Pages file: export it as .docx or .pdf.",
    ".numbers": "Apple Numbers file: export it as .xlsx or .csv.",
    ".key": "Apple Keynote file: export it as .pptx or .pdf.",
    ".msg": "Outlook .msg e-mail: save the message as .eml (File -> Save As) instead.",
    ".zip": "Archive: unzip it into Input_Files first.",
    ".rar": "Archive: unpack it into Input_Files first.",
    ".7z": "Archive: unpack it into Input_Files first.",
    ".eps": "EPS needs Ghostscript to be installed.",
}

_cache = {}                 # key -> (time stored, document dict)
_cache_lock = threading.Lock()

_ODF_TEXT = "urn:oasis:names:tc:opendocument:xmlns:text:1.0"
_ODF_TABLE = "urn:oasis:names:tc:opendocument:xmlns:table:1.0"
_ODF_DRAW = "urn:oasis:names:tc:opendocument:xmlns:drawing:1.0"
_ODF_OFFICE = "urn:oasis:names:tc:opendocument:xmlns:office:1.0"


# ---------------------------------------------------------------------------
# Folders and file types
# ---------------------------------------------------------------------------
def ensure_folders():
    """
    Create the Input_Files and Output_Files folders, each with a short guide file, if missing.

    An existing guide file is never overwritten.

    Inputs:
        None.

    Returns:
        dict: {"input_folder": str, "output_folder": str, "created": list[str] (what was new)}

    Raises:
        ToolboxError: If a folder cannot be created.
    """
    created = []
    for folder, guide in FOLDER_GUIDES.items():
        try:
            if not folder.exists():
                folder.mkdir(parents=True)
                created.append(str(folder))
            guide_path = folder / GUIDE_FILE_NAME
            if not guide_path.exists():
                guide_path.write_text(guide, encoding="utf-8")
                created.append(str(guide_path))
        except OSError as error:
            raise ToolboxError(f"Could not create {folder}: {error}") from None
    return {"input_folder": str(INPUT_FOLDER), "output_folder": str(OUTPUT_FOLDER), "created": created}


def _image_extensions():
    """
    The image extensions image_reader can read on this computer.

    Inputs:
        None.

    Returns:
        set[str]: Extensions such as ".png", ".heic", ".nef", ".svg".
    """
    try:
        return set(image_reader.supported_formats()["all"])
    except Exception:
        return {".png", ".jpg", ".jpeg", ".gif", ".bmp", ".webp", ".tif", ".tiff"}


def supported_document_types():
    """
    List the readable file extensions, grouped by kind, and the libraries that are missing.

    Inputs:
        None.

    Returns:
        dict: {
            "categories": dict[str, list[str]] - kind -> extensions it covers
                          ("pdf", "word", "spreadsheet", ..., "image"),
            "all":        list[str]            - every readable extension,
            "missing":    list[str]            - install hints for unavailable kinds
        }
    """
    available = {"pdf": PDF_AVAILABLE, "word": DOCX_AVAILABLE, "presentation": PPTX_AVAILABLE,
                 "rtf": RTF_AVAILABLE, "opendocument": DEFUSEDXML_AVAILABLE, "ebook": DEFUSEDXML_AVAILABLE}
    hints = {"pdf": "pip install pypdf", "word": "pip install python-docx", "presentation": "pip install python-pptx",
             "rtf": "pip install striprtf", "opendocument": "pip install defusedxml",
             "ebook": "pip install defusedxml"}
    categories, missing = {}, []
    for kind, extensions in CATEGORIES.items():
        extensions = set(extensions)
        if kind == "spreadsheet":
            if not XLSX_AVAILABLE:
                extensions -= {".xlsx", ".xlsm", ".xltx", ".xltm"}
                missing.append("Excel .xlsx: pip install openpyxl")
            if not XLS_AVAILABLE:
                extensions.discard(".xls")
                missing.append("Old Excel .xls: pip install xlrd")
        elif not available.get(kind, True):
            missing.append(f"{kind}: {hints[kind]}")
            continue
        categories[kind] = sorted(extensions)
    categories["image"] = sorted(_image_extensions())
    every = sorted({extension for extensions in categories.values() for extension in extensions})
    return {"categories": categories, "all": every, "missing": missing}


def _category_of(extension):
    """
    Find the kind of a file from its extension.

    Inputs:
        extension (str): Lower-case extension with the dot, e.g. ".pdf".

    Returns:
        str | None: The kind ("pdf", "word", ..., "image"), or None if not readable.
    """
    for kind, extensions in supported_document_types()["categories"].items():
        if extension in extensions:
            return kind
    return None


def _human_size(size):
    """
    Format a number of bytes for people: 2048 -> "2.0 KB".

    Inputs:
        size (int): Size in bytes.

    Returns:
        str: The size with a unit.
    """
    for unit in ("bytes", "KB", "MB"):
        if size < 1024:
            return f"{size} bytes" if unit == "bytes" else f"{size:.1f} {unit}"
        size /= 1024
    return f"{size:.1f} GB"


def _folder_path(folder):
    """
    Resolve the folder to read from (Input_Files by default), creating Input_Files if needed.

    Inputs:
        folder (str | Path | None): A folder, or None for Input_Files.

    Returns:
        Path: The resolved folder.

    Raises:
        ToolboxError: If the folder does not exist.
    """
    if folder is None:
        ensure_folders()
        return INPUT_FOLDER.resolve()
    try:
        path = Path(str(folder)).expanduser().resolve(strict=True)
    except (OSError, RuntimeError):
        raise ToolboxError(f"Folder not found: {folder}") from None
    if not path.is_dir():
        raise ToolboxError(f"Not a folder: {path}")
    return path


def _relative(path, folder):
    """
    Show a path relative to the folder, with forward slashes ("reports/march.pdf").

    Inputs:
        path (Path):   A file inside the folder.
        folder (Path): The folder.

    Returns:
        str: The relative path (or the file name if it is not inside the folder).
    """
    try:
        return path.relative_to(folder).as_posix()
    except ValueError:
        return path.name


def list_input_files(folder=None, recursive=True):
    """
    List the files in Input_Files (or another folder) and say which ones can be read.

    Hidden files, Office lock files ("~$report.docx") and the folder guide are left out.

    Inputs:
        folder (str | Path | None): Folder to list; None = Input_Files (created if missing).
        recursive (bool):           Also list sub-folders (default True).

    Returns:
        dict: {
            "folder": str,
            "files": list[dict] - one per file: {"name", "relative_path", "kind" (or None),
                                  "readable" (bool), "size", "file_bytes", "modified",
                                  "hint" (why it cannot be read, if so)},
            "readable": int, "unreadable": int,
            "truncated": bool  - True if more than MAX_FILES files were found
        }

    Raises:
        ToolboxError: If the folder does not exist or recursive is not True/False.
    """
    if not isinstance(recursive, bool):
        raise ToolboxError("'recursive' must be True or False.")
    root = _folder_path(folder)
    entries, truncated = [], False
    try:
        for current, folders, names in os.walk(root, followlinks=False):
            folders[:] = sorted(name for name in folders if not name.startswith("."))
            for name in sorted(names, key=str.lower):
                if name.startswith((".", "~$")) or (name == GUIDE_FILE_NAME and Path(current) == root):
                    continue
                if len(entries) >= MAX_FILES:
                    truncated = True
                    break
                path = Path(current) / name
                try:
                    stat = path.stat()
                except OSError:
                    continue
                extension = path.suffix.lower()
                kind = _category_of(extension)
                entry = {"name": name, "relative_path": _relative(path, root), "kind": kind,
                         "readable": kind is not None, "size": _human_size(stat.st_size),
                         "file_bytes": stat.st_size,
                         "modified": datetime.fromtimestamp(stat.st_mtime).isoformat(timespec="seconds")}
                if kind is None:
                    entry["hint"] = UNSUPPORTED_HINTS.get(extension, f"'{extension or 'no extension'}' files "
                                                                     "cannot be read.")
                elif stat.st_size > (image_reader.MAX_FILE_BYTES if kind == "image" else MAX_FILE_BYTES):
                    entry["readable"] = False
                    entry["hint"] = "Too large to read."
                entries.append(entry)
            if truncated or not recursive:
                break
    except OSError as error:
        raise ToolboxError(f"Could not list {root}: {error}") from None
    readable = sum(entry["readable"] for entry in entries)
    return {"folder": str(root), "files": entries, "readable": readable, "unreadable": len(entries) - readable,
            "truncated": truncated}


def find_input_file(name, folder=None):
    """
    Match a file name the user typed to a real file in Input_Files.

    Tries, in order: the exact relative path, the exact name (any case), the
    name without extension, a file name containing the words typed, then
    close spellings ("invoce" -> "invoice.pdf").

    Inputs:
        name (str):                 What the user typed, e.g. "Sales Report" or "notes.txt".
        folder (str | Path | None): Folder to search; None = Input_Files.

    Returns:
        dict: {"match": str | None   - relative path of the best match,
               "candidates": list[str] - other possible files (when unsure),
               "how": str             - "exact", "name", "stem", "words", "similar" or "none"}

    Raises:
        ToolboxError: If name is not text or the folder does not exist.
    """
    if not isinstance(name, str) or not name.strip():
        raise ToolboxError("Give the name of a file.")
    wanted = name.strip().strip('"\'').replace("\\", "/")
    files = [entry["relative_path"] for entry in list_input_files(folder)["files"]]
    lower = {path.lower(): path for path in files}
    if wanted.lower() in lower:
        return {"match": lower[wanted.lower()], "candidates": [], "how": "exact"}
    by_name = [path for path in files if posixpath.basename(path).lower() == posixpath.basename(wanted).lower()]
    if len(by_name) == 1:
        return {"match": by_name[0], "candidates": [], "how": "name"}
    if len(by_name) > 1:
        return {"match": None, "candidates": by_name, "how": "name"}
    stem = posixpath.splitext(posixpath.basename(wanted))[0].lower()
    by_stem = [path for path in files if posixpath.splitext(posixpath.basename(path))[0].lower() == stem]
    if len(by_stem) == 1:
        return {"match": by_stem[0], "candidates": [], "how": "stem"}
    if len(by_stem) > 1:
        return {"match": None, "candidates": by_stem, "how": "stem"}
    words = [word for word in re.split(r"[\s_\-.]+", stem) if word]

    def simplify(path):
        """
        Lower-case a file name and replace separators with spaces, for word matching.

        Inputs:
            path (str): A relative path.

        Returns:
            str: The simplified name, e.g. "sales report 2024 pdf".
        """
        return re.sub(r"[\s_\-.]+", " ", posixpath.basename(path).lower())

    by_words = [path for path in files if words and all(word in simplify(path) for word in words)]
    if len(by_words) == 1:
        return {"match": by_words[0], "candidates": [], "how": "words"}
    if len(by_words) > 1:
        return {"match": None, "candidates": by_words[:10], "how": "words"}
    stems = {posixpath.splitext(posixpath.basename(path))[0].lower(): path for path in files}
    close = difflib.get_close_matches(stem, list(stems), n=5, cutoff=0.6)
    # pick a similar name automatically only for real typos ("repot" -> report); different names such as
    # "beta_notes" vs "alpha_notes" (0.67) are offered as candidates instead of silently swapped
    if close and difflib.SequenceMatcher(None, stem, close[0]).ratio() >= 0.8:
        return {"match": stems[close[0]], "candidates": [stems[c] for c in close[1:]], "how": "similar"}
    return {"match": None, "candidates": [stems[c] for c in close], "how": "similar" if close else "none"}


def _resolve_file(name, folder):
    """
    Turn a file name into a safe path inside the folder (the path-traversal guard).

    Inputs:
        name (str | Path):   A relative path inside the folder (or an absolute path inside it).
        folder (Path):       The resolved folder.

    Returns:
        Path: The resolved file path.

    Raises:
        ToolboxError: If the file is outside the folder, missing or not a file.
    """
    if not isinstance(name, (str, Path)) or not str(name).strip():
        raise ToolboxError("Give the name of a file in Input_Files.")
    text = str(name).strip().strip('"\'')
    candidate = Path(text)
    if not candidate.is_absolute():
        candidate = folder / candidate
    try:
        resolved = candidate.resolve(strict=True)
    except (OSError, RuntimeError):
        suggestion = ""
        try:
            found = find_input_file(text, folder)
            options = [found["match"]] if found["match"] else found["candidates"]
            if options:
                suggestion = " Did you mean: " + ", ".join(options[:5]) + "?"
        except ToolboxError:
            pass
        raise ToolboxError(f"No file called '{text}' in {folder.name}.{suggestion}") from None
    try:
        resolved.relative_to(folder)
    except ValueError:
        raise ToolboxError(f"Only files inside {folder.name} can be read.") from None
    if not resolved.is_file():
        raise ToolboxError(f"'{text}' is not a file.")
    if resolved.name == GUIDE_FILE_NAME and resolved.parent == folder:
        raise ToolboxError(f"{GUIDE_FILE_NAME} is the folder guide, not a document.")
    return resolved


# ---------------------------------------------------------------------------
# Collecting text into sections
# ---------------------------------------------------------------------------
class _Collector:
    """
    Gathers the sections of one document while enforcing the text and time limits.

    Inputs (constructor):
        max_chars (int):   Most characters of text to keep.
        time_limit (float): Seconds allowed for this document.

    Output:
        An object with .sections (list of dicts), .images, .warnings, .metadata,
        .truncated (bool) and helper methods to add text.
    """

    def __init__(self, max_chars=MAX_DOCUMENT_CHARS, time_limit=DOCUMENT_TIME_LIMIT):
        """
        Start an empty collection.

        Inputs:
            max_chars (int):    Most characters of text to keep.
            time_limit (float): Seconds allowed.

        Returns:
            None.
        """
        self.sections, self.images, self.warnings, self.metadata = [], [], [], {}
        self.characters, self.max_chars, self.truncated = 0, max_chars, False
        self.deadline = time.time() + time_limit
        self.pending_images = []            # (location, bytes) waiting to be analysed

    def full(self):
        """
        Check whether reading should stop (text limit reached or time is up).

        Inputs:
            None.

        Returns:
            bool: True if no more text should be added.
        """
        if not self.truncated and time.time() > self.deadline:
            self.truncated = True
            self.warn(f"Reading stopped after {DOCUMENT_TIME_LIMIT} seconds; the rest of the file was skipped.")
        return self.truncated

    def warn(self, message):
        """
        Record a warning once.

        Inputs:
            message (str): The warning.

        Returns:
            None.
        """
        if message not in self.warnings:
            self.warnings.append(message)

    def add(self, title, location, text):
        """
        Add one section of text (trimmed to the remaining character budget).

        Inputs:
            title (str):    Heading shown for the section, e.g. "Page 3".
            location (str): Where it is in the file, used in citations, e.g. "page 3".
            text (str):     The text.

        Returns:
            bool: False when the document is full and reading should stop.
        """
        if self.full():
            return False
        text = _tidy_text(text)
        if not text:
            return True
        room = self.max_chars - self.characters
        if len(text) > room:
            text = text[:max(room, 0)]
            self.truncated = True
            self.warn(f"The text was cut at {self.max_chars:,} characters; later parts were not read.")
        if text:
            self.sections.append({"title": title, "location": location, "text": text})
            self.characters += len(text)
        return not self.truncated

    def add_lines(self, title, location, lines, unit="lines"):
        """
        Add a long run of lines, split into sections of about SECTION_CHARS characters.

        Inputs:
            title (str):    Base heading, e.g. "notes.txt".
            location (str): Base location ("" for none); the line range is added.
            lines (list[str]): The lines (or paragraphs).
            unit (str):     What a line is called in locations: "lines" or "paragraphs".

        Returns:
            bool: False when the document is full.
        """
        lines = list(lines)
        if sum(len(line) + 1 for line in lines) <= SECTION_CHARS:
            label = f"{unit} 1-{len(lines)}" if len(lines) > 1 else unit.rstrip("s") + " 1"
            return self.add(title, (location + ", " if location else "") + label, "\n".join(lines))
        start, size, chunk = 0, 0, []
        for index, line in enumerate(lines):
            chunk.append(line)
            size += len(line) + 1
            if size >= SECTION_CHARS or index == len(lines) - 1:
                label = f"{unit} {start + 1}-{index + 1}"
                where = (location + ", " if location else "") + label
                if not self.add(f"{title} ({label})", where, "\n".join(chunk)):
                    return False
                start, size, chunk = index + 1, 0, []
        return True

    def add_rows(self, title, location, rows, first_row_number=1):
        """
        Add table rows in sections of ROWS_PER_SECTION, repeating the header row in each.

        Inputs:
            title (str):    E.g. "Sheet 'Sales'".
            location (str): E.g. "sheet 'Sales'"; the row range is added.
            rows (list[list[str]]): The rows, already turned into text; row 0 is the header.
            first_row_number (int): The spreadsheet row number of rows[0].

        Returns:
            bool: False when the document is full.
        """
        if not rows:
            return True
        header = rows[0]
        body = rows[1:] or []
        if not body:
            return self.add(title, location, _join_row(header))
        for start in range(0, len(body), ROWS_PER_SECTION):
            part = body[start:start + ROWS_PER_SECTION]
            first = first_row_number + 1 + start
            label = f"rows {first}-{first + len(part) - 1}"
            text = "\n".join([_join_row(header)] + [_join_row(row) for row in part])
            if not self.add(f"{title} ({label})", f"{location}, {label}", text):
                return False
        return True

    def image(self, location, data):
        """
        Remember a picture found inside the document, to be analysed at the end.

        Inputs:
            location (str): Where it was found, e.g. "page 2" or "slide 5".
            data (bytes):   The picture's bytes.

        Returns:
            None.
        """
        if isinstance(data, (bytes, bytearray)) and len(data) >= MIN_EMBEDDED_IMAGE_BYTES:
            self.pending_images.append((location, bytes(data)))


def _tidy_text(text):
    """
    Clean extracted text: normalise line endings, drop control characters, squeeze blank lines.

    Inputs:
        text (str): Raw text.

    Returns:
        str: Clean text without leading/trailing blank space.
    """
    if not isinstance(text, str):
        text = "" if text is None else str(text)
    text = text.replace("\r\n", "\n").replace("\r", "\n").replace("\x0c", "\n")
    text = re.sub(r"[\x00-\x08\x0b\x0e-\x1f\x7f]", "", text)
    text = re.sub(r"[ \t ]+\n", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def _cell_text(value):
    """
    Turn a spreadsheet cell value into short text.

    Inputs:
        value (any): A cell value (None, number, date, bool, text).

    Returns:
        str: The value as text ("" for empty cells).
    """
    if value is None:
        return ""
    if isinstance(value, bool):
        return "TRUE" if value else "FALSE"
    if isinstance(value, datetime):
        return value.date().isoformat() if value.time() == datetime.min.time() else value.isoformat(sep=" ")
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, float):
        return f"{value:.10g}"
    return " ".join(str(value).split())


def _join_row(cells):
    """
    Join the cells of one row with " | ", leaving out empty cells at the end.

    Inputs:
        cells (list[str]): The cell texts.

    Returns:
        str: The row as one line.
    """
    cells = list(cells)
    while cells and not cells[-1]:
        cells.pop()
    return " | ".join(cells)


def _clean_rows(rows):
    """
    Turn raw spreadsheet rows into text rows, dropping empty rows and capping columns.

    Inputs:
        rows (iterable): Rows of cell values.

    Returns:
        tuple: (list[list[str]] rows with content, int number of the first kept row (1-based),
                bool True if the MAX_SHEET_ROWS limit was hit)
    """
    kept, first, hit_limit = [], None, False
    for number, row in enumerate(rows, start=1):
        if number > MAX_SHEET_ROWS:
            hit_limit = True
            break
        cells = [_cell_text(value) for value in list(row)[:MAX_COLUMNS]]
        if any(cells):
            if first is None:
                first = number
            kept.append(cells)
    return kept, first or 1, hit_limit


# ---------------------------------------------------------------------------
# Safety checks shared by the readers
# ---------------------------------------------------------------------------
def _check_zip(data, name):
    """
    Open a ZIP-based file (Office, OpenDocument, EPUB) after checking for zip bombs.

    Inputs:
        data (bytes): The file contents.
        name (str):   File name for error messages.

    Returns:
        zipfile.ZipFile: The opened archive.

    Raises:
        ToolboxError: If it is not a valid ZIP or unpacks to a dangerous size.
    """
    try:
        archive = zipfile.ZipFile(io.BytesIO(data))
        entries = archive.infolist()
    except (zipfile.BadZipFile, OSError, ValueError):
        raise ToolboxError(f"'{name}' is damaged or is not really this type of file.") from None
    if len(entries) > ZIP_MAX_ENTRIES:
        raise ToolboxError(f"'{name}' contains too many parts ({len(entries):,}) to open safely.")
    total = sum(entry.file_size for entry in entries)
    if total > ZIP_MAX_TOTAL:
        raise ToolboxError(f"'{name}' would unpack to {total / 1048576:,.0f} MB; it was not opened (zip bomb?).")
    for entry in entries:
        if entry.file_size > 10 * 1024 * 1024 and entry.file_size > ZIP_MAX_RATIO * max(entry.compress_size, 1):
            raise ToolboxError(f"'{name}' contains a part that is compressed suspiciously well; "
                               "it was not opened (zip bomb?).")
    return archive


def _zip_read(archive, member, limit=50 * 1024 * 1024):
    """
    Read one member of a ZIP archive with a size limit.

    Inputs:
        archive (zipfile.ZipFile): The archive.
        member (str):              Member name.
        limit (int):               Most bytes to read.

    Returns:
        bytes | None: The member's bytes, or None if it is missing or too big.
    """
    try:
        with archive.open(member) as handle:
            data = handle.read(limit + 1)
        return data if len(data) <= limit else None
    except (KeyError, zipfile.BadZipFile, OSError, RuntimeError):
        return None


def _parse_xml(data, name):
    """
    Parse XML safely (no external entities, no entity expansion bombs).

    Inputs:
        data (bytes): XML bytes.
        name (str):   Part name for error messages.

    Returns:
        xml.etree.ElementTree.Element: The root element.

    Raises:
        ToolboxError: If defusedxml is missing or the XML is invalid or unsafe.
    """
    if not DEFUSEDXML_AVAILABLE:
        raise ToolboxError("Reading this file type needs defusedxml: pip install defusedxml")
    try:
        return SafeET.fromstring(data)
    except Exception as error:
        raise ToolboxError(f"Could not read {name}: {type(error).__name__}") from None


def _decode_text(data, name):
    """
    Decode the bytes of a text file, guessing the encoding.

    Inputs:
        data (bytes): The file contents.
        name (str):   File name for the error message.

    Returns:
        str: The text.

    Raises:
        ToolboxError: If the file looks binary rather than text.
    """
    if data.startswith((b"\xff\xfe", b"\xfe\xff")):
        try:
            return data.decode("utf-16")
        except UnicodeDecodeError:
            pass
    if b"\x00" in data[:8192]:
        raise ToolboxError(f"'{name}' does not look like a text file (it contains binary data).")
    for encoding in ("utf-8-sig", "cp1252"):
        try:
            return data.decode(encoding)
        except UnicodeDecodeError:
            continue
    return data.decode("latin-1")


def _local(tag):
    """
    Strip the XML namespace from a tag or attribute name.

    Inputs:
        tag (str): E.g. "{urn:...:text:1.0}p".

    Returns:
        str: E.g. "p".
    """
    return tag.rsplit("}", 1)[-1] if isinstance(tag, str) else ""


# ---------------------------------------------------------------------------
# HTML to text (web pages, e-books, HTML e-mails)
# ---------------------------------------------------------------------------
class _HTMLText(HTMLParser):
    """
    Turns HTML into readable text, split into parts at h1-h3 headings.

    Inputs (constructor):
        None.

    Output:
        After feed(): .title (str) and .parts (list of (heading or None, text)).
    """

    BLOCKS = {"p", "div", "br", "li", "tr", "section", "article", "header", "footer", "table", "ul", "ol", "pre",
              "blockquote", "hr", "dt", "dd", "h4", "h5", "h6", "figcaption", "caption", "main", "aside", "nav"}
    SKIP = {"script", "style", "noscript", "template", "svg", "iframe", "object", "head"}
    HEADINGS = {"h1", "h2", "h3"}

    def __init__(self):
        """
        Prepare an empty parser.

        Inputs:
            None.

        Returns:
            None.
        """
        super().__init__(convert_charrefs=True)
        self.title, self.parts = "", []
        self._buffer, self._heading, self._current_heading = [], None, None
        self._skip_depth, self._in_title = 0, False

    def handle_starttag(self, tag, attrs):
        """
        React to an opening tag: start skipping, start a heading, or break a line.

        Inputs:
            tag (str):   Tag name.
            attrs (list): Tag attributes (unused).

        Returns:
            None.
        """
        if tag == "title":
            self._in_title = True
        if tag in self.SKIP:
            self._skip_depth += 1
        elif tag in self.HEADINGS and not self._skip_depth:
            self._flush()
            self._heading = []
        elif tag == "li":
            self._buffer.append("\n• ")
        elif tag in ("td", "th"):
            self._buffer.append(" | ")
        elif tag == "img":
            alt = dict(attrs).get("alt")
            if alt:
                self._buffer.append(f" [image: {alt}] ")
        elif tag in self.BLOCKS:
            self._buffer.append("\n")

    def handle_endtag(self, tag):
        """
        React to a closing tag: stop skipping, finish a heading, or break a line.

        Inputs:
            tag (str): Tag name.

        Returns:
            None.
        """
        if tag == "title":
            self._in_title = False
        if tag in self.SKIP:
            self._skip_depth = max(0, self._skip_depth - 1)
        elif tag in self.HEADINGS and self._heading is not None:
            self._current_heading = " ".join("".join(self._heading).split())[:200] or None
            self._heading = None
        elif tag in self.BLOCKS:
            self._buffer.append("\n")

    def handle_data(self, data):
        """
        Collect text (into the title, the current heading, or the body).

        Inputs:
            data (str): Text between tags.

        Returns:
            None.
        """
        if self._in_title:
            self.title += data
            return
        if self._skip_depth:
            return
        if self._heading is not None:
            self._heading.append(data)
        else:
            self._buffer.append(data)

    def _flush(self):
        """
        Close the current part (heading + text) and start a new one.

        Inputs:
            None.

        Returns:
            None.
        """
        text = re.sub(r"[ \t]+", " ", "".join(self._buffer))
        text = "\n".join(line.strip() for line in text.split("\n"))
        if text.strip() or self._current_heading:
            self.parts.append((self._current_heading, text.strip()))
        self._buffer = []

    def close(self):
        """
        Finish parsing and close the last part.

        Inputs:
            None.

        Returns:
            None.
        """
        super().close()
        self._flush()
        self.title = " ".join(self.title.split())


def _html_parts(markup):
    """
    Convert HTML to text parts split at headings.

    Inputs:
        markup (str): HTML text.

    Returns:
        tuple: (title str, list of (heading str | None, text str))
    """
    parser = _HTMLText()
    try:
        parser.feed(markup)
        parser.close()
    except Exception:
        return "", [(None, re.sub(r"<[^>]+>", " ", markup))]
    return parser.title, parser.parts


def _add_html(collector, markup, base_title, base_location):
    """
    Add an HTML page to the collector, one section per heading.

    Inputs:
        collector (_Collector): Where to add the text.
        markup (str):           HTML text.
        base_title (str):       Title prefix, e.g. "Chapter 3".
        base_location (str):    Location prefix, e.g. "chapter 3".

    Returns:
        str: The page title (may be "").
    """
    title, parts = _html_parts(markup)
    for heading, text in parts:
        where = f"{base_location}, '{heading}'" if heading and base_location else (
            f"section '{heading}'" if heading else base_location or "page")
        name = f"{base_title}: {heading}" if heading and base_title else heading or base_title or "Page"
        body = f"{heading}\n{text}" if heading else text
        if not collector.add_lines(name, where, [line for line in body.split("\n") if line.strip()]):
            break
    return title


# ---------------------------------------------------------------------------
# Readers: each takes (data, name, collector, options) and fills the collector
# ---------------------------------------------------------------------------
def _read_pdf(data, name, collector, options):
    """
    Read a PDF: metadata, text per page, OCR of scanned pages, embedded pictures.

    Inputs:
        data (bytes):          The file contents.
        name (str):            File name.
        collector (_Collector): Where the text goes.
        options (dict):        {"password": str | None, "ocr": bool, ...}

    Returns:
        None.

    Raises:
        ToolboxError: If the PDF is damaged or password-protected.
    """
    if not PDF_AVAILABLE:
        raise ToolboxError("Reading PDF files needs pypdf: pip install pypdf")
    try:
        reader = pypdf.PdfReader(io.BytesIO(data))
        if reader.is_encrypted:
            password = options.get("password") or ""
            try:
                unlocked = reader.decrypt(password)
            except Exception as error:      # e.g. AES without the cryptography package
                raise ToolboxError(f"'{name}' is encrypted and could not be opened ({error}). "
                                   "Try: pip install cryptography") from None
            if not unlocked:
                raise ToolboxError(f"'{name}' is password-protected. Give the password to read it.")
        pages = reader.pages
        total = len(pages)
    except ToolboxError:
        raise
    except Exception as error:
        raise ToolboxError(f"'{name}' could not be opened as a PDF (damaged?): {type(error).__name__}") from None

    collector.metadata["pages"] = total
    try:
        info = reader.metadata
        if info:
            for key, attribute in (("title", "title"), ("author", "author"), ("subject", "subject"),
                                   ("created_by", "creator")):
                value = getattr(info, attribute, None)
                if value and str(value).strip():
                    collector.metadata[key] = str(value).strip()[:300]
            created = getattr(info, "creation_date", None)
            if created:
                collector.metadata["created"] = created.isoformat(timespec="seconds")
    except Exception:
        pass
    if total > MAX_PAGES:
        collector.warn(f"Only the first {MAX_PAGES} of {total} pages were read.")

    scanned = []
    numbers = list(range(min(total, MAX_PAGES)))
    language = options.get("language", "eng")
    stop = False
    # Pages are handled in batches: text is taken from each page, then the OCR of all scanned pages in the
    # batch runs in parallel (Tesseract is a separate program, so threads really overlap), then the pages
    # are added in their original order.
    for start in range(0, len(numbers), OCR_BATCH):
        if stop or collector.full():
            break
        batch = []
        for number in numbers[start:start + OCR_BATCH]:
            try:
                page = pages[number]
                text = page.extract_text() or ""
            except Exception as error:
                collector.warn(f"Page {number + 1} could not be read ({type(error).__name__}).")
                continue
            page_images = []
            wanted = (not text.strip()) or options.get("images") == "full" or \
                (options.get("images") == "ocr" and options.get("ocr"))      # only decode pictures that will be used
            if wanted:
                try:
                    page_images = [picture.data for picture in page.images][:MAX_EMBEDDED_IMAGES]
                except Exception:
                    page_images = []
            batch.append((number, text, page_images))
        jobs = [(number, picture) for number, text, page_images in batch
                if not text.strip() and page_images and options.get("ocr") for picture in page_images]
        found_text = {}
        results = parallel.map_threads(
            lambda job: image_reader.extract_text_from_image(job[1], language=language)["text"], jobs)
        for (number, _), (outcome, value) in zip(jobs, results):
            if outcome == "ok" and value.strip():          # pictures OCR could not read are skipped, as before
                found_text.setdefault(number, []).append(value)
        for number, text, page_images in batch:
            if not text.strip() and page_images:
                if found_text.get(number):
                    collector.add(f"Page {number + 1} (text read by OCR)", f"page {number + 1}",
                                  "\n".join(found_text[number]))
                    continue
                scanned.append(number + 1)
                continue
            if not collector.add(f"Page {number + 1}", f"page {number + 1}", text):
                stop = True
                break
            for picture in page_images:
                collector.image(f"page {number + 1}", picture)
    if scanned:
        listed = ", ".join(str(page) for page in scanned[:15]) + (" ..." if len(scanned) > 15 else "")
        collector.warn(f"{len(scanned)} page(s) have no text layer (probably scanned): {listed}. "
                       + ("OCR found no text on them." if options.get("ocr") else image_reader.TESSERACT_HINT))


def _docx_blocks(document):
    """
    Yield the paragraphs and tables of a Word document in reading order.

    Inputs:
        document (docx.document.Document): The opened document.

    Returns:
        generator: DocxParagraph and DocxTable objects.
    """
    try:
        yield from document.iter_inner_content()
        return
    except AttributeError:
        pass
    for child in document.element.body.iterchildren():
        tag = _local(child.tag)
        if tag == "p":
            yield DocxParagraph(child, document)
        elif tag == "tbl":
            yield DocxTable(child, document)


def _docx_table_rows(table):
    """
    Turn a Word table into text rows (merged cells are not repeated).

    Inputs:
        table (DocxTable): The table.

    Returns:
        list[str]: One line per row, cells joined with " | ".
    """
    lines = []
    try:
        for row in table.rows:
            cells, previous = [], None
            for cell in row.cells:
                if previous is not None and cell._tc is previous:
                    continue                    # merged cell: python-docx repeats it
                previous = cell._tc
                cells.append(" ".join(cell.text.split()))
            line = _join_row(cells)
            if line.strip(" |"):
                lines.append(line)
    except Exception:
        pass
    return lines


def _read_docx(data, name, collector, options):
    """
    Read a Word document: properties, sections by heading, lists, tables, headers/footers, pictures.

    Inputs:
        data (bytes):          The file contents.
        name (str):            File name.
        collector (_Collector): Where the text goes.
        options (dict):        Reading options (unused here).

    Returns:
        None.

    Raises:
        ToolboxError: If python-docx is missing or the file is damaged.
    """
    if not DOCX_AVAILABLE:
        raise ToolboxError("Reading Word files needs python-docx: pip install python-docx")
    archive = _check_zip(data, name)
    if "word/document.xml" not in archive.namelist():
        raise ToolboxError(f"'{name}' is not a Word document (is it password-protected?).")
    try:
        document = docx.Document(io.BytesIO(data))
    except Exception as error:
        raise ToolboxError(f"'{name}' could not be opened as a Word document: {type(error).__name__}") from None
    try:
        props = document.core_properties
        for key, value in (("title", props.title), ("author", props.author), ("subject", props.subject),
                           ("last_modified_by", props.last_modified_by)):
            if value and str(value).strip():
                collector.metadata[key] = str(value).strip()[:300]
        for key, value in (("created", props.created), ("modified", props.modified)):
            if value:
                collector.metadata[key] = value.isoformat(timespec="seconds")
    except Exception:
        pass

    heading, lines, part = None, [], 0
    paragraphs_seen = 0

    def flush():
        """
        Add the lines gathered under the current heading as section(s).

        Inputs:
            None (uses heading, lines and part from the enclosing function).

        Returns:
            bool: False when the document is full.
        """
        nonlocal lines, part
        if not lines:
            return True
        part += 1
        title = heading or ("Document" if part == 1 else f"Document (part {part})")
        where = f"section '{heading}'" if heading else "start of document" if part == 1 else f"part {part}"
        ok = collector.add_lines(title, where, lines, unit="paragraphs")
        lines = []
        return ok

    for block in _docx_blocks(document):
        if collector.full():
            break
        try:
            if isinstance(block, DocxTable):
                rows = _docx_table_rows(block)
                if rows:
                    lines.extend(["[Table]"] + rows + ["[End of table]"])
                continue
            text = block.text.strip()
            if not text:
                continue
            paragraphs_seen += 1
            try:
                style = (block.style.name or "") if block.style is not None else ""
            except Exception:
                style = ""
            if style.startswith("Heading") or style == "Title":
                if not flush():
                    break
                heading = " ".join(text.split())[:200]
                lines.append(text)
            elif "List" in style:
                lines.append("• " + text)
            else:
                lines.append(text)
        except Exception:
            continue
    flush()

    extras = []
    try:
        for section in document.sections:
            for part_name, container in (("Header", section.header), ("Footer", section.footer)):
                for paragraph in container.paragraphs:
                    text = paragraph.text.strip()
                    if text and f"{part_name}: {text}" not in extras:
                        extras.append(f"{part_name}: {text}")
    except Exception:
        pass
    if extras:
        collector.add("Headers and footers", "headers/footers", "\n".join(extras[:20]))
    if not collector.sections:
        collector.warn("No text was found in this Word document.")
    for member in archive.namelist():
        if member.startswith("word/media/"):
            picture = _zip_read(archive, member, image_reader.MAX_FILE_BYTES)
            if picture:
                collector.image(f"picture {posixpath.basename(member)}", picture)


def _read_xlsx(data, name, collector, options):
    """
    Read an Excel workbook (.xlsx/.xlsm/...): every sheet, row by row.

    Formulas show the value Excel last calculated (empty if the file was
    never opened in Excel after the formula was written).

    Inputs:
        data (bytes):          The file contents.
        name (str):            File name.
        collector (_Collector): Where the text goes.
        options (dict):        Reading options (unused here).

    Returns:
        None.

    Raises:
        ToolboxError: If openpyxl is missing or the file is damaged.
    """
    if not XLSX_AVAILABLE:
        raise ToolboxError("Reading Excel files needs openpyxl: pip install openpyxl")
    _check_zip(data, name)
    try:
        workbook = openpyxl.load_workbook(io.BytesIO(data), read_only=True, data_only=True)
    except Exception as error:
        raise ToolboxError(f"'{name}' could not be opened as an Excel workbook: {type(error).__name__}") from None
    try:
        props = workbook.properties
        for key, value in (("title", props.title), ("author", props.creator)):
            if value:
                collector.metadata[key] = str(value)[:300]
        if props.created:
            collector.metadata["created"] = props.created.isoformat(timespec="seconds")
    except Exception:
        pass
    try:
        collector.metadata["sheets"] = list(workbook.sheetnames)
        for sheet in workbook.worksheets:
            if collector.full():
                break
            try:
                rows, first, hit_limit = _clean_rows(sheet.iter_rows(values_only=True))
            except Exception as error:
                collector.warn(f"Sheet '{sheet.title}' could not be read ({type(error).__name__}).")
                continue
            if hit_limit:
                collector.warn(f"Only the first {MAX_SHEET_ROWS:,} rows of sheet '{sheet.title}' were read.")
            if not rows:
                continue
            if not collector.add_rows(f"Sheet '{sheet.title}'", f"sheet '{sheet.title}'", rows, first):
                break
    finally:
        try:
            workbook.close()
        except Exception:
            pass


def _read_xls(data, name, collector, options):
    """
    Read an old-format Excel workbook (.xls) with xlrd.

    Inputs:
        data (bytes):          The file contents.
        name (str):            File name.
        collector (_Collector): Where the text goes.
        options (dict):        Reading options (unused here).

    Returns:
        None.

    Raises:
        ToolboxError: If xlrd is missing or the file is damaged.
    """
    if not XLS_AVAILABLE:
        raise ToolboxError("Reading old .xls files needs xlrd: pip install xlrd")
    try:
        book = xlrd.open_workbook(file_contents=data, on_demand=True)
    except Exception as error:
        raise ToolboxError(f"'{name}' could not be opened as an .xls workbook: {error}") from None
    try:
        collector.metadata["sheets"] = book.sheet_names()
        for index in range(book.nsheets):
            if collector.full():
                break
            sheet = book.sheet_by_index(index)

            def values(sheet=sheet):
                """
                Yield each row's values, turning Excel date numbers into dates.

                Inputs:
                    sheet (xlrd.sheet.Sheet): The sheet (bound at definition).

                Returns:
                    generator: Lists of cell values.
                """
                for row_index in range(min(sheet.nrows, MAX_SHEET_ROWS + 1)):
                    row = []
                    for cell in sheet.row(row_index)[:MAX_COLUMNS]:
                        if cell.ctype == xlrd.XL_CELL_DATE:
                            try:
                                row.append(xlrd.xldate.xldate_as_datetime(cell.value, book.datemode))
                                continue
                            except Exception:
                                pass
                        row.append(None if cell.ctype == xlrd.XL_CELL_EMPTY else cell.value)
                    yield row

            rows, first, hit_limit = _clean_rows(values())
            if hit_limit:
                collector.warn(f"Only the first {MAX_SHEET_ROWS:,} rows of sheet '{sheet.name}' were read.")
            if rows and not collector.add_rows(f"Sheet '{sheet.name}'", f"sheet '{sheet.name}'", rows, first):
                break
    finally:
        try:
            book.release_resources()
        except Exception:
            pass


def _read_csv(data, name, collector, options):
    """
    Read a CSV or TSV file as table rows.

    Inputs:
        data (bytes):          The file contents.
        name (str):            File name.
        collector (_Collector): Where the text goes.
        options (dict):        Reading options (unused here).

    Returns:
        None.

    Raises:
        ToolboxError: If the file is not text.
    """
    text = _decode_text(data, name)
    if name.lower().endswith(".tsv"):
        dialect = csv.excel_tab
    else:
        try:
            dialect = csv.Sniffer().sniff(text[:20000], delimiters=",;\t|")
        except csv.Error:
            dialect = csv.excel
    try:
        reader = csv.reader(io.StringIO(text), dialect)
        rows, first, hit_limit = _clean_rows(reader)
    except csv.Error as error:
        collector.warn(f"The file is not clean CSV ({error}); it was read as plain text.")
        collector.add_lines(name, "", text.splitlines())
        return
    if hit_limit:
        collector.warn(f"Only the first {MAX_SHEET_ROWS:,} rows were read.")
    collector.metadata["rows"] = len(rows)
    collector.add_rows("Table", "table", rows, first)


def _pptx_shapes(shapes, lines, collector, location):
    """
    Collect the text, tables, chart data and pictures of slide shapes (including groups).

    Inputs:
        shapes (iterable):     python-pptx shapes.
        lines (list[str]):     Where text lines are appended.
        collector (_Collector): Where pictures are registered.
        location (str):        E.g. "slide 3".

    Returns:
        None.
    """
    for shape in shapes:
        try:
            if shape.shape_type == MSO_SHAPE_TYPE.GROUP:
                _pptx_shapes(shape.shapes, lines, collector, location)
                continue
            if getattr(shape, "has_text_frame", False) and shape.has_text_frame:
                text = shape.text_frame.text.strip()
                if text:
                    lines.append(text)
            if getattr(shape, "has_table", False) and shape.has_table:
                lines.append("[Table]")
                for row in shape.table.rows:
                    line = _join_row([" ".join(cell.text.split()) for cell in row.cells])
                    if line.strip(" |"):
                        lines.append(line)
                lines.append("[End of table]")
            if getattr(shape, "has_chart", False) and shape.has_chart:
                chart = shape.chart
                title = ""
                try:
                    if chart.has_title:
                        title = chart.chart_title.text_frame.text
                except Exception:
                    pass
                lines.append(f"[Chart{': ' + title if title else ''}]")
                try:
                    categories = [str(category) for category in chart.plots[0].categories]
                    for series in chart.plots[0].series:
                        values = [_cell_text(value) for value in series.values]
                        pairs = ", ".join(f"{c}: {v}" for c, v in zip(categories, values)) if categories else \
                            ", ".join(values)
                        lines.append(f"{series.name}: {pairs}")
                except Exception:
                    pass
            if hasattr(shape, "image"):
                try:
                    collector.image(location, shape.image.blob)
                except Exception:
                    pass
        except Exception:
            continue


def _read_pptx(data, name, collector, options):
    """
    Read a PowerPoint file: slide titles, text, tables, charts, speaker notes, pictures.

    Inputs:
        data (bytes):          The file contents.
        name (str):            File name.
        collector (_Collector): Where the text goes.
        options (dict):        Reading options (unused here).

    Returns:
        None.

    Raises:
        ToolboxError: If python-pptx is missing or the file is damaged.
    """
    if not PPTX_AVAILABLE:
        raise ToolboxError("Reading PowerPoint files needs python-pptx: pip install python-pptx")
    _check_zip(data, name)
    try:
        presentation = pptx.Presentation(io.BytesIO(data))
    except Exception as error:
        raise ToolboxError(f"'{name}' could not be opened as a PowerPoint file: {type(error).__name__}") from None
    try:
        props = presentation.core_properties
        for key, value in (("title", props.title), ("author", props.author)):
            if value:
                collector.metadata[key] = str(value)[:300]
    except Exception:
        pass
    slides = list(presentation.slides)
    collector.metadata["slides"] = len(slides)
    if len(slides) > MAX_SLIDES:
        collector.warn(f"Only the first {MAX_SLIDES} of {len(slides)} slides were read.")
    for number, slide in enumerate(slides[:MAX_SLIDES], start=1):
        if collector.full():
            break
        location = f"slide {number}"
        title = ""
        try:
            if slide.shapes.title is not None:
                title = " ".join(slide.shapes.title.text.split())
        except Exception:
            pass
        lines = []
        _pptx_shapes(slide.shapes, lines, collector, location)
        try:
            if slide.has_notes_slide:
                notes = slide.notes_slide.notes_text_frame.text.strip()
                if notes:
                    lines.append(f"Speaker notes: {notes}")
        except Exception:
            pass
        heading = f"Slide {number}" + (f": {title[:150]}" if title else "")
        if lines and not collector.add(heading, location, "\n".join(lines)):
            break


def _odf_text(element):
    """
    Get the text of an OpenDocument element, keeping spaces, tabs and line breaks.

    Inputs:
        element (Element): An ODF XML element (e.g. a text:p paragraph).

    Returns:
        str: The element's text.
    """
    pieces = []

    def walk(node):
        """
        Add a node's text, its children and its tail to pieces.

        Inputs:
            node (Element): The XML node.

        Returns:
            None.
        """
        tag = _local(node.tag)
        if tag == "s":
            pieces.append(" " * min(int(node.get(f"{{{_ODF_TEXT}}}c", "1") or 1), 50))
        elif tag == "tab":
            pieces.append("\t")
        elif tag == "line-break":
            pieces.append("\n")
        elif tag in ("note", "annotation"):
            pass
        else:
            if node.text:
                pieces.append(node.text)
            for child in node:
                walk(child)
        if node.tail and node is not element:
            pieces.append(node.tail)

    walk(element)
    return "".join(pieces)


def _odf_table_rows(table):
    """
    Read the rows of an OpenDocument table (repeated rows/cells are capped).

    Inputs:
        table (Element): A table:table element.

    Returns:
        list[list[str]]: Rows of cell texts (empty rows dropped).
    """
    rows = []
    for row in table.iter(f"{{{_ODF_TABLE}}}table-row"):
        if len(rows) >= MAX_SHEET_ROWS:
            break
        cells = []
        for cell in row:
            if _local(cell.tag) not in ("table-cell", "covered-table-cell"):
                continue
            kind = cell.get(f"{{{_ODF_OFFICE}}}value-type")
            if kind in ("float", "percentage", "currency"):
                value = cell.get(f"{{{_ODF_OFFICE}}}value", "")
                text = _cell_text(float(value)) if value else ""
            elif kind == "date":
                text = cell.get(f"{{{_ODF_OFFICE}}}date-value", "")
            else:
                text = " ".join(_odf_text(p) for p in cell if _local(p.tag) == "p").strip()
            repeat = int(cell.get(f"{{{_ODF_TABLE}}}number-columns-repeated", "1") or 1)
            cells.extend([text] * (min(repeat, 50) if text else min(repeat, 1)))
            if len(cells) >= MAX_COLUMNS:
                break
        cells = cells[:MAX_COLUMNS]
        if any(cells):
            repeat = int(row.get(f"{{{_ODF_TABLE}}}number-rows-repeated", "1") or 1)
            rows.extend([cells] * min(repeat, 50))
    return rows[:MAX_SHEET_ROWS]


def _read_odf(data, name, collector, options):
    """
    Read an OpenDocument file: .odt (text), .ods (sheets) or .odp (slides).

    Inputs:
        data (bytes):          The file contents.
        name (str):            File name.
        collector (_Collector): Where the text goes.
        options (dict):        Reading options (unused here).

    Returns:
        None.

    Raises:
        ToolboxError: If the file is damaged or defusedxml is missing.
    """
    archive = _check_zip(data, name)
    content = _zip_read(archive, "content.xml")
    if content is None:
        raise ToolboxError(f"'{name}' is not a valid OpenDocument file.")
    root = _parse_xml(content, f"{name} (content)")
    meta = _zip_read(archive, "meta.xml")
    if meta:
        try:
            for element in _parse_xml(meta, "meta").iter():
                tag = _local(element.tag)
                if tag in ("title", "initial-creator", "creation-date") and (element.text or "").strip():
                    key = {"title": "title", "initial-creator": "author", "creation-date": "created"}[tag]
                    collector.metadata.setdefault(key, element.text.strip()[:300])
        except ToolboxError:
            pass
    body = next((child for child in root if _local(child.tag) == "body"), None)
    if body is None or not len(body):
        collector.warn("No content was found.")
        return
    kind = _local(body[0].tag)                 # "text", "spreadsheet" or "presentation"

    if kind == "spreadsheet":
        sheets = [table for table in body[0] if _local(table.tag) == "table"]
        collector.metadata["sheets"] = [sheet.get(f"{{{_ODF_TABLE}}}name", "") for sheet in sheets]
        for sheet in sheets:
            sheet_name = sheet.get(f"{{{_ODF_TABLE}}}name", "Sheet")
            rows = _odf_table_rows(sheet)
            if rows and not collector.add_rows(f"Sheet '{sheet_name}'", f"sheet '{sheet_name}'", rows):
                break
    elif kind == "presentation":
        pages = [page for page in body[0] if _local(page.tag) == "page"]
        collector.metadata["slides"] = len(pages)
        for number, page in enumerate(pages[:MAX_SLIDES], start=1):
            lines, notes = [], []
            for element in page.iter():
                if _local(element.tag) == "notes":
                    notes.extend(_odf_text(p).strip() for p in element.iter() if _local(p.tag) == "p")
            note_set = set(notes)
            for element in page.iter():
                if _local(element.tag) in ("p", "h"):
                    text = _odf_text(element).strip()
                    if text and text not in note_set:
                        lines.append(text)
            if any(notes):
                lines.append("Speaker notes: " + " ".join(n for n in notes if n))
            title = page.get(f"{{{_ODF_DRAW}}}name", "")
            if lines and not collector.add(f"Slide {number}" + (f": {title}" if title else ""), f"slide {number}",
                                           "\n".join(lines)):
                break
    else:
        heading, lines, part = None, [], 0

        def flush():
            """
            Add the paragraphs gathered under the current heading.

            Inputs:
                None (uses heading, lines and part from the enclosing function).

            Returns:
                bool: False when the document is full.
            """
            nonlocal lines, part
            if not lines:
                return True
            part += 1
            title = heading or ("Document" if part == 1 else f"Document (part {part})")
            where = f"section '{heading}'" if heading else "start of document" if part == 1 else f"part {part}"
            ok = collector.add_lines(title, where, lines, unit="paragraphs")
            lines = []
            return ok

        def walk(node):
            """
            Visit the document body in order: headings, paragraphs, lists and tables.

            Inputs:
                node (Element): The current XML element.

            Returns:
                bool: False when the document is full.
            """
            nonlocal heading
            for child in node:
                tag = _local(child.tag)
                if tag == "h":
                    if not flush():
                        return False
                    heading = " ".join(_odf_text(child).split())[:200] or None
                    if heading:
                        lines.append(heading)
                elif tag == "p":
                    text = _odf_text(child).strip()
                    if text:
                        lines.append(text)
                elif tag == "list-item":
                    for paragraph in child.iter():
                        if _local(paragraph.tag) == "p" and _odf_text(paragraph).strip():
                            lines.append("• " + _odf_text(paragraph).strip())
                elif tag == "table":
                    rows = _odf_table_rows(child)
                    if rows:
                        lines.extend(["[Table]"] + [_join_row(row) for row in rows] + ["[End of table]"])
                elif tag not in ("tracked-changes", "sequence-decls", "variable-decls"):
                    if not walk(child):
                        return False
            return True

        walk(body[0])
        flush()
    for member in archive.namelist():
        if member.startswith("Pictures/"):
            picture = _zip_read(archive, member, image_reader.MAX_FILE_BYTES)
            if picture:
                collector.image(f"picture {posixpath.basename(member)}", picture)


def _read_rtf(data, name, collector, options):
    """
    Read an RTF document as plain text.

    Inputs:
        data (bytes):          The file contents.
        name (str):            File name.
        collector (_Collector): Where the text goes.
        options (dict):        Reading options (unused here).

    Returns:
        None.

    Raises:
        ToolboxError: If striprtf is missing or the file is not RTF.
    """
    if not RTF_AVAILABLE:
        raise ToolboxError("Reading RTF files needs striprtf: pip install striprtf")
    raw = _decode_text(data, name)
    if not raw.lstrip().startswith("{\\rtf"):
        raise ToolboxError(f"'{name}' is not a valid RTF document.")
    try:
        text = rtf_to_text(raw, errors="ignore")
    except Exception as error:
        raise ToolboxError(f"'{name}' could not be read as RTF: {type(error).__name__}") from None
    collector.add_lines("Document", "", [line for line in text.splitlines()], unit="lines")


def _read_epub(data, name, collector, options):
    """
    Read an EPUB e-book chapter by chapter, in reading order.

    Inputs:
        data (bytes):          The file contents.
        name (str):            File name.
        collector (_Collector): Where the text goes.
        options (dict):        Reading options (unused here).

    Returns:
        None.

    Raises:
        ToolboxError: If the file is not a valid EPUB.
    """
    archive = _check_zip(data, name)
    names = archive.namelist()
    order = []
    try:
        container = _parse_xml(_zip_read(archive, "META-INF/container.xml") or b"", "container")
        opf_path = next(el.get("full-path") for el in container.iter() if _local(el.tag) == "rootfile")
        opf = _parse_xml(_zip_read(archive, opf_path) or b"", "package")
        base = posixpath.dirname(opf_path)
        manifest = {}
        for element in opf.iter():
            tag = _local(element.tag)
            if tag == "item":
                href = posixpath.normpath(posixpath.join(base, urllib.parse.unquote(element.get("href", ""))))
                manifest[element.get("id")] = (href, element.get("media-type", ""))
            elif tag in ("title", "creator", "language") and (element.text or "").strip():
                collector.metadata.setdefault({"creator": "author"}.get(tag, tag), element.text.strip()[:300])
        for element in opf.iter():
            if _local(element.tag) == "itemref" and element.get("idref") in manifest:
                order.append(manifest[element.get("idref")][0])
        for href, media in manifest.values():
            if media.startswith("image/"):
                picture = _zip_read(archive, href, image_reader.MAX_FILE_BYTES)
                if picture:
                    collector.image(f"picture {posixpath.basename(href)}", picture)
    except (ToolboxError, StopIteration, TypeError):
        order = sorted(n for n in names if n.lower().endswith((".xhtml", ".html", ".htm")))
        collector.warn("The e-book's table of contents could not be read; chapters are in file order.")
    if not order:
        raise ToolboxError(f"'{name}' has no readable chapters.")
    collector.metadata["chapters"] = len(order)
    chapter = 0
    for href in order:
        if collector.full():
            break
        page = _zip_read(archive, href)
        if not page:
            continue
        markup = _decode_text(page, href)
        title, parts = _html_parts(markup)
        if not any(text.strip() for _, text in parts):
            continue
        chapter += 1
        label = title or next((heading for heading, _ in parts if heading), "")
        text = "\n\n".join((f"{heading}\n{body}" if heading else body) for heading, body in parts)
        if not collector.add_lines(f"Chapter {chapter}" + (f": {label[:150]}" if label else ""),
                                   f"chapter {chapter}", text.split("\n")):
            break


def _read_email(data, name, collector, options):
    """
    Read an e-mail (.eml): headers, body, and its attachments (read like other files).

    Inputs:
        data (bytes):          The file contents.
        name (str):            File name.
        collector (_Collector): Where the text goes.
        options (dict):        Reading options; "depth" counts nested attachments.

    Returns:
        None.

    Raises:
        ToolboxError: If the file is not an e-mail.
    """
    try:
        message = email.message_from_bytes(data, policy=email.policy.default)
    except Exception as error:
        raise ToolboxError(f"'{name}' could not be read as an e-mail: {type(error).__name__}") from None
    headers = []
    for key in ("From", "To", "Cc", "Date", "Subject"):
        try:
            value = message.get(key)
        except Exception:
            value = None
        if value:
            headers.append(f"{key}: {' '.join(str(value).split())[:500]}")
            collector.metadata[key.lower()] = " ".join(str(value).split())[:300]
    if not headers:
        raise ToolboxError(f"'{name}' does not look like an e-mail (no From/To/Subject).")
    body_text = ""
    try:
        body = message.get_body(preferencelist=("plain", "html"))
        if body is not None:
            content = body.get_content()
            if body.get_content_subtype() == "html":
                content = "\n".join(text for _, text in _html_parts(content)[1])
            body_text = content
    except Exception:
        body_text = ""
    collector.add("E-mail", "e-mail headers and body", "\n".join(headers) + "\n\n" + body_text)

    attachments = []
    try:
        for part in message.iter_attachments():
            filename = part.get_filename() or "attachment"
            payload = part.get_payload(decode=True) or b""
            attachments.append(f"{filename} ({_human_size(len(payload))})")
            extension = Path(filename).suffix.lower()
            if extension in _image_extensions():
                collector.image(f"attachment '{filename}'", payload)
                continue
            reader = _READERS.get(_category_of(extension) or "")
            if reader is None or not payload or len(payload) > MAX_FILE_BYTES:
                continue
            if options.get("depth", 0) >= MAX_ATTACHMENT_DEPTH:
                collector.warn("Attachments nested too deeply were not read.")
                continue
            inner = _Collector(max_chars=max(collector.max_chars - collector.characters, 0))
            try:
                reader(payload, filename, inner, dict(options, depth=options.get("depth", 0) + 1))
            except ToolboxError as error:
                collector.warn(f"Attachment '{filename}' could not be read: {error}")
                continue
            for section in inner.sections:
                if not collector.add(f"Attachment '{filename}' - {section['title']}",
                                     f"attachment '{filename}', {section['location']}", section["text"]):
                    break
            for location, picture in inner.pending_images:
                collector.image(f"attachment '{filename}', {location}", picture)
    except Exception as error:
        collector.warn(f"Some attachments could not be read ({type(error).__name__}).")
    if attachments:
        collector.metadata["attachments"] = attachments


def _read_web(data, name, collector, options):
    """
    Read an HTML page as text, one section per heading.

    Inputs:
        data (bytes):          The file contents.
        name (str):            File name.
        collector (_Collector): Where the text goes.
        options (dict):        Reading options (unused here).

    Returns:
        None.
    """
    title = _add_html(collector, _decode_text(data, name), "", "")
    if title:
        collector.metadata["title"] = title[:300]


def _read_notebook(data, name, collector, options):
    """
    Read a Jupyter notebook: Markdown cells, code cells and their text outputs.

    Inputs:
        data (bytes):          The file contents.
        name (str):            File name.
        collector (_Collector): Where the text goes.
        options (dict):        Reading options (unused here).

    Returns:
        None.

    Raises:
        ToolboxError: If the file is not a valid notebook.
    """
    try:
        notebook = json.loads(_decode_text(data, name))
        cells = notebook["cells"]
    except (ValueError, KeyError, TypeError):
        raise ToolboxError(f"'{name}' is not a valid Jupyter notebook.") from None
    collector.metadata["cells"] = len(cells)
    for number, cell in enumerate(cells, start=1):
        try:
            source = cell.get("source", "")
            source = "".join(source) if isinstance(source, list) else str(source)
            kind = cell.get("cell_type", "cell")
            parts = [source]
            for output in cell.get("outputs", []) or []:
                text = output.get("text") or (output.get("data") or {}).get("text/plain")
                if text:
                    parts.append("Output:\n" + ("".join(text) if isinstance(text, list) else str(text))[:3000])
                for mime, payload in (output.get("data") or {}).items():
                    if mime.startswith("image/") and mime != "image/svg+xml" and isinstance(payload, str):
                        try:
                            import base64
                            collector.image(f"cell {number}", base64.b64decode(payload))
                        except Exception:
                            pass
            if not collector.add(f"Cell {number} ({kind})", f"cell {number}", "\n".join(parts)):
                break
        except AttributeError:
            continue


def _read_data(data, name, collector, options):
    """
    Read a data/config file (JSON, JSON Lines, XML, YAML, TOML, INI ...) as text.

    JSON is re-indented so its structure is easy to read. XML is NOT parsed
    (it is shown as text), so no XML tricks can run.

    Inputs:
        data (bytes):          The file contents.
        name (str):            File name.
        collector (_Collector): Where the text goes.
        options (dict):        Reading options (unused here).

    Returns:
        None.
    """
    text = _decode_text(data, name)
    if name.lower().endswith(".json") and len(text) < 5_000_000:
        try:
            text = json.dumps(json.loads(text), indent=1, ensure_ascii=False)
        except ValueError:
            collector.warn("The JSON is not valid; it is shown as plain text.")
    collector.add_lines(name, "", text.splitlines())


def _read_text(data, name, collector, options):
    """
    Read a plain text, Markdown, log or source-code file in sections of lines.

    Inputs:
        data (bytes):          The file contents.
        name (str):            File name.
        collector (_Collector): Where the text goes.
        options (dict):        Reading options (unused here).

    Returns:
        None.
    """
    text = _decode_text(data, name)
    lines = text.splitlines()
    collector.metadata["lines"] = len(lines)
    if not name.lower().endswith((".md", ".markdown")) or not any(re.match(r"#{1,6}\s+\S", l) for l in lines):
        collector.add_lines(name, "", lines)
        return
    # Markdown: one section per heading ("# Title", "## Part"), like headings in Word
    heading, block = None, []
    for line in lines + ["# "]:                      # the sentinel heading closes the last block
        match = re.match(r"(#{1,6})\s+(.*)", line)
        if match:
            body = [entry for entry in block if entry.strip()]
            if body:
                where = f"section '{heading}'" if heading else "start of document"
                if not collector.add_lines(heading or name, where, body):
                    return
            heading = match.group(2).strip().strip("#").strip()[:200] or None
            block = [line] if heading else []
        else:
            block.append(line)


def _read_spreadsheet(data, name, collector, options):
    """
    Choose the right spreadsheet reader from the extension (.xls, .csv/.tsv or Excel).

    Inputs:
        data (bytes):          The file contents.
        name (str):            File name.
        collector (_Collector): Where the text goes.
        options (dict):        Reading options.

    Returns:
        None.
    """
    extension = Path(name).suffix.lower()
    if extension == ".xls":
        return _read_xls(data, name, collector, options)
    if extension in (".csv", ".tsv"):
        return _read_csv(data, name, collector, options)
    return _read_xlsx(data, name, collector, options)


_READERS = {
    "pdf": _read_pdf, "word": _read_docx, "spreadsheet": _read_spreadsheet, "presentation": _read_pptx,
    "opendocument": _read_odf, "rtf": _read_rtf, "ebook": _read_epub, "email": _read_email,
    "web": _read_web, "notebook": _read_notebook, "data": _read_data, "text": _read_text, "code": _read_text,
}


# ---------------------------------------------------------------------------
# Pictures inside documents
# ---------------------------------------------------------------------------
def _analyse_pictures(collector, mode, language):
    """
    Analyse the pictures found inside a document (OCR, or all image levels).

    Inputs:
        collector (_Collector): Holds pending_images; results go to collector.images.
        mode (str):     "none" (only count them), "ocr" (read text in them when
                        Tesseract is installed) or "full" (also the vision model; slow).
        language (str): OCR language code(s).

    Returns:
        None.
    """
    pictures = collector.pending_images
    if not pictures:
        return
    collector.metadata["pictures"] = len(pictures)
    if mode == "none":
        return
    ocr_ready = bool(image_reader.PYTESSERACT_AVAILABLE and image_reader._find_tesseract())
    if mode == "ocr" and not ocr_ready:
        collector.warn(f"{len(pictures)} picture(s) inside the file were not read: {image_reader.TESSERACT_HINT}")
        return
    seen, unique = set(), []
    for location, data in pictures:
        fingerprint = hashlib.sha256(data).hexdigest()
        if fingerprint not in seen:                      # the same logo on every page is analysed once
            seen.add(fingerprint)
            unique.append((location, data))
    levels = "auto" if mode == "full" else [1, 2]
    analysed = 0
    # Pictures are analysed in batches whose OCR runs in parallel; results are used in their original order.
    batches = [unique[start:start + OCR_BATCH] for start in range(0, len(unique), OCR_BATCH)]
    for batch in batches:
        if analysed >= MAX_EMBEDDED_IMAGES or collector.full():
            break
        outcomes = parallel.map_threads(
            lambda item: image_reader.read_image(item[1], levels=levels, language=language), batch)
        for (location, data), (outcome, result) in zip(batch, outcomes):
            if analysed >= MAX_EMBEDDED_IMAGES or collector.full():
                break
            if outcome == "error":
                continue
            analysed += _use_picture(collector, location, result)
    if analysed >= MAX_EMBEDDED_IMAGES and len(unique) > analysed:
        collector.warn(f"Only {MAX_EMBEDDED_IMAGES} of {len(pictures)} pictures inside the file were analysed.")


def _use_picture(collector, location, result):
    """
    Add one analysed picture's text and description to the document (tiny icons and empty pictures are skipped).

    Inputs:
        collector (_Collector): The document being built.
        location (str):         Where the picture is, e.g. "page 3".
        result (dict):          The image_reader.read_image() result.

    Returns:
        int: 1 if the picture counts as analysed (it is not a tiny icon), 0 if it was skipped.
    """
    info = result["info"]
    if info.get("width", 0) * info.get("height", 0) < 64 * 64:
        return 0                                         # icons and bullets
    text = (result.get("text") or {}).get("text", "") if "error" not in (result.get("text") or {}) else ""
    vision = (result.get("vision") or {}).get("answer", "") if "error" not in (result.get("vision") or {}) else ""
    if not text.strip() and not vision.strip():
        return 1
    collector.images.append({"location": location, "summary": result["summary"]})
    body = "\n".join(part for part in (f"Text in the picture:\n{text}" if text.strip() else "",
                                       f"What the picture shows:\n{vision}" if vision.strip() else "") if part)
    collector.add(f"Picture ({location})", location, body)
    return 1


# ---------------------------------------------------------------------------
# Main entry points
# ---------------------------------------------------------------------------
def _check_choice(value, name, choices):
    """
    Check that a setting is one of the allowed words.

    Inputs:
        value (str):     The setting.
        name (str):      Its name, for the error message.
        choices (tuple): Allowed values.

    Returns:
        str: The value.

    Raises:
        ToolboxError: If it is not allowed.
    """
    if value not in choices:
        raise ToolboxError(f"'{name}' must be one of {', '.join(map(repr, choices))}, got {value!r}.")
    return value


def read_document(name, folder=None, password=None, pictures="ocr", image_levels="auto", image_question=None,
                  language="eng", max_chars=MAX_DOCUMENT_CHARS, use_cache=True):
    """
    Read one file from Input_Files into sections of text (the main entry point).

    Inputs:
        name (str | Path):      File name or relative path inside the folder, e.g.
                                "report.pdf" or "2024/sales.xlsx". Close names are
                                suggested if the file is not found.
        folder (str | Path | None): Folder to read from; None = Input_Files.
        password (str | None):  Password for an encrypted PDF.
        pictures (str):         Pictures INSIDE documents: "ocr" (default: read their
                                text when Tesseract is installed), "full" (also describe
                                them with the vision model; slow) or "none".
        image_levels (str | list[int]): For image FILES: "auto" (default) or e.g. [1, 2]
                                (see image_reader.read_image).
        image_question (str | None): A question for the vision model about an image file.
        language (str):         OCR language code(s), default "eng".
        max_chars (int):        Most characters of text to keep (1,000 - 1,000,000).
        use_cache (bool):       Reuse the result if the same file was read before
                                with the same settings and has not changed (default True).

    Returns:
        dict: {
            "file": str, "relative_path": str, "path": str,
            "kind": str            - "pdf", "word", "spreadsheet", ..., "image",
            "extension": str, "file_bytes": int, "size": str, "modified": str,
            "fingerprint": str     - SHA-256 of the file,
            "metadata": dict       - e.g. title, author, created, pages/sheets/slides,
            "sections": list[dict] - [{"title": str, "location": str, "text": str}, ...]
                                     in reading order; "location" is for citations,
            "pictures": list[dict] - pictures inside the file that had text/content:
                                     [{"location", "summary"}],
            "image": dict          - for image files only: the image_reader.read_image result,
            "characters": int, "words": int,
            "truncated": bool      - True if limits stopped the reading early,
            "warnings": list[str]  - e.g. scanned pages, skipped rows,
            "seconds": float       - time taken,
            "cached": bool
        }

    Raises:
        ToolboxError: If the file is missing, outside the folder, unsupported,
                      too large, damaged or password-protected.
    """
    _check_choice(pictures, "pictures", ("ocr", "full", "none"))
    if password is not None and not isinstance(password, str):
        raise ToolboxError("'password' must be text.")
    if isinstance(max_chars, bool) or not isinstance(max_chars, int) or not 1000 <= max_chars <= MAX_DOCUMENT_CHARS:
        raise ToolboxError(f"'max_chars' must be a whole number from 1000 to {MAX_DOCUMENT_CHARS:,}.")
    if not isinstance(use_cache, bool):
        raise ToolboxError("'use_cache' must be True or False.")
    language = image_reader._check_language(language)
    root = _folder_path(folder)
    path = _resolve_file(name, root)
    extension = path.suffix.lower()
    kind = _category_of(extension)
    if kind is None:
        hint = UNSUPPORTED_HINTS.get(extension, "")
        raise ToolboxError(f"'{path.name}' cannot be read ({extension or 'no extension'} files are not supported)."
                           + (" " + hint if hint else ""))
    try:
        stat = path.stat()
    except OSError as error:
        raise ToolboxError(f"Cannot read '{path.name}': {error}") from None
    limit = image_reader.MAX_FILE_BYTES if kind == "image" else MAX_FILE_BYTES
    if stat.st_size > limit:
        raise ToolboxError(f"'{path.name}' is {_human_size(stat.st_size)}; the limit is {_human_size(limit)}.")

    key = (str(path), stat.st_size, stat.st_mtime_ns, password, pictures, str(image_levels), image_question,
           language, max_chars)
    if use_cache:
        with _cache_lock:
            saved = _cache.get(key)
        if saved:
            result = copy.deepcopy(saved[1])
            result["cached"] = True
            return result

    started = time.time()
    base = {"file": path.name, "relative_path": _relative(path, root), "path": str(path), "kind": kind,
            "extension": extension, "file_bytes": stat.st_size, "size": _human_size(stat.st_size),
            "modified": datetime.fromtimestamp(stat.st_mtime).isoformat(timespec="seconds")}
    collector = _Collector(max_chars=max_chars)

    if kind == "image":
        image = image_reader.read_image(path, question=image_question, levels=image_levels, language=language)
        base["fingerprint"] = image["info"].get("fingerprint", "")
        collector.add("Image", "image", image["summary"])
        for level, reason in image.get("skipped", {}).items():
            if level != "question":
                collector.warn(f"Level {level} skipped: {reason}")
        for level_name in ("text", "vision"):
            failed = image.get(level_name) or {}
            if "error" in failed:
                collector.warn(f"{level_name.capitalize()} reading failed: {failed['error']}")
        base["image"] = image
    else:
        try:
            data = path.read_bytes()
        except OSError as error:
            raise ToolboxError(f"Cannot read '{path.name}': {error}") from None
        if not data:
            raise ToolboxError(f"'{path.name}' is empty.")
        base["fingerprint"] = hashlib.sha256(data).hexdigest()
        ocr_ready = bool(image_reader.PYTESSERACT_AVAILABLE and image_reader._find_tesseract())
        options = {"password": password, "images": pictures, "ocr": ocr_ready and pictures != "none",
                   "language": language, "depth": 0}
        try:
            _READERS[kind](data, path.name, collector, options)
        except ToolboxError:
            raise
        except RecursionError:
            raise ToolboxError(f"'{path.name}' is nested too deeply to read.") from None
        except Exception as error:      # a library failing on an unusual file
            raise ToolboxError(f"'{path.name}' could not be read: {type(error).__name__}: {error}") from None
        _analyse_pictures(collector, pictures, language)
        if not collector.sections:
            collector.warn("No readable text was found in this file.")

    text_total = sum(len(section["text"]) for section in collector.sections)
    result = dict(base, metadata=collector.metadata, sections=collector.sections, pictures=collector.images,
                  characters=text_total, words=sum(len(s["text"].split()) for s in collector.sections),
                  truncated=collector.truncated, warnings=collector.warnings,
                  seconds=round(time.time() - started, 2), cached=False)
    if use_cache:
        with _cache_lock:
            _cache[key] = (time.time(), copy.deepcopy(result))
            if len(_cache) > CACHE_SIZE:
                oldest = min(_cache, key=lambda item: _cache[item][0])
                _cache.pop(oldest, None)
    return result


def read_all_documents(folder=None, pictures="ocr", image_levels="auto", language="eng", use_cache=True):
    """
    Read every readable file in Input_Files (or another folder).

    One bad file does not stop the others: its problem is listed under "errors".

    Inputs:
        folder (str | Path | None): Folder to read; None = Input_Files.
        pictures (str):         Pictures inside documents: "ocr" (default), "full" or "none".
        image_levels (str | list[int]): For image files: "auto" (default) or e.g. [1, 2].
        language (str):         OCR language code(s), default "eng".
        use_cache (bool):       Reuse results for unchanged files (default True).

    Returns:
        dict: {
            "folder": str,
            "documents": list[dict] - read_document results,
            "errors": list[dict]    - [{"file": str, "error": str}],
            "skipped": list[dict]   - unreadable files: [{"file": str, "hint": str}],
            "files_read": int, "characters": int, "seconds": float
        }

    Raises:
        ToolboxError: If the folder does not exist or a setting is invalid.
    """
    _check_choice(pictures, "pictures", ("ocr", "full", "none"))
    started = time.time()
    listing = list_input_files(folder)
    documents, errors, skipped = [], [], []
    for entry in listing["files"]:
        if not entry["readable"]:
            skipped.append({"file": entry["relative_path"], "hint": entry.get("hint", "")})
            continue
        try:
            documents.append(read_document(entry["relative_path"], folder=listing["folder"], pictures=pictures,
                                           image_levels=image_levels, language=language, use_cache=use_cache))
        except ToolboxError as error:
            errors.append({"file": entry["relative_path"], "error": str(error)})
    if listing["truncated"]:
        errors.append({"file": "(folder)", "error": f"Only the first {MAX_FILES} files were read."})
    return {"folder": listing["folder"], "documents": documents, "errors": errors, "skipped": skipped,
            "files_read": len(documents), "characters": sum(doc["characters"] for doc in documents),
            "seconds": round(time.time() - started, 2)}


def document_to_text(document, max_chars=None):
    """
    Turn a read_document result into plain text with section headings (for an AI model).

    Inputs:
        document (dict):        A result of read_document().
        max_chars (int | None): Cut the text at this many characters (None = no limit).

    Returns:
        str: E.g. "=== report.pdf (pdf, 3 pages) ===\\n--- Page 1 ---\\n...".

    Raises:
        ToolboxError: If the input is not a read_document result.
    """
    if not isinstance(document, dict) or "sections" not in document:
        raise ToolboxError("document_to_text needs a result of read_document().")
    meta = document.get("metadata", {})
    extra = []
    for key, word in (("pages", "pages"), ("slides", "slides"), ("chapters", "chapters")):
        if meta.get(key):
            extra.append(f"{meta[key]} {word}")
    if meta.get("sheets"):
        extra.append("sheets: " + ", ".join(map(str, meta["sheets"][:20])))
    header = f"=== {document.get('relative_path', document.get('file', 'document'))} ({document.get('kind', '?')}" + \
             (", " + ", ".join(extra) if extra else "") + ") ==="
    parts = [header]
    for key in ("title", "author", "subject", "created", "from", "to", "date"):
        if meta.get(key):
            parts.append(f"{key.capitalize()}: {meta[key]}")
    for section in document["sections"]:
        parts.append(f"--- {section['title']} ---\n{section['text']}")
    for warning in document.get("warnings", []):
        parts.append(f"[Note: {warning}]")
    text = "\n".join(parts)
    if max_chars is not None:
        if isinstance(max_chars, bool) or not isinstance(max_chars, int) or max_chars < 100:
            raise ToolboxError("'max_chars' must be a whole number of at least 100.")
        if len(text) > max_chars:
            text = text[:max_chars] + "\n...[text shortened]"
    return text


def clear_document_cache():
    """
    Forget all documents kept in memory (they will be read again next time).

    Inputs:
        None.

    Returns:
        dict: {"removed": int}
    """
    with _cache_lock:
        count = len(_cache)
        _cache.clear()
    return {"removed": count}


# ---------------------------------------------------------------------------
# Demo
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    try:
        made = ensure_folders()
        for item in made["created"]:
            print("Created:", item)
        listing = list_input_files()
        print(f"Input_Files: {listing['folder']}")
        if not listing["files"]:
            print("  (empty - put some files in the folder and run this again)")
        for entry in listing["files"]:
            status = entry["kind"] if entry["readable"] else "not readable: " + entry.get("hint", "")
            print(f"  {entry['relative_path']:40} {entry['size']:>10}  {status}")
        everything = read_all_documents()
        for doc in everything["documents"]:
            print(f"\n{doc['relative_path']}: {len(doc['sections'])} section(s), {doc['words']:,} words, "
                  f"{doc['seconds']}s")
            if doc["sections"]:
                first = doc["sections"][0]
                print(f"  [{first['location']}] {first['text'][:200]!r}")
            for warning in doc["warnings"]:
                print("  note:", warning)
        for problem in everything["errors"]:
            print(f"\nCould not read {problem['file']}: {problem['error']}")
    except ToolboxError as error:
        print("Document error:", error)
