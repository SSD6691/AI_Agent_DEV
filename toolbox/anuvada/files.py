"""
toolbox/anuvada/files.py

Files to translate on the अनुवाद page. The reading itself is shared with the Calculator page and lives in
toolbox/page_files.py (any file type the document reader supports, pictures read with OCR); this file keeps
the names the अनुवाद code and its tests use.

What this file provides:
    EXTENSIONS                         - every file type that can be uploaded.
    MAX_FILE_BYTES                     - the largest upload.
    read_upload(name, data, max_chars) - {"name", "text", "characters", "sections", "truncated", "kind"}.
"""

from toolbox import page_files

EXTENSIONS = page_files.EXTENSIONS
MAX_FILE_BYTES = page_files.MAX_FILE_BYTES
DEFAULT_MAX_CHARS = page_files.DEFAULT_MAX_CHARS


def read_upload(name, data, max_chars=DEFAULT_MAX_CHARS):
    """
    Read an uploaded file into text for translation.

    Inputs:
        name (str):      The file name.
        data (bytes):    The file's bytes.
        max_chars (int): Most characters kept.

    Returns:
        dict: As toolbox.page_files.read_upload().

    Raises:
        ToolboxError: For an unsupported type, an empty or too big file, a file with no text, or a reading error.
    """
    return page_files.read_upload(name, data, max_chars=max_chars, purpose="translated")
