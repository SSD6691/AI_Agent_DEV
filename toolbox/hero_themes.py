"""
toolbox/hero_themes.py

The look of the web app when the assistant plays a superhero (and the logo of every role):
colours, fonts, a background pattern, a corner style, an emblem (logo), a browser-tab emoji and the
header's title and motto. Everything here is drawn in code as ORIGINAL artwork - no official
emblem, costume or logo of DC or Marvel is copied; heroes are recognised by their well-known colours
and generic symbols (a lightning bolt, a star, waves ...).

How it works
  - register() adds every hero from toolbox/personas.py to toolbox/role_themes.THEMES as "hero_<key>"
    (it runs when this module is imported). The normal look machinery then applies, INCLUDING the
    automatic contrast fixing: text, links, labels and button labels stay readable on every hero page.
  - pattern_uri(kind, colour) draws a small tile (stars, web lines, waves, circuit ...) as an SVG data
    URI; role_themes.css() lays it over the page background.
  - emblem_svg(hero_key) draws a hero's emblem (a round badge in the hero's colours with a white symbol);
    role_emblem_svg(theme_key) does the same for everyday roles (their emoji on their colours).

Main functions (never raise on odd input; unknown keys fall back to the assistant look):
  look_key(role, theme_key)      -> the page-look key for a role: "hero_batman" or the everyday theme key
  emblem_svg(hero_key, size)     -> SVG text of a hero emblem
  role_emblem_svg(theme_key, size) -> SVG text of an everyday role's emblem
  logo_svg(role, theme_key)      -> the emblem for whatever role is active
  logo_png(role, theme_key, size)-> the same as PNG bytes (heroes only; None for everyday roles)
  tab_icon(role, theme_key)      -> the browser-tab emoji
  header(role, theme_key)        -> {"title", "tagline", "hero": hero dict or None}
  pattern_uri(kind, colour)      -> "data:image/svg+xml;base64,..." background tile

Example:
  from toolbox import hero_themes
  hero_themes.look_key("Batman (DC superhero)", "superhero")     # "hero_batman"
"""

import base64
import html
import math

from toolbox import APP_NAME, avatar, personas, role_themes

EMBLEM_KINDS = ("sunburst", "moon", "star_laurel", "bolt", "trident", "ring", "circuit", "thunderbolt", "planet",
                "comet", "web", "core", "star", "storm", "crack", "claws", "crosshair", "mystic", "slashes",
                "starburst")
PATTERN_KINDS = ("night", "web", "stars", "rays", "bolts", "waves", "rings", "circuit", "storm", "dots", "mystic",
                 "claws")


# ---------------------------------------------------------------------------
# Registering the hero looks
# ---------------------------------------------------------------------------
def register():
    """
    Add every hero's look to role_themes.THEMES as "hero_<key>" (safe to call more than once).

    Inputs:
        None.

    Returns:
        list[str]: The registered look keys.
    """
    keys = []
    for data in personas.heroes():
        key = "hero_" + data["key"]
        role_themes.THEMES[key] = {
            "bg": data["bg"], "bg2": data["bg2"], "surface": data["surface"], "text": data["text"],
            "accent": data["accent"], "hero": tuple(data["hero"]), "heading": data["heading"], "body": data["body"],
            "dark": bool(data.get("dark")), "pattern": data["pattern"], "radius": data["radius"]}
        keys.append(key)
    return keys


def look_key(role, theme_key):
    """
    The page-look key for the active role.

    Inputs:
        role (str):      The role text.
        theme_key (str): The everyday theme key in use (avatar theme / the visitor's chosen look).

    Returns:
        str: "hero_<key>" for a superhero role, otherwise theme_key.
    """
    hero_key = personas.find_hero(role)
    return f"hero_{hero_key}" if hero_key and f"hero_{hero_key}" in role_themes.THEMES else theme_key


# ---------------------------------------------------------------------------
# Small drawing helpers
# ---------------------------------------------------------------------------
def _star_points(cx, cy, outer, inner, points=5, rotate=-90):
    """
    The corner points of a star polygon.

    Inputs:
        cx, cy (float):  Centre.
        outer (float):   Outer radius.
        inner (float):   Inner radius.
        points (int):    Number of points.
        rotate (float):  Rotation in degrees (-90 = a point at the top).

    Returns:
        str: "x,y x,y ..." for an SVG polygon.
    """
    corners = []
    for index in range(points * 2):
        radius = outer if index % 2 == 0 else inner
        angle = math.radians(rotate + index * 180 / points)
        corners.append(f"{cx + radius * math.cos(angle):.1f},{cy + radius * math.sin(angle):.1f}")
    return " ".join(corners)


def _symbol(kind):
    """
    The white symbol of an emblem, drawn on a 100 x 100 canvas.

    Inputs:
        kind (str): One of EMBLEM_KINDS.

    Returns:
        str: SVG elements (white shapes).
    """
    w = 'fill="#FFFFFF"'
    s = 'fill="none" stroke="#FFFFFF" stroke-linecap="round" stroke-linejoin="round"'
    if kind == "sunburst":
        rays = "".join(f'<polygon {w} points="{50 + 34 * math.cos(math.radians(a)):.1f},'
                       f'{50 + 34 * math.sin(math.radians(a)):.1f} {50 + 16 * math.cos(math.radians(a - 12)):.1f},'
                       f'{50 + 16 * math.sin(math.radians(a - 12)):.1f} {50 + 16 * math.cos(math.radians(a + 12)):.1f},'
                       f'{50 + 16 * math.sin(math.radians(a + 12)):.1f}"/>' for a in range(0, 360, 30))
        return rays + f'<circle cx="50" cy="50" r="14" {w}/>'
    if kind == "moon":
        return (f'<path {w} d="M58 22 A26 26 0 1 0 74 66 A20 20 0 1 1 58 22 Z"/>'
                f'<path {w} d="M22 82 V70 H30 V62 H36 V74 H44 V58 H52 V72 H60 V66 H68 V76 H78 V82 Z"/>')
    if kind == "star_laurel":
        leaves = "".join(f'<ellipse {w} cx="{50 + side * 30 * math.cos(math.radians(a)):.1f}" '
                         f'cy="{58 + 30 * math.sin(math.radians(a)):.1f}" rx="4" ry="8" '
                         f'transform="rotate({side * (a - 90):.0f} {50 + side * 30 * math.cos(math.radians(a)):.1f} '
                         f'{58 + 30 * math.sin(math.radians(a)):.1f})"/>'
                         for side in (-1, 1) for a in (20, 50, 80))
        return f'<polygon {w} points="{_star_points(50, 44, 22, 9)}"/>' + leaves
    if kind in ("bolt", "thunderbolt"):
        bolt = f'<polygon {w} points="56,14 30,54 47,54 40,86 70,42 52,42 62,14"/>'
        return bolt if kind == "bolt" else f'<circle cx="50" cy="50" r="38" {s} stroke-width="4"/>' + bolt
    if kind == "trident":
        return (f'<path {s} stroke-width="5" d="M50 20 V70 M34 26 V40 Q34 48 50 48 Q66 48 66 40 V26"/>'
                f'<path {s} stroke-width="4" d="M18 78 Q26 72 34 78 T50 78 T66 78 T82 78"/>')
    if kind == "ring":
        return f'<circle cx="50" cy="46" r="20" {s} stroke-width="9"/><rect x="40" y="70" width="20" height="10" {w}/>'
    if kind == "circuit":
        return (f'<path {s} stroke-width="4" d="M20 30 H44 V50 H80 M20 70 H56 V50 M44 50 V80"/>'
                + "".join(f'<circle cx="{x}" cy="{y}" r="5" {w}/>' for x, y in ((20, 30), (80, 50), (20, 70),
                                                                               (44, 80), (56, 50))))
    if kind == "planet":
        return (f'<circle cx="50" cy="50" r="18" {w}/>'
                f'<ellipse cx="50" cy="50" rx="36" ry="10" {s} stroke-width="4" transform="rotate(-20 50 50)"/>')
    if kind == "comet":
        return f'<polygon {w} points="18,22 70,52 62,60"/><circle cx="66" cy="60" r="14" {w}/>'
    if kind == "web":
        spokes = "".join(f'<line x1="50" y1="50" x2="{50 + 38 * math.cos(math.radians(a)):.1f}" '
                         f'y2="{50 + 38 * math.sin(math.radians(a)):.1f}" {s} stroke-width="2.5"/>'
                         for a in range(0, 360, 45))
        rings = "".join(f'<polygon {s} stroke-width="2.5" points="' + " ".join(
            f"{50 + r * math.cos(math.radians(a)):.1f},{50 + r * math.sin(math.radians(a)):.1f}"
            for a in range(0, 360, 45)) + '"/>' for r in (12, 24, 36))
        return spokes + rings
    if kind == "core":
        bars = "".join(f'<rect x="47" y="14" width="6" height="10" {w} transform="rotate({a} 50 50)"/>'
                       for a in range(0, 360, 45))
        return bars + f'<circle cx="50" cy="50" r="22" {s} stroke-width="5"/><circle cx="50" cy="50" r="10" {w}/>'
    if kind == "star":
        return f'<polygon {w} points="{_star_points(50, 52, 34, 14)}"/>'
    if kind == "storm":
        return (f'<path {w} d="M26 52 A12 12 0 0 1 30 30 A16 16 0 0 1 60 26 A12 12 0 0 1 76 50 Z"/>'
                f'<polygon {w} points="52,54 40,74 50,74 44,90 64,66 54,66 60,54"/>')
    if kind == "crack":
        return (f'<path {s} stroke-width="5" d="M50 14 L44 34 L58 44 L42 58 L54 70 L48 88 '
                f'M44 34 L26 30 M58 44 L78 40 M42 58 L22 66 M54 70 L74 78"/>')
    if kind == "claws":
        return "".join(f'<path {s} stroke-width="6" d="M{x} 20 Q{x + 8} 50 {x} 82"/>' for x in (32, 48, 64))
    if kind == "crosshair":
        return (f'<circle cx="50" cy="50" r="26" {s} stroke-width="5"/><circle cx="50" cy="50" r="5" {w}/>'
                f'<path {s} stroke-width="5" d="M50 12 V30 M50 70 V88 M12 50 H30 M70 50 H88"/>')
    if kind == "mystic":
        return (f'<circle cx="50" cy="50" r="34" {s} stroke-width="3"/><circle cx="50" cy="50" r="24" {s} '
                f'stroke-width="3"/><rect x="33" y="33" width="34" height="34" {s} stroke-width="3"/>'
                f'<rect x="33" y="33" width="34" height="34" {s} stroke-width="3" transform="rotate(45 50 50)"/>')
    if kind == "slashes":
        return "".join(f'<path {s} stroke-width="7" d="M{x} 22 L{x + 24} 78"/>' for x in (22, 38, 54))
    if kind == "starburst":
        return f'<polygon {w} points="{_star_points(50, 50, 38, 16, points=8, rotate=-90)}"/>'
    return f'<circle cx="50" cy="50" r="20" {w}/>'


def _badge(colours, inner, size, label):
    """
    A round badge: a gradient circle in the given colours with shapes on top.

    Inputs:
        colours (tuple[str, str]): Gradient start and end colours.
        inner (str):               SVG elements drawn on top (100 x 100 canvas).
        size (int):                Width and height in pixels.
        label (str):               Accessible name (escaped here).

    Returns:
        str: SVG text.
    """
    first, second = colours
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{int(size)}" height="{int(size)}" viewBox="0 0 100 100" '
            f'role="img" aria-label="{html.escape(label)}"><defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1">'
            f'<stop offset="0" stop-color="{first}"/><stop offset="1" stop-color="{second}"/></linearGradient></defs>'
            f'<circle cx="50" cy="50" r="48" fill="url(#g)"/><circle cx="50" cy="50" r="45" fill="none" '
            f'stroke="#FFFFFF" stroke-opacity="0.35" stroke-width="2"/>{inner}</svg>')


# ---------------------------------------------------------------------------
# Emblems, logos, header
# ---------------------------------------------------------------------------
def emblem_svg(hero_key, size=96):
    """
    A hero's emblem: an original round badge in the hero's colours with a white symbol.

    Inputs:
        hero_key (str): The hero key, e.g. "batman".
        size (int):     Width and height in pixels.

    Returns:
        str: SVG text (a neutral badge for unknown keys).
    """
    data = personas.hero(hero_key)
    if not data:
        return _badge(("#4F46E5", "#7C3AED"), _symbol(""), size, APP_NAME)
    return _badge((data["hero"][0], data["hero"][-1]), _symbol(data["emblem"]), size, f"{data['name']} emblem")


def role_emblem_svg(theme_key, size=96):
    """
    An everyday role's emblem: its emoji on a badge in the role's colours.

    Inputs:
        theme_key (str): An avatar theme key (e.g. "chef").
        size (int):      Width and height in pixels.

    Returns:
        str: SVG text.
    """
    if theme_key == "rishi":                            # the Rishi: the Vedic emblem (OM in a lotus)
        try:
            from toolbox import vedic_theme
            return vedic_theme.emblem_svg(size)
        except Exception:
            pass
    theme = avatar.THEMES.get(theme_key, avatar.THEMES["assistant"])
    look = role_themes.get_theme(theme_key)
    emoji = html.escape(theme.get("emoji", "🤖"))
    inner = f'<text x="50" y="66" font-size="46" text-anchor="middle">{emoji}</text>'
    return _badge((look["hero"][0], look["hero"][-1]), inner, size, f"{theme.get('label', 'Assistant')} emblem")


def logo_svg(role, theme_key, size=96):
    """
    The emblem for the active role (hero emblem, or the everyday role's emblem).

    Inputs:
        role (str):      The role text.
        theme_key (str): The everyday theme key in use.
        size (int):      Width and height in pixels.

    Returns:
        str: SVG text.
    """
    hero_key = personas.find_hero(role)
    return emblem_svg(hero_key, size) if hero_key else role_emblem_svg(theme_key, size)


def logo_png(role, theme_key, size=128):
    """
    The active role's emblem as PNG (for documents). Hero emblems are pure shapes and draw everywhere;
    everyday emblems use an emoji, which PNG drawing cannot show, so they return None.

    Inputs:
        role (str):      The role text.
        theme_key (str): The everyday theme key in use.
        size (int):      Width and height in pixels.

    Returns:
        bytes | None: PNG bytes, or None (everyday role, or PNG drawing not available).
    """
    hero_key = personas.find_hero(role)
    if not hero_key:
        return None
    try:
        return avatar.avatar_png(emblem_svg(hero_key, size), size=size)
    except Exception:
        return None


def tab_icon(role, theme_key):
    """
    The browser-tab emoji for the active role.

    Inputs:
        role (str):      The role text.
        theme_key (str): The everyday theme key in use.

    Returns:
        str: An emoji.
    """
    data = personas.hero(personas.find_hero(role))
    if data:
        return data["emoji"]
    return avatar.THEMES.get(theme_key, avatar.THEMES["assistant"]).get("emoji", "🤖")


def header(role, theme_key):
    """
    What the page header shows for the active role.

    Inputs:
        role (str):      The role text.
        theme_key (str): The everyday theme key in use.

    Returns:
        dict: {"title": str, "tagline": str | None, "hero": hero dict or None}
    """
    data = personas.hero(personas.find_hero(role))
    if data:
        return {"title": data["name"], "tagline": data["tagline"], "hero": data}
    label = avatar.THEMES.get(theme_key, avatar.THEMES["assistant"]).get("label", "Assistant")
    return {"title": label, "tagline": None, "hero": None}


# ---------------------------------------------------------------------------
# Background patterns
# ---------------------------------------------------------------------------
def pattern_uri(kind, colour, opacity=0.12):
    """
    A small repeating background tile as an SVG data URI.

    Inputs:
        kind (str):      One of PATTERN_KINDS.
        colour (str):    "#RRGGBB" of the lines and shapes.
        opacity (float): How strong the pattern is (0-1; keep it faint so text stays readable).

    Returns:
        str: "data:image/svg+xml;base64,..." ("" for unknown kinds).
    """
    c = colour if isinstance(colour, str) and colour.startswith("#") and len(colour) == 7 else "#888888"
    o = max(0.02, min(float(opacity), 0.3))
    fill = f'fill="{c}" fill-opacity="{o}"'
    line = f'fill="none" stroke="{c}" stroke-opacity="{o}" stroke-width="2"'
    size, body = 120, ""
    if kind == "night":
        body = "".join(f'<circle cx="{x}" cy="{y}" r="{r}" {fill}/>' for x, y, r in
                       ((12, 18, 1.6), (48, 8, 1.1), (90, 30, 1.8), (30, 62, 1.2), (70, 74, 1.5), (104, 96, 1.1),
                        (16, 104, 1.4), (58, 40, 0.9)))
    elif kind == "web":
        body = "".join(f'<line x1="60" y1="60" x2="{60 + 85 * math.cos(math.radians(a)):.0f}" '
                       f'y2="{60 + 85 * math.sin(math.radians(a)):.0f}" {line}/>' for a in range(0, 360, 45))
        body += "".join(f'<circle cx="60" cy="60" r="{r}" {line}/>' for r in (18, 36, 54))
    elif kind == "stars":
        body = "".join(f'<polygon points="{_star_points(x, y, 6, 2.5)}" {fill}/>' for x, y in
                       ((20, 22), (80, 40), (40, 90), (100, 100)))
    elif kind == "rays":
        body = "".join(f'<polygon points="{x},0 {x + 14},0 {x - 46},120 {x - 60},120" {fill}/>' for x in (40, 100, 160))
    elif kind == "bolts":
        body = f'<polyline points="10,10 40,40 25,40 55,75" {line}/><polyline points="70,50 100,80 85,80 115,112" {line}/>'
    elif kind == "waves":
        body = "".join(f'<path d="M0 {y} Q30 {y - 12} 60 {y} T120 {y}" {line}/>' for y in (30, 70, 110))
    elif kind == "rings":
        body = "".join(f'<circle cx="{x}" cy="{y}" r="14" {line}/>' for x, y in ((30, 30), (90, 90)))
    elif kind == "circuit":
        body = (f'<path d="M0 30 H50 V80 H120 M30 120 V100 H90 V60" {line}/>'
                + "".join(f'<circle cx="{x}" cy="{y}" r="3" {fill}/>' for x, y in ((50, 30), (50, 80), (90, 60))))
    elif kind == "storm":
        body = "".join(f'<line x1="{x}" y1="0" x2="{x - 30}" y2="120" {line}/>' for x in (30, 70, 110, 150))
    elif kind == "dots":
        size = 40
        body = f'<circle cx="10" cy="10" r="2.2" {fill}/><circle cx="30" cy="30" r="2.2" {fill}/>'
    elif kind == "mystic":
        body = (f'<circle cx="60" cy="60" r="34" {line}/><rect x="36" y="36" width="48" height="48" {line} '
                f'transform="rotate(45 60 60)"/>')
    elif kind == "claws":
        body = "".join(f'<path d="M{x} 20 Q{x + 10} 60 {x} 100" {line}/>' for x in (40, 56, 72))
    else:
        return ""
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" '
           f'viewBox="0 0 {size} {size}">{body}</svg>')
    return "data:image/svg+xml;base64," + base64.b64encode(svg.encode("utf-8")).decode("ascii")


register()
