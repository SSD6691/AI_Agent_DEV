"""
tests/test_heroes.py

Tests for the superhero roles and their looks:
  - toolbox/personas.py: 20 heroes (10 DC, 10 Marvel), name matching ("spiderman", "Captain America"),
    role texts, the persona instruction (tone only - tools and facts unchanged), the 6 extra everyday roles (incl. the Rishi),
    avatar theme and outfit colour per hero, the printable role list
  - toolbox/hero_themes.py: every hero look passes the contrast rules, has its own fonts, pattern and corner
    style; emblems and logos are valid SVG; tab icons, header title and tagline; logo PNG
  - assistant_5.py: the hero persona goes into the system prompt, other roles get none
  - app.py (Streamlit AppTest): the grouped role picker (Everyday / DC heroes / Marvel heroes), applying
    Batman changes the page look, fonts, header tagline and avatar colours; an extra everyday role works

How to run (from any folder):  python tests/test_heroes.py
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

import os
import sys
import xml.dom.minidom
from pathlib import Path
from types import SimpleNamespace as NS

sys.path.insert(0, PROJECT_ROOT)
os.chdir(PROJECT_ROOT)
from toolbox import ai_provider as ap, avatar, hero_themes as ht, personas, role_themes as rt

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


def valid_svg(text):
    """
    Whether a text is well-formed SVG.

    Inputs:
        text (str): The SVG markup.

    Returns:
        bool: True when it parses as XML with an <svg> root.
    """
    try:
        return xml.dom.minidom.parseString(text).documentElement.tagName == "svg"
    except Exception:
        return False


def fake_chain():
    """
    A provider chain whose AI is a stand-in (so the app never calls a real AI in this test).

    Inputs:
        None.

    Returns:
        ai_provider.ProviderChain: The chain.
    """
    def create(model, messages, **options):
        """
        Always answer "ok".

        Inputs:
            model (str): Ignored.
            messages (list): Ignored.
            **options: Ignored.

        Returns:
            object: A chat completion.
        """
        return NS(choices=[NS(message=NS(content="ok", tool_calls=None))],
                  usage=NS(prompt_tokens=1, completion_tokens=1, total_tokens=2))

    client = NS(chat=NS(completions=NS(create=create)), models=NS(list=lambda: NS(data=[])))
    provider = ap.Provider("openai", "https://api.openai.com/v1", "test-key-not-real", "gpt-4.1-mini", client=client)
    provider.status = {"available": True, "reason": "ready"}
    return ap.ProviderChain([provider])


def look_css(at):
    """
    The page-look style block currently on the page.

    Inputs:
        at (AppTest): The running app.

    Returns:
        str: The CSS ("" when none is found).
    """
    for element in at.html:
        body = str(getattr(element, "value", "") or getattr(element, "body", ""))
        if "html {font-size:" in body and body.lstrip().startswith("<style>"):   # not the phone styles
            return body
    return ""


def page_markdown(at):
    """
    All markdown shown on the page, joined (to find the header card).

    Inputs:
        at (AppTest): The running app.

    Returns:
        str: The joined markdown.
    """
    return "\n".join(str(m.value) for m in at.markdown)


try:
    # ---------------- personas ----------------
    check("20 heroes", len(personas.HEROES), 20)
    check("10 DC", len(personas.heroes("DC")), 10)
    check("10 Marvel", len(personas.heroes("Marvel")), 10)
    check("DC first", personas.heroes()[0]["universe"], "DC")
    names = {h["name"] for h in personas.heroes()}
    for name in ("Superman", "Batman", "Wonder Woman", "Spider-Man", "Iron Man", "Black Panther", "Captain Marvel"):
        check(f"hero {name} present", name in names, True)
    check("find spiderman", personas.find_hero("spiderman"), "spider_man" if "spider_man" in personas.HEROES
          else personas.find_hero("Spider-Man"))
    check("find by role text", personas.find_hero("Batman (DC superhero)"), "batman")
    check("captain america vs captain marvel", personas.find_hero("Captain America") != personas.find_hero(
        "Captain Marvel"), True)
    check("no hero in a plain role", personas.find_hero("a friendly chef"), None)
    check("a flash photographer is not The Flash", personas.find_hero("a flash photographer"), None)
    check("role text", personas.role_text("batman"), "Batman (DC superhero)")
    check("unknown key -> empty role text", personas.role_text("nobody"), "")
    check("resolve hero name", personas.resolve_role("batman"), "Batman (DC superhero)")
    check("resolve extra role key", personas.resolve_role("career_coach"), personas.EXTRA_ROLES["career_coach"][2])
    check("plain text kept", personas.resolve_role("a strict maths teacher"), "a strict maths teacher")
    check("long sentence naming a hero kept",
          personas.resolve_role("a teacher who explains physics using batman examples"),
          "a teacher who explains physics using batman examples")
    instruction = personas.persona_instruction("Batman (DC superhero)")
    check("persona names the hero", "Batman" in instruction, True)
    check("persona keeps facts and tools", "tools" in instruction and "fact" in instruction, True)
    check("no persona for plain roles", personas.persona_instruction("a chef"), "")
    check("hero avatar theme", personas.avatar_theme_for("Thor (Marvel superhero)"), "superhero")
    check("plain role avatar theme", personas.avatar_theme_for("a chef"), None)
    check("6 extra everyday roles (incl. the Rishi)", len(personas.EXTRA_ROLES), 6)
    for key, (label, emoji, text, theme) in personas.EXTRA_ROLES.items():
        check(f"{key}: theme exists", theme in avatar.THEMES, True)
        check(f"{key}: avatar theme from text", personas.avatar_theme_for(text), theme)
    check("hero outfit colour", personas.outfit_for("Hulk (Marvel superhero)"), personas.HEROES["hulk"]["outfit"])
    check("no outfit for plain roles", personas.outfit_for("a chef"), None)
    listing = personas.format_roles({"chef": "a chef"})
    check("role list shows both universes", "Batman" in listing and "Iron Man" in listing, True)

    # ---------------- hero looks ----------------
    for data in personas.heroes():
        key = data["key"]
        look = rt.get_theme(f"hero_{key}")
        check(f"{key}: look registered", look["key"], f"hero_{key}")
        check(f"{key}: contrast", rt.check_theme(look), [])
        check(f"{key}: pattern", look.get("pattern") in ht.PATTERN_KINDS, True)
        check(f"{key}: corners", look.get("radius") in ("sharp", "round"), True)
        check(f"{key}: emblem kind", data["emblem"] in ht.EMBLEM_KINDS, True)
        check(f"{key}: emblem svg", valid_svg(ht.emblem_svg(key)), True)
        role = personas.role_text(key)
        check(f"{key}: look key", ht.look_key(role, "superhero"), f"hero_{key}")
        check(f"{key}: tab icon", ht.tab_icon(role, "superhero"), data["emoji"])
        top = ht.header(role, "superhero")
        check(f"{key}: header", (bool(top["hero"]), top["title"], bool(top["tagline"])), (True, data["name"], True))
        css = rt.css(f"hero_{key}")
        check(f"{key}: css has fonts and pattern", data["heading"].split(",")[0].strip("'\" ") in css.replace("+", " ")
              and "url(" in css, True)
    batman = rt.css("hero_batman")
    check("batman: sharp corners", "4px" in batman, True)
    check("batman: dark page", rt.get_theme("hero_batman")["dark"], True)
    check("plain role look", ht.look_key("a chef", "chef"), "chef")
    check("plain role header", bool(ht.header("a chef", "chef")["hero"]), False)
    check("plain role tab icon", ht.tab_icon("a chef", "chef"), avatar.THEMES["chef"]["emoji"])
    for theme in avatar.THEMES:
        check(f"{theme}: role emblem svg", valid_svg(ht.role_emblem_svg(theme)), True)
    check("logo svg for a hero", valid_svg(ht.logo_svg("Batman (DC superhero)", "superhero")), True)
    png = ht.logo_png("Batman (DC superhero)", "superhero")
    check("logo png", bool(png) and png[:8] == b"\x89PNG\r\n\x1a\n", True)
    for kind in ht.PATTERN_KINDS:
        check(f"pattern {kind}", ht.pattern_uri(kind, "#FFFFFF").startswith("data:image/svg+xml"), True)
    check("no script in emblem", "<script" in ht.logo_svg("<script>alert(1)</script>", "assistant"), False)

    # ---------------- engine ----------------
    import assistant_5 as a5
    prompt = a5.build_system_prompt("Iron Man (Marvel superhero)", [])
    check("hero persona in system prompt", "Play Iron Man" in prompt, True)
    check("no persona for plain roles", "friendly fan role-play" in a5.build_system_prompt("a helpful assistant", []),
          False)

    # ---------------- app.py ----------------
    import shutil
    import tempfile
    from streamlit.testing.v1 import AppTest
    db_folder = tempfile.mkdtemp(prefix="assistant5_hero_test_")
    os.environ["DATABASE_URL"] = f"sqlite:///{(Path(db_folder) / 'heroes.db').as_posix()}"
    from toolbox import auth, database
    at = AppTest.from_file(APP_FILE, default_timeout=60)
    at.session_state["_test_chain"] = fake_chain()
    at.session_state["user"] = auth.public_user(database.create_user("heroes@example.com", is_verified=True))
    at.run()
    check("app runs", [e.value for e in at.exception], [])
    at.segmented_control(key="role_group").set_value("DC").run()
    check("DC hero list", len(at.selectbox(key="preset_hero_DC").options), 10)
    at.selectbox(key="preset_hero_DC").set_value("batman")
    next(b for b in at.button if b.label == "Apply role").click().run()
    check("no errors after Batman", [e.value for e in at.exception], [])
    check("role is Batman", at.session_state["role"], "Batman (DC superhero)")
    css = look_css(at)
    check("Batman look", rt.get_theme("hero_batman")["bg"] in css and "Cinzel" in css, True)
    shown = page_markdown(at)
    check("header shows Batman and motto", "Batman" in shown and personas.HEROES["batman"]["tagline"][:20] in
          shown, True)
    at.segmented_control(key="role_group").set_value("Marvel").run()
    check("Marvel hero list", len(at.selectbox(key="preset_hero_Marvel").options), 10)
    at.selectbox(key="preset_hero_Marvel").set_value("hulk")
    next(b for b in at.button if b.label == "Apply role").click().run()
    check("Hulk look", rt.get_theme("hero_hulk")["bg"] in look_css(at), True)
    at.segmented_control(key="role_group").set_value("everyday").run()
    at.selectbox(key="preset_role").set_value("travel_guide")
    next(b for b in at.button if b.label == "Apply role").click().run()
    check("extra everyday role", at.session_state["role"], personas.EXTRA_ROLES["travel_guide"][2])
    check("no hero look for travel guide", rt.get_theme("hero_hulk")["bg"] in look_css(at), False)
    at.text_input[0].set_value("spiderman")
    next(b for b in at.button if b.label == "Apply role").click().run()
    check("typed hero name", at.session_state["role"], personas.role_text(personas.find_hero("spiderman")))
    check("no errors at the end", [e.value for e in at.exception], [])
    for cached in list(database._engines.values()):
        cached.dispose()
    database.reset_engines()
    shutil.rmtree(db_folder, ignore_errors=True)
except Exception as error:                                    # an unexpected crash counts as a failure
    import traceback
    traceback.print_exc()
    fails += 1
    print(f"FAIL unexpected error: {type(error).__name__}: {error}")

print(f"FAILURES: {fails}")
sys.exit(1 if fails else 0)
