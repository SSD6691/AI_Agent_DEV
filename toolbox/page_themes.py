"""
toolbox/page_themes.py

The themed backgrounds of the tool pages - original drawings only (no film pictures, names or logos):

    Calculator, one subject  its own look (original designs that only borrow a mood - no titles, logos,
                             characters or pictures from any film or series):
        Mathematics          "mind" - the mood of A Beautiful Mind: a dark chalkboard, chalk-white handwritten
                             equations scattered like notes on a window, a warm amber accent
        Physics              "cosmos" - the mood of The Theory of Everything: deep cosmic blue, a starfield with
                             chalk-style physics formulas, an elegant serif
        Chemistry            "lab" - the mood of Breaking Bad: sun-bleached desert sand and lab green, generic
                             element tiles and reaction equations, a heavy display font
        Computer science     "mirror" - the mood of Black Mirror: near-black glass with thin cracked-screen lines,
                             cold blue, code and binary
    Calculator, mixed or none a faint watermark of formulas behind the page (the visitor's own look):
        Mathematics          ∫, Σ, e^{iπ} + 1 = 0, a Taylor series, limits, the quadratic formula ...
        Physics              F = Gm₁m₂/r², Maxwell's laws, E = mc², V = IR, F = ma, de Broglie ...
        Chemistry            PV = nRT, 2H₂ + O₂ → 2H₂O, pH = −log[H⁺], ΔG = ΔH − TΔS, equilibria ...
        Computer science     O(n log n), binary, logic (A ∧ B) ∨ ¬C, T(n) = 2T(n/2) + n, f(x) = σ(Wx + b) ...
      A set of questions with several subjects mixes their formulas. The look itself stays the visitor's.
    Strong password          "matrix": green on black, a monospace font, falling code (katakana, digits, binary)
                             and a padlock emblem - cryptography.
    Roll dice                "inception": slate and gold, folding "dream levels" (nested, turning squares) with
                             probability formulas (Bayes, the binomial, the bell curve) and a spinning top.
    World clock              "interstellar": deep space, a starfield that twinkles, time-dilation formulas
                             (Δt′ = Δt / √(1 − v²/c²)) and a black hole with its glowing disk; the clock cards
                             get orbit rings.

What happens in this file:
  - register() adds the three looks to toolbox/role_themes.THEMES as "tool_matrix", "tool_inception" and
    "tool_interstellar" (the "tool_" prefix keeps them out of the avatar looks), so they get its contrast checks
    (text 7:1, everything else 4.5:1), fonts, buttons and text-size handling like every other look.
  - faint_colour(look, tint) picks the decoration colour: the strongest tint (up to 18 %) at which the page
    text keeps 7:1 and captions and links keep 4.5:1 where they cross the drawing.
  - The drawings are SVG tiles (formula_tile, rain_tile, levels_tile, star_tile) shown by layer_css() in a
    fixed layer behind the page that never catches clicks; animations (rain, twinkle, the spinning top) stop for
    visitors who prefer reduced motion.
  - theme_css(kind, font_size, mode) and calculator_css(subjects, look_key, mode) give the <style> blocks;
    banner_html(kind) the emblem and tagline at the top of a page. With the "Standard" page look nothing is
    drawn.
"""

import base64
import html
import math
import random

from toolbox import role_themes

KINDS = ("matrix", "inception", "interstellar")
SUBJECT_KINDS = {"math": "mind", "physics": "cosmos", "chemistry": "lab", "cs": "mirror"}
PALETTES = {
    "matrix": {"bg": "#020A05", "bg2": "#03140A", "surface": "#061A0E", "text": "#C9F7D2", "accent": "#0E7A35",
               "hero": ("#021A0B", "#04381A", "#0B5D2C"), "heading": "Share Tech Mono", "body": "Roboto Mono",
               "dark": True, "pattern": None, "radius": "sharp"},
    "inception": {"bg": "#0E1116", "bg2": "#1A1F29", "surface": "#161B24", "text": "#ECE7DA", "accent": "#8A5F10",
                  "hero": ("#1B2230", "#3A2F1A", "#6B4E16"), "heading": "Cinzel", "body": "Inter",
                  "dark": True, "pattern": None, "radius": "round"},
    "interstellar": {"bg": "#03040A", "bg2": "#0A0F24", "surface": "#0D1330", "text": "#E6ECFF", "accent": "#B4410C",
                     "hero": ("#05081A", "#1E1B4B", "#7C2D12"), "heading": "Orbitron", "body": "Exo 2",
                     "dark": True, "pattern": None, "radius": "round"},
}
PALETTES.update({
    "mind": {"bg": "#1D2A23", "bg2": "#24352C", "surface": "#22322A", "text": "#F2EEE2", "accent": "#A75A0E",
             "hero": ("#1D2A23", "#3A4A3E", "#7A5426"), "heading": "Caveat", "body": "Inter",
             "dark": True, "pattern": None, "radius": "round"},
    "cosmos": {"bg": "#0A0F2A", "bg2": "#141B44", "surface": "#121A40", "text": "#EAEEFF", "accent": "#A5491B",
               "hero": ("#0A0F2A", "#262B6B", "#6B3A1F"), "heading": "Cormorant Garamond", "body": "Inter",
               "dark": True, "pattern": None, "radius": "round"},
    "lab": {"bg": "#F4E8C4", "bg2": "#E8D6A0", "surface": "#FBF4DE", "text": "#1C2418", "accent": "#1F6B3A",
            "hero": ("#14532D", "#3F6212", "#8A5A06"), "heading": "Archivo Black", "body": "Inter",
            "dark": False, "pattern": None, "radius": "sharp"},
    "mirror": {"bg": "#07090D", "bg2": "#0F141C", "surface": "#111722", "text": "#E6EDF5", "accent": "#2459D6",
               "hero": ("#07090D", "#16233D", "#1E3A8A"), "heading": "Space Grotesk", "body": "Inter",
               "dark": True, "pattern": None, "radius": "sharp"},
})
TINTS = {"matrix": "#22C55E", "inception": "#D4A23A", "interstellar": "#93C5FD", "mind": "#FFFFFF",
         "cosmos": "#C7D2FE", "lab": "#166534", "mirror": "#60A5FA"}
CHALK_FONT = "'Caveat', 'Segoe Print', 'Comic Sans MS', cursive"
ELEMENTS = [("H", 1), ("C", 6), ("N", 7), ("O", 8), ("Na", 11), ("Mg", 12), ("Al", 13), ("Si", 14), ("P", 15),
            ("S", 16), ("Cl", 17), ("K", 19), ("Ca", 20), ("Fe", 26), ("Cu", 29), ("Zn", 30), ("Ag", 47),
            ("Au", 79)]
TAGLINES_SUBJECT = {"mind": "Mathematics – patterns everywhere, waiting to be found.",
                    "cosmos": "Physics – from the smallest particle to the whole universe.",
                    "lab": "Chemistry – the study of change.",
                    "cs": "Computer science – what the machines are really doing."}
TAGLINES = {"matrix": ("Strong password", "Cryptographically secure – made by your computer's secure random generator."),
            "inception": ("Roll dice", "Every roll is a fair dream within a dream – chance, measured."),
            "interstellar": ("World clock", "Time is relative – here is what it reads across the world.")}
SUBJECT_FORMULAS = {
    "math": ["∫₀^∞ e^(−x²) dx = √π/2", "e^(iπ) + 1 = 0", "Σ 1/n² = π²/6", "lim (1 + 1/n)ⁿ = e",
             "x = (−b ± √(b² − 4ac)) / 2a", "f(x) = Σ f⁽ⁿ⁾(a)(x−a)ⁿ/n!", "d/dx sin x = cos x", "a² + b² = c²",
             "det(A − λI) = 0", "∮ f(z) dz = 2πi Σ Res", "∇²φ = 0", "P(A∩B) = P(A)P(B|A)"],
    "physics": ["F = G m₁m₂ / r²", "E = mc²", "∇·E = ρ/ε₀", "∇×B = μ₀J + μ₀ε₀ ∂E/∂t", "V = IR", "F = ma",
                "λ = h / p", "v = u + at", "E = hf", "P = VI", "s = ut + ½at²", "Δx Δp ≥ ħ/2"],
    "chemistry": ["PV = nRT", "2H₂ + O₂ → 2H₂O", "pH = −log[H⁺]", "ΔG = ΔH − TΔS", "N₂ + 3H₂ ⇌ 2NH₃",
                  "K = [C]ᶜ[D]ᵈ / [A]ᵃ[B]ᵇ", "n = m / M", "E = E° − (RT/nF) ln Q", "CH₄ + 2O₂ → CO₂ + 2H₂O",
                  "c = n / V", "k = A e^(−Ea/RT)", "NaCl → Na⁺ + Cl⁻"],
    "cs": ["O(n log n)", "1011 0110₂", "(A ∧ B) ∨ ¬C", "T(n) = 2T(n/2) + n", "f(x) = σ(Wx + b)", "0xFF = 255",
           "H(X) = −Σ p log₂ p", "P ≟ NP", "for i in range(n):", "λx. x", "2¹⁰ = 1024", "A ⊕ B"],
}
DICE_FORMULAS = ["P(A|B) = P(B|A)P(A) / P(B)", "C(n,k) pᵏ(1−p)ⁿ⁻ᵏ", "E[X] = Σ x p(x)", "σ² = E[X²] − E[X]²",
                 "P(7) = 6/36", "φ(x) = e^(−x²/2) / √(2π)"]
TIME_FORMULAS = ["Δt′ = Δt / √(1 − v²/c²)", "E = mc²", "r_s = 2GM / c²", "ds² = −c²dt² + dx²",
                 "t = t₀ √(1 − 2GM/rc²)", "c = 299 792 458 m/s"]
MATH_FONT = "'Cambria Math', 'STIX Two Math', 'Latin Modern Math', 'Times New Roman', serif"


def register():
    """
    Add the three tool-page looks to role_themes.THEMES (safe to call more than once).

    Inputs:
        None.

    Returns:
        list[str]: The registered keys ("tool_matrix", "tool_inception", "tool_interstellar").
    """
    for kind, palette in PALETTES.items():
        role_themes.THEMES[look_key(kind)] = dict(palette)
    return [look_key(kind) for kind in PALETTES]


def look_key(kind):
    """
    The role_themes key of a tool page's look.

    Inputs:
        kind (str): "matrix", "inception" or "interstellar".

    Returns:
        str: E.g. "tool_matrix".
    """
    return f"tool_{kind}"


def look(kind):
    """
    The finished look (colours checked for contrast) of a tool page.

    Inputs:
        kind (str): "matrix", "inception" or "interstellar".

    Returns:
        dict: role_themes.get_theme() result.
    """
    register()
    return role_themes.get_theme(look_key(kind))


def faint_colour(theme, tint, max_share=0.18):
    """
    The colour for a background drawing: the page colour tinted, as strongly as allowed (up to max_share) while
    the page text keeps 7:1 and captions and links keep 4.5:1 against it.

    Inputs:
        theme (dict):      A role_themes.get_theme() result.
        tint (str):        "#RRGGBB" to tint with.
        max_share (float): The strongest tint tried (0-1).

    Returns:
        str: "#RRGGBB".
    """
    share = max_share
    while share > 0.02:
        colour = role_themes.mix(theme["bg"], tint, share)
        if (role_themes.contrast_ratio(theme["text"], colour) >= role_themes.TEXT_RATIO
                and min(role_themes.contrast_ratio(theme[k], colour) for k in ("muted", "link")) >= role_themes.AA_RATIO):
            return colour
        share -= 0.01
    return role_themes.mix(theme["bg"], tint, 0.02)


def _uri(svg):
    """An SVG text as a data URI. Inputs: svg (str). Returns: str."""
    return "data:image/svg+xml;base64," + base64.b64encode(svg.encode("utf-8")).decode("ascii")


# ---------------------------------------------------------------------------
# Tiles
# ---------------------------------------------------------------------------
def formula_tile(formulas, colour, width=720, height=460, size=22, font=None, spread=9):
    """
    Formulas scattered over a repeating tile (slightly turned, never overlapping).

    Inputs:
        formulas (list[str]): The formulas (Unicode text).
        colour (str):         Their colour.
        width, height (int):  The tile size.
        size (int):           The font size.
        font (str | None):    CSS font family (None = a maths font).
        spread (float):       The largest turn of a formula, in degrees.

    Returns:
        str: A data URI.
    """
    rows, columns = 4, 3
    rng = random.Random(len(formulas) * 31 + size)
    parts = []
    for index, formula in enumerate(formulas[:rows * columns]):
        row, column = divmod(index, columns)
        x = (column + 0.5) * width / columns + (40 if row % 2 else -40)
        y = (row + 0.6) * height / rows
        angle = rng.uniform(-spread, spread)
        parts.append(f'<text x="{x:.0f}" y="{y:.0f}" text-anchor="middle" font-size="{size}" '
                     f'transform="rotate({angle:.1f} {x:.0f} {y:.0f})">{html.escape(formula)}</text>')
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">'
           f'<g fill="{colour}" font-family="{html.escape(font or MATH_FONT, quote=True)}" font-style="italic">'
           + "".join(parts) + "</g></svg>")
    return _uri(svg)


def rain_tile(colour, head, width=480, height=640):
    """
    Falling code: columns of katakana, digits and binary, the last glyph of each column brighter.

    Inputs:
        colour (str):        The glyph colour.
        head (str):          The colour of each column's leading glyph.
        width, height (int): The tile size.

    Returns:
        str: A data URI.
    """
    rng = random.Random(7)
    glyphs = "ｱｲｳｴｵｶｷｸｹｺｻｼｽｾｿﾀﾁﾂﾃﾄ0123456789ABCDEF01"
    parts = []
    for column in range(width // 24):
        x = column * 24 + 12
        start = rng.randint(-200, 200)
        count = rng.randint(8, 22)
        for line in range(count):
            y = start + line * 26
            if 0 <= y <= height:
                fill = head if line == count - 1 else colour
                parts.append(f'<text x="{x}" y="{y}" fill="{fill}">{html.escape(rng.choice(glyphs))}</text>')
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">'
           f'<g font-family="\'MS Gothic\', \'Noto Sans JP\', monospace" font-size="20" text-anchor="middle">'
           + "".join(parts) + "</g></svg>")
    return _uri(svg)


def levels_tile(colour, formulas, width=760, height=520):
    """
    Folding "dream levels": nested squares, each turned a little more, with probability formulas between them.

    Inputs:
        colour (str):         The line and text colour.
        formulas (list[str]): Formulas written on the tile.
        width, height (int):  The tile size.

    Returns:
        str: A data URI.
    """
    parts = []
    for cx, cy in ((190, 150), (570, 380)):
        for level in range(7):
            half = 120 - level * 16
            parts.append(f'<rect x="{cx - half}" y="{cy - half}" width="{2 * half}" height="{2 * half}" fill="none" '
                         f'stroke="{colour}" stroke-width="1.4" transform="rotate({level * 9} {cx} {cy})"/>')
    spots = ((560, 90), (200, 400), (560, 200), (180, 300), (420, 480), (640, 470))
    for (x, y), formula in zip(spots, formulas):
        parts.append(f'<text x="{x}" y="{y}" text-anchor="middle" font-size="19" fill="{colour}" '
                     f'font-family="{html.escape(MATH_FONT, quote=True)}" font-style="italic">{html.escape(formula)}</text>')
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">'
           + "".join(parts) + "</svg>")
    return _uri(svg)


def star_tile(colour, bright, formulas, width=800, height=560):
    """
    A starfield (fixed random seed, so it is the same every time) with formulas about time.

    Inputs:
        colour (str):         Faint star and text colour.
        bright (str):         The colour of the few bright stars.
        formulas (list[str]): Formulas written on the tile.
        width, height (int):  The tile size.

    Returns:
        str: A data URI.
    """
    rng = random.Random(42)
    parts = []
    for _ in range(140):
        x, y = rng.uniform(0, width), rng.uniform(0, height)
        radius = rng.choice((0.6, 0.8, 1.0, 1.2, 1.6))
        fill = bright if radius >= 1.6 else colour
        parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{radius}" fill="{fill}"/>')
    spots = ((200, 120), (600, 230), (260, 330), (620, 470), (420, 60), (150, 500))
    for (x, y), formula in zip(spots, formulas):
        parts.append(f'<text x="{x}" y="{y}" text-anchor="middle" font-size="18" fill="{colour}" '
                     f'font-family="{html.escape(MATH_FONT, quote=True)}" font-style="italic">{html.escape(formula)}</text>')
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">'
           + "".join(parts) + "</svg>")
    return _uri(svg)


def element_tile(colour, formulas, width=760, height=520):
    """
    Generic element tiles (symbol and atomic number in a square) with reaction equations between them.

    Inputs:
        colour (str):         Line and text colour.
        formulas (list[str]): Reactions written on the tile.
        width, height (int):  The tile size.

    Returns:
        str: A data URI.
    """
    rng = random.Random(11)
    parts, used = [], set()
    spots = [(70, 60), (300, 40), (560, 90), (150, 260), (430, 230), (660, 300), (60, 430), (330, 420), (600, 460)]
    for x, y in spots:
        symbol, number = rng.choice([e for e in ELEMENTS if e[0] not in used] or ELEMENTS)
        used.add(symbol)
        parts.append(f'<rect x="{x}" y="{y}" width="70" height="70" fill="none" stroke="{colour}" stroke-width="2"/>'
                     f'<text x="{x + 6}" y="{y + 18}" font-size="13" fill="{colour}">{number}</text>'
                     f'<text x="{x + 35}" y="{y + 52}" font-size="30" font-weight="700" text-anchor="middle" '
                     f'fill="{colour}">{html.escape(symbol)}</text>')
    for (x, y), formula in zip(((420, 150), (200, 360), (560, 390), (180, 170)), formulas):
        parts.append(f'<text x="{x}" y="{y}" font-size="18" text-anchor="middle" fill="{colour}" '
                     f'font-family="{html.escape(MATH_FONT, quote=True)}">{html.escape(formula)}</text>')
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" '
           f'font-family="Arial, sans-serif">' + "".join(parts) + "</svg>")
    return _uri(svg)


def crack_tile(colour, texts, width=760, height=520):
    """
    A cracked-glass motif: thin lines breaking out from two points, with fragments of code and binary.

    Inputs:
        colour (str):        Line and text colour.
        texts (list[str]):   Code / binary written on the tile.
        width, height (int): The tile size.

    Returns:
        str: A data URI.
    """
    rng = random.Random(23)
    parts = []
    for cx, cy in ((230, 170), (590, 390)):
        for index in range(9):
            angle = index * 40 + rng.uniform(-12, 12)
            points, x, y = [f"{cx},{cy}"], cx, cy
            for _ in range(4):
                length = rng.uniform(30, 70)
                angle += rng.uniform(-18, 18)
                x += length * math.cos(math.radians(angle))
                y += length * math.sin(math.radians(angle))
                points.append(f"{x:.0f},{y:.0f}")
            parts.append(f'<polyline points="{" ".join(points)}" fill="none" stroke="{colour}" stroke-width="1"/>')
        for radius in (12, 26):
            parts.append(f'<circle cx="{cx}" cy="{cy}" r="{radius}" fill="none" stroke="{colour}" stroke-width="1"/>')
    for (x, y), text in zip(((520, 80), (90, 360), (420, 300), (650, 200), (260, 480)), texts):
        parts.append(f'<text x="{x}" y="{y}" font-size="17" fill="{colour}" font-family="Consolas, monospace">'
                     f'{html.escape(text)}</text>')
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">'
           + "".join(parts) + "</svg>")
    return _uri(svg)


# ---------------------------------------------------------------------------
# Emblems
# ---------------------------------------------------------------------------
def emblem_svg(kind, size=64):
    """
    The emblem of a tool page: a padlock (matrix), a spinning top (inception) or a black hole (interstellar).

    Inputs:
        kind (str): A KINDS key.
        size (int): Pixels.

    Returns:
        str: SVG text (with a title for screen readers).
    """
    head = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100" width="{int(size)}" height="{int(size)}" '
            f'role="img" aria-label="{kind} emblem">')
    if kind == "matrix":
        body = ('<title>Padlock</title><circle cx="50" cy="50" r="47" fill="#03140A" stroke="#22C55E" stroke-width="2"/>'
                '<path d="M34,46 V36 a16,16 0 0 1 32,0 V46" fill="none" stroke="#86EFAC" stroke-width="6"/>'
                '<rect x="27" y="45" width="46" height="34" rx="6" fill="#16A34A"/>'
                '<circle cx="50" cy="59" r="5" fill="#03140A"/><rect x="47.5" y="61" width="5" height="10" fill="#03140A"/>'
                '<text x="50" y="94" text-anchor="middle" font-size="8" fill="#86EFAC" font-family="monospace">'
                '1011 0110</text>')
    elif kind == "inception":
        body = ('<title>Spinning top</title><style>.top{transform-origin:50px 78px;animation:spin 1.6s ease-in-out '
                'infinite alternate}@keyframes spin{from{transform:rotate(-7deg)}to{transform:rotate(7deg)}}'
                '@media (prefers-reduced-motion: reduce){.top{animation:none}}</style>'
                '<circle cx="50" cy="50" r="47" fill="#161B24" stroke="#D4A23A" stroke-width="2"/>'
                '<ellipse cx="50" cy="84" rx="18" ry="3" fill="#000" fill-opacity=".35"/>'
                '<g class="top"><rect x="47.5" y="14" width="5" height="18" rx="2" fill="#E8C774"/>'
                '<path d="M22,40 Q50,26 78,40 L52,80 Q50,83 48,80 Z" fill="#B8872A"/>'
                '<path d="M22,40 Q50,52 78,40" fill="none" stroke="#F3DFA2" stroke-width="2"/></g>')
    else:
        body = ('<title>Black hole</title><defs><radialGradient id="glow" cx="50%" cy="50%" r="50%">'
                '<stop offset="55%" stop-color="#F59E0B" stop-opacity="0"/><stop offset="72%" stop-color="#FDBA74"/>'
                '<stop offset="100%" stop-color="#F59E0B" stop-opacity="0"/></radialGradient></defs>'
                '<circle cx="50" cy="50" r="47" fill="#05081A" stroke="#93C5FD" stroke-width="1.5"/>'
                '<ellipse cx="50" cy="52" rx="44" ry="11" fill="none" stroke="#FB923C" stroke-width="5" opacity=".9"/>'
                '<circle cx="50" cy="50" r="26" fill="url(#glow)"/><circle cx="50" cy="50" r="17" fill="#000"/>'
                '<path d="M8,52 Q50,66 92,52" fill="none" stroke="#FDBA74" stroke-width="3"/>')
    return head + body + "</svg>"


def banner_html(kind):
    """
    The emblem and tagline shown under a tool page's title.

    Inputs:
        kind (str): A KINDS key.

    Returns:
        str: HTML (fixed text only).
    """
    _title, tagline = TAGLINES[kind]
    return (f'<div class="tool-banner tool-{kind}">{emblem_svg(kind, 58)}'
            f'<div class="tool-tagline">{html.escape(tagline)}</div></div>')


# ---------------------------------------------------------------------------
# Styles
# ---------------------------------------------------------------------------
def layer_css(uri, width, height, animation=""):
    """
    A drawing in a fixed layer behind the whole page (never catches clicks; hidden from screen readers).

    Inputs:
        uri (str):        The tile (data URI).
        width, height:    The tile size in pixels.
        animation (str):  A CSS animation for the layer ("" = still).

    Returns:
        str: CSS rules.
    """
    moving = f" animation:{animation};" if animation else ""
    return (f'[data-testid="stApp"] {{isolation:isolate;}}\n'
            f'[data-testid="stAppViewContainer"], [data-testid="stMain"] {{background:transparent;}}\n'
            f'[data-testid="stApp"]::before {{content:""; position:fixed; inset:0; z-index:-1; pointer-events:none;'
            f' background-image:url("{uri}"); background-repeat:repeat; background-size:{width}px {height}px;{moving}}}\n'
            f'@media (prefers-reduced-motion: reduce) {{[data-testid="stApp"]::before {{animation:none;}}}}\n')


def _banner_css(theme):
    """
    Styles for the tool banner and clock-card orbits.

    Inputs:
        theme (dict): The finished look.

    Returns:
        str: CSS rules.
    """
    return (f'.tool-banner {{display:flex; align-items:center; gap:.8rem; margin:-.4rem 0 .8rem 0;}}\n'
            f'.tool-tagline {{color:{theme["muted"]}; font-size:.95rem;}}\n')


def theme_css(kind, font_size="medium", mode="role"):
    """
    The whole look of a tool page: colours and fonts (role_themes.css) plus its background drawing.

    Inputs:
        kind (str):      "matrix", "inception" or "interstellar".
        font_size (str): The visitor's text size.
        mode (str):      "role" (themed) or "standard" (only the text size; nothing drawn).

    Returns:
        str: "<style>...</style>" blocks.
    """
    register()
    base = role_themes.css(look_key(kind), font_size=font_size, mode=mode)
    if mode != "role":
        return base
    theme = look(kind)
    faint = faint_colour(theme, TINTS[kind], 0.22 if kind in SUBJECT_KINDS.values() else 0.18)
    if kind == "matrix":
        head = faint_colour(theme, "#86EFAC", 0.30)
        layer = layer_css(rain_tile(faint, head), 480, 640, "matrix-rain 18s linear infinite")
        extra = ('@keyframes matrix-rain {from {background-position:0 0;} to {background-position:0 640px;}}\n'
                 f'[data-testid="stApp"] h1 {{letter-spacing:.06em; text-shadow:0 0 12px {theme["accent"]};}}\n'
                 '[data-testid="stCode"] pre, [data-testid="stCode"] code {font-family:"Roboto Mono", monospace;}\n')
    elif kind == "inception":
        layer = layer_css(levels_tile(faint, DICE_FORMULAS), 760, 520)
        extra = (f'[data-testid="stMetric"] {{background:{theme["surface"]}; border-radius:14px;}}\n'
                 f'[data-testid="stApp"] h1 {{letter-spacing:.08em;}}\n')
    elif kind == "mind":
        layer = layer_css(formula_tile(SUBJECT_FORMULAS["math"], faint, 760, 480, 30, CHALK_FONT, 14), 760, 480)
        extra = f'[data-testid="stApp"] h1 {{font-size: 3rem; letter-spacing:.02em;}}\n'
    elif kind == "cosmos":
        bright = faint_colour(theme, "#FFFFFF", 0.35)
        layer = layer_css(star_tile(faint, bright, SUBJECT_FORMULAS["physics"]), 800, 560)
        extra = '[data-testid="stApp"] h1 {letter-spacing:.04em; font-style: italic;}\n'
    elif kind == "lab":
        layer = layer_css(element_tile(faint, SUBJECT_FORMULAS["chemistry"]), 760, 520)
        extra = '[data-testid="stApp"] h1 {letter-spacing:.03em; text-transform: uppercase;}\n'
    elif kind == "mirror":
        layer = layer_css(crack_tile(faint, SUBJECT_FORMULAS["cs"]), 760, 520)
        extra = (f'[data-testid="stApp"] h1 {{letter-spacing:.12em; text-transform: uppercase; '
                 f'text-shadow: 0 0 14px {theme["accent"]}88;}}\n')
    else:
        bright = faint_colour(theme, "#FFFFFF", 0.35)
        layer = layer_css(star_tile(faint, bright, TIME_FORMULAS), 800, 560, "star-drift 120s linear infinite")
        extra = ('@keyframes star-drift {from {background-position:0 0;} to {background-position:-800px 0;}}\n'
                 f'[class*="st-key-clock_card_"] {{border-radius:46% / 22% !important; '
                 f'box-shadow:0 0 0 6px {theme["surface"]}, 0 0 0 7px {theme["border"]}, 0 0 22px {theme["accent"]}55;}}\n'
                 f'[data-testid="stApp"] h1 {{letter-spacing:.1em;}}\n')
    return base + f"<style>\n{layer}{extra}{_banner_css(theme)}</style>"


def calculator_css(subjects, look_key, mode="role"):
    """
    The Calculator's formula watermark for the chosen subject(s), over the visitor's own look.

    Inputs:
        subjects (list[str]): "math", "physics", "chemistry", "cs" (several = their formulas mixed).
        look_key (str):       The visitor's look (role_themes key) - the colours to stay readable on.
        mode (str):           "role" (drawn) or "standard" (nothing drawn).

    Returns:
        str: "<style>...</style>" or "" (standard look, or no subject).
    """
    chosen = [s for s in subjects or [] if s in SUBJECT_FORMULAS]
    if mode != "role" or not chosen:
        return ""
    theme = role_themes.get_theme(look_key)
    tint = theme["link"]
    faint = faint_colour(theme, tint, 0.14)
    formulas = []
    for index in range(12):                             # mix the subjects' formulas, one each in turn
        subject = chosen[index % len(chosen)]
        pool = SUBJECT_FORMULAS[subject]
        formulas.append(pool[(index // len(chosen)) % len(pool)])
    return f"<style>\n{layer_css(formula_tile(formulas, faint), 720, 460)}</style>"


def subject_kind(subjects):
    """
    The Calculator look for the chosen subjects: a subject's own look when there is exactly one.

    Inputs:
        subjects (list[str]): Subject keys.

    Returns:
        str | None: "mind", "cosmos", "lab" or "mirror", or None (several or none: the visitor's look with the
                    mixed formula watermark).
    """
    chosen = [s for s in dict.fromkeys(subjects or []) if s in SUBJECT_KINDS]
    return SUBJECT_KINDS[chosen[0]] if len(chosen) == 1 else None


def subject_formulas(subjects):
    """
    The formulas a subject watermark shows (for the tests and the README).

    Inputs:
        subjects (list[str]): Subject keys.

    Returns:
        list[str]: The formulas.
    """
    out = []
    for subject in subjects or []:
        out += SUBJECT_FORMULAS.get(subject, [])
    return out
