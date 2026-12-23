"""
tests/test_tool_pages.py

Tests for the tool pages of the web app and the left panel on every page (no network, no AI):
  - toolbox/calculator_forms.py: the four subjects load; the calculators are grouped by stage and topic;
    every calculator's example turns into form texts and back into exactly the same inputs (all of them);
    safe reading of values (numbers, lists, matrices, arithmetic, keywords; code and huge powers are never run);
    required fields; the result view; the time limit; search
  - app.py: the top bar has Calculator, Strong password, Roll dice and World clock; the left panel (persona,
    AI model, settings, account box) is on every page; "Clear chat" and the files panel only on the Chat page;
    no upload of any kind on the tool pages; the Chat page has no password / dice / clock buttons; the app's
    name विद्यावर्धिनी सखा; the QR code downloads as a PDF; the phone layout styles (webui/responsive.py) on every
    page, only for narrow or touch screens
  - app_pages/calculator.py: browse and search, the ready-filled form, Calculate (result, "no AI used",
    history), a wrong input gives a message, physics / chemistry / computer science
  - app_pages/password.py: password, passphrase, PIN and the strength check
  - app_pages/dice.py: a roll (faces, total, chances), d20, history
  - app_pages/world_clock.py: city cards, the converter, an unknown city

How to run (from any folder):  python tests/test_tool_pages.py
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

import inspect
import logging
import os
import shutil
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, PROJECT_ROOT)
os.chdir(PROJECT_ROOT)
logging.getLogger("streamlit").setLevel(logging.ERROR)
DB_FOLDER = tempfile.mkdtemp(prefix="assistant5_tools_test_")
os.environ["DATABASE_URL"] = f"sqlite:///{(Path(DB_FOLDER) / 'tools.db').as_posix()}"
from streamlit.testing.v1 import AppTest

from toolbox import ToolboxError, auth, calculator_forms as cf, database
from toolbox.maths import _core, catalog

fails = 0
APP_FILE = str(Path(PROJECT_ROOT) / "app.py")
USERS = {"count": 0}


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
        print("FAIL", label, "-> got", repr(got)[:300], "expected", repr(expected)[:200])


def raises(label, function, *args, **kwargs):
    """
    Check that a call raises ToolboxError.

    Inputs:
        label (str):       name of the check
        function (callable): the call
        *args, **kwargs:   its inputs

    Returns:
        str: the error text ("" when nothing was raised, which counts as a failure).
    """
    try:
        function(*args, **kwargs)
    except ToolboxError as error:
        return str(error)
    check(label + " raises ToolboxError", "no error", "ToolboxError")
    return ""


def start(page=None):
    """
    Start the app signed in as a new test account and open a page.

    Inputs:
        page (str | None): A page file such as "app_pages/calculator.py" (None = the Chat page).

    Returns:
        AppTest: the app after the page was drawn.
    """
    USERS["count"] += 1
    user = auth.public_user(database.create_user(f"tools{USERS['count']}@example.com", is_verified=True))
    at = AppTest.from_file(APP_FILE, default_timeout=120)
    at.session_state["user"] = user
    at.run()
    if page:
        at.switch_page(page).run()
    return at


def texts(at):
    """
    All Markdown, caption, code, message and metric text on the page, joined.

    Inputs:
        at (AppTest): the running app

    Returns:
        str: the text
    """
    parts = []
    for kind in ("markdown", "caption", "code", "error", "warning", "info", "success", "title"):
        try:
            parts += [str(element.value) for element in getattr(at, kind)]
        except Exception:
            pass
    try:
        parts += [f"{m.label} {m.value}" for m in at.metric]
    except Exception:
        pass
    return "\n".join(parts)


def button(at, label, where="main"):
    """
    The first button with this label.

    Inputs:
        at (AppTest): the running app
        label (str):  the button's label
        where (str):  "main" or "sidebar"

    Returns:
        the button element (or None).
    """
    area = at.sidebar if where == "sidebar" else at.main
    return next((b for b in area.button if b.label == label), None)


def no_exceptions(label, at):
    """
    Check that the page raised no exception.

    Inputs:
        label (str):  name of the check
        at (AppTest): the running app

    Returns:
        None.
    """
    check(label + " no exception", [str(e.value)[:200] for e in at.exception], [])


try:
    # ---------------- calculator_forms: loading and grouping ----------------
    check("subjects load", cf.load_subjects(), {"math": None, "physics": None, "chemistry": None, "cs": None})
    totals = cf.counts()
    check("every subject has calculators", all(totals[s] > 50 for s in cf.SUBJECT_PACKAGES), True)
    check("counts add up", sum(totals.values()), len(_core.REGISTRY))
    groups = cf.catalogue("physics")
    check("physics stages in roadmap order", list(groups)[:2], ["primary", "middle"])
    check("every physics calculator grouped once",
          sum(len(n) for topics in groups.values() for n in topics.values()), totals["physics"])
    check("maths 'advanced' is master's work", "masters" in cf.catalogue("math"), True)
    raises("unknown subject", cf.catalogue, "biology")
    check("stage of ml", cf.stage_of("ml"), "masters")

    # ---------------- safe reading of values ----------------
    check("integer", cf.parse_value("42"), 42)
    check("negative float", cf.parse_value("-2.5"), -2.5)
    check("arithmetic", cf.parse_value("2**61 - 1"), 2 ** 61 - 1)
    check("list", cf.parse_value("[1, 2, 3]"), [1, 2, 3])
    check("matrix", cf.parse_value("[[1, 0], [0, 1]]"), [[1, 0], [0, 1]])
    check("dict", cf.parse_value("{'a': 1}"), {"a": 1})
    check("bool", cf.parse_value("True"), True)
    check("pi", round(cf.parse_value("2*pi"), 6), round(2 * 3.141592653589793, 6))
    check("formula stays text", cf.parse_value("3x + 5 = 20"), "3x + 5 = 20")
    check("caret stays text", cf.parse_value("x^2 + 1"), "x^2 + 1")
    check("code is never run", cf.parse_value("__import__('os').getcwd()"), "__import__('os').getcwd()")
    check("huge power is not worked out", cf.parse_value("10**100000"), "10**100000")
    check("text kind keeps digits as text", cf.parse_value("2024", "text"), "2024")
    check("text kind strips quotes", cf.parse_value("'H2O'", "text"), "H2O")
    check("many from commas", cf.parse_value("12, 18, 24", "many"), [12, 18, 24])
    check("many single", cf.parse_value("7", "many"), [7])
    check("keywords", cf.parse_value("a=6, b=10, height=4", "keywords"), {"a": 6, "b": 10, "height": 4})
    raises("keywords need names", cf.parse_value, "6, 10", "keywords")
    check("empty is missing", cf.parse_value("   ") is cf.MISSING, True)
    check("show text that looks like a number keeps quotes", cf.show_value("5"), "'5'")
    check("show plain text", cf.show_value("3x + 5 = 20"), "3x + 5 = 20")
    check("show list", cf.show_value([1, 2]), "[1, 2]")
    check("show many", cf.show_value([12, 18], "many"), "12, 18")

    # ---------------- forms: every calculator's example round-trips ----------------
    mismatched = []
    for name, info in _core.REGISTRY.items():
        parameters = inspect.signature(info["function"]).parameters
        expected = {}
        for key, value in cf.example_inputs(name).items():
            kind = parameters[key].kind
            if kind is inspect.Parameter.VAR_KEYWORD:
                expected.update(value)
            elif kind is inspect.Parameter.VAR_POSITIONAL:
                expected[key] = list(value)
            else:
                expected[key] = value
        try:
            got = cf.build_inputs(name, {f["name"]: f["text"] for f in cf.form_fields(name)})
        except ToolboxError as error:
            mismatched.append((name, str(error)))
            continue
        for key in list(got):                           # defaults shown in the form are not in the example
            p = parameters.get(key)
            if p is not None and key not in expected and p.default is not inspect.Parameter.empty \
                    and got[key] == p.default:
                del got[key]
        if got != expected:
            mismatched.append((name, got, expected))
    check("every example round-trips through the form", mismatched[:5], [])
    fields = cf.form_fields("compound_interest")
    check("fields in signature order", [f["name"] for f in fields][:3], ["principal", "rate", "years"])
    check("fields filled from the example", [f["text"] for f in fields][:3], ["1000", "5", "3"])
    check("optional field", fields[-1]["required"], False)
    message = raises("required field", cf.build_inputs, "compound_interest", {"principal": "", "rate": "5",
                                                                               "years": "3"})
    check("required field names it", "principal" in message, True)
    hcf = cf.form_fields("hcf")
    check("*numbers is a 'many' field", (hcf[0]["kind"], hcf[0]["required"]), ("many", True))
    check("**extras is a 'keywords' field", cf.form_fields("area_2d")[-1]["kind"], "keywords")
    check("formula field is text", cf.form_fields("solve_linear")[0]["kind"], "text")
    raises("unknown calculator", cf.form_fields, "no_such_calculator")

    # ---------------- run, result view, time limit, search ----------------
    outcome = cf.run("compound_interest", {"principal": "1000", "rate": "5", "years": "3"})
    check("run gives the calculator's answer", outcome["result"], catalog.compute("compound_interest",
                                                                                   principal=1000, rate=5, years=3))
    check("run reports the time", outcome["seconds"] >= 0, True)
    check("run with *numbers", cf.run("hcf", {"numbers": "12, 18, 24"})["result"],
          catalog.compute("hcf", numbers=[12, 18, 24]))
    raises("calculator error is a message", cf.run, "divide", {"a": "1", "b": "0"})
    original = catalog.compute
    catalog.compute = lambda *a, **k: time.sleep(2)
    try:
        message = raises("time limit", cf.run, "add", {"a": "1", "b": "2"}, time_limit=0.2)
        check("time limit message", "took longer" in message, True)
    finally:
        catalog.compute = original
    view = cf.result_view({"answer": 5, "steps": ["a", "b"], "table": [[1, 2]]})
    check("headline", view["headline"], [("answer", "5")])
    check("steps", view["steps"], ["a", "b"])
    check("details", view["details"], {"table": [[1, 2]]})
    check("plain answer", cf.result_view(7)["headline"], [("answer", "7")])
    check("search finds compound interest", "compound_interest" in cf.search("compound interest", "math"), True)
    check("search in physics", bool(cf.search("ohm", "physics")), True)
    check("search with no meaningful words", cf.search("the of", "math"), [])
    check("describe", cf.describe("compound_interest")["stage"], "middle")

    # ---------------- app: navigation and the left panel ----------------
    chat = start()
    no_exceptions("chat", chat)
    for label in ("Apply role", "Sign out", "Clear chat"):
        check(f"chat page left panel has {label}", button(chat, label, "sidebar") is not None, True)
    for page, name in (("app_pages/calculator.py", "calculator"), ("app_pages/password.py", "password"),
                       ("app_pages/dice.py", "dice"), ("app_pages/world_clock.py", "clock"),
                       ("app_pages/translate.py", "anuvada"), ("app_pages/account.py", "account")):
        at = start(page)
        no_exceptions(name, at)
        check(f"{name}: left panel persona", button(at, "Apply role", "sidebar") is not None, True)
        check(f"{name}: left panel account box", button(at, "Sign out", "sidebar") is not None, True)
        check(f"{name}: left panel settings", any(t.label == "Remember the conversation" for t in at.sidebar.toggle),
              True)
        check(f"{name}: no chat-only actions", button(at, "Clear chat", "sidebar"), None)
        check(f"{name}: no files panel in the left panel", len(at.sidebar.get("file_uploader")), 0)
        page_styles = "\n".join(str(getattr(e, "value", "") or getattr(e, "body", "")) for e in at.html)
        check(f"{name}: phone layout styles", "@media (max-width: 640px)" in page_styles, True)
        if name in ("password", "dice", "clock"):              # the tool pages have no upload at all
            check(f"{name}: no upload anywhere", len(at.get("file_uploader")), 0)
        at.session_state["avatar_mode"] = "upload"
        at.run()
        check(f"{name}: no avatar picture upload off the Chat page", len(at.get("file_uploader")) == 0 or
              name == "anuvada", True)
    check("chat page: files panel", len(chat.sidebar.get("file_uploader")) >= 1, True)
    check("chat page: password, dice and clock buttons gone",
          [b.label for b in chat.button if b.label in ("Strong password", "Roll dice", "World clock")], [])
    from webui import responsive
    phone = responsive.css()
    check("phone styles only on narrow or touch screens", (phone.count("@media"), "(pointer: coarse)" in phone), (2, True))
    check("phone styles: 16 px text boxes, 44 px tap targets, scrolling tables",
          ("font-size: 16px" in phone, "min-height: 44px" in phone, "overflow-x: auto" in phone), (True, True, True))
    check("phone styles leave the sidebar to Streamlit", "stSidebar" in phone, False)
    import app as web_app
    from toolbox import APP_NAME
    check("the app's name", (web_app.APP_TITLE, APP_NAME), ("विद्यावर्धिनी सखा", "विद्यावर्धिनी सखा"))
    from toolbox import password_generator
    qr = web_app.qr_pdf(web_app.qr_art_to_png(password_generator.password_qr_code("hello")["terminal"]))
    check("QR code download is a PDF", qr[:4], b"%PDF")
    check("broken QR picture still downloads", web_app.qr_pdf(b"not a picture"), b"not a picture")
    source = Path(APP_FILE).read_text(encoding="utf-8")
    for page in ("calculator", "password", "dice", "world_clock"):
        check(f"{page} page in the top bar", f'st.Page("app_pages/{page}.py"' in source, True)

    # ---------------- calculator page ----------------
    calc = start("app_pages/calculator.py")
    check("calculator title", "Calculator" in texts(calc), True)
    check("ready-filled form", any(t.value for t in calc.main.text_input), True)
    button(calc, "Calculate").click().run()
    no_exceptions("calculate", calc)
    check("result shown", "no AI used" in texts(calc), True)
    check("history kept", len(calc.session_state["calc_history"]), 1)
    calc.session_state["calc_mode"] = "search"
    calc.run()
    query = next(t for t in calc.main.text_input if t.key == "calc_query_math")
    query.set_value("compound interest").run()
    check("search picks compound interest", calc.session_state["calc_pick_search_math"], "compound_interest")
    principal = next(t for t in calc.main.text_input if t.key == "calc_in_compound_interest_principal")
    principal.set_value("abc")                          # a form: the typed value is sent with the submit
    button(calc, "Calculate").click().run()
    no_exceptions("wrong input", calc)
    check("wrong input is a message", bool(calc.error), True)
    for subject in ("physics", "chemistry", "cs"):
        page = start("app_pages/calculator.py")
        page.session_state["calc_subject"] = subject
        page.run()
        button(page, "Calculate").click().run()
        no_exceptions(f"calculate {subject}", page)
        check(f"{subject} calculator works", "no AI used" in texts(page), True)

    # ---------------- password page ----------------
    pw = start("app_pages/password.py")
    button(pw, "Generate").click().run()
    no_exceptions("password", pw)
    made = pw.session_state["pw_results"]["items"][0]["password"]
    check("password length", len(made), 20)
    check("password shown in a copy box", any(c.value == made for c in pw.code), True)
    check("strength shown", "bits" in texts(pw), True)
    pw.session_state["pw_kind"] = "passphrase"
    pw.run()
    button(pw, "Generate").click().run()
    check("passphrase words", len(pw.session_state["pw_results"]["items"][0]["passphrase"].split("-")), 6)
    pw.session_state["pw_kind"] = "pin"
    pw.run()
    button(pw, "Generate").click().run()
    check("pin digits", pw.session_state["pw_results"]["items"][0]["pin"].isdigit(), True)
    pw.session_state["pw_kind"] = "check"
    pw.run()
    next(t for t in pw.main.text_input if t.key == "pw_check_text").set_value("password123").run()
    no_exceptions("check", pw)
    check("weak password found", "Weak" in texts(pw) and "Use at least 12 characters" in texts(pw), True)

    # ---------------- dice page ----------------
    dice_page = start("app_pages/dice.py")
    button(dice_page, "Roll").click().run()
    no_exceptions("dice", dice_page)
    last = dice_page.session_state["dice_last"]
    check("two six-sided dice", (last["count"], last["sides"]), (2, 6))
    check("total metric", any(m.label == "Total" and str(m.value) == str(last["total"]) for m in dice_page.metric), True)
    check("chances shown", "ways out of 36" in texts(dice_page), True)
    dice_page.session_state["dice_preset"] = 20
    dice_page.run()
    button(dice_page, "Roll").click().run()
    check("d20", dice_page.session_state["dice_last"]["sides"], 20)
    check("history", len(dice_page.session_state["dice_history"]), 2)

    # ---------------- world clock page ----------------
    clock = start("app_pages/world_clock.py")
    no_exceptions("clock", clock)
    check("city cards", all(city in texts(clock) for city in ("Mumbai", "Tokyo")), True)
    check("UTC offsets", "UTC+05:30" in texts(clock), True)
    button(clock, "Convert").click().run()
    no_exceptions("convert", clock)
    check("converted", "London" in "\n".join(s.value for s in clock.success), True)
    clock.session_state["clock_cities"] = ["Mumbai", "Atlantis-on-Mars"]
    clock.run()
    no_exceptions("unknown city", clock)
    check("unknown city is a message", bool(clock.error), True)
finally:
    try:
        for cached in list(database._engines.values()):
            cached.dispose()
        database.reset_engines()
    except Exception:
        pass
    shutil.rmtree(DB_FOLDER, ignore_errors=True)
print("FAILURES:", fails)
