"""
toolbox/page_files.py

Uploaded files for the pages that take a question or a text (Chat has its own files panel): the अनुवाद page
(text to translate) and the Calculator page (questions to answer). Any file type the project's document reader
supports - Word, PDF, Excel, CSV, PowerPoint, OpenDocument, RTF, HTML, Markdown, text, e-mail, EPUB, code,
data files and pictures - becomes plain text, with the same safety rules as the chat (size limits, zip-bomb
checks, no code run).

What happens:
  - The file is written into a new private temporary folder (its own name made safe), read there by
    toolbox/document_reader.py, and the folder is deleted at once.
  - Pictures (photos of a page, screenshots, scanned PDFs, pictures inside Word files) are read with OCR
    when the OCR engine is installed; otherwise the file's own text is used.
  - The text of every section is joined in reading order (spreadsheets row by row); a text longer than
    max_chars is cut at a paragraph end and the result says so.

What this file provides:
    EXTENSIONS                                  - every file type that can be uploaded (no dot), from the reader.
    MAX_FILE_BYTES                              - the largest upload (25 MB).
    read_upload(name, data, max_chars, purpose) - {"name", "text", "characters", "sections", "truncated", "kind"}.
"""

import re
import shutil
import tempfile
from pathlib import Path

from toolbox.errors import ToolboxError

MAX_FILE_BYTES = 25 * 1024 * 1024        # 25 MB per uploaded file
DEFAULT_MAX_CHARS = 20_000               # longest text kept
_FALLBACK_EXTENSIONS = ["txt", "md", "docx", "pdf", "xlsx", "xls", "csv", "pptx", "odt", "ods", "odp", "rtf",
                        "html", "htm", "png", "jpg", "jpeg"]


def supported_extensions():
    """
    Every file extension the document reader can read.

    Inputs:
        None.

    Returns:
        list[str]: Sorted extensions without the dot ("pdf", "docx", "xlsx", "png" ...).
    """
    try:
        from toolbox import document_reader
        found = sorted({ext.lstrip(".").lower() for ext in document_reader.supported_document_types()["all"]})
        return found or list(_FALLBACK_EXTENSIONS)
    except Exception:                                  # the reader's optional parts may be missing
        return list(_FALLBACK_EXTENSIONS)


EXTENSIONS = supported_extensions()


def _safe_name(name):
    """
    A file name that cannot leave the temporary folder.

    Inputs:
        name (str): The name the visitor's computer gave.

    Returns:
        str: The base name with only letters, digits, spaces, dots, dashes and underscores.
    """
    base = Path(str(name or "file")).name
    cleaned = re.sub(r"[^\w .\-]", "_", base).strip(" .") or "file"
    return cleaned[:120]


def _picture_text(document):
    """
    The words OCR read in an uploaded picture.

    Inputs:
        document (dict): A document_reader result whose kind is "image".

    Returns:
        str: The text ("" when OCR did not run or found nothing).
    """
    found = (document.get("image") or {}).get("text")
    if isinstance(found, dict):
        found = found.get("text") or found.get("full_text") or ""
    return str(found or "").strip()


def read_upload(name, data, max_chars=DEFAULT_MAX_CHARS, purpose="translated"):
    """
    Read an uploaded file into plain text.

    Inputs:
        name (str):      The file name (its extension decides how it is read).
        data (bytes):    The file's bytes.
        max_chars (int): Most characters kept.
        purpose (str):   For messages: what happens to the text ("translated", "answered").

    Returns:
        dict: {"name": the safe name, "text": str, "characters": int (before cutting), "sections": int,
               "truncated": bool, "kind": the document reader's kind ("pdf", "word", "spreadsheet" ...)}.

    Raises:
        ToolboxError: For an unsupported type, an empty or too big file, a file with no text, or a reading error.
    """
    safe = _safe_name(name)
    extension = safe.rsplit(".", 1)[-1].lower() if "." in safe else ""
    if extension not in EXTENSIONS:
        raise ToolboxError(f"'{safe}' cannot be {purpose} here: the file type .{extension or '?'} cannot be read. "
                           "Use a document, spreadsheet, presentation, text or picture file.")
    if not data:
        raise ToolboxError(f"'{safe}' is empty.")
    if len(data) > MAX_FILE_BYTES:
        raise ToolboxError(f"'{safe}' is larger than {MAX_FILE_BYTES // (1024 * 1024)} MB.")
    folder = Path(tempfile.mkdtemp(prefix="page_upload_"))
    try:
        (folder / safe).write_bytes(data)
        from toolbox import document_reader
        try:
            document = document_reader.read_document(safe, folder=folder, pictures="ocr", use_cache=False)
        except ToolboxError:
            raise
        except Exception as error:                     # a damaged file becomes a clear message
            raise ToolboxError(f"'{safe}' could not be read ({type(error).__name__}: {str(error)[:160]}).") from None
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    if document.get("kind") == "image":                # a picture: only the words OCR read count (not its description)
        parts = [_picture_text(document)]
        if not parts[0]:
            hint = next((w for w in document.get("warnings", []) if "OCR" in w), "")
            raise ToolboxError(f"'{safe}' is a picture, and no words could be read from it."
                               + (f" {hint.split(': ', 1)[-1]}" if hint else ""))
    else:
        parts = [str(section.get("text", "")).strip() for section in document.get("sections", [])]
    text = "\n\n".join(p for p in parts if p)
    if not text.strip():
        raise ToolboxError(f"'{safe}' has no text that could be read (a picture or scanned page needs the OCR "
                           "engine; see the README).")
    total = len(text)
    truncated = total > max_chars
    if truncated:
        cut = text.rfind("\n\n", 0, max_chars)
        text = text[:cut if cut > max_chars // 2 else max_chars].rstrip()
    return {"name": safe, "text": text, "characters": total, "sections": len([p for p in parts if p]),
            "truncated": truncated, "kind": document.get("kind", extension)}
