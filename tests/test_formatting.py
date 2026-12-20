r"""
tests/test_formatting.py

Tests for toolbox/formatting.py - readable maths in AI answers:
  - latex_to_text: fractions, roots, powers, indices, Greek letters, operators, \text, \left/\right,
    unknown commands, broken input
  - for_streamlit: the reported example "[ M = \frac{275625}{525} = 525 ]" becomes a display formula,
    \[..\] / \(..\) / ( ..latex.. ) are converted, real $..$ formulas are kept, prices are escaped,
    LaTeX outside formulas becomes text, code / checkboxes / links are never touched
  - for_terminal: formulas become plain readable text
  - math_instruction: the rule for the AI
  - assistant_5: the rule is in the system prompt (web and terminal versions), terminal answers
    are printed readably
  - app.py: AI answers are shown with the formula drawn (AppTest), quick-command output unchanged

How to run (from any folder):  python tests/test_formatting.py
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

import contextlib
import io
import sys

sys.path.insert(0, PROJECT_ROOT)
from toolbox import formatting as f

fails = 0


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


REPORTED = r"[ M = \frac{275625}{525} = 525 ]"

try:
    # ---------------- latex_to_text ----------------
    cases = {
        r"M = \frac{275625}{525} = 525": "M = 275625/525 = 525",
        r"\frac{a+b}{c-d}": "(a+b)/(c-d)",
        r"\dfrac{1}{2}": "1/2",
        r"x^{2} + y^2 + z^{10}": "x² + y² + z¹⁰",
        r"x^{n+1}": "xⁿ⁺¹",
        r"e^{i\pi}": "e^(iπ)",
        r"x_{1} + a_n": "x₁ + aₙ",
        r"\sqrt{16} = 4": "√16 = 4",
        r"\sqrt{b^2-4ac}": "√(b²-4ac)",
        r"\sqrt[3]{27}": "∛27",
        r"\alpha \times \beta \div \gamma": "α × β ÷ γ",
        r"a \leq b \geq c \neq d \approx e": "a ≤ b ≥ c ≠ d ≈ e",
        r"\pm \infty": "± ∞",
        r"90^\circ": "90°",
        r"\text{area} = \pi r^2": "area = π r²",
        r"\left( \frac{1}{2} \right)": "( 1/2 )",
        r"\sin \theta + \log x": "sin θ + log x",
        r"\sum_{i=1}^{n} i": "Σᵢ₌₁ⁿ i",
        r"\binom{5}{2}": "C(5, 2)",
        r"50\%": "50%",
        r"\unknowncmd{x}": "unknowncmdx",
        r"\frac{1}{": "1/",
        "": "",
    }
    for source, expected in cases.items():
        check(f"latex_to_text {source!r}", f.latex_to_text(source), expected)

    # ---------------- for_streamlit (web) ----------------
    check("reported example -> display formula", f.for_streamlit(REPORTED), "$$\nM = \\frac{275625}{525} = 525\n$$")
    check("\\[ \\] -> display formula",
          f.for_streamlit("The mass is:\n\\[ M = \\frac{275625}{525} = 525 \\]\nSo M is 525."),
          "The mass is:\n\n$$\nM = \\frac{275625}{525} = 525\n$$\n\nSo M is 525.")
    check("\\( \\) -> inline", f.for_streamlit(r"Use \( x^2 + 1 \) here."), "Use $x^2 + 1$ here.")
    check("( latex ) -> inline", f.for_streamlit(r"So ( \sqrt{16} = 4 ) holds."), "So $\\sqrt{16} = 4$ holds.")
    check("real inline formula kept", f.for_streamlit(r"Quadratic: $x = \frac{-b \pm \sqrt{b^2-4ac}}{2a}$"),
          r"Quadratic: $x = \frac{-b \pm \sqrt{b^2-4ac}}{2a}$")
    check("$$ $$ on its own lines", f.for_streamlit(r"$$\sum_{i=1}^{n} x_i$$"), "$$\n\\sum_{i=1}^{n} x_i\n$$")
    check("prices escaped, formula kept", f.for_streamlit("It costs $5 and $10, where $r$ is the rate."),
          "It costs \\$5 and \\$10, where $r$ is the rate.")
    check("price only", f.for_streamlit("Total: $1,250.00"), "Total: \\$1,250.00")
    check("already escaped price untouched", f.for_streamlit("Costs \\$5"), "Costs \\$5")
    check("bare latex -> text", f.for_streamlit(r"The answer is \frac{1}{2} and \theta \leq 90^\circ."),
          "The answer is 1/2 and θ ≤ 90°.")
    check("plain text unchanged", f.for_streamlit("Hello **world**, 2 + 2 = 4."), "Hello **world**, 2 + 2 = 4.")
    check("checkboxes and links unchanged", f.for_streamlit("- [ ] task\n- [x] done\nSee [link](http://a.com)"),
          "- [ ] task\n- [x] done\nSee [link](http://a.com)")
    check("bracketed words unchanged", f.for_streamlit("[ Note: see page 3 ]"), "[ Note: see page 3 ]")
    check("code untouched", f.for_streamlit("Run `echo $HOME` and\n```\n\\frac{a}{b} $x$\n```"),
          "Run `echo $HOME` and\n```\n\\frac{a}{b} $x$\n```")
    check("multi-line formula joined",
          f.for_streamlit("\\[ a = 1 +\n 2 \\]"), "$$\na = 1 + 2\n$$")
    check("empty", f.for_streamlit(""), "")
    check("not text", f.for_streamlit(None), "")

    # ---------------- for_terminal ----------------
    check("terminal: reported example", f.for_terminal(REPORTED), "    M = 275625/525 = 525")
    check("terminal: display in a sentence",
          f.for_terminal("The mass is:\n\\[ M = \\frac{275625}{525} = 525 \\]\nSo M is 525."),
          "The mass is:\n    M = 275625/525 = 525\nSo M is 525.")
    check("terminal: inline", f.for_terminal(r"Use $x^2 + 1$ and \( \sqrt{9} \)."), "Use x² + 1 and √9.")
    check("terminal: prices kept", f.for_terminal("It costs $5 and $10."), "It costs $5 and $10.")
    check("terminal: bare latex", f.for_terminal(r"so \alpha \approx 0.5"), "so α ≈ 0.5")
    check("terminal: code untouched", f.for_terminal("`\\frac{a}{b}`"), "`\\frac{a}{b}`")
    check("terminal: plain unchanged", f.for_terminal("Line one\nLine two\n"), "Line one\nLine two\n")

    # ---------------- the AI's instructions ----------------
    check("web rule mentions $$", "$$" in f.math_instruction(True), True)
    check("terminal rule says plain text", "not LaTeX" in f.math_instruction(False), True)

    # ---------------- assistant_5 ----------------
    with contextlib.redirect_stdout(io.StringIO()):
        import assistant_5 as a5
    with a5.use_state(a5.new_state(web=True)):
        check("web prompt has web rule", f.math_instruction(True) in a5.build_system_prompt("a tutor", []), True)
    check("terminal prompt has terminal rule", f.math_instruction(False) in a5.build_system_prompt("a tutor", []),
          True)
    from types import SimpleNamespace as NS
    client = NS(chat=NS(completions=NS(create=lambda **kw: NS(choices=[NS(message=NS(content=REPORTED,
                                                                                     tool_calls=None))]))))
    printed = io.StringIO()
    saved = dict(a5.STATE)
    try:
        a5.STATE["recorder"] = None
        with contextlib.redirect_stdout(printed):
            a5.answer_once(client, "m", "https://api.openai.com/v1", "a tutor", "what is M?")
    finally:
        a5.STATE.clear()
        a5.STATE.update(saved)
    check("terminal answer printed readably", "M = 275625/525 = 525" in printed.getvalue(), True)
    check("no raw latex printed", "\\frac" in printed.getvalue(), False)

    # ---------------- app.py: the formula is drawn ----------------
    import app
    check("app formats AI replies", app.format_ai_reply(REPORTED), f.for_streamlit(REPORTED))
except Exception as error:                                    # an unexpected crash counts as a failure
    import traceback
    traceback.print_exc()
    fails += 1
    print(f"FAIL unexpected error: {type(error).__name__}: {error}")

print(f"FAILURES: {fails}")
sys.exit(1 if fails else 0)
