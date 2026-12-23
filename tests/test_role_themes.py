"""
tests/test_role_themes.py

Tests for the role-based page looks (toolbox/role_themes.py) and their use in app.py:
  - colour maths: contrast ratios match WCAG reference values, ensure_contrast fixes weak colours
  - every one of the 25 looks passes all contrast rules (AAA body text, AA everything else,
    white text on buttons and on the header) and matches an avatar theme
  - css(): Google Fonts import, font sizes, "standard" mode only changes the size, unknown looks
    fall back to "assistant", focus outlines are never removed
  - app.py (Streamlit AppTest): the page look follows the role (assistant -> chef), the "Page look"
    switch turns it off, the "Text size" slider changes the size, a chosen avatar look wins

How to run (from any folder):  python tests/test_role_themes.py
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
from pathlib import Path
from types import SimpleNamespace as NS

sys.path.insert(0, PROJECT_ROOT)
os.chdir(PROJECT_ROOT)
from toolbox import ai_provider as ap, avatar, role_themes as rt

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


try:
    # ---------------- colour maths ----------------
    check("black on white = 21", round(rt.contrast_ratio("#000000", "#FFFFFF"), 2), 21.0)
    check("same colour = 1", round(rt.contrast_ratio("#777777", "#777777"), 2), 1.0)
    check("reference grey #767676 on white = 4.54", round(rt.contrast_ratio("#767676", "#FFFFFF"), 2), 4.54)
    check("mix halfway", rt.mix("#000000", "#FFFFFF", 0.5), "#808080")
    fixed = rt.ensure_contrast("#FFDD88", ["#FFFFFF"], 4.5)
    check("weak colour darkened", rt.contrast_ratio(fixed, "#FFFFFF") >= 4.5, True)
    lifted = rt.ensure_contrast("#222244", ["#0B1026"], 4.5)
    check("dark colour on dark page lightened", rt.contrast_ratio(lifted, "#0B1026") >= 4.5, True)
    check("good colour unchanged", rt.ensure_contrast("#1E1B4B", ["#FFFFFF"], 4.5), "#1E1B4B")
    try:
        rt.contrast_ratio("red", "#FFFFFF")
        check("bad colour refused", "no error", "ValueError")
    except ValueError:
        pass

    # ---------------- all looks ----------------
    check("one look per avatar theme", rt.theme_keys(), list(avatar.THEMES))
    for key in rt.theme_keys():
        theme = rt.get_theme(key)
        check(f"{key}: contrast", rt.check_theme(theme), [])
        check(f"{key}: fonts set", bool(theme["heading_font"] and theme["body_font"]), True)
    check("unknown look -> assistant", rt.get_theme("nonsense")["key"], "assistant")
    check("dark looks", [k for k in rt.theme_keys() if rt.get_theme(k)["dark"]], ["astronaut", "programmer"])

    # ---------------- css ----------------
    chef = rt.css("chef", font_size="large")
    check("css is a style block", chef.startswith("<style>") and chef.endswith("</style>"), True)
    check("chef background", rt.THEMES["chef"]["bg"] in chef, True)
    check("chef fonts imported", "fonts.googleapis.com" in chef and "Pacifico" in chef and "Nunito" in chef, True)
    check("large text = 18px", "font-size: 18px" in chef, True)
    for size, px in (("small", 14), ("medium", 16), ("x-large", 20), ("huge", 16)):
        check(f"font size {size}", rt.font_px(size), px)
    standard = rt.css("chef", font_size="small", mode="standard")
    check("standard: only the size", standard, "<style>\nhtml {font-size: 14px;}\n</style>")
    dark = rt.css("astronaut")
    check("dark look: secondary buttons use the look's colours",
          f'[data-testid="stBaseButton-secondary"], [data-testid="stBaseButton-secondaryFormSubmit"]\n  '
          f'{{background: {rt.THEMES["astronaut"]["surface"]}' in dark, True)
    check("buttons and alerts keep their own text colour", "[data-testid=\"stAlert\"] p {color: inherit;}" in dark,
          True)
    check("unknown look css = assistant css", rt.css("<script>"), rt.css("assistant"))
    check("no script can be injected", "<script" in rt.css("<script>alert(1)</script>"), False)
    for key in rt.theme_keys():
        text = rt.css(key)
        if "outline: none" in text or "outline:none" in text:
            check(f"{key}: focus outline kept", "removed", "kept")

    # ---------------- app.py ----------------
    import shutil
    import tempfile
    from streamlit.testing.v1 import AppTest
    db_folder = tempfile.mkdtemp(prefix="assistant5_theme_test_")
    os.environ["DATABASE_URL"] = f"sqlite:///{(Path(db_folder) / 'themes.db').as_posix()}"
    from toolbox import auth, database
    signin = AppTest.from_file(APP_FILE, default_timeout=60)
    signin.session_state["_test_chain"] = fake_chain()
    signin.run()
    check("sign-in page has the look too", rt.THEMES["assistant"]["bg"] in look_css(signin), True)
    at = AppTest.from_file(APP_FILE, default_timeout=60)
    at.session_state["_test_chain"] = fake_chain()
    at.session_state["user"] = auth.public_user(database.create_user("looks@example.com", is_verified=True))
    at.run()
    check("app runs", [e.value for e in at.exception], [])
    css = look_css(at)
    check("assistant look on start", rt.THEMES["assistant"]["bg"] in css, True)
    at.selectbox(key="preset_role").set_value("chef")
    next(b for b in at.button if b.label == "Apply role").click().run()
    css = look_css(at)
    check("chef role -> chef look", rt.THEMES["chef"]["bg"] in css and "Pacifico" in css, True)
    at.select_slider(key="font_size").set_value("x-large").run()
    check("text size slider", "font-size: 20px" in look_css(at), True)
    at.segmented_control(key="look_mode").set_value("standard").run()
    css = look_css(at)
    check("standard look: no role colours", rt.THEMES["chef"]["bg"] in css, False)
    check("standard look keeps the size", "font-size: 20px" in css, True)
    at.segmented_control(key="look_mode").set_value("role").run()
    look = next(s for s in at.selectbox if s.label == "Look")
    look.set_value("astronaut").run()
    check("chosen avatar look wins", rt.THEMES["astronaut"]["bg"] in look_css(at), True)
    check("no errors after changes", [e.value for e in at.exception], [])
    at.switch_page("app_pages/account.py").run()
    check("look kept on another page", rt.THEMES["astronaut"]["bg"] in look_css(at) and "font-size: 20px" in
          look_css(at), True)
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
