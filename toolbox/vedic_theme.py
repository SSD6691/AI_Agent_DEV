"""
toolbox/vedic_theme.py

The Vedic look of the Anuvāda (translation) page and of the Rishi role - original designs only.

What happens in this file:
  - Two looks (page palettes in toolbox/role_themes.py):
        "rishi"        Prabhāta (dawn): parchment page, ink-brown text, deep saffron accent, a header that runs
                       from maroon through saffron to turmeric gold, a faint palm-leaf manuscript pattern.
                       It is also the look of the Rishi avatar theme, so choosing the Rishi role in the chat
                       gives the chat page the same look.
        "vedic_night"  Sandhyā (dusk, the evening lamp): deep brown-black page, parchment text, glowing saffron
                       accent, a faint lotus pattern. Registered by register() like the superhero looks.
    Both go through role_themes' contrast checks (text >= 7:1, everything else >= 4.5:1).
  - Patterns (small repeating SVG tiles): palm_leaf (ruled manuscript lines with two binding holes),
    lotus (small eight-petal lotuses) and mandala (a geometric corner rosette).
  - The emblem: OM (ॐ) inside an eight-petal lotus badge - used as the sidebar logo and in the header.
  - The diya: a small oil lamp whose flame flickers while the page works (no movement for visitors who
    prefer reduced motion).
  - Mottos: well-known public-domain sayings with their source and meaning, one per day.
  - page_css(): extra styles for the Anuvāda page (manuscript-style double borders, the ॥ divider,
    Noto fonts for the Indian scripts, right-to-left text for Urdu, Kashmiri and Sindhi).

Respect: only cultural symbols (ॐ, lotus, diya, palm-leaf manuscripts) are used - no images of deities.
"""

import base64
import datetime
import html
import math

from toolbox import role_themes

LOOKS = {"dawn": "rishi", "dusk": "vedic_night"}
LOOK_LABELS = {"dawn": "🌅 Prabhāta (dawn)", "dusk": "🌇 Sandhyā (dusk)"}
PATTERN_KINDS = ("palm_leaf", "lotus", "mandala")
SAFFRON, MAROON, TURMERIC, PARCHMENT, INK = "#C2570C", "#6B1E1E", "#A16207", "#FBF3E4", "#2B1A0E"

DUSK = {"bg": "#1A0F0A", "bg2": "#2A1810", "surface": "#24150D", "text": "#F6E7C8", "accent": "#B4530A",
        "hero": ("#3B0F0F", "#7C2D12", "#8A5A00"), "heading": "Tiro Devanagari Sanskrit", "body": "Noto Sans",
        "dark": True, "pattern": "lotus", "radius": "round"}

MOTTOS = [
    {"text": "असतो मा सद्गमय", "iast": "asato mā sad gamaya", "meaning": "Lead me from the unreal to the real.",
     "source": "Bṛhadāraṇyaka Upaniṣad 1.3.28"},
    {"text": "सत्यमेव जयते", "iast": "satyam eva jayate", "meaning": "Truth alone triumphs.",
     "source": "Muṇḍaka Upaniṣad 3.1.6"},
    {"text": "वसुधैव कुटुम्बकम्", "iast": "vasudhaiva kuṭumbakam", "meaning": "The whole world is one family.",
     "source": "Mahā Upaniṣad 6.71"},
    {"text": "विद्या ददाति विनयम्", "iast": "vidyā dadāti vinayam", "meaning": "Knowledge gives humility.",
     "source": "Hitopadeśa"},
    {"text": "तमसो मा ज्योतिर्गमय", "iast": "tamaso mā jyotir gamaya", "meaning": "Lead me from darkness to light.",
     "source": "Bṛhadāraṇyaka Upaniṣad 1.3.28"},
]


def register():
    """
    Add the dusk look to role_themes.THEMES as "vedic_night" (safe to call more than once).

    Inputs:
        None.

    Returns:
        list[str]: The registered look keys.
    """
    role_themes.THEMES["vedic_night"] = dict(DUSK)
    return ["vedic_night"]


def look_for(time_of_day):
    """
    The look key for the time-of-day switch on the Anuvāda page.

    Inputs:
        time_of_day (str): "dawn" or "dusk" (anything else = dawn).

    Returns:
        str: "rishi" or "vedic_night".
    """
    register()
    return LOOKS.get(time_of_day, LOOKS["dawn"])


def motto(day=None):
    """
    The motto of the day (the list is walked through one day at a time).

    Inputs:
        day (datetime.date | None): The day; None = today.

    Returns:
        dict: {"text", "iast", "meaning", "source"}.
    """
    day = day or datetime.date.today()
    return MOTTOS[day.toordinal() % len(MOTTOS)]


def _petals(cx, cy, count, length, width, colour, opacity=1.0, rotate=0.0):
    """
    Lotus petals (pointed ellipses) around a centre.

    Inputs:
        cx, cy (float): The centre.
        count (int):    How many petals.
        length (float): Petal length.
        width (float):  Petal width.
        colour (str):   Fill colour.
        opacity (float): Fill opacity.
        rotate (float): Start angle in degrees.

    Returns:
        str: SVG markup.
    """
    out = []
    for index in range(count):
        angle = rotate + index * 360 / count
        out.append(f'<path d="M{cx},{cy} Q{cx + width},{cy - length / 2} {cx},{cy - length} '
                   f'Q{cx - width},{cy - length / 2} {cx},{cy} Z" fill="{colour}" fill-opacity="{opacity}" '
                   f'transform="rotate({angle:.1f} {cx} {cy})"/>')
    return "".join(out)


def emblem_svg(size=96, dark=False):
    """
    The Vedic emblem: OM (ॐ) inside an eight-petal lotus on a round saffron badge.

    Inputs:
        size (int):  Width and height in pixels.
        dark (bool): A deeper badge for the dusk look.

    Returns:
        str: SVG text (the ॐ is a text glyph; every modern system has a Devanagari font).
    """
    ring = "#7C2D12" if dark else MAROON
    inner = "#3B0F0F" if dark else "#7C2D12"
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100" width="{int(size)}" height="{int(size)}" '
            f'role="img" aria-label="Om in a lotus - emblem"><title>Om in a lotus</title>'
            f'<circle cx="50" cy="50" r="48" fill="{ring}"/><circle cx="50" cy="50" r="44" fill="none" '
            f'stroke="#FCD34D" stroke-width="1.5"/>'
            + _petals(50, 50, 8, 40, 11, "#F59E0B", 0.95)
            + _petals(50, 50, 8, 30, 8, "#FDBA74", 0.95, rotate=22.5)
            + f'<circle cx="50" cy="50" r="19" fill="{inner}"/>'
            f'<text x="50" y="58" font-size="24" text-anchor="middle" fill="#FDE68A" '
            f'font-family="\'Noto Sans Devanagari\', \'Nirmala UI\', \'Mangal\', sans-serif">ॐ</text></svg>')


def emblem_data_uri(size=96, dark=False):
    """
    The emblem as a data URI (for <img> tags).

    Inputs:
        size (int):  Pixels.
        dark (bool): Dusk colours.

    Returns:
        str: "data:image/svg+xml;base64,...".
    """
    return "data:image/svg+xml;base64," + base64.b64encode(emblem_svg(size, dark).encode("utf-8")).decode("ascii")


def diya_svg(size=56, animated=True):
    """
    A small oil lamp (diya) whose flame flickers while the page works.

    Inputs:
        size (int):      Pixels.
        animated (bool): Let the flame flicker (it stays still for visitors who prefer reduced motion).

    Returns:
        str: SVG text.
    """
    style = ("<style>.diya-flame{transform-box:fill-box;transform-origin:50% 100%;"
             "animation:diya 1.1s ease-in-out infinite alternate}"
             "@keyframes diya{0%{transform:scale(1,1) rotate(-2deg)}50%{transform:scale(.92,1.08) rotate(2deg)}"
             "100%{transform:scale(1.04,.95) rotate(-1deg)}}"
             "@media (prefers-reduced-motion: reduce){.diya-flame{animation:none}}</style>") if animated else ""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" width="{int(size)}" height="{int(size)}" '
            f'role="img" aria-label="A lit oil lamp (diya)"><title>Diya</title>{style}'
            '<ellipse cx="32" cy="34" rx="11" ry="5" fill="#FDE68A" fill-opacity="0.35"/>'
            '<path class="diya-flame" d="M32,14 C38,24 38,30 32,34 C26,30 26,24 32,14 Z" fill="#F59E0B"/>'
            '<path class="diya-flame" d="M32,22 C35,27 35,30 32,33 C29,30 29,27 32,22 Z" fill="#FEF3C7"/>'
            '<path d="M8,38 Q32,60 56,38 Q44,44 32,44 Q20,44 8,38 Z" fill="#B45309"/>'
            '<path d="M8,38 Q32,48 56,38" fill="none" stroke="#7C2D12" stroke-width="2"/>'
            '<path d="M50,36 L60,32" stroke="#7C2D12" stroke-width="3" stroke-linecap="round"/></svg>')


def pattern_uri(kind, colour, opacity=0.1):
    """
    A faint repeating background tile (an original drawing) as an SVG data URI.

    Inputs:
        kind (str):      "palm_leaf", "lotus" or "mandala".
        colour (str):    "#RRGGBB" for the lines and shapes.
        opacity (float): Strength (0.02-0.3; kept faint so text stays readable).

    Returns:
        str: "data:image/svg+xml;base64,..." ("" for unknown kinds).
    """
    c = colour if isinstance(colour, str) and colour.startswith("#") and len(colour) == 7 else "#888888"
    o = max(0.02, min(float(opacity), 0.3))
    line = f'fill="none" stroke="{c}" stroke-opacity="{o}" stroke-width="1.5"'
    fill = f'fill="{c}" fill-opacity="{o}"'
    if kind == "palm_leaf":                      # ruled lines of a palm-leaf manuscript, two binding holes
        size = (240, 64)
        body = "".join(f'<line x1="12" y1="{y}" x2="228" y2="{y}" {line}/>' for y in (12, 24, 36, 48))
        body += f'<circle cx="70" cy="30" r="4" {line}/><circle cx="170" cy="30" r="4" {line}/>'
    elif kind == "lotus":                        # small lotuses
        size = (120, 120)
        body = _petals(30, 34, 8, 16, 5, c, o) + _petals(90, 94, 8, 16, 5, c, o)
    elif kind == "mandala":                      # a geometric rosette
        size = (140, 140)
        body = "".join(f'<circle cx="70" cy="70" r="{r}" {line}/>' for r in (14, 30, 46))
        body += "".join(f'<line x1="{70 + 14 * math.cos(math.radians(a)):.1f}" y1="{70 + 14 * math.sin(math.radians(a)):.1f}" '
                        f'x2="{70 + 46 * math.cos(math.radians(a)):.1f}" y2="{70 + 46 * math.sin(math.radians(a)):.1f}" '
                        f'{line}/>' for a in range(0, 360, 30))
        body += f'<circle cx="70" cy="70" r="4" {fill}/>'
    else:
        return ""
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{size[0]}" height="{size[1]}" '
           f'viewBox="0 0 {size[0]} {size[1]}">{body}</svg>')
    return "data:image/svg+xml;base64," + base64.b64encode(svg.encode("utf-8")).decode("ascii")


def header_html(dark=False, day=None):
    """
    The Anuvāda page header: emblem, title in Devanagari and Latin, and the motto of the day.

    Inputs:
        dark (bool):                 Dusk colours.
        day (datetime.date | None):  The day for the motto.

    Returns:
        str: HTML (only fixed text - nothing from users).
    """
    look = role_themes.get_theme(look_for("dusk" if dark else "dawn"))
    h1, h2, h3 = look["hero"]
    saying = motto(day)
    return (f'<div class="anuvada-hero" style="background:linear-gradient(120deg,{h1} 0%,{h2} 55%,{h3} 100%)">'
            f'<img src="{emblem_data_uri(72, dark)}" alt="Om in a lotus" width="72" height="72">'
            f'<div><div class="anuvada-title" lang="sa">॥ अनुवाद ॥ <span lang="en">Anuvāda</span></div>'
            f'<div class="anuvada-sub">Translate between the 22 Indian languages, English and the world\'s '
            f'languages</div>'
            f'<div class="anuvada-motto"><span lang="sa">{html.escape(saying["text"])}</span> · '
            f'<i>{html.escape(saying["iast"])}</i> — {html.escape(saying["meaning"])} '
            f'<span class="anuvada-source">({html.escape(saying["source"])})</span></div></div></div>')


def page_css(dark=False):
    """
    Extra styles for the Anuvāda page (on top of role_themes.css for the look).

    Inputs:
        dark (bool): Dusk colours.

    Returns:
        str: "<style>...</style>".
    """
    look = role_themes.get_theme(look_for("dusk" if dark else "dawn"))
    from toolbox.languages import fonts
    fonts_url = fonts.google_fonts_url(["devanagari", "bengali", "gurmukhi", "gujarati", "odia", "tamil", "telugu",
                                        "kannada", "malayalam", "ol_chiki", "meetei_mayek", "urdu", "sindhi"])
    border = look["border"]
    return f"""<style>
@import url('{fonts_url}');
.anuvada-hero {{display:flex; gap:1rem; align-items:center; border-radius:18px; padding:1rem 1.25rem;
  margin-bottom:.75rem; color:#FFFFFF; box-shadow:0 10px 26px rgba(0,0,0,.18);}}
.anuvada-hero img {{flex:0 0 auto;}}
.anuvada-title {{font-family:'Tiro Devanagari Sanskrit', serif; font-size:1.9rem; line-height:1.2; color:#FFFFFF;}}
.anuvada-title span {{font-size:1.2rem; opacity:.95;}}
.anuvada-sub, .anuvada-motto {{color:#FFFFFF; font-size:.95rem;}}
.anuvada-motto {{margin-top:.25rem;}}
.anuvada-source {{opacity:.9; font-size:.85rem;}}
.palm-card {{background:{look["surface"]}; color:{look["text"]}; border:3px double {border}; border-radius:14px;
  padding:.8rem 1rem; margin:.4rem 0;}}
.palm-card h4 {{margin:0 0 .35rem 0; color:{look["link"]}; font-family:'Tiro Devanagari Sanskrit', serif;}}
.palm-card .roman {{color:{look["muted"]}; font-style:italic; margin-top:.35rem;}}
.palm-card .engine {{color:{look["muted"]}; font-size:.8rem;}}
.indic-text {{font-size:1.25rem; line-height:1.75; white-space:pre-wrap; overflow-wrap:anywhere;}}
.indic-text[dir="rtl"] {{text-align:right;}}
.vedic-divider {{text-align:center; color:{look["link"]}; letter-spacing:.4rem; margin:.5rem 0;}}
.diya-wait {{display:flex; align-items:center; gap:.6rem; color:{look["text"]};}}
.letter-grid {{display:flex; flex-wrap:wrap; gap:.4rem;}}
.letter-cell {{background:{look["surface"]}; border:2px double {border}; border-radius:10px; min-width:4.2rem;
  padding:.35rem .4rem; text-align:center; color:{look["text"]};}}
.letter-cell .letter {{font-size:1.7rem; line-height:1.4;}}
.letter-cell .roman {{color:{look["muted"]}; font-size:.85rem;}}
.letter-cell .ipa {{color:{look["muted"]}; font-size:.75rem;}}
</style>"""
