"""
webui/indic_fonts.py

Shows text in any language correctly on the web page: the right Noto font for its script, the right
direction (Urdu, Kashmiri, Sindhi, Arabic, Persian, Pashto and Hebrew are written right to left) and the
right lang attribute (so screen readers and browsers handle it properly).

What happens in this file:
  - lang_code(language): the HTML lang code ("ta", "sat", "mni" ...).
  - text_html(text, language): the text, HTML-escaped (it may come from the AI or the user), in a
    <div class="indic-text"> with lang, dir and font-family set.
  - card_html(entry): one translation result as a palm-leaf card (title, text, romanised line, engine).
The fonts themselves are loaded once by toolbox/vedic_theme.page_css (Google Fonts).
"""

import html

from toolbox import languages as langs
from toolbox.languages import fonts, scripts


def lang_code(language):
    """
    The HTML lang code of a language.

    Inputs:
        language (str): A language key or name.

    Returns:
        str: The ISO 639-1 code, else the ISO 639-3 code, else "und" (undetermined).
    """
    data = langs.language(language) if language else None
    if not data:
        return "und"
    return data.get("iso1") or data.get("iso3") or "und"


def text_html(text, language, css_class="indic-text"):
    """
    A block of text in the right font, direction and language.

    Inputs:
        text (str):      The text (escaped here - it may come from the AI or the user).
        language (str):  A language key or name, or a script key such as "ol_chiki" ("" = unknown).
        css_class (str): The CSS class.

    Returns:
        str: HTML.
    """
    name = str(language or "").strip().lower()
    key = langs.find_language(language) if language else None          # a language first ("tamil")
    script = name if not key and name in scripts.SCRIPTS else None     # else a script ("ol_chiki")
    if script:
        direction = "rtl" if scripts.is_rtl(script) else "ltr"
    else:
        direction = "rtl" if key and langs.is_rtl(key) else "ltr"
    font = fonts.css_font_stack(script or key or "latin")
    return (f'<div class="{html.escape(css_class)}" lang="{lang_code(key)}" dir="{direction}" '
            f'style="font-family:{html.escape(font, quote=True)}">{html.escape(str(text or ""))}</div>')


def card_html(entry):
    """
    One translation result as a palm-leaf card.

    Inputs:
        entry (dict): One item of translator.translate()["results"].

    Returns:
        str: HTML (every piece of text is escaped).
    """
    language = entry.get("target") or ""
    parts = [f'<div class="palm-card"><h4>{html.escape(entry.get("label") or entry.get("name") or "")}</h4>',
             text_html(entry.get("text", ""), language)]
    if entry.get("romanised"):
        parts.append(f'<div class="roman">{html.escape(entry["romanised"])}</div>')
    if entry.get("engines"):
        parts.append(f'<div class="engine">{html.escape(", ".join(entry["engines"]))}</div>')
    parts.append("</div>")
    return "".join(parts)
