"""
toolbox/role_themes.py

Page looks that follow the role the assistant plays: background, colours, fonts and font size.
A chef gets warm oranges, a doctor calm greens, an astronaut a dark starry page, a programmer
an editor-like dark theme, a pirate sea blues, a Rishi a parchment page with a palm-leaf pattern ... (26 looks -
one for every avatar theme in toolbox/avatar.py, so the page and the avatar always match; the superhero looks
and the Vedic dusk look are added by toolbox/hero_themes.py and toolbox/vedic_theme.py).

How it works
  - THEMES holds a small palette per look (background, surface, text, accent, header gradient)
    plus a heading font and a readable body font (Google Fonts).
  - get_theme(key) "finalises" a palette: every colour that carries text is darkened or lightened
    (keeping its hue) until it meets WCAG contrast rules, so no look can become hard to read:
        body text on page and panels       >= 7.0  (AAA)
        muted text, links, chip text        >= 4.5  (AA)
        white text on buttons and header    >= 4.5  (AA)
  - css(key, font_size, mode) builds the <style> block that app.py adds with st.html.
    Streamlit's own theme (config.toml) cannot change while the app runs, so CSS is the only way
    to follow the role live; the CSS only recolours and never hides focus outlines.
  - mode "standard" keeps the normal look (only the font size applies); mode "role" = match the role.

Main functions:
  theme_keys()                              -> list of the 26 everyday keys (not hero_* / vedic_*)
  get_theme(key)                            -> finalised palette dict (unknown key -> "assistant")
  contrast_ratio(colour_a, colour_b)        -> float (1-21)
  check_theme(theme)                        -> list of contrast problems (empty = all good)
  css(key, font_size="medium", mode="role") -> "<style>...</style>"
  font_px(font_size)                        -> base font size in pixels

Example:
  from toolbox import role_themes
  st.html(role_themes.css("chef", font_size="large"))
"""

import re
from urllib.parse import quote_plus

FONT_SIZES = {"small": 14, "medium": 16, "large": 18, "x-large": 20}
MODES = ("role", "standard")
WHITE, BLACK = "#FFFFFF", "#000000"
TEXT_RATIO, AA_RATIO = 7.0, 4.5

# key: background, background2 (bottom of the page gradient), surface (sidebar/cards), text, accent,
#      hero (3 gradient stops behind white text), heading font, body font, dark (True = light text)
THEMES = {
    "assistant": {"bg": "#F5F7FF", "bg2": "#E8ECFF", "surface": "#FFFFFF", "text": "#1E1B4B", "accent": "#4F46E5",
                  "hero": ("#4338CA", "#6D28D9", "#BE185D"), "heading": "Poppins", "body": "Inter"},
    "teacher": {"bg": "#FFFBEB", "bg2": "#FEF3C7", "surface": "#FFFFFF", "text": "#3B2A08", "accent": "#1D4ED8",
                "hero": ("#1E3A8A", "#1D4ED8", "#B45309"), "heading": "Fredoka", "body": "Nunito"},
    "professor": {"bg": "#F7F5FF", "bg2": "#ECE7FB", "surface": "#FFFFFF", "text": "#231942", "accent": "#991B1B",
                  "hero": ("#3F3D56", "#5B21B6", "#991B1B"), "heading": "Playfair Display", "body": "Lora"},
    "pirate": {"bg": "#ECFEFF", "bg2": "#CFFAFE", "surface": "#FFFFFF", "text": "#082F49", "accent": "#7F1D1D",
               "hero": ("#0C4A6E", "#155E75", "#7F1D1D"), "heading": "Pirata One", "body": "Nunito"},
    "doctor": {"bg": "#F0FDF4", "bg2": "#DCFCE7", "surface": "#FFFFFF", "text": "#052E16", "accent": "#047857",
               "hero": ("#065F46", "#047857", "#0F766E"), "heading": "Nunito", "body": "Source Sans 3"},
    "nurse": {"bg": "#FDF2F8", "bg2": "#FCE7F3", "surface": "#FFFFFF", "text": "#3B0A24", "accent": "#BE123C",
              "hero": ("#9F1239", "#BE185D", "#0369A1"), "heading": "Quicksand", "body": "Nunito"},
    "chef": {"bg": "#FFF7ED", "bg2": "#FFEDD5", "surface": "#FFFFFF", "text": "#431407", "accent": "#C2410C",
             "hero": ("#9A3412", "#C2410C", "#B91C1C"), "heading": "Pacifico", "body": "Nunito"},
    "scientist": {"bg": "#F0F9FF", "bg2": "#E0F2FE", "surface": "#FFFFFF", "text": "#0C1E33", "accent": "#0369A1",
                  "hero": ("#0C4A6E", "#0369A1", "#4338CA"), "heading": "Space Grotesk", "body": "Inter"},
    "detective": {"bg": "#FBF7EE", "bg2": "#F1E6CC", "surface": "#FFFDF7", "text": "#2B1D0E", "accent": "#92400E",
                  "hero": ("#3F2A14", "#78350F", "#57534E"), "heading": "Special Elite", "body": "Lora"},
    "wizard": {"bg": "#F6F3FF", "bg2": "#E4DBFF", "surface": "#FFFFFF", "text": "#1E1038", "accent": "#6D28D9",
               "hero": ("#2E1065", "#5B21B6", "#7C3AED"), "heading": "Cinzel", "body": "Lora"},
    "astronaut": {"bg": "#0B1026", "bg2": "#1E1B4B", "surface": "#161B3D", "text": "#E5E7FF", "accent": "#C2410C",
                  "hero": ("#1E1B4B", "#312E81", "#9A3412"), "heading": "Orbitron", "body": "Exo 2", "dark": True},
    "lawyer": {"bg": "#F8FAFC", "bg2": "#E5E7EB", "surface": "#FFFFFF", "text": "#0F172A", "accent": "#1D4ED8",
               "hero": ("#111827", "#1E3A8A", "#374151"), "heading": "Libre Baskerville", "body": "Source Sans 3"},
    "artist": {"bg": "#FFF5FB", "bg2": "#FAE8FF", "surface": "#FFFFFF", "text": "#2A0E2E", "accent": "#0F766E",
               "hero": ("#86198F", "#BE185D", "#0F766E"), "heading": "Caveat", "body": "Nunito"},
    "musician": {"bg": "#FAF5FF", "bg2": "#F3E8FF", "surface": "#FFFFFF", "text": "#1F1235", "accent": "#BE185D",
                 "hero": ("#1F2937", "#6B21A8", "#BE185D"), "heading": "Righteous", "body": "Nunito"},
    "coach": {"bg": "#F0FDF4", "bg2": "#DCFCE7", "surface": "#FFFFFF", "text": "#0A2A14", "accent": "#B91C1C",
              "hero": ("#14532D", "#B91C1C", "#1D4ED8"), "heading": "Bebas Neue", "body": "Roboto"},
    "programmer": {"bg": "#0D1117", "bg2": "#161B22", "surface": "#161B22", "text": "#E6EDF3", "accent": "#1F6FEB",
                   "hero": ("#0D1117", "#1F2937", "#1E3A8A"), "heading": "JetBrains Mono", "body": "Inter",
                   "dark": True},
    "accountant": {"bg": "#F0FDF9", "bg2": "#D1FAE5", "surface": "#FFFFFF", "text": "#022C22", "accent": "#065F46",
                   "hero": ("#064E3B", "#065F46", "#334155"), "heading": "IBM Plex Sans", "body": "IBM Plex Sans"},
    "king": {"bg": "#FEFCE8", "bg2": "#FEF9C3", "surface": "#FFFFFF", "text": "#2E1065", "accent": "#6D28D9",
             "hero": ("#4C1D95", "#6D28D9", "#92400E"), "heading": "Cinzel", "body": "Lora"},
    "queen": {"bg": "#FDF2F8", "bg2": "#FCE7F3", "surface": "#FFFFFF", "text": "#3B0726", "accent": "#BE185D",
              "hero": ("#831843", "#BE185D", "#92400E"), "heading": "Cinzel", "body": "Lora"},
    "ninja": {"bg": "#F4F4F5", "bg2": "#E4E4E7", "surface": "#FFFFFF", "text": "#09090B", "accent": "#B91C1C",
              "hero": ("#09090B", "#27272A", "#991B1B"), "heading": "Kanit", "body": "Inter"},
    "superhero": {"bg": "#EFF6FF", "bg2": "#DBEAFE", "surface": "#FFFFFF", "text": "#0B1B3F", "accent": "#B91C1C",
                  "hero": ("#1E3A8A", "#1D4ED8", "#B91C1C"), "heading": "Bangers", "body": "Roboto"},
    "farmer": {"bg": "#F7FEE7", "bg2": "#ECFCCB", "surface": "#FFFFFF", "text": "#1A2E05", "accent": "#3F6212",
               "hero": ("#365314", "#4D7C0F", "#92400E"), "heading": "Bitter", "body": "Nunito"},
    "writer": {"bg": "#FDFBF7", "bg2": "#F5EFE3", "surface": "#FFFFFF", "text": "#2A2118", "accent": "#92400E",
               "hero": ("#44403C", "#78350F", "#6B21A8"), "heading": "Merriweather", "body": "Merriweather"},
    "santa": {"bg": "#FEF2F2", "bg2": "#FEE2E2", "surface": "#FFFFFF", "text": "#3A0909", "accent": "#B91C1C",
              "hero": ("#991B1B", "#B91C1C", "#166534"), "heading": "Mountains of Christmas", "body": "Nunito"},
    "student": {"bg": "#F0F9FF", "bg2": "#E0F2FE", "surface": "#FFFFFF", "text": "#0B2545", "accent": "#1D4ED8",
                "hero": ("#1E40AF", "#2563EB", "#C2410C"), "heading": "Fredoka", "body": "Nunito"},
    # the Vedic dawn look ("Prabhata"): parchment, saffron and turmeric, a faint palm-leaf manuscript pattern
    "rishi": {"bg": "#FBF3E4", "bg2": "#F3E2C3", "surface": "#FFFBF2", "text": "#2B1A0E", "accent": "#B4530A",
              "hero": ("#6B1E1E", "#B4530A", "#A16207"), "heading": "Tiro Devanagari Sanskrit", "body": "Noto Sans",
              "pattern": "palm_leaf", "radius": "round"},
}
_HEX = re.compile(r"^#[0-9A-Fa-f]{6}$")


# ---------------------------------------------------------------------------
# Colour maths (WCAG 2.x)
# ---------------------------------------------------------------------------
def _rgb(colour):
    """
    Split "#RRGGBB" into red, green, blue (0-255).

    Inputs:
        colour (str): A hex colour.

    Returns:
        tuple[int, int, int]: The channels.

    Raises:
        ValueError: If the colour is not "#RRGGBB".
    """
    if not isinstance(colour, str) or not _HEX.match(colour):
        raise ValueError(f"Colours must look like #RRGGBB, got {colour!r}.")
    return tuple(int(colour[i:i + 2], 16) for i in (1, 3, 5))


def _hex(rgb):
    """
    Join red, green, blue back into "#RRGGBB".

    Inputs:
        rgb (tuple): Three numbers (rounded and clipped to 0-255).

    Returns:
        str: The hex colour.
    """
    return "#" + "".join(f"{max(0, min(255, round(c))):02X}" for c in rgb)


def mix(colour, other, share):
    """
    Blend two colours.

    Inputs:
        colour (str): The first colour.
        other (str):  The second colour.
        share (float): How much of `other` (0 = colour, 1 = other).

    Returns:
        str: The blended colour.
    """
    a, b = _rgb(colour), _rgb(other)
    return _hex(tuple(x + (y - x) * share for x, y in zip(a, b)))


def luminance(colour):
    """
    WCAG relative luminance of a colour.

    Inputs:
        colour (str): "#RRGGBB".

    Returns:
        float: 0 (black) to 1 (white).
    """
    def channel(value):
        """
        Linearise one sRGB channel.

        Inputs:
            value (int): 0-255.

        Returns:
            float: Linear value.
        """
        c = value / 255
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

    r, g, b = (channel(v) for v in _rgb(colour))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast_ratio(colour_a, colour_b):
    """
    WCAG contrast ratio between two colours.

    Inputs:
        colour_a (str): "#RRGGBB".
        colour_b (str): "#RRGGBB".

    Returns:
        float: 1 (no contrast) to 21 (black on white).
    """
    high, low = sorted((luminance(colour_a), luminance(colour_b)), reverse=True)
    return (high + 0.05) / (low + 0.05)


def ensure_contrast(colour, backgrounds, ratio):
    """
    Darken or lighten a colour (keeping its hue as far as possible) until it has enough contrast
    with every background.

    Inputs:
        colour (str):            The colour to adjust.
        backgrounds (list[str]): The colours it must stand out from.
        ratio (float):           The minimum contrast ratio.

    Returns:
        str: The (possibly adjusted) colour.
    """
    if all(contrast_ratio(colour, bg) >= ratio for bg in backgrounds):
        return colour
    darkest = min(luminance(bg) for bg in backgrounds)
    target = BLACK if darkest > 0.18 else WHITE           # move away from the backgrounds
    for step in range(1, 41):
        candidate = mix(colour, target, step / 40)
        if all(contrast_ratio(candidate, bg) >= ratio for bg in backgrounds):
            return candidate
    return target


# ---------------------------------------------------------------------------
# Themes
# ---------------------------------------------------------------------------
def theme_keys():
    """
    The names of all looks (the same keys as toolbox/avatar.THEMES).

    Inputs:
        None.

    Returns:
        list[str]: The keys.
    """
    return [key for key in THEMES if not key.startswith(("hero_", "vedic_", "tool_"))]


def get_theme(key):
    """
    A look with all colours finalised for readable contrast.

    Inputs:
        key (str): A theme key; unknown keys give the "assistant" look.

    Returns:
        dict: {"key", "dark", "bg", "bg2", "surface", "text", "muted", "heading_text", "accent",
               "accent_hover", "link", "chip_bg", "chip_text", "border", "hero" (3 colours),
               "heading_font", "body_font"}
    """
    if isinstance(key, str) and key.startswith("vedic_") and key not in THEMES:
        try:                                            # the Vedic dusk look lives in toolbox/vedic_theme.py
            from toolbox import vedic_theme
            vedic_theme.register()
        except Exception:
            pass
    if isinstance(key, str) and key.startswith("tool_") and key not in THEMES:
        try:                                            # the tool pages' looks live in toolbox/page_themes.py
            from toolbox import page_themes
            page_themes.register()
        except Exception:
            pass
    if isinstance(key, str) and key.startswith("hero_") and key not in THEMES:
        try:                                            # superhero looks live in toolbox/hero_themes.py
            from toolbox import hero_themes
            hero_themes.register()
        except Exception:
            pass
    key = key if key in THEMES else "assistant"
    raw = THEMES[key]
    dark = bool(raw.get("dark"))
    bg, bg2, surface = raw["bg"], raw["bg2"], raw["surface"]
    panels = [bg, bg2, surface]
    text = ensure_contrast(raw["text"], panels, TEXT_RATIO)
    muted = ensure_contrast(mix(text, bg, 0.35), panels, AA_RATIO)
    accent = ensure_contrast(raw["accent"], [WHITE], AA_RATIO)          # white labels on buttons
    link = ensure_contrast(raw["accent"], panels, AA_RATIO)
    chip_bg = mix(raw["accent"], surface, 0.86)
    chip_text = ensure_contrast(raw["accent"], [chip_bg], AA_RATIO)
    hero = tuple(ensure_contrast(stop, [WHITE], AA_RATIO) for stop in raw["hero"])
    return {"key": key, "dark": dark, "bg": bg, "bg2": bg2, "surface": surface, "text": text, "muted": muted,
            "heading_text": ensure_contrast(raw["hero"][0] if not dark else text, panels, AA_RATIO),
            "accent": accent, "accent_hover": mix(accent, BLACK if not dark else WHITE, 0.15), "link": link,
            "chip_bg": chip_bg, "chip_text": chip_text, "border": mix(raw["accent"], surface, 0.7), "hero": hero,
            "heading_font": raw["heading"], "body_font": raw["body"],
            "pattern": raw.get("pattern"), "radius": raw.get("radius")}


def check_theme(theme):
    """
    List every contrast rule a finalised look breaks.

    Inputs:
        theme (dict): A get_theme() result.

    Returns:
        list[str]: Problems such as "text on bg 5.2 < 7.0" (empty = all good).
    """
    problems = []
    pairs = [("text", "bg", TEXT_RATIO), ("text", "bg2", TEXT_RATIO), ("text", "surface", TEXT_RATIO),
             ("muted", "bg", AA_RATIO), ("muted", "surface", AA_RATIO), ("link", "bg", AA_RATIO),
             ("link", "surface", AA_RATIO), ("heading_text", "bg", AA_RATIO), ("chip_text", "chip_bg", AA_RATIO)]
    for fore, back, ratio in pairs:
        value = contrast_ratio(theme[fore], theme[back])
        if value < ratio:
            problems.append(f"{fore} on {back} {value:.2f} < {ratio}")
    if contrast_ratio(WHITE, theme["accent"]) < AA_RATIO:
        problems.append("white on accent below 4.5")
    for index, stop in enumerate(theme["hero"]):
        if contrast_ratio(WHITE, stop) < AA_RATIO:
            problems.append(f"white on hero stop {index} below 4.5")
    return problems


def font_px(font_size):
    """
    The base font size in pixels for a size name.

    Inputs:
        font_size (str): "small", "medium", "large" or "x-large" (anything else = medium).

    Returns:
        int: 14, 16, 18 or 20.
    """
    return FONT_SIZES.get(font_size, FONT_SIZES["medium"])


def _font_stack(name, fallback):
    """
    A CSS font-family value with safe fallbacks.

    Inputs:
        name (str):     The Google font.
        fallback (str): "sans-serif", "serif", "monospace" or "cursive".

    Returns:
        str: E.g. "'Nunito', system-ui, sans-serif".
    """
    return f"'{name}', system-ui, {fallback}" if fallback == "sans-serif" else f"'{name}', {fallback}"


def _fallback(name):
    """
    The generic family that best matches a font (used if Google Fonts cannot load).

    Inputs:
        name (str): The font name.

    Returns:
        str: The generic family.
    """
    if name in ("Lora", "Merriweather", "Playfair Display", "Libre Baskerville", "Bitter", "Cinzel",
                "Tiro Devanagari Sanskrit", "Cormorant Garamond"):
        return "serif"
    if name in ("JetBrains Mono", "Special Elite", "Share Tech Mono", "Roboto Mono"):
        return "monospace"
    if name in ("Caveat", "Pacifico", "Mountains of Christmas"):
        return "cursive"
    return "sans-serif"


def _google_fonts_url(fonts):
    """
    One Google Fonts stylesheet address for the fonts a look uses.

    Inputs:
        fonts (list[str]): Font names.

    Returns:
        str: The https://fonts.googleapis.com/css2?... address.
    """
    families = "&".join(f"family={quote_plus(name)}:wght@400;600;700" if name not in
                        ("Pirata One", "Special Elite", "Pacifico", "Bangers", "Bebas Neue", "Righteous",
                         "Mountains of Christmas", "Russo One", "Audiowide", "Tiro Devanagari Sanskrit",
                         "Share Tech Mono", "Archivo Black")          # fonts with one weight only
                        else f"family={quote_plus(name)}"
                        for name in dict.fromkeys(fonts))
    return f"https://fonts.googleapis.com/css2?{families}&display=swap"


def css(key, font_size="medium", mode="role"):
    """
    The <style> block for the web app (added with st.html).

    Inputs:
        key (str):       The look (theme key); unknown = "assistant".
        font_size (str): "small", "medium", "large" or "x-large".
        mode (str):      "role" = match the role; "standard" = normal look, only the font size changes.

    Returns:
        str: "<style>...</style>".
    """
    size = font_px(font_size)
    base = f"html {{font-size: {size}px;}}\n"
    if mode != "role":
        return f"<style>\n{base}</style>"
    t = get_theme(key)
    heading = _font_stack(t["heading_font"], _fallback(t["heading_font"]))
    body = _font_stack(t["body_font"], _fallback(t["body_font"]))
    h1, h2, h3 = t["hero"]
    shadow = mix(t["accent"], WHITE if t["dark"] else BLACK, 0.1)
    pattern = ""
    if t.get("pattern"):                               # hero and Vedic looks: a faint original pattern on the page
        try:
            from toolbox import hero_themes, vedic_theme
            maker = vedic_theme.pattern_uri if t["pattern"] in vedic_theme.PATTERN_KINDS else hero_themes.pattern_uri
            uri = maker(t["pattern"], WHITE if t["dark"] else t["accent"], 0.10 if t["dark"] else 0.09)
            pattern = f'url("{uri}") repeat, ' if uri else ""
        except Exception:
            pattern = ""
    corners = {"sharp": "4px", "round": "18px"}.get(t.get("radius") or "", "")
    rules = f"""@import url('{_google_fonts_url([t["heading_font"], t["body_font"]])}');
{base}:root {{--a5-bg:{t["bg"]}; --a5-surface:{t["surface"]}; --a5-text:{t["text"]}; --a5-muted:{t["muted"]};
  --a5-accent:{t["accent"]}; --a5-link:{t["link"]}; --a5-border:{t["border"]};}}
[data-testid="stApp"] {{background: {pattern}linear-gradient(180deg, {t["bg"]} 0%, {t["bg2"]} 100%) fixed; color: {t["text"]};}}
[data-testid="stHeader"] {{background: transparent;}}
[data-testid="stBottom"] > div, [data-testid="stBottomBlockContainer"] {{background: transparent;}}
[data-testid="stSidebar"] {{background: {t["surface"]}; border-right: 1px solid {t["border"]};}}
[data-testid="stApp"] [data-testid="stMarkdownContainer"], [data-testid="stApp"] [data-testid="stWidgetLabel"],
[data-testid="stApp"] [data-testid="stExpander"] summary, [data-testid="stApp"] label,
[data-testid="stApp"] [data-testid="stChatMessage"] {{color: {t["text"]}; font-family: {body};}}
[data-testid="stApp"] p, [data-testid="stApp"] li {{font-family: {body};}}
[data-testid="stApp"] button [data-testid="stMarkdownContainer"], [data-testid="stApp"] button p,
[data-testid="stApp"] [data-testid="stAlert"] [data-testid="stMarkdownContainer"],
[data-testid="stApp"] [data-testid="stAlert"] p {{color: inherit;}}
[data-testid="stApp"] [data-testid="stCaptionContainer"] {{color: {t["muted"]};}}
[data-testid="stApp"] h1, [data-testid="stApp"] h2, [data-testid="stApp"] h3, [data-testid="stApp"] h4
  {{font-family: {heading}; color: {t["heading_text"]};}}
[data-testid="stApp"] a {{color: {t["link"]};}}
[data-testid="stChatMessage"] {{background: {t["surface"]}; border: 1px solid {t["border"]}; border-radius: 16px;}}
[data-testid="stBaseButton-primary"], [data-testid="stBaseButton-primaryFormSubmit"]
  {{background: {t["accent"]}; border-color: {t["accent"]}; color: {WHITE};}}
[data-testid="stBaseButton-primary"]:hover, [data-testid="stBaseButton-primaryFormSubmit"]:hover
  {{background: {t["accent_hover"]}; border-color: {t["accent_hover"]}; color: {WHITE};}}
[data-testid="stBaseButton-primary"] p, [data-testid="stBaseButton-primaryFormSubmit"] p {{color: {WHITE};}}
[data-testid="stBaseButton-secondary"], [data-testid="stBaseButton-secondaryFormSubmit"]
  {{background: {t["surface"]}; border-color: {t["border"]}; color: {t["text"]};}}
[data-testid="stBaseButton-secondary"]:hover, [data-testid="stBaseButton-secondaryFormSubmit"]:hover
  {{border-color: {t["link"]}; color: {t["link"]};}}
[data-testid="stApp"] button[data-testid="stBaseButton-segmented_control"],
[data-testid="stApp"] button[data-variant="segmented_control"]
  {{background: {t["surface"]}; border-color: {t["border"]}; color: {t["text"]};}}
[data-testid="stApp"] button[data-testid="stBaseButton-segmented_controlActive"],
[data-testid="stApp"] button[data-variant="segmented_control"][aria-checked="true"]
  {{background: {t["accent"]}; border-color: {t["accent"]}; color: {WHITE};}}
[data-testid="stChatInput"], [data-testid="stChatInput"] > div
  {{background: {t["surface"]}; border-color: {t["border"]};}}
[data-testid="stChatInputTextArea"] {{color: {t["text"]}; caret-color: {t["text"]};}}
[data-testid="stChatInputTextArea"]::placeholder {{color: {t["muted"]};}}
[data-testid="stTextArea"] textarea, [data-testid="stTextInput"] input, [data-testid="stNumberInput"] input,
[data-baseweb="textarea"], [data-baseweb="input"], [data-baseweb="base-input"], [data-baseweb="select"] > div
  {{background: {t["surface"]}; color: {t["text"]}; border-color: {t["border"]};}}
[data-testid="stTextArea"] textarea::placeholder, [data-testid="stTextInput"] input::placeholder
  {{color: {t["muted"]}; opacity: 1;}}
.hero {{background: linear-gradient(120deg, {h1} 0%, {h2} 55%, {h3} 100%);
  box-shadow: 0 12px 30px {shadow}55;}}
.hero h1 {{font-family: {heading}; color: {WHITE};}}
.hero .sub, .hero .pill {{color: {WHITE};}}
.chip {{background: {t["chip_bg"]}; color: {t["chip_text"]}; border-color: {t["border"]};}}
.welcome {{background: {t["surface"]}; border-color: {t["border"]}; color: {t["text"]};}}
"""
    if corners:                                        # superhero looks: sharp or rounded cards and buttons
        rules += (f".hero, .welcome, [data-testid=\"stChatMessage\"], [data-testid=\"stBaseButton-primary\"], "
                  f"[data-testid=\"stBaseButton-secondary\"] {{border-radius: {corners};}}\n")
    return f"<style>\n{rules}</style>"
