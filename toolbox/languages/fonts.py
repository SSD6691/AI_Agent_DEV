"""
toolbox/languages/fonts.py

Which font shows each script, where the font files are, and how to get the missing ones.

What happens in this file:
  - FONTS: font family -> where to download it and which scripts it covers. All are Google's Noto fonts
    (SIL Open Font License 1.1, free to bundle and share).
  - The fonts for India's scripts (Devanagari, Bengali/Assamese, Gurmukhi, Gujarati, Odia, Tamil, Telugu,
    Kannada, Malayalam, Ol Chiki, Meetei Mayek, Tirhuta, Naskh and Nastaliq Arabic script) are BUNDLED in
    assets/fonts (about 5 MB) - downloads and PDFs work offline.
  - The others (Sinhala, Tibetan, Myanmar, Thai, Hebrew, and the big Chinese / Japanese / Korean fonts of
    10-20 MB each) are downloaded once, when first needed, into data/fonts (git-ignored).
  - download_fonts() fetches several fonts at the same time (threads: the work is waiting on the network),
    writes each file safely (temporary file, then rename) and checks it really is a font.
  - google_fonts_url() / css_font_stack() give the web page the same fonts from Google Fonts.
  - Urdu and Kashmiri are shown in Nastaliq, the style their readers expect; Sindhi, Arabic and Persian
    in Naskh.
"""

import os
import urllib.request
from pathlib import Path

from toolbox.errors import ToolboxError
from toolbox.languages import LANGUAGES, find_language
from toolbox.languages.scripts import SCRIPTS

PROJECT_ROOT = Path(__file__).resolve().parents[2]
BUNDLED_DIR = PROJECT_ROOT / "assets" / "fonts"
DOWNLOAD_DIR = Path(os.getenv("FONTS_DIR") or PROJECT_ROOT / "data" / "fonts")
NOTO = "https://raw.githubusercontent.com/notofonts/notofonts.github.io/main/fonts/{family}/hinted/ttf/{family}-{weight}.ttf"
GOOGLE = "https://raw.githubusercontent.com/google/fonts/main/ofl/{folder}/{family}%5Bwght%5D.ttf"
MAX_FONT_BYTES = 40 * 1024 * 1024

# family -> {"google": Google Fonts name, "bundled": bool, "weights": [...], "url": template, "folder": ...}
FONTS = {
    "NotoSansDevanagari": {"google": "Noto Sans Devanagari", "bundled": True},
    "NotoSansBengali": {"google": "Noto Sans Bengali", "bundled": True},
    "NotoSansGurmukhi": {"google": "Noto Sans Gurmukhi", "bundled": True},
    "NotoSansGujarati": {"google": "Noto Sans Gujarati", "bundled": True},
    "NotoSansOriya": {"google": "Noto Sans Oriya", "bundled": True},
    "NotoSansTamil": {"google": "Noto Sans Tamil", "bundled": True},
    "NotoSansTelugu": {"google": "Noto Sans Telugu", "bundled": True},
    "NotoSansKannada": {"google": "Noto Sans Kannada", "bundled": True},
    "NotoSansMalayalam": {"google": "Noto Sans Malayalam", "bundled": True},
    "NotoSansOlChiki": {"google": "Noto Sans Ol Chiki", "bundled": True},
    "NotoSansMeeteiMayek": {"google": "Noto Sans Meetei Mayek", "bundled": True},
    "NotoSansTirhuta": {"google": "Noto Sans Tirhuta", "bundled": True, "weights": ["Regular"]},
    "NotoNaskhArabic": {"google": "Noto Naskh Arabic", "bundled": True},
    "NotoNastaliqUrdu": {"google": "Noto Nastaliq Urdu", "bundled": True},
    "NotoSansSinhala": {"google": "Noto Sans Sinhala", "bundled": False},
    "NotoSerifTibetan": {"google": "Noto Serif Tibetan", "bundled": False},
    "NotoSansMyanmar": {"google": "Noto Sans Myanmar", "bundled": False},
    "NotoSansThai": {"google": "Noto Sans Thai", "bundled": False},
    "NotoSansHebrew": {"google": "Noto Sans Hebrew", "bundled": False},
    "NotoSansSC": {"google": "Noto Sans SC", "bundled": False, "folder": "notosanssc", "variable": True},
    "NotoSansTC": {"google": "Noto Sans TC", "bundled": False, "folder": "notosanstc", "variable": True},
    "NotoSansJP": {"google": "Noto Sans JP", "bundled": False, "folder": "notosansjp", "variable": True},
    "NotoSansKR": {"google": "Noto Sans KR", "bundled": False, "folder": "notosanskr", "variable": True},
}
LANGUAGE_FONTS = {"urdu": "NotoNastaliqUrdu", "kashmiri": "NotoNastaliqUrdu",
                  "chinese_traditional": "NotoSansTC"}
LATIN_FONT = BUNDLED_DIR / "DejaVuSans.ttf"          # Latin, Cyrillic and Greek (already bundled)


def _weights(family):
    """
    The weights downloaded for a family.

    Inputs:
        family (str): A FONTS key.

    Returns:
        list[str]: E.g. ["Regular", "Bold"]; ["Variable"] for the big variable CJK fonts.
    """
    data = FONTS[family]
    if data.get("variable"):
        return ["Variable"]
    return data.get("weights", ["Regular", "Bold"])


def font_url(family, weight="Regular"):
    """
    Where a font file is downloaded from.

    Inputs:
        family (str): A FONTS key.
        weight (str): "Regular", "Bold" or "Variable".

    Returns:
        str: The URL.
    """
    data = FONTS[family]
    if data.get("variable"):
        return GOOGLE.format(folder=data["folder"], family=family)
    return NOTO.format(family=family, weight=weight)


def font_path(family, weight="Regular"):
    """
    Where a font file lives on this computer (bundled or downloaded folder).

    Inputs:
        family (str): A FONTS key.
        weight (str): "Regular", "Bold" or "Variable".

    Returns:
        Path: The file path (it may not exist yet).
    """
    folder = BUNDLED_DIR if FONTS[family]["bundled"] else DOWNLOAD_DIR
    return folder / f"{family}-{weight}.ttf"


def family_for(script_or_language):
    """
    The font family for a script or a language.

    Inputs:
        script_or_language (str): A script key ("tamil", "ol_chiki") or a language ("urdu", "japanese").

    Returns:
        str | None: A FONTS key, or None for scripts the bundled Latin font covers (Latin, Cyrillic, Greek).
    """
    name = str(script_or_language or "").strip().lower()
    key = find_language(name) if name not in SCRIPTS else None
    if key in LANGUAGE_FONTS:
        return LANGUAGE_FONTS[key]
    script = name if name in SCRIPTS else (LANGUAGES[key]["scripts"][0] if key else "")
    family = (SCRIPTS.get(script) or {}).get("font")
    return family if family in FONTS else None


def font_files(script_or_language):
    """
    The regular and bold font files for a script or language, when they are on this computer.

    Inputs:
        script_or_language (str): A script key or language.

    Returns:
        dict: {"family": str | None, "regular": Path | None, "bold": Path | None}. Latin, Cyrillic and Greek
              use the bundled DejaVu Sans.
    """
    family = family_for(script_or_language)
    if not family:
        bold = BUNDLED_DIR / "DejaVuSans-Bold.ttf"
        return {"family": "DejaVuSans", "regular": LATIN_FONT if LATIN_FONT.is_file() else None,
                "bold": bold if bold.is_file() else None}
    weights = _weights(family)
    regular = font_path(family, weights[0])
    bold = font_path(family, "Bold") if "Bold" in weights else None
    return {"family": family, "regular": regular if regular.is_file() else None,
            "bold": bold if bold and bold.is_file() else None}


def missing_fonts(bundled_only=False):
    """
    The font files that are not on this computer yet.

    Inputs:
        bundled_only (bool): Only the fonts meant to be bundled (the Indian scripts).

    Returns:
        list[tuple[str, str]]: (family, weight) pairs.
    """
    missing = []
    for family, data in FONTS.items():
        if bundled_only and not data["bundled"]:
            continue
        for weight in _weights(family):
            if not font_path(family, weight).is_file():
                missing.append((family, weight))
    return missing


def _is_font(data):
    """
    Whether some bytes look like a TrueType / OpenType font.

    Inputs:
        data (bytes): The downloaded bytes.

    Returns:
        bool: True when the file starts with a font signature.
    """
    return data[:4] in (b"\x00\x01\x00\x00", b"OTTO", b"true", b"ttcf")


def _download_one(job, opener=None):
    """
    Download one font file safely (temporary file, size limit, font check, then rename).

    Inputs:
        job (tuple): (family, weight).
        opener (callable | None): Replacement for urllib.request.urlopen (tests).

    Returns:
        str: The saved path.

    Raises:
        ToolboxError: If the download fails or the file is not a font.
    """
    family, weight = job
    url, target = font_url(family, weight), font_path(family, weight)
    try:
        open_url = opener or urllib.request.urlopen
        with open_url(url, timeout=60) as response:
            data = response.read(MAX_FONT_BYTES + 1)
    except Exception as error:
        raise ToolboxError(f"Could not download {family} {weight}: {type(error).__name__}: {error}") from error
    if len(data) > MAX_FONT_BYTES or not _is_font(data):
        raise ToolboxError(f"{family} {weight}: the download is not a font file.")
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        temporary = target.with_suffix(".tmp")
        temporary.write_bytes(data)
        os.replace(temporary, target)
    except OSError as error:
        raise ToolboxError(f"Could not save {target.name}: {error}") from error
    return str(target)


def download_fonts(jobs=None, workers=4, opener=None):
    """
    Download font files at the same time (threads), skipping the ones already present.

    Inputs:
        jobs (list[tuple] | None): (family, weight) pairs; None = every missing font.
        workers (int):             Downloads at once.
        opener (callable | None):  Replacement for urllib.request.urlopen (tests).

    Returns:
        dict: {"downloaded": [paths], "failed": {"family weight": reason}, "skipped": [already present]}.
    """
    from toolbox import parallel

    wanted = list(jobs) if jobs is not None else missing_fonts()
    skipped = [f"{family} {weight}" for family, weight in wanted if font_path(family, weight).is_file()]
    todo = [(family, weight) for family, weight in wanted if not font_path(family, weight).is_file()]
    results = parallel.map_threads(lambda job: _download_one(job, opener), todo, workers=workers)
    downloaded, failed = [], {}
    for (family, weight), (status, value) in zip(todo, results):
        if status == "ok":
            downloaded.append(value)
        else:
            failed[f"{family} {weight}"] = str(value)
    return {"downloaded": downloaded, "failed": failed, "skipped": skipped}


def ensure_font(script_or_language, opener=None):
    """
    Make sure the font for a script or language is on this computer (download it once if needed).

    Inputs:
        script_or_language (str): A script key or language.
        opener (callable | None): Replacement for urllib.request.urlopen (tests).

    Returns:
        dict: font_files() for it after the download.

    Raises:
        ToolboxError: If a needed download fails.
    """
    family = family_for(script_or_language)
    if family:
        jobs = [(family, weight) for weight in _weights(family) if not font_path(family, weight).is_file()]
        if jobs:
            result = download_fonts(jobs, opener=opener)
            if result["failed"] and not font_path(family, _weights(family)[0]).is_file():
                raise ToolboxError("; ".join(result["failed"].values()))
    return font_files(script_or_language)


def google_fonts_url(names):
    """
    A Google Fonts stylesheet address for some scripts or languages (for the web page).

    Inputs:
        names (list[str]): Script keys or languages.

    Returns:
        str: E.g. "https://fonts.googleapis.com/css2?family=Noto+Sans+Tamil&family=Noto+Sans&display=swap".
    """
    families = ["Noto Sans"]
    for name in names or []:
        family = family_for(name)
        google = FONTS[family]["google"] if family else None
        if google and google not in families:
            families.append(google)
    query = "&".join("family=" + family.replace(" ", "+") for family in families)
    return f"https://fonts.googleapis.com/css2?{query}&display=swap"


def css_font_stack(script_or_language):
    """
    A CSS font-family list for a script or language.

    Inputs:
        script_or_language (str): A script key or language.

    Returns:
        str: E.g. "'Noto Nastaliq Urdu', 'Noto Sans', sans-serif".
    """
    family = family_for(script_or_language)
    first = f"'{FONTS[family]['google']}', " if family else ""
    return f"{first}'Noto Sans', sans-serif"
