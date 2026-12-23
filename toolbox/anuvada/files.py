"""
toolbox/anuvada/files.py

Files to translate on the अनुवाद page: an uploaded file becomes plain text (with its pages or sections kept
apart by blank lines), using the project's document reader (toolbox/document_reader.py), so the same safety
rules apply (size limits, zip-bomb checks, no code run).

What happens:
  - The file is written into a new private temporary folder (its own name made safe), read there with
    pictures switched off (no OCR - only the file's own text), and the folder is deleted at once.
  - The text of every section is joined in reading order; a text longer than max_chars is cut at a paragraph
    end and the result says so.

What this file provides:
    EXTENSIONS                         - the file types offered for translation.
    read_upload(name, data, max_chars) - {"name", "text", "characters", "sections", "truncated", "kind"}.
"""

import re
import shutil
import tempfile
from pathlib import Path

from toolbox.errors import ToolboxError

EXTENSIONS = ["txt", "md", "docx", "pdf", "odt", "rtf", "html", "htm"]
MAX_FILE_BYTES = 10 * 1024 * 1024        # 10 MB per uploaded file
DEFAULT_MAX_CHARS = 20_000               # the translator's longest text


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


def read_upload(name, data, max_chars=DEFAULT_MAX_CHARS):
    """
    Read an uploaded file into text for translation.

    Inputs:
        name (str):      The file name (its extension decides how it is read).
        data (bytes):    The file's bytes.
        max_chars (int): Most characters kept.

    Returns:
        dict: {"name": the safe name, "text": str, "characters": int (before cutting), "sections": int,
               "truncated": bool, "kind": the document reader's kind ("pdf", "word" ...)}.

    Raises:
        ToolboxError: For an unsupported type, an empty or too big file, a file with no text, or a reading error.
    """
    safe = _safe_name(name)
    extension = safe.rsplit(".", 1)[-1].lower() if "." in safe else ""
    if extension not in EXTENSIONS:
        raise ToolboxError(f"'{safe}' cannot be translated here. Use one of: {', '.join('.' + e for e in EXTENSIONS)}.")
    if not data:
        raise ToolboxError(f"'{safe}' is empty.")
    if len(data) > MAX_FILE_BYTES:
        raise ToolboxError(f"'{safe}' is larger than {MAX_FILE_BYTES // (1024 * 1024)} MB.")
    folder = Path(tempfile.mkdtemp(prefix="anuvada_upload_"))
    try:
        (folder / safe).write_bytes(data)
        from toolbox import document_reader
        try:
            document = document_reader.read_document(safe, folder=folder, pictures="none", use_cache=False)
        except ToolboxError:
            raise
        except Exception as error:                     # a damaged file becomes a clear message
            raise ToolboxError(f"'{safe}' could not be read ({type(error).__name__}: {str(error)[:160]}).") from None
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    parts = [section.get("text", "").strip() for section in document.get("sections", [])]
    text = "\n\n".join(p for p in parts if p)
    if not text.strip():
        raise ToolboxError(f"'{safe}' has no text to translate (a scanned PDF or picture needs OCR first).")
    total = len(text)
    truncated = total > max_chars
    if truncated:
        cut = text.rfind("\n\n", 0, max_chars)
        text = text[:cut if cut > max_chars // 2 else max_chars].rstrip()
    return {"name": safe, "text": text, "characters": total, "sections": len([p for p in parts if p]),
            "truncated": truncated, "kind": document.get("kind", extension)}
