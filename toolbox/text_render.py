"""
toolbox/text_render.py

Writing every script correctly in downloads (PDF and pictures). Indian scripts join letters into clusters
(क् + ष = क्ष, Tamil and Malayalam vowel signs move around their consonant), Urdu and Sindhi are written right to
left with joined letters, and Chinese / Japanese / Korean need their own fonts. Plain drawing gets all of this
wrong, so:

    PDF      - fpdf2 with its HarfBuzz text shaping (uharfbuzz) and the bundled Noto fonts as fallback fonts:
               the right font is chosen per character and the letters are shaped and ordered (also right to
               left). Only the fonts for the scripts in the chat are loaded.
    Pictures - Pillow lays out the page; lines that need shaping are drawn by resvg (the same renderer as the
               avatars, which shapes text with rustybuzz) from a one-line SVG with the Noto fonts, and pasted
               into the page. Lines in Latin, Greek or Cyrillic are drawn by Pillow as before.

Fonts: DejaVu Sans (Latin, Greek, Cyrillic, maths) and the Noto fonts in assets/fonts (all Indian scripts,
Arabic, Urdu); Sinhala, Thai, Tibetan, Myanmar, Hebrew and Chinese / Japanese / Korean fonts are used when they
were downloaded (toolbox/languages/fonts.py, /languages fonts). Characters with no font are left out of the
picture rather than drawn as boxes.

What this file provides:
    needs_shaping(text)               - True when a text has characters plain drawing cannot handle.
    scripts_in(texts)                 - the scripts that occur in some texts.
    font_files_for(scripts)           - the font files (regular, bold) for those scripts, when present.
    setup_pdf(pdf, texts)             - add the fonts to an fpdf2 document and switch shaping on.
    pdf_family(line, scripts)         - the main font for one line of a PDF.
    measure(text, size, bold)         - the approximate width of a line in pixels (for wrapping).
    shaped_line(text, size, colour, bold) - a transparent picture of one line, shaped (resvg).
    is_rtl_line(text)                 - whether a line is written right to left.
"""

import functools
import html
import io

from toolbox.languages import fonts as font_registry
from toolbox.languages.scripts import is_rtl, main_script, script_counts

PLAIN_SCRIPTS = {"latin", "greek", "cyrillic", ""}       # DejaVu Sans draws these without shaping
PDF_FAMILY = "DejaVu"


def needs_shaping(text):
    """
    Whether a text has characters that plain drawing gets wrong (Indian scripts, Arabic script, CJK ...).

    Inputs:
        text (str): The text.

    Returns:
        bool: True when shaping (or another font) is needed.
    """
    return any(script not in PLAIN_SCRIPTS for script in script_counts(str(text or "")))


def scripts_in(texts):
    """
    The scripts that occur in some texts.

    Inputs:
        texts (iterable[str]): Texts.

    Returns:
        set[str]: Script keys (only those that need their own font).
    """
    found = set()
    for text in texts:
        found.update(s for s in script_counts(str(text or "")) if s not in PLAIN_SCRIPTS)
    return found


@functools.lru_cache(maxsize=64)
def _files(script):
    """
    The regular and bold font files of one script, when present.

    Inputs:
        script (str): A script key.

    Returns:
        tuple: (family, regular path or None, bold path or None).
    """
    try:
        info = font_registry.font_files(script)
    except Exception:                                  # unknown script: no font
        return None, None, None
    return info["family"], info["regular"], info["bold"]


def font_files_for(scripts):
    """
    The font files for some scripts (Perso-Arabic uses Naskh in documents: Nastaliq lines are very tall).

    Inputs:
        scripts (iterable[str]): Script keys.

    Returns:
        list[tuple[str, Path, Path]]: (family, regular, bold - the regular file when there is no bold), only
                                      for fonts that are on this computer.
    """
    out, seen = [], set()
    for script in sorted(scripts):
        family, regular, bold = _files(script)
        if script == "perso_arabic":
            family = "NotoNaskhArabic"
            regular = font_registry.font_path(family, "Regular")
            bold = font_registry.font_path(family, "Bold")
            regular, bold = (regular if regular.is_file() else None), (bold if bold.is_file() else None)
        if family and regular and family not in seen:
            seen.add(family)
            out.append((family, regular, bold or regular))
    return out


def setup_pdf(pdf, texts):
    """
    Prepare an fpdf2 document for every script in the texts: DejaVu as the main font, the scripts' Noto fonts
    as fallbacks, and HarfBuzz shaping (when uharfbuzz is installed).

    Inputs:
        pdf (FPDF):           The document.
        texts (iterable[str]): All texts that will be written.

    Returns:
        dict: {"fallbacks": [families], "shaping": bool, "scripts": {script: family}} - use pdf_family() with
              "scripts" to choose the main font of each line.
    """
    fallbacks, by_script = [], {}
    wanted = scripts_in(texts)
    for script in sorted(wanted):
        for family, regular, bold in font_files_for({script}):
            if family not in fallbacks:
                try:
                    pdf.add_font(family, "", str(regular))
                    pdf.add_font(family, "B", str(bold))
                    fallbacks.append(family)
                except Exception:                      # a broken font file: that script is left out
                    continue
            by_script[script] = family
    if fallbacks:
        # DejaVu is a fallback too: a line in an Indian font may still contain Latin words or digits
        pdf.set_fallback_fonts(fallbacks + [PDF_FAMILY], exact_match=False)
    shaping = False
    try:
        pdf.set_text_shaping(True)
        shaping = True
    except Exception:                                  # uharfbuzz missing: letters are not joined, but print
        shaping = False
    return {"fallbacks": fallbacks, "shaping": shaping, "scripts": by_script}


def pdf_family(line, scripts):
    """
    The main font for one line of a PDF: the line's own script font (so DejaVu's few Arabic letters never mix
    with the Urdu font, and shaping sees one font per run), else DejaVu.

    Inputs:
        line (str):     The line.
        scripts (dict): setup_pdf()["scripts"].

    Returns:
        str: A family name added to the PDF.
    """
    script = main_script(line) if needs_shaping(line) else ""
    return scripts.get(script, PDF_FAMILY)


@functools.lru_cache(maxsize=64)
def _pil_font(path, size):
    """
    A Pillow font (cached).

    Inputs:
        path (str): The font file.
        size (int): Pixels.

    Returns:
        ImageFont.FreeTypeFont: The font.
    """
    from PIL import ImageFont
    return ImageFont.truetype(path, size)


def _font_for(text, bold):
    """
    The font file that suits a text's main script.

    Inputs:
        text (str):  The text.
        bold (bool): Bold?

    Returns:
        str: A font file path (DejaVu when the script has no font here).
    """
    script = main_script(text)
    files = font_files_for({script}) if script not in PLAIN_SCRIPTS else []
    if files:
        return str(files[0][2] if bold else files[0][1])
    name = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
    return str(font_registry.BUNDLED_DIR / name)


def measure(text, size, bold=False):
    """
    The approximate width of a line in pixels (for wrapping; shaping changes it only a little).

    Inputs:
        text (str):  The line.
        size (int):  Font size in pixels.
        bold (bool): Bold?

    Returns:
        float: The width.
    """
    try:
        return _pil_font(_font_for(text, bold), size).getlength(text)
    except Exception:                                  # no font: a rough estimate
        return 0.6 * size * len(text)


@functools.lru_cache(maxsize=2)
def _all_font_files(bold=False):
    """
    The font files of one weight that pictures may need (bundled and downloaded). Regular and bold files share
    a family name, so only one weight is given to resvg - otherwise it may pick the bold one for normal text.

    Inputs:
        bold (bool): Bold files (with the regular file for families that have no bold).

    Returns:
        tuple[str]: Paths.
    """
    folders = [font_registry.BUNDLED_DIR] + ([font_registry.DOWNLOAD_DIR] if font_registry.DOWNLOAD_DIR.is_dir() else [])
    files = [p for folder in folders for p in sorted(folder.glob("*.ttf"))]
    regular = [p for p in files if "Bold" not in p.stem]
    if not bold:
        return tuple(str(p) for p in regular)
    bold_files = {p.stem.replace("-Bold", ""): p for p in files if "Bold" in p.stem}
    return tuple(str(bold_files.get(p.stem.replace("-Regular", "").replace("-Variable", ""), p)) for p in regular)


def _families_css():
    """
    The font-family list for SVG text: DejaVu first, then every Noto family (resvg picks per character).

    Inputs:
        None.

    Returns:
        str: A CSS font-family value.
    """
    names = ["DejaVu Sans"] + [data["google"] for data in font_registry.FONTS.values()]
    return ", ".join(f"'{name}'" for name in names)


def shaped_line(text, size, colour=(30, 30, 30), bold=False):
    """
    A transparent picture of one line of text, shaped by resvg (joined Indian letters, right to left Urdu ...).

    Inputs:
        text (str):            The line.
        size (int):            Font size in pixels.
        colour (tuple[int]):   RGB colour.
        bold (bool):           Bold?

    Returns:
        PIL.Image.Image | None: An RGBA picture cropped to the text, or None when resvg cannot draw it.
    """
    try:
        import resvg_py
        from PIL import Image
    except ImportError:
        return None
    width = int(measure(text, size, bold) * 1.4) + 4 * size
    height = int(size * 2.2)
    rtl = is_rtl(main_script(text))
    anchor = (f'x="{width - size}" text-anchor="end" direction="rtl" unicode-bidi="embed"' if rtl
              else f'x="{size // 2}"')
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}">'
           f'<text {anchor} y="{int(size * 1.45)}" font-size="{size}" font-family="{html.escape(_families_css())}" '
           f'font-weight="{"bold" if bold else "normal"}" fill="rgb{tuple(colour)}">{html.escape(text)}</text></svg>')
    try:
        png = resvg_py.svg_to_bytes(svg_string=svg, font_files=list(_all_font_files(bold)), skip_system_fonts=True)
        picture = Image.open(io.BytesIO(bytes(png))).convert("RGBA")
    except Exception:                                  # resvg could not draw it: the caller falls back
        return None
    box = picture.getbbox()
    if not box:
        return None
    return picture.crop((box[0], 0, box[2], height))       # the text's own width, the full line height


def is_rtl_line(text):
    """
    Whether a line is written right to left (Urdu, Sindhi, Kashmiri, Arabic, Persian, Hebrew ...).

    Inputs:
        text (str): The line.

    Returns:
        bool: True for right-to-left lines.
    """
    return is_rtl(main_script(text))
