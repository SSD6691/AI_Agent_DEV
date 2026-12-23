"""
toolbox/math_latex.py

Turns answers into LaTeX so the web app can draw them with KaTeX (Streamlit Markdown: $...$ inline, $$...$$ or
st.latex for a display formula). Used by the Calculator page (and its question solver), the chat and अनुवाद.

Nothing here ever runs code: expressions are read by a small tokenizer and parser written for this file
(numbers, names, + - * / ^ ** = < > ≤ ≥ ≠ ≈ ≡, brackets, function calls, √, Unicode powers). Anything it
cannot read safely gives None, and the caller shows the plain text instead - a wrong formula is worse than
plain text.

What this file provides:
    number_latex(x)        12 -> "12", 0.000012 -> "1.2 \\times 10^{-5}", 3.14159265358979 -> "3.141592654"
    expr_latex(text)       "x^2(x*cos(x) + 3sin(x))" -> "x^{2} \\left(x \\cos\\left(x\\right) + 3 \\sin\\left(x\\right)\\right)",
                           "(20-5)/3" -> "\\frac{20-5}{3}", "sqrt(16) = 4" -> "\\sqrt{16} = 4" (None if unreadable)
    chem_latex(text)       "4 Fe + 3 O₂ → 2 Fe₂O₃" -> "4\\,\\mathrm{Fe} + 3\\,\\mathrm{O_{2}} \\rightarrow 2\\,\\mathrm{Fe_{2}O_{3}}"
    matrix_latex(rows)     [[4, -1], [-7, 2]] -> "\\begin{bmatrix} 4 & -1 \\\\ -7 & 2 \\end{bmatrix}"
    text_latex(text)       any text (Devanagari too) as \\text{...} with LaTeX's special characters escaped
    value_latex(value)     any calculator value -> LaTeX, or None when plain text reads better
    step_markdown(step)    one step of working as Markdown: real LaTeX kept, AI-style LaTeX repaired
                           (formatting.for_streamlit), and plain maths such as "3x + 5 = 20" or "x^2" wrapped in $..$
    md_escape(text)        plain text made safe for Markdown ($, *, _ and friends escaped)
    answer_parts(value)    a calculator's answer split for display: the final answer, the other values (each as
                           LaTeX or text), the steps (Markdown), tables (lists of rows) and the remaining details
    sandhi_latex(rules)    the अनुवाद rules' sandhi splits as equations: \\text{वसुधैव} = \\text{वसुधा} + \\text{एव},
                           with verb roots as \\sqrt{\\text{गम्}}
"""

import math
import re

from toolbox import formatting

FUNCTIONS = {"sin", "cos", "tan", "cot", "sec", "csc", "arcsin", "arccos", "arctan", "sinh", "cosh", "tanh",
             "log", "ln", "exp", "lim", "max", "min", "det", "gcd", "deg", "arg"}
GREEK = {"alpha", "beta", "gamma", "delta", "epsilon", "zeta", "eta", "theta", "iota", "kappa", "lambda", "mu",
         "nu", "xi", "pi", "rho", "sigma", "tau", "upsilon", "phi", "chi", "psi", "omega", "Gamma", "Delta",
         "Theta", "Lambda", "Xi", "Pi", "Sigma", "Phi", "Psi", "Omega"}
SPECIAL_NAMES = {"oo": "\\infty", "inf": "\\infty", "infinity": "\\infty", "π": "\\pi", "I": "i"}
RELATIONS = {"=": "=", "==": "=", "<": "<", ">": ">", "<=": "\\le", ">=": "\\ge", "!=": "\\ne", "≤": "\\le",
             "≥": "\\ge", "≠": "\\ne", "≈": "\\approx", "≡": "\\equiv", "→": "\\to", "~": "\\sim"}
SUPERSCRIPTS = {"⁰": "0", "¹": "1", "²": "2", "³": "3", "⁴": "4", "⁵": "5", "⁶": "6", "⁷": "7", "⁸": "8", "⁹": "9",
                "⁻": "-", "⁺": "+", "ⁿ": "n"}
SUBSCRIPTS = {"₀": "0", "₁": "1", "₂": "2", "₃": "3", "₄": "4", "₅": "5", "₆": "6", "₇": "7", "₈": "8", "₉": "9"}
_TOKEN = re.compile(r"\s*(?:(?P<num>\d+(?:\.\d+)?(?:[eE][+-]?\d+)?)|(?P<name>[A-Za-z_][A-Za-z_0-9]*|π)"
                    r"|(?P<sup>[⁰¹²³⁴⁵⁶⁷⁸⁹⁻⁺ⁿ]+)|(?P<op>\*\*|<=|>=|!=|==|[-+*/^=(),<>!√≤≥≠≈≡±×÷·|]))")
_LATEX_SPECIAL = {"\\": "\\textbackslash{}", "{": "\\{", "}": "\\}", "$": "\\$", "&": "\\&", "#": "\\#",
                  "^": "\\^{}", "_": "\\_", "%": "\\%", "~": "\\~{}",
                  "·": "}{\\cdot}\\text{"}                   # KaTeX has no text-mode middle dot
_MD_SPECIAL = re.compile(r"([\\`*_\[\]$~])")          # what would start formatting, links or maths
STOP_WORDS = {"is", "so", "of", "to", "an", "in", "at", "by", "or", "as", "it", "be", "if", "we", "on", "no", "do",
              "up", "and", "the", "for", "not", "are", "was", "has", "its", "our", "you", "use", "all", "but"}
MAX_EXPR = 400                                     # longer texts are not parsed as one formula


class _Unreadable(Exception):
    """Raised inside the parser when a text is not a formula it can read safely."""


def md_escape(text):
    """
    Plain text made safe for Markdown: characters that would start formatting or maths are escaped.

    Inputs:
        text (str): Any text.

    Returns:
        str: The escaped text.
    """
    return _MD_SPECIAL.sub(r"\\\1", str(text if text is not None else ""))


def text_latex(text):
    """
    Text inside a formula: \\text{...} with LaTeX's special characters escaped (KaTeX draws Devanagari and other
    scripts in \\text with the page's fonts).

    Inputs:
        text (str): Any text.

    Returns:
        str: E.g. "\\text{वसुधा}".
    """
    return "\\text{" + "".join(_LATEX_SPECIAL.get(ch, ch) for ch in str(text)) + "}"


def number_latex(value):
    """
    A number as LaTeX: whole numbers as they are, decimals to 10 significant digits, very large or small numbers
    as a × 10^b.

    Inputs:
        value (int | float): The number.

    Returns:
        str: LaTeX ("\\infty", "-\\infty" or "\\text{NaN}" for those floats).
    """
    if isinstance(value, bool):
        return text_latex("yes" if value else "no")
    if isinstance(value, int):
        return str(value)
    number = float(value)
    if math.isnan(number):
        return text_latex("NaN")
    if math.isinf(number):
        return "\\infty" if number > 0 else "-\\infty"
    if number == int(number) and abs(number) < 1e15:
        return str(int(number))
    if abs(number) >= 1e9 or abs(number) < 1e-4:
        mantissa, exponent = f"{number:.6e}".split("e")
        mantissa = mantissa.rstrip("0").rstrip(".")
        return f"{mantissa} \\times 10^{{{int(exponent)}}}"
    return f"{number:.10g}"


# ---------------------------------------------------------------------------
# Expressions: tokenizer + a small precedence parser (never eval)
# ---------------------------------------------------------------------------
def _tokens(text):
    """
    Split an expression into tokens.

    Inputs:
        text (str): The expression.

    Returns:
        list[tuple[str, str]]: (kind, value) with kind "num", "name", "sup" or "op".

    Raises:
        _Unreadable: For any character the parser does not know.
    """
    out, position = [], 0
    text = text.strip()
    while position < len(text):
        match = _TOKEN.match(text, position)
        if not match or match.end() == position:
            raise _Unreadable(text[position:position + 10])
        kind = match.lastgroup
        out.append((kind, match.group(kind)))
        position = match.end()
        while position < len(text) and text[position].isspace():
            position += 1
    return out


class _Parser:
    """
    Reads tokens into LaTeX. Each rule returns (latex, kind); kind "group" marks a bracketed part, so a fraction
    or a power can drop the brackets.

    Inputs (constructor):
        tokens (list): From _tokens().

    Output:
        .parse() -> LaTeX string.
    """

    def __init__(self, tokens):
        """Remember the tokens. Inputs: tokens (list). Returns: None."""
        self.tokens, self.index = tokens, 0

    def peek(self):
        """The next token or None. Inputs: None. Returns: tuple | None."""
        return self.tokens[self.index] if self.index < len(self.tokens) else None

    def take(self, value=None):
        """
        Take the next token (checking its value when given).

        Inputs:
            value (str | None): The expected value.

        Returns:
            tuple: The token.

        Raises:
            _Unreadable: At the end, or for another value.
        """
        token = self.peek()
        if token is None or (value is not None and token[1] != value):
            raise _Unreadable(f"expected {value}")
        self.index += 1
        return token

    def parse(self):
        """Read the whole expression. Inputs: None. Returns: str (LaTeX). Raises: _Unreadable."""
        latex, _ = self.relation()
        if self.peek() is not None:
            raise _Unreadable("left over")
        return latex

    def relation(self):
        """a = b, a ≤ b ... Inputs: None. Returns: (latex, kind)."""
        left, kind = self.additive()
        while self.peek() and self.peek()[0] == "op" and self.peek()[1] in RELATIONS:
            symbol = RELATIONS[self.take()[1]]
            right, _ = self.additive()
            left, kind = f"{_show(left, kind)} {symbol} {right}", "relation"
        return left, kind

    def additive(self):
        """a + b - c, a ± b. Inputs: None. Returns: (latex, kind)."""
        left, kind = self.term()
        while self.peek() and self.peek()[1] in ("+", "-", "±"):
            symbol = {"±": "\\pm"}.get(self.take()[1], self.tokens[self.index - 1][1])
            right, right_kind = self.term()
            left, kind = f"{_show(left, kind)} {symbol} {_show(right, right_kind)}", "sum"
        return left, kind

    def _starts_atom(self):
        """Whether the next token can start a factor (for implicit multiplication). Returns: bool."""
        token = self.peek()
        return token is not None and (token[0] in ("num", "name") or token[1] in ("(", "√"))

    def term(self):
        """a * b, a / b, implicit products (3x, 2(x+1)). Inputs: None. Returns: (latex, kind)."""
        left, kind = self.unary()
        while True:
            token = self.peek()
            if token and token[1] in ("*", "×", "·"):
                self.take()
                right, right_kind = self.unary()
                joiner = " \\times " if token[1] == "×" or right_kind in ("num", "neg") else " "
                left, kind = f"{_show(left, kind)}{joiner}{_show(right, right_kind)}", "product"
            elif token and token[1] in ("/", "÷"):
                self.take()
                right, right_kind = self.unary()
                left, kind = f"\\frac{{{_strip(left, kind)}}}{{{_strip(right, right_kind)}}}", "frac"
            elif self._starts_atom() and kind not in ("relation",):
                right, right_kind = self.unary()
                left, kind = f"{_show(left, kind)} {_show(right, right_kind)}", "product"
            else:
                return left, kind

    def unary(self):
        """-a, +a. Inputs: None. Returns: (latex, kind)."""
        token = self.peek()
        if token and token[1] in ("-", "+"):
            self.take()
            inner, kind = self.unary()
            return f"{token[1]}{_show(inner, kind) if kind in ('sum', 'relation') else inner}", "neg"
        return self.power()

    def power(self):
        """a^b, a**b, a² (right-associative). Inputs: None. Returns: (latex, kind)."""
        base, kind = self.postfix()
        token = self.peek()
        if token and token[0] == "sup":
            self.take()
            exponent = "".join(SUPERSCRIPTS[ch] for ch in token[1])
            return f"{_base(base, kind)}^{{{exponent}}}", "power"
        if token and token[1] in ("^", "**"):
            self.take()
            exponent, exponent_kind = self.unary()
            return f"{_base(base, kind)}^{{{_strip(exponent, exponent_kind)}}}", "power"
        return base, kind

    def postfix(self):
        """a! (factorial). Inputs: None. Returns: (latex, kind)."""
        inner, kind = self.atom()
        while self.peek() and self.peek()[1] == "!":
            self.take()
            inner, kind = f"{_base(inner, kind)}!", "atom"
        return inner, kind

    def atom(self):
        """Numbers, names, function calls, brackets, √, |x|. Inputs: None. Returns: (latex, kind)."""
        token = self.take()
        kind, value = token
        if kind == "num":
            return value, "num"
        if value == "(":
            if self.peek() and self.peek()[1] == "mod":               # (mod 50)
                self.take()
                modulus, modulus_kind = self.additive()
                self.take(")")
                return f"\\pmod{{{_strip(modulus, modulus_kind)}}}", "atom"
            inner, inner_kind = self.relation()
            self.take(")")
            return inner, "group"
        if value == "|":
            inner, inner_kind = self.additive()
            self.take("|")
            return f"\\left|{inner}\\right|", "atom"
        if value == "√":
            inner, inner_kind = self.postfix()
            return f"\\sqrt{{{_strip(inner, inner_kind)}}}", "atom"
        if kind == "name":
            return self.name(value)
        raise _Unreadable(value)

    def name(self, value):
        """
        A name: a variable, a Greek letter, a constant or a function call.

        Inputs:
            value (str): The name.

        Returns:
            tuple: (latex, kind).
        """
        called = self.peek() is not None and self.peek()[1] == "("
        if called and value in {"sqrt", "abs", "exp"} | FUNCTIONS:
            self.take("(")
            argument, argument_kind = self.relation()
            while self.peek() and self.peek()[1] == ",":               # log(8, 2) -> \log_{2}(8)
                self.take(",")
                base, base_kind = self.relation()
                if value != "log":
                    raise _Unreadable("arguments")
                self.take(")")
                return f"\\log_{{{_strip(base, base_kind)}}}\\left({_strip(argument, argument_kind)}\\right)", "atom"
            self.take(")")
            inner = _strip(argument, argument_kind)
            if value == "sqrt":
                return f"\\sqrt{{{inner}}}", "atom"
            if value == "abs":
                return f"\\left|{inner}\\right|", "atom"
            return f"\\{value}\\left({inner}\\right)", "atom"
        if value == "mod":
            right, right_kind = self.unary()
            return f"\\bmod {_show(right, right_kind)}", "atom"
        if value in SPECIAL_NAMES:
            return SPECIAL_NAMES[value], "atom"
        if value in GREEK:
            return f"\\{value}", "atom"
        match = re.fullmatch(r"([A-Za-z]+)_?(\d+)", value)
        if match and len(match.group(1)) == 1:                         # x1, x_1 -> x_{1}
            return f"{match.group(1)}_{{{match.group(2)}}}", "atom"
        if len(value) == 1:
            return value, "atom"
        if re.fullmatch(r"[A-Za-z]{2,3}", value) and value.lower() not in STOP_WORDS:
            return "\\mathrm{" + value + "}", "atom"                    # short names: "Fe", "kg", "max"
        raise _Unreadable(value)                                      # a real word: not a formula


def _show(latex, kind):
    """A part as it appears inside a larger formula: bracketed parts get their brackets back. Returns: str."""
    return f"\\left({latex}\\right)" if kind == "group" else latex


def _strip(latex, kind):
    """A part where the brackets are not needed (fractions, powers, roots). Returns: str."""
    return latex


def _base(latex, kind):
    """The base of a power or factorial: anything bigger than one symbol is bracketed. Returns: str."""
    if kind in ("num", "atom") and (len(latex) <= 2 or latex.startswith("\\") and " " not in latex):
        return latex if not latex.startswith("-") else f"\\left({latex}\\right)"
    return f"\\left({latex}\\right)"


def expr_latex(text):
    """
    An expression or equation written in plain or Python style as LaTeX.

    Inputs:
        text (str): E.g. "x^2(x*cos(x) + 3sin(x))", "x**2 + 2*x + 1 = 0", "(20 - 5)/3", "sqrt(16) = 4",
                    "x ≡ 45 (mod 50)", "3x² - 2x".

    Returns:
        str | None: LaTeX, or None when the text is not a formula this parser can read safely.
    """
    text = str(text or "").strip()
    if not text or len(text) > MAX_EXPR:
        return None
    text = "".join(SUBSCRIPTS.get(ch, ch) for ch in text)               # x₁ -> x1 (read as x_{1})
    try:
        return _Parser(_tokens(text)).parse()
    except (_Unreadable, RecursionError, IndexError, KeyError):
        return None
    except Exception:                                  # anything unexpected: show the plain text instead
        return None


# ---------------------------------------------------------------------------
# Chemistry, matrices, values
# ---------------------------------------------------------------------------
_CHEM_ARROWS = {"→": "\\rightarrow", "->": "\\rightarrow", "⇌": "\\rightleftharpoons", "<=>": "\\rightleftharpoons",
                "⟶": "\\rightarrow", "=": "\\rightarrow"}
_FORMULA = re.compile(r"^(?:[A-Z][a-z]?|[()\[\]]|[₀-₉0-9]|[⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻]|·)+(?:\((?:s|l|g|aq)\))?$")


def is_chemical(text):
    """
    Whether a text looks like a chemical formula or equation (H₂SO₄, Ca(OH)₂, "4 Fe + 3 O₂ → 2 Fe₂O₃").

    Inputs:
        text (str): The text.

    Returns:
        bool: True for chemistry.
    """
    text = str(text or "").strip()
    if not text or len(text) > MAX_EXPR:
        return False
    parts = [p for p in re.split(r"\s+", text) if p]
    formulas = [p for p in parts if p not in ("+",) and p not in _CHEM_ARROWS and not p.isdigit()]
    if not formulas or not all(_FORMULA.match(p) for p in formulas):
        return False
    return any(ch in text for ch in "₀₁₂₃₄₅₆₇₈₉→⇌⁺⁻") or any(re.search(r"[A-Z][a-z]?\d", p) for p in formulas)


def _formula_latex(formula):
    """
    One chemical formula as LaTeX: H₂SO₄ -> \\mathrm{H_{2}SO_{4}}, SO₄²⁻ -> \\mathrm{SO_{4}^{2-}}.

    Inputs:
        formula (str): The formula.

    Returns:
        str: LaTeX.
    """
    out, index = [], 0
    while index < len(formula):
        ch = formula[index]
        if ch in SUBSCRIPTS or (ch in "0123456789" and index > 0):
            digits = ""
            while index < len(formula) and (formula[index] in SUBSCRIPTS or formula[index] in "0123456789"):
                digits += SUBSCRIPTS.get(formula[index], formula[index])
                index += 1
            out.append(f"_{{{digits}}}")
            continue
        if ch in SUPERSCRIPTS:
            charge = ""
            while index < len(formula) and formula[index] in SUPERSCRIPTS:
                charge += SUPERSCRIPTS[formula[index]]
                index += 1
            out.append(f"^{{{charge}}}")
            continue
        out.append("\\cdot " if ch == "·" else ch)
        index += 1
    return "\\mathrm{" + "".join(out) + "}"


def chem_latex(text):
    """
    A chemical formula or equation as LaTeX.

    Inputs:
        text (str): E.g. "4 Fe + 3 O₂ → 2 Fe₂O₃", "Ca(OH)₂", "CH₃COOH ⇌ CH₃COO⁻ + H⁺".

    Returns:
        str | None: LaTeX, or None when it is not chemistry.
    """
    if not is_chemical(text):
        return None
    pieces = []
    for part in re.split(r"\s+", str(text).strip()):
        if part in _CHEM_ARROWS:
            pieces.append(_CHEM_ARROWS[part])
        elif part == "+":
            pieces.append("+")
        elif part.isdigit():
            pieces.append(part + "\\,")
        else:
            pieces.append(_formula_latex(part))
    return " ".join(pieces).replace("\\, ", "\\,")


def _cell_latex(value):
    """
    One matrix or list cell as LaTeX.

    Inputs:
        value (any): The cell.

    Returns:
        str: LaTeX (text in \\text{} when it is not maths).
    """
    found = value_latex(value)
    return found if found is not None else text_latex(value)


def matrix_latex(rows):
    """
    A matrix (list of equally long lists, at most 12 × 12) as a bracketed LaTeX matrix.

    Inputs:
        rows (list[list]): The rows.

    Returns:
        str | None: LaTeX, or None when it is not a matrix.
    """
    if (not isinstance(rows, (list, tuple)) or not rows or len(rows) > 12
            or not all(isinstance(row, (list, tuple)) and row for row in rows)):
        return None
    width = len(rows[0])
    if width > 12 or any(len(row) != width for row in rows):
        return None
    if any(isinstance(cell, (list, tuple, dict)) for row in rows for cell in row):
        return None
    body = " \\\\ ".join(" & ".join(_cell_latex(cell) for cell in row) for row in rows)
    return "\\begin{bmatrix} " + body + " \\end{bmatrix}"


def looks_like_formula(text):
    """
    Whether a short text is maths rather than words: it has an operator and reads as a formula.

    Inputs:
        text (str): The text.

    Returns:
        bool: True for a formula such as "3x + 5 = 20", "x^2", "√16", "x ≡ 45 (mod 50)".
    """
    text = str(text or "")
    return bool(re.search(r"[=^*/√²³≤≥≠≈≡±×÷<>]|\b(?:sqrt|sin|cos|tan|log|ln|exp)\(", text)) and \
        expr_latex(text) is not None


def value_latex(value):
    """
    Any calculator value as LaTeX, or None when plain text reads better.

    Inputs:
        value (any): A number, an expression or equation string, a chemical formula, a matrix, a short list, or a
                     dict with a "latex" or "exact" entry.

    Returns:
        str | None: LaTeX.
    """
    try:
        if isinstance(value, bool) or value is None:
            return None
        if isinstance(value, (int, float)):
            return number_latex(value)
        if isinstance(value, str):
            text = value.strip()
            if re.fullmatch(r"-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?", text):
                return number_latex(float(text)) if any(c in text for c in ".eE") else text
            return chem_latex(text) or (expr_latex(text) if looks_like_formula(text) else None)
        if isinstance(value, dict):
            if isinstance(value.get("latex"), str) and value["latex"].strip():
                return value["latex"].strip()
            if "exact" in value:
                exact = value_latex(value["exact"])
                decimal = value.get("decimal")
                try:
                    same = float(str(value["exact"])) == float(decimal)
                except (TypeError, ValueError):
                    same = False
                if exact is not None and isinstance(decimal, (int, float)) and not same:
                    return f"{exact} \\approx {number_latex(decimal)}"
                return exact
            return None
        if isinstance(value, (list, tuple)):
            matrix = matrix_latex(value)
            if matrix:
                return matrix
            if 0 < len(value) <= 20 and all(isinstance(v, (int, float, str)) and not isinstance(v, bool)
                                            and len(str(v)) <= 40 for v in value):
                cells = [value_latex(v) for v in value]
                if all(cell is not None for cell in cells):         # only numbers and formulas (not words, art)
                    return "\\left[" + ",\\ ".join(cells) + "\\right]"
        return None
    except Exception:                                  # odd values are shown as text
        return None


# ---------------------------------------------------------------------------
# Steps of working
# ---------------------------------------------------------------------------
_MATH_PIECE = re.compile(r"^[0-9A-Za-z_.()\[\]^*/+\-=<>≤≥≠≈≡±×÷·√π²³⁰¹⁴-⁹|!]+$")
_OPERATOR = re.compile(r"[=^*/√²³≤≥≠≈≡±×÷<>+\-]")
_WORD = re.compile(r"[A-Za-z]{3,}")
_DOLLAR_OR_CODE = re.compile(r"(\$\$.*?\$\$|\$[^$\n]+\$|```.*?```|`[^`\n]+`)", re.DOTALL)


def _mathy(piece):
    """
    Whether one space-separated piece of a step can be part of a formula.

    Inputs:
        piece (str): The piece (no spaces).

    Returns:
        bool: True for numbers, single letters, operators, function calls and bracketed maths.
    """
    if not _MATH_PIECE.match(piece):
        return False
    if re.fullmatch(r"[A-Za-z]{2,}", piece) and piece not in GREEK:       # a plain word ("is", "Area")
        return False
    words = [w for w in _WORD.findall(piece) if w not in FUNCTIONS | {"sqrt", "mod", "abs"} | GREEK]
    return not words


def _is_formula_run(text):
    """
    Whether a run of formula-like pieces is really maths (not a range "3-4", a date "2026/12/23" or "1/2 cup").

    Inputs:
        text (str): The run.

    Returns:
        bool: True when it has a clear maths sign, or * or / next to a letter variable.
    """
    if not re.search(r"[0-9A-Za-z]", text):
        return False
    if re.search(r"[=^√²³≤≥≠≈≡±×÷<>]", text):
        return True
    return bool(re.search(r"[*/]", text) and re.search(r"(?<![A-Za-z])[A-Za-z](?![A-Za-z])|\b(?:sqrt|sin|cos|tan|log|ln)\(",
                                                          text))


def _convert_plain(text):
    """
    Wrap the maths inside a piece of plain text in $..$: runs of formula-like pieces that contain an operator.

    Inputs:
        text (str): Text with no $..$ and no code.

    Returns:
        str: The text with its formulas as inline LaTeX (words escaped for Markdown are left as they are).
    """
    pieces = re.split(r"(\s+)", text)
    out, run = [], []

    def flush():
        """Turn the collected run into a formula (or put it back as it was)."""
        if not run:
            return
        joined = "".join(run).strip()
        lead = ""
        while re.match(r"^(?:=|<|>|≤|≥|≈|≠)\s*", joined):             # "Area = πr²": the = stays as text
            found = re.match(r"^(?:=|<|>|≤|≥|≈|≠)\s*", joined).group(0)
            lead, joined = lead + found, joined[len(found):]
        trail = ""
        while joined and joined[-1] in ",.;:":
            trail, joined = joined[-1] + trail, joined[:-1]
        latex = expr_latex(joined) if _is_formula_run(joined) else None
        if latex and not re.fullmatch(r"[+\-]", joined):
            leading = run[0][:len(run[0]) - len(run[0].lstrip())]
            out.append(f"{leading}{lead}${latex}${trail}")
        else:
            out.append("".join(run))
        run.clear()

    for piece in pieces:
        if piece.isspace() or piece == "":
            if run:
                run.append(piece)
            else:
                out.append(piece)
            continue
        core = piece.rstrip(",.;:")
        if core and _mathy(core):
            run.append(piece)
            if piece != core:                               # punctuation ends the formula
                flush()
        else:
            trailing_space = []
            while run and run[-1].isspace():
                trailing_space.insert(0, run.pop())
            flush()
            out.extend(trailing_space)
            out.append(piece)
    while run and run[-1].isspace():
        space = run.pop()
        flush()
        out.append(space)
    flush()
    return "".join(out)


def step_markdown(step):
    """
    One step of working as Markdown with its maths drawn by KaTeX.

    Inputs:
        step (str): E.g. "Subtract 5 from both sides: 3x = 15", "x = (20 - 5)/3 = 5", or AI text with \\[..\\].

    Returns:
        str: Markdown: real LaTeX kept, AI-style LaTeX repaired, plain formulas wrapped in $..$, prices escaped.
    """
    try:
        text = formatting.for_streamlit(str(step if step is not None else ""))
        parts = _DOLLAR_OR_CODE.split(text)
        return "".join(part if _DOLLAR_OR_CODE.fullmatch(part) else _convert_plain(part) for part in parts)
    except Exception:                                  # never lose a step: show it as it was
        return md_escape(step)


# ---------------------------------------------------------------------------
# Whole answers
# ---------------------------------------------------------------------------
STEP_KEYS = ("steps", "working", "explanation", "method")
HIDDEN_WITH_LATEX = {"latex", "exact"}
FINAL_WORDS = ("answer", "result", "solution", "roots", "root", "balanced", "derivative", "integral", "inverse",
               "value", "total")                # which value is the final answer, in this order            # shown through the "latex" entry instead


def _label(key):
    """A dict key as a label: "molar_mass" -> "Molar mass". Returns: str."""
    text = str(key).replace("_", " ").strip()
    return text[:1].upper() + text[1:] if text else ""


def _is_table(value):
    """Whether a value is a list of rows (dicts) that reads best as a table. Returns: bool."""
    return isinstance(value, (list, tuple)) and 0 < len(value) <= 500 and all(isinstance(v, dict) for v in value)


def _item(key, value):
    """
    One value as an item: its label and LaTeX, or its text when LaTeX does not fit.

    Inputs:
        key (str):   The name.
        value (any): The value.

    Returns:
        dict | None: {"label", "latex", "text"} (None when the value is too big for an item).
    """
    latex = value_latex(value)
    if latex is not None:
        return {"label": _label(key), "latex": latex, "text": str(value)}
    if isinstance(value, bool):
        return {"label": _label(key), "latex": None, "text": "yes" if value else "no"}
    if isinstance(value, (int, float, str)) and len(str(value)) <= 300:
        return {"label": _label(key), "latex": None, "text": str(value)}
    return None


def answer_parts(value):
    """
    Split a calculator's answer for display.

    Inputs:
        value (any): The answer (usually a dict of named values).

    Returns:
        dict: {"final": {"label", "latex", "text"} | None, "items": [{"label", "latex", "text"}],
               "steps": [Markdown str], "tables": [{"label", "rows"}], "details": dict | None (everything else)}.
    """
    parts = {"final": None, "items": [], "steps": [], "tables": [], "details": None}
    try:
        if not isinstance(value, dict):
            parts["final"] = _item("answer", value) or {"label": "Answer", "latex": None, "text": str(value)[:2000]}
            return parts
        details = {}
        has_latex = isinstance(value.get("latex"), str) and value["latex"].strip()
        for key, item in value.items():
            if key in STEP_KEYS:
                steps = item if isinstance(item, (list, tuple)) else [item]
                parts["steps"] = [step_markdown(step) for step in steps if str(step).strip()]
            elif has_latex and key in HIDDEN_WITH_LATEX:
                continue
            elif _is_table(item):
                parts["tables"].append({"label": _label(key), "rows": list(item)})
            else:
                found = _item(key, item)
                if found:
                    parts["items"].append(found)
                else:
                    details[key] = item
        if has_latex:
            first = parts["items"].pop(0) if parts["items"] else {"label": "Answer", "text": ""}
            parts["final"] = {"label": first["label"], "latex": value["latex"].strip(), "text": first["text"]}
        elif parts["items"]:
            labels = [item["label"].lower() for item in parts["items"]]
            choice = next((i for word in FINAL_WORDS for i, label in enumerate(labels) if word in label), None)
            if choice is None:
                choice = next((i for i, item in enumerate(parts["items"]) if item["latex"]), 0)
            parts["final"] = parts["items"].pop(choice)
        parts["details"] = details or None
    except Exception:                                  # never lose an answer: show it whole as details
        parts = {"final": None, "items": [], "steps": [], "tables": [], "details": value}
    return parts


def sandhi_latex(rules):
    """
    The sandhi splits the अनुवाद rules found, as equations (one per group of words that was split).

    Inputs:
        rules (dict | None): toolbox.anuvada.pipeline.prepare() result (its "analysis").

    Returns:
        list[str]: LaTeX lines such as "\\text{वसुधैव} = \\text{वसुधा} + \\text{एव}"; a verb is followed by
                   "\\leftarrow \\sqrt{\\text{गम्}}" (its root).
    """
    lines = []
    try:
        for group in ((rules or {}).get("analysis") or {}).get("groups", []):
            words = group.get("words") or []
            if not words:
                continue
            pieces = []
            for word in words:
                piece = text_latex(word.get("word", ""))
                stem = str(word.get("stem") or "")
                if stem.startswith("√"):
                    root = stem[1:].split(" ")[0]
                    piece += f"\\,\\scriptstyle(\\sqrt{{{text_latex(root)}}})"
                pieces.append(piece)
            if group.get("split") and len(words) > 1:
                lines.append(f"{text_latex(group.get('surface', ''))} = " + " + ".join(pieces))
            elif any("sqrt" in piece for piece in pieces):
                lines.append(" ".join(pieces))
    except Exception:                                  # the table still shows everything
        return []
    return lines
