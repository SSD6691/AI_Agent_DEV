"""
tests/test_rich_output.py

Tests for drawing answers with LaTeX (toolbox/math_latex.py and webui/rich_output.py), no network, no AI:
  - numbers: whole numbers, decimals to 10 digits, very large / small numbers as a × 10^b, infinity
  - expressions: powers (^, **, Unicode ²), implicit products, fractions, square roots, functions, log with a
    base, factorials, |x|, (mod m), subscripts, Greek names, π; words and code are never read as formulas;
    nothing is ever run (a text with __import__ gives None)
  - chemistry: formulas and equations with subscripts, charges and arrows; plain words are not chemistry
  - matrices and lists (only numbers and formulas; words and text art stay text)
  - text inside formulas (Devanagari, special characters, the middle dot)
  - steps of working: "Subtract 5 …: 3x = 15", "Area = πr²", AI-style \\[ \\] repaired, prices escaped,
    ranges, dates and "1/2 cup" left as text
  - answer_parts: the final answer (latex entry, then answer / roots / balanced ..., then the first formula),
    items, steps, tables, details, a plain number, a broken value
  - sandhi_latex: वसुधैव = वसुधा + एव and a verb root as √गम्
  - every calculator example's answer (all 1,070) splits into parts without an error
  - the pages (Streamlit AppTest): the Calculator draws its answer with st.latex in the highlighted box; the
    अनुवाद rules panel shows the sandhi equations (when the Sanskrit data is installed); notes with $ and * are
    escaped

How to run (from any folder):  python tests/test_rich_output.py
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

import logging
import os
import shutil
import sys
import tempfile
from pathlib import Path

DB_FOLDER = tempfile.mkdtemp(prefix="assistant5_rich_output_test_")
os.environ["DATABASE_URL"] = f"sqlite:///{(Path(DB_FOLDER) / 'rich.db').as_posix()}"
sys.path.insert(0, PROJECT_ROOT)
os.chdir(PROJECT_ROOT)
logging.getLogger("streamlit").setLevel(logging.ERROR)

from toolbox import auth, calculator_forms as forms, database, math_latex as ml, parallel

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


try:
    # ---------------- numbers ----------------
    check("whole number", ml.number_latex(12), "12")
    check("float that is whole", ml.number_latex(3.0), "3")
    check("decimal", ml.number_latex(3.14159265358979), "3.141592654")
    check("small", ml.number_latex(0.000012), "1.2 \\times 10^{-5}")
    check("large", ml.number_latex(6.02214076e23), "6.022141 \\times 10^{23}")
    check("infinity", (ml.number_latex(float("inf")), ml.number_latex(float("-inf"))), ("\\infty", "-\\infty"))

    # ---------------- expressions ----------------
    cases = {
        "x^2(x*cos(x) + 3sin(x))": "x^{2} \\left(x \\cos\\left(x\\right) + 3 \\sin\\left(x\\right)\\right)",
        "x**2 + 2*x + 1 = 0": "x^{2} + 2 x + 1 = 0",
        "(20 - 5)/3": "\\frac{20 - 5}{3}",
        "sqrt(16) = 4": "\\sqrt{16} = 4",
        "√16": "\\sqrt{16}",
        "x ≡ 45 (mod 50)": "x \\equiv 45 \\pmod{50}",
        "3x² - 2x": "3 x^{2} - 2 x",
        "2*3*4": "2 \\times 3 \\times 4",
        "log(8, 2)": "\\log_{2}\\left(8\\right)",
        "e^(i*pi) + 1 = 0": "e^{i \\pi} + 1 = 0",
        "x_1 + x2": "x_{1} + x_{2}",
        "-x^2": "-x^{2}",
        "5!": "5!",
        "|x - 3| < 2": "\\left|x - 3\\right| < 2",
        "a <= b": "a \\le b",
        "theta + alpha": "\\theta + \\alpha",
    }
    for text, latex in cases.items():
        check(f"expr {text}", ml.expr_latex(text), latex)
    for text in ("hello world", "Compound interest", "__import__('os').system('x')", "x = (", "", "a" * 500):
        check(f"not a formula: {text[:20]!r}", ml.expr_latex(text), None)
    check("looks like a formula", (ml.looks_like_formula("3x + 5 = 20"), ml.looks_like_formula("two real roots"),
                                   ml.looks_like_formula("45213")), (True, False, False))

    # ---------------- chemistry ----------------
    check("equation", ml.chem_latex("4 Fe + 3 O₂ → 2 Fe₂O₃"),
          "4\\,\\mathrm{Fe} + 3\\,\\mathrm{O_{2}} \\rightarrow 2\\,\\mathrm{Fe_{2}O_{3}}")
    check("brackets", ml.chem_latex("Ca(OH)₂"), "\\mathrm{Ca(OH)_{2}}")
    check("charges and equilibrium", ml.chem_latex("CH₃COOH ⇌ CH₃COO⁻ + H⁺"),
          "\\mathrm{CH_{3}COOH} \\rightleftharpoons \\mathrm{CH_{3}COO^{-}} + \\mathrm{H^{+}}")
    check("ion", ml.chem_latex("SO₄²⁻"), "\\mathrm{SO_{4}^{2-}}")
    check("ASCII digits", ml.chem_latex("H2SO4"), "\\mathrm{H_{2}SO_{4}}")
    check("not chemistry", (ml.chem_latex("Hello"), ml.chem_latex("two real roots"), ml.is_chemical("NaCl")),
          (None, None, False))

    # ---------------- matrices, lists, text ----------------
    check("matrix", ml.matrix_latex([[4, -1], [-7, 2]]), "\\begin{bmatrix} 4 & -1 \\\\ -7 & 2 \\end{bmatrix}")
    check("ragged rows are not a matrix", ml.matrix_latex([[1, 2], [3]]), None)
    check("number list", ml.value_latex([3.0, 2.0]), "\\left[3,\\ 2\\right]")
    check("words and text art stay text", (ml.value_latex(["apple", "pear"]), ml.value_latex(["··█", "·█·"])),
          (None, None))
    check("exact with decimal", ml.value_latex({"exact": "1/3", "decimal": 0.3333333333}),
          "\\frac{1}{3} \\approx 0.3333333333")
    check("exact equals decimal", ml.value_latex({"exact": "1", "decimal": 1.0}), "1")
    check("latex entry wins", ml.value_latex({"latex": "x^{2}", "exact": "x**2"}), "x^{2}")
    check("booleans are text", ml.value_latex(True), None)
    check("Devanagari and special characters in text", ml.text_latex("वसुधा {x} $5 a·b"),
          "\\text{वसुधा \\{x\\} \\$5 a}{\\cdot}\\text{b}")
    check("markdown escape", ml.md_escape("a*b_c $5 | x [y]"), "a\\*b\\_c \\$5 | x \\[y\\]")

    # ---------------- steps ----------------
    steps = {
        "Subtract 5 from both sides: 3x = 15.": "Subtract 5 from both sides: $3 x = 15$.",
        "x = (20 - 5)/3 = 5": "$x = \\frac{20 - 5}{3} = 5$",
        "Area = pi*r^2 = 12.566": "Area = $\\pi r^{2} = 12.566$",
        "Step 2: a = 5 and b = -3": "Step 2: $a = 5$ and $b = -3$",
        "Then 2*x/3 + y": "Then $\\frac{2 x}{3} + y$",
        "Price is $5 and $10": "Price is \\$5 and \\$10",
        "Pages 3-4 and 2026/12/23": "Pages 3-4 and 2026/12/23",
        "Use 1/2 cup": "Use 1/2 cup",
        "Multiply both sides by 2": "Multiply both sides by 2",
        "The answer is $x^2$ already": "The answer is $x^2$ already",
    }
    for text, markdown in steps.items():
        check(f"step {text}", ml.step_markdown(text), markdown)
    check("AI display brackets repaired", ml.step_markdown("\\[ M = \\frac{1}{2} \\]"), "$$\nM = \\frac{1}{2}\n$$")
    check("code left alone", ml.step_markdown("run `x = 2*y`"), "run `x = 2*y`")

    # ---------------- answer_parts ----------------
    parts = ml.answer_parts({"derivative": "x^2 cos(x)", "exact": "x**2*cos(x)", "latex": "x^{2} \\cos x"})
    check("latex entry is the final answer", (parts["final"]["label"], parts["final"]["latex"], parts["items"]),
          ("Derivative", "x^{2} \\cos x", []))
    parts = ml.answer_parts({"discriminant": 1, "root_type": "two real roots", "roots": [3.0, 2.0]})
    check("roots are the final answer", (parts["final"]["label"], [i["label"] for i in parts["items"]]),
          ("Roots", ["Discriminant", "Root type"]))
    parts = ml.answer_parts({"formula": "Ca(OH)₂", "molar mass (g/mol)": 74.092,
                             "composition": [{"element": "Ca", "atoms": 1}], "steps": ["x = (20-5)/3 = 5"],
                             "big": {"nested": [1, {"a": 2}]}})
    check("tables, steps, details", (parts["tables"][0]["label"], parts["steps"], parts["details"]),
          ("Composition", ["$x = \\frac{20 - 5}{3} = 5$"], {"big": {"nested": [1, {"a": 2}]}}))
    check("plain number", ml.answer_parts(42)["final"], {"label": "Answer", "latex": "42", "text": "42"})
    check("text answer", ml.answer_parts("two real roots")["final"]["latex"], None)

    # ---------------- sandhi ----------------
    rules = {"analysis": {"groups": [
        {"surface": "वसुधैव", "split": True, "words": [{"word": "वसुधा", "stem": "वसुधा"}, {"word": "एव", "stem": ""}]},
        {"surface": "गच्छति", "split": False, "words": [{"word": "गच्छति", "stem": "√गम्"}]},
        {"surface": "रामः", "split": False, "words": [{"word": "रामः", "stem": "राम"}]}]}}
    check("sandhi equations", ml.sandhi_latex(rules),
          ["\\text{वसुधैव} = \\text{वसुधा} + \\text{एव}", "\\text{गच्छति}\\,\\scriptstyle(\\sqrt{\\text{गम्}})"])
    check("no analysis", (ml.sandhi_latex(None), ml.sandhi_latex({"analysis": {"groups": "odd"}})), ([], []))

    # ---------------- every calculator example ----------------
    from toolbox.maths._core import REGISTRY
    forms.load_subjects()

    def split_example(name):
        """
        Run one calculator's example and split its answer.

        Inputs:
            name (str): The calculator.

        Returns:
            tuple[str, str]: (name, "ok" / "no answer" / the error).
        """
        try:
            result = forms.run(name, {f["name"]: f["text"] for f in forms.form_fields(name)}, time_limit=20)["result"]
        except Exception:                               # an example that cannot run is not this file's concern
            return name, "no answer"
        try:
            ml.answer_parts(result)
            return name, "ok"
        except Exception as error:
            return name, f"{type(error).__name__}: {error}"

    outcomes = parallel.map_threads(split_example, list(REGISTRY), workers=8)
    broken = [value for status, value in outcomes if status != "ok" or value[1] not in ("ok", "no answer")]
    check("every calculator answer splits into parts", broken, [])
    check("almost every example answered", sum(1 for s, v in outcomes if s == "ok" and v[1] == "ok") > 1000, True)

    # ---------------- the pages ----------------
    from streamlit.testing.v1 import AppTest
    user = auth.public_user(database.create_user("rich@example.com", is_verified=True))
    app = AppTest.from_file(APP_FILE, default_timeout=120)
    app.session_state["user"] = user
    app.run()
    app.switch_page("app_pages/calculator.py").run()
    next(b for b in app.main.button if b.label == "Calculate").click().run()
    check("calculator runs", [str(e.value)[:200] for e in app.exception], [])
    check("answer drawn with st.latex", len(app.latex) >= 1, True)
    check("no AI caption kept", any("no AI used" in str(c.value) for c in app.caption), True)
    check("answer box styles", any("answer_final_" in str(getattr(h, "value", "")) for h in app.html), True)

    from toolbox.anuvada import sanskrit
    if sanskrit.ready():
        app.switch_page("app_pages/translate.py").run()
        app.text_area(key="anuvada_text").set_value("वसुधैव कुटुम्बकम्")
        app.selectbox(key="anuvada_from").set_value("sanskrit")
        app.multiselect(key="anuvada_to").set_value(["english"])
        next(b for b in app.main.button if b.label == "Translate").click().run()
        check("अनुवाद runs", [str(e.value)[:200] for e in app.exception], [])
        check("sandhi equation drawn", any("\\text{वसुधैव} = \\text{वसुधा}" in str(m.value) for m in app.markdown), True)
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
