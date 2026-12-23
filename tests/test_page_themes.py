"""
tests/test_page_themes.py

Tests for the themed tool pages (toolbox/page_themes.py, webui/session.apply_tool_theme and the pages), no
network, no AI:
  - the three looks (tool_matrix, tool_inception, tool_interstellar) pass every contrast rule, are dark, and stay
    out of the avatar looks (theme_keys)
  - the drawing colours: page text keeps 7:1, captions and links 4.5:1, against the faint colour - for the three
    looks, and for the Calculator watermark on EVERY look of the app (everyday, superhero, Vedic, tool looks)
  - the tiles are valid SVG, hold their formulas (each subject's, dice and time formulas) and are the same every
    time (fixed random seeds); emblems are valid SVG with a title, the spinning top stops for reduced motion
  - theme_css: fonts, the fixed layer that never catches clicks, animations that stop for reduced motion; the
    "Standard" look draws nothing
  - calculator_css: one subject, mixed subjects, the Standard look and no subject
  - the four Calculator subject looks (mind / cosmos / lab / mirror - original designs borrowing a mood only): contrast,
    one subject one look, element tiles, cracked glass, chalk handwriting, fonts (one-weight fonts asked correctly);
    the page uses a subject's look for one subject, the mixed watermark for several, nothing with the Standard look
  - the pages (Streamlit AppTest): Strong password (falling code, padlock, tagline), Roll dice, World clock (orbit
    styles) and the Calculator watermark following the chosen subject; the Standard look draws no theme

How to run (from any folder):  python tests/test_page_themes.py
It needs no network and no AI model and prints "FAILURES: 0" when everything passes.
"""


def _find_project_root():
    """
    Find the project folder (the one that contains assistant_5.py), so the tests run from anywhere.

    Inputs:
        None (starts from this file's folder and walks up).

    Returns:
        str: The project folder.

    Raises:
        SystemExit: If assistant_5.py cannot be found above this file.
    """
    from pathlib import Path as _Path
    for folder in _Path(__file__).resolve().parents:
        if (folder / "assistant_5.py").is_file():
            return str(folder)
    raise SystemExit("Could not find assistant_5.py above " + str(_Path(__file__).resolve()))


PROJECT_ROOT = _find_project_root()

import base64
import logging
import os
import re
import shutil
import sys
import tempfile
import xml.dom.minidom
from pathlib import Path

DB_FOLDER = tempfile.mkdtemp(prefix="assistant5_themes_test_")
os.environ["DATABASE_URL"] = f"sqlite:///{(Path(DB_FOLDER) / 'themes.db').as_posix()}"
sys.path.insert(0, PROJECT_ROOT)
os.chdir(PROJECT_ROOT)
logging.getLogger("streamlit").setLevel(logging.ERROR)

from toolbox import auth, avatar, database, hero_themes, page_themes as pt, role_themes as rt, vedic_theme

fails = 0
APP_FILE = str(Path(PROJECT_ROOT) / "app.py")


def check(label, got, expected):
    """
    Compare a result with the expected value; print and count a failure when they differ.

    Inputs:
        label (str): name of the check, printed if it fails
        got (any): the value the code produced
        expected (any): the value it should have produced

    Returns:
        None. Adds 1 to the global failure counter on a mismatch.
    """
    global fails
    if got != expected:
        fails += 1
        print(f"FAIL {label}: got {got!r}, expected {expected!r}")


def svg_of(uri):
    """
    The SVG text inside a data URI.

    Inputs:
        uri (str): "data:image/svg+xml;base64,...".

    Returns:
        str: The SVG.
    """
    return base64.b64decode(uri.split(",", 1)[1]).decode("utf-8")


def valid_svg(text):
    """
    Whether a text is well-formed SVG.

    Inputs:
        text (str): The markup.

    Returns:
        bool: True for an <svg> document.
    """
    try:
        return xml.dom.minidom.parseString(text).documentElement.tagName == "svg"
    except Exception:
        return False


def readable(theme, colour):
    """
    Whether text, captions and links stay readable on a drawing colour.

    Inputs:
        theme (dict):  A finished look.
        colour (str):  The drawing colour.

    Returns:
        bool: True when text >= 7:1 and captions / links >= 4.5:1.
    """
    return (rt.contrast_ratio(theme["text"], colour) >= 7 and
            min(rt.contrast_ratio(theme[k], colour) for k in ("muted", "link")) >= 4.5)


try:
    # ---------------- looks ----------------
    keys = pt.register()
    check("registered keys", keys, ["tool_matrix", "tool_inception", "tool_interstellar", "tool_mind", "tool_cosmos",
                                    "tool_lab", "tool_mirror"])
    for kind in (*pt.KINDS, *pt.SUBJECT_KINDS.values()):
        theme = pt.look(kind)
        check(f"{kind}: contrast rules", rt.check_theme(theme), [])
        check(f"{kind}: dark or light as designed", theme["dark"], kind != "lab")
        faint = pt.faint_colour(theme, pt.TINTS[kind], 0.22)
        check(f"{kind}: readable over the drawing", readable(theme, faint), True)
        check(f"{kind}: the drawing is visible", rt.contrast_ratio(faint, theme["bg"]) > 1.05, True)
    check("tool looks are not avatar looks", rt.theme_keys(), list(avatar.THEMES))
    check("one subject, one look", [pt.subject_kind([s]) for s in ("math", "physics", "chemistry", "cs")],
          ["mind", "cosmos", "lab", "mirror"])
    check("several or no subjects: no subject look", (pt.subject_kind(["math", "cs"]), pt.subject_kind([])), (None, None))
    elements = svg_of(pt.element_tile("#1F6B3A", pt.SUBJECT_FORMULAS["chemistry"]))
    check("element tiles", (valid_svg(elements), elements.count("<rect") == 9, "PV = nRT" in elements),
          (True, True, True))
    cracks = svg_of(pt.crack_tile("#60A5FA", pt.SUBJECT_FORMULAS["cs"]))
    check("cracked glass", (valid_svg(cracks), cracks.count("<polyline") == 18, "O(n log n)" in cracks), (True, True, True))
    chalk = svg_of(pt.formula_tile(pt.SUBJECT_FORMULAS["math"], "#FFF", font=pt.CHALK_FONT, spread=14))
    check("chalk handwriting", ("Caveat" in chalk, valid_svg(chalk)), (True, True))
    for kind, font in (("mind", "Caveat"), ("cosmos", "Cormorant+Garamond"), ("lab", "Archivo+Black"),
                       ("mirror", "Space+Grotesk")):
        css_text = pt.theme_css(kind)
        check(f"{kind} look", (font in css_text, "pointer-events:none" in css_text), (True, True))
    check("single-weight fonts asked for correctly", "family=Archivo+Black&" in pt.theme_css("lab")
          or "family=Archivo+Black:" not in pt.theme_css("lab"), True)
    check("looks registered on demand", rt.get_theme("tool_matrix")["key"], "tool_matrix")

    # ---------------- the Calculator watermark on every look ----------------
    hero_themes.register()
    vedic_theme.register()
    unreadable = []
    for key in list(rt.THEMES):
        theme = rt.get_theme(key)
        if not readable(theme, pt.faint_colour(theme, theme["link"], 0.14)):
            unreadable.append(key)
    check(f"watermark readable on all {len(rt.THEMES)} looks", unreadable, [])

    # ---------------- tiles and emblems ----------------
    for subject in pt.SUBJECT_FORMULAS:
        tile = svg_of(pt.formula_tile(pt.SUBJECT_FORMULAS[subject], "#123456"))
        check(f"{subject} tile", (valid_svg(tile), pt.SUBJECT_FORMULAS[subject][1] in tile.replace("&amp;", "&")),
              (True, True))
    check("chemistry formulas", "PV = nRT" in pt.subject_formulas(["chemistry"]), True)
    check("physics formulas", ("F = G m₁m₂ / r²" in pt.subject_formulas(["physics"]),
                               "∇·E = ρ/ε₀" in pt.subject_formulas(["physics"])), (True, True))
    rain = svg_of(pt.rain_tile("#0F0", "#8F8"))
    check("falling code tile", (valid_svg(rain), rain == svg_of(pt.rain_tile("#0F0", "#8F8")), "#8F8" in rain),
          (True, True, True))
    levels = svg_of(pt.levels_tile("#AA8", pt.DICE_FORMULAS))
    check("dream levels tile", (valid_svg(levels), levels.count("<rect") == 14, "P(A|B)" in levels), (True, True, True))
    stars = svg_of(pt.star_tile("#334", "#FFF", pt.TIME_FORMULAS))
    check("starfield tile", (valid_svg(stars), stars.count("<circle") == 140, "Δt′" in stars,
                             stars == svg_of(pt.star_tile("#334", "#FFF", pt.TIME_FORMULAS))), (True, True, True, True))
    for kind in pt.KINDS:
        emblem = pt.emblem_svg(kind)
        check(f"{kind} emblem", (valid_svg(emblem), "<title>" in emblem), (True, True))
    check("spinning top stops for reduced motion", "prefers-reduced-motion" in pt.emblem_svg("inception"), True)
    check("banner", ("tool-banner" in pt.banner_html("matrix"), "secure random" in pt.banner_html("matrix")),
          (True, True))

    # ---------------- styles ----------------
    css = pt.theme_css("matrix")
    check("matrix css", ("Share+Tech+Mono" in css, "pointer-events:none" in css, "matrix-rain" in css,
                         "prefers-reduced-motion" in css, "position:fixed" in css), (True, True, True, True, True))
    check("interstellar css", ("star-drift" in pt.theme_css("interstellar"),
                               "st-key-clock_card_" in pt.theme_css("interstellar")), (True, True))
    check("inception css", "Cinzel" in pt.theme_css("inception"), True)
    check("standard look draws nothing", ("::before" in pt.theme_css("matrix", mode="standard"),
                                          "#020A05" in pt.theme_css("matrix", mode="standard")), (False, False))
    one = pt.calculator_css(["chemistry"], "assistant")
    check("one subject watermark", "PV = nRT" in svg_of(re.search(r'url\("([^"]+)"\)', one).group(1)), True)
    mixed = svg_of(re.search(r'url\("([^"]+)"\)', pt.calculator_css(["math", "cs"], "assistant")).group(1))
    check("mixed subjects", ("e^(iπ) + 1 = 0" in mixed, "O(n log n)" in mixed), (True, True))
    check("standard look and no subject", (pt.calculator_css(["math"], "assistant", "standard"),
                                           pt.calculator_css([], "assistant")), ("", ""))

    # ---------------- the pages ----------------
    from streamlit.testing.v1 import AppTest
    user = auth.public_user(database.create_user("themes@example.com", is_verified=True))

    def open_page(page, **state):
        """
        Open a page signed in, with extra session values.

        Inputs:
            page (str):  The page file.
            **state:     Session values set before the page is drawn.

        Returns:
            AppTest: The app on that page.
        """
        app = AppTest.from_file(APP_FILE, default_timeout=120)
        app.session_state["user"] = user
        app.run()
        for key, value in state.items():
            app.session_state[key] = value
        app.switch_page(page).run()
        return app

    def styles(app):
        """All st.html blocks of a page, joined. Inputs: app (AppTest). Returns: str."""
        return "\n".join(str(getattr(e, "value", "") or getattr(e, "body", "")) for e in app.html)

    password = open_page("app_pages/password.py")
    page = styles(password)
    check("password page", ([str(e.value)[:200] for e in password.exception], "matrix-rain" in page,
                            "tool-banner" in page, "Padlock" in page), ([], True, True, True))
    dice_page = open_page("app_pages/dice.py")
    check("dice page", ([str(e.value)[:200] for e in dice_page.exception], "Spinning top" in styles(dice_page),
                        "Cinzel" in styles(dice_page)), ([], True, True))
    clock = open_page("app_pages/world_clock.py")
    check("clock page", ([str(e.value)[:200] for e in clock.exception], "star-drift" in styles(clock),
                         "Black hole" in styles(clock)), ([], True, True))
    for subject, marker in (("math", "Caveat"), ("physics", "Cormorant+Garamond"), ("chemistry", "Archivo+Black"),
                            ("cs", "Space+Grotesk")):
        calculator = open_page("app_pages/calculator.py", ask_subjects=[subject])
        check(f"calculator: {subject} look", (marker in styles(calculator),
                                              [str(e.value)[:200] for e in calculator.exception]), (True, []))
    physics = open_page("app_pages/calculator.py", ask_subjects=["physics"])
    found = re.search(r'url\("(data:image/svg\+xml;base64,[^"]+)"\)[^<]*?background-size:800px', styles(physics))
    check("physics stars carry physics formulas", found is not None and "E = mc²" in svg_of(found.group(1)), True)
    mixed = open_page("app_pages/calculator.py", ask_subjects=["math", "cs"])
    found = re.search(r'url\("(data:image/svg\+xml;base64,[^"]+)"\)[^<]*?background-size:720px', styles(mixed))
    check("mixed subjects: mixed formula watermark, no subject look",
          (found is not None and "O(n log n)" in svg_of(found.group(1)), "Cormorant" in styles(mixed)), (True, False))
    standard = open_page("app_pages/calculator.py", ask_subjects=["math"], look_mode="standard")
    check("standard look: no subject look", "Caveat" in styles(standard), False)
    plain = open_page("app_pages/password.py", look_mode="standard")
    check("standard look: no theme", ("matrix-rain" in styles(plain), 'class="tool-banner' in styles(plain)), (False, False))
except Exception as error:                                    # an unexpected crash counts as a failure
    import traceback
    traceback.print_exc()
    fails += 1
    print(f"FAIL unexpected error: {type(error).__name__}: {error}")
finally:
    try:
        for cached in list(database._engines.values()):
            cached.dispose()
        database.reset_engines()
    except Exception:
        pass
    shutil.rmtree(DB_FOLDER, ignore_errors=True)

print(f"FAILURES: {fails}")
sys.exit(1 if fails else 0)
