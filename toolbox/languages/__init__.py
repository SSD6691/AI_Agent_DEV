"""
toolbox/languages - Indian and world languages: names, scripts, detection, transliteration, numbers, fonts.

What happens in this package:
  scripts.py        - the writing systems: Unicode ranges, digits, direction, full stops, fonts
  registry.py       - the 22 languages of India's Eighth Schedule (names, codes, scripts, review status)
  world.py          - English, Russian, Chinese, Japanese, French, other world languages, India's neighbours
  detect.py         - finds the language and script of any text (own rules for Indian scripts, the lingua
                      library or a built-in word list for the rest, an optional AI tie-breaker)
  transliterate.py  - writes a text in another script (नमस्ते -> நமஸ்தே -> namastē), incl. Ol Chiki,
                      Meetei Mayek and Perso-Arabic
  numbers.py        - native digits <-> 0-9, Indian digit grouping (12,34,567), numbers in words
  fonts.py          - which font shows each script; bundled fonts and downloads of the others

This file joins the language lists and finds a language from any name people use:
  find_language("Bangla") -> "bengali", find_language("தமிழ்") -> "tamil", find_language("zh") -> ...
"""

import difflib

from toolbox.errors import ToolboxError
from toolbox.languages.registry import INDIAN
from toolbox.languages.scripts import SCRIPTS
from toolbox.languages.world import WORLD

LANGUAGES = {**INDIAN, **WORLD}
GROUP_ORDER = ("indian", "world", "neighbour")
GROUP_LABELS = {"indian": "Indian languages", "world": "World languages", "neighbour": "India's neighbours"}


def _normal(text):
    """
    Lower-case a name and tidy its spaces, dashes and underscores (for matching).

    Inputs:
        text (str): A language name or code.

    Returns:
        str: The tidied name.
    """
    return " ".join(str(text or "").strip().lower().replace("_", " ").replace("-", " ").split())


def _build_names():
    """
    Every name, native name, code and alias -> language key.

    Inputs:
        None.

    Returns:
        dict: tidied name -> language key (the first language wins for shared codes such as "zh").
    """
    names = {}
    for key, data in LANGUAGES.items():
        candidates = [key, data["name"], data["native"], data.get("iso1"), data.get("iso3"),
                      *data.get("flores", []), *data.get("aliases", [])]
        if "(" in data["name"]:
            candidates.append(data["name"].split("(")[0])
        for candidate in candidates:
            if candidate:
                names.setdefault(_normal(candidate), key)
    return names


_NAMES = _build_names()


def find_language(name):
    """
    Find a language from any name people use for it.

    Inputs:
        name (str): A key, English name, native name, ISO code, FLORES code or alias - e.g. "Tamil",
                    "தமிழ்", "ta", "tam_Taml", "oriya", "meitei", "chinese".

    Returns:
        str | None: The language key ("tamil"), or None when nothing matches.
    """
    try:
        return _NAMES.get(_normal(name))
    except Exception:
        return None


def require_language(name):
    """
    Like find_language, but explains the problem (with close matches) when nothing matches.

    Inputs:
        name (str): A language name or code.

    Returns:
        str: The language key.

    Raises:
        ToolboxError: If the language is unknown.
    """
    key = find_language(name)
    if key:
        return key
    close = difflib.get_close_matches(_normal(name), list(_NAMES), n=3, cutoff=0.7)
    hint = f" Did you mean: {', '.join(sorted({LANGUAGES[_NAMES[c]]['name'] for c in close}))}?" if close else ""
    raise ToolboxError(f"Unknown language '{name}'.{hint} Type /languages to see them all.")


def language(key):
    """
    A language's details.

    Inputs:
        key (str): A language key or any name find_language understands.

    Returns:
        dict | None: The details plus "key", or None when unknown.
    """
    found = key if key in LANGUAGES else find_language(key)
    return dict(LANGUAGES[found], key=found) if found else None


def languages(group=None):
    """
    All languages, Indian first, then world, then neighbours (alphabetical inside each group).

    Inputs:
        group (str | None): "indian", "world", "neighbour" or None for all.

    Returns:
        list[dict]: Language details with "key".
    """
    rows = [dict(data, key=key) for key, data in LANGUAGES.items() if group in (None, data["group"])]
    return sorted(rows, key=lambda row: (GROUP_ORDER.index(row["group"]), row["name"]))


def label(key):
    """
    How a language is shown in lists: its own name, then the English name.

    Inputs:
        key (str): A language key.

    Returns:
        str: E.g. "தமிழ் · Tamil", or "English" when both names are the same; the key itself when unknown.
    """
    data = LANGUAGES.get(key)
    if not data:
        return str(key)
    return data["name"] if data["native"] == data["name"] else f"{data['native']} · {data['name']}"


def main_script(key):
    """
    The script a language is usually written in.

    Inputs:
        key (str): A language key.

    Returns:
        str: A script key (e.g. "tamil", "ol_chiki", "perso_arabic"), "latin" for unknown languages.
    """
    data = LANGUAGES.get(key)
    return data["scripts"][0] if data else "latin"


def is_rtl(key):
    """
    Whether a language is (usually) written right to left.

    Inputs:
        key (str): A language key.

    Returns:
        bool: True for Urdu, Kashmiri, Sindhi, Arabic, Persian, Pashto and Hebrew.
    """
    return SCRIPTS.get(main_script(key), {}).get("direction") == "rtl"


def summary():
    """
    A printable list of all languages (for the terminal's /languages command).

    Inputs:
        None.

    Returns:
        str: Lines grouped as Indian / World / Neighbours, with native names, scripts and review status.
    """
    lines = []
    for group in GROUP_ORDER:
        rows = languages(group)
        lines.append(f"{GROUP_LABELS[group]} ({len(rows)}):")
        for row in rows:
            scripts = ", ".join(SCRIPTS[s]["name"] for s in row["scripts"] if s in SCRIPTS)
            note = "  (grammar: needs native-speaker review)" if row.get("review") == "needs review" else ""
            lines.append(f"  {row['name']:<22} {row['native']:<16} {scripts}{note}")
    return "\n".join(lines)
