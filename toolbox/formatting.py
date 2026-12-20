"""
toolbox/formatting.py

Makes the maths in AI answers readable.

AI models often write formulas in LaTeX, in forms the screen does not understand, e.g.
    \\[ M = \\frac{275625}{525} = 525 \\]        (LaTeX display brackets)
    [ M = \\frac{275625}{525} = 525 ]          (the same, with the backslashes lost)
    \\( x^2 + 1 \\)  or  ( \\sqrt{16} = 4 )     (inline forms)
Shown as-is, the user sees raw code. This module fixes that for both screens:

  for_streamlit(text) - for the web app (Streamlit Markdown, which draws LaTeX with KaTeX):
      * \\[..\\], [ ..latex.. ] lines and $$..$$  -> a display formula block ($$ on their own lines)
      * \\(..\\) and ( ..latex.. )                 -> inline formulas ($..$)
      * real $..$ formulas are kept
      * every other "$" (prices such as "$5") is escaped as "\\$", because one formula switches on
        maths for the whole message and "$5 and $10" would otherwise turn into a formula
      * LaTeX commands outside any formula (e.g. "the answer is \\frac{1}{2}") become readable text
      * code blocks and `inline code` are never changed

  for_terminal(text) - for the terminal: formulas become readable plain text with Unicode, e.g.
      "M = \\frac{275625}{525} = 525"  ->  "M = 275625/525 = 525"
      "x^{2} + \\sqrt{y} \\leq \\pi"    ->  "x² + √y ≤ π"

  latex_to_text(latex) - the converter used by both (fractions, roots, powers, indices, Greek
      letters, operators, \\text{...}, \\left/\\right ...). Unknown commands are kept by name.

  math_instruction(web) - the rule added to the AI's instructions so it writes maths in the form
      each screen can show.

Nothing here raises on odd input: the worst case is that a piece of text is left unchanged.

Example:
  from toolbox import formatting
  st.markdown(formatting.for_streamlit(reply))
  print(formatting.for_terminal(reply))
"""

import re

SYMBOLS = {
    "times": "×", "cdot": "·", "div": "÷", "pm": "±", "mp": "∓", "leq": "≤", "le": "≤", "geq": "≥", "ge": "≥",
    "neq": "≠", "ne": "≠", "approx": "≈", "equiv": "≡", "sim": "~", "propto": "∝", "infty": "∞", "to": "→",
    "rightarrow": "→", "Rightarrow": "⇒", "leftarrow": "←", "Leftarrow": "⇐", "leftrightarrow": "↔",
    "Leftrightarrow": "⇔", "implies": "⇒", "iff": "⇔", "sum": "Σ", "prod": "Π", "int": "∫", "oint": "∮",
    "partial": "∂", "nabla": "∇", "degree": "°", "circ": "°", "ldots": "…", "cdots": "⋯", "dots": "…",
    "in": "∈", "notin": "∉", "subset": "⊂", "subseteq": "⊆", "supset": "⊃", "cup": "∪", "cap": "∩",
    "emptyset": "∅", "forall": "∀", "exists": "∃", "neg": "¬", "land": "∧", "lor": "∨", "angle": "∠",
    "perp": "⊥", "parallel": "∥", "therefore": "∴", "because": "∵", "prime": "′", "star": "*", "ast": "*",
    "alpha": "α", "beta": "β", "gamma": "γ", "delta": "δ", "epsilon": "ε", "varepsilon": "ε", "zeta": "ζ",
    "eta": "η", "theta": "θ", "vartheta": "θ", "iota": "ι", "kappa": "κ", "lambda": "λ", "mu": "μ", "nu": "ν",
    "xi": "ξ", "pi": "π", "rho": "ρ", "sigma": "σ", "tau": "τ", "upsilon": "υ", "phi": "φ", "varphi": "φ",
    "chi": "χ", "psi": "ψ", "omega": "ω", "Gamma": "Γ", "Delta": "Δ", "Theta": "Θ", "Lambda": "Λ", "Xi": "Ξ",
    "Pi": "Π", "Sigma": "Σ", "Phi": "Φ", "Psi": "Ψ", "Omega": "Ω",
    "%": "%", "$": "$", "{": "{", "}": "}", "&": "&", "#": "#", "_": "_", "|": "‖",
}
NAMED_FUNCTIONS = {"sin", "cos", "tan", "cot", "sec", "csc", "arcsin", "arccos", "arctan", "sinh", "cosh", "tanh",
                   "log", "ln", "lg", "exp", "lim", "max", "min", "sup", "inf", "det", "gcd", "deg", "mod", "arg"}
SPACES = {",": " ", ";": " ", ":": " ", "!": "", " ": " ", "quad": "  ", "qquad": "   ", "enspace": " ",
          "thinspace": " ", "displaystyle": "", "textstyle": "", "limits": "", "nolimits": "", "left": "",
          "right": "", "big": "", "Big": "", "bigg": "", "Bigg": "", "bigl": "", "bigr": "", "Bigl": "",
          "Bigr": "", "middle": "", "nonumber": "", "notag": ""}
TEXT_COMMANDS = {"text", "textrm", "textbf", "textit", "mathrm", "mathbf", "mathit", "mathsf", "mathtt",
                 "operatorname", "mbox", "boldsymbol", "bm", "mathbb", "mathcal", "emph", "underline",
                 "overline", "hat", "bar", "vec", "tilde", "dot", "ddot", "widehat", "overrightarrow"}
FRACTIONS = {"frac", "dfrac", "tfrac", "cfrac"}
SUPERSCRIPT = str.maketrans("0123456789+-=()niabcdefghjklmoprstuvwxyz",
                            "⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻⁼⁽⁾ⁿⁱᵃᵇᶜᵈᵉᶠᵍʰʲᵏˡᵐᵒᵖʳˢᵗᵘᵛʷˣʸᶻ")
SUBSCRIPT = str.maketrans("0123456789+-=()aehijklmnoprstuvx", "₀₁₂₃₄₅₆₇₈₉₊₋₌₍₎ₐₑₕᵢⱼₖₗₘₙₒₚᵣₛₜᵤᵥₓ")
_SUPER_OK = set("0123456789+-=()niabcdefghjklmoprstuvwxyz")
_SUB_OK = set("0123456789+-=()aehijklmnoprstuvx")
_SIMPLE = re.compile(r"^[\w.,′°√πθαβγλμσφω∞⁰¹²³⁴⁵⁶⁷⁸⁹ⁿ₀₁₂₃₄₅₆₇₈₉]+$")

# A LaTeX command that shows a piece of text is maths (used to recognise formulas without delimiters)
_LATEX_HINT = re.compile(r"\\(?:" + "|".join(sorted(
    set(SYMBOLS) - {"%", "$", "{", "}", "&", "#", "_", "|"} | FRACTIONS | NAMED_FUNCTIONS | TEXT_COMMANDS
    | {"sqrt", "left", "right", "cdot"}, key=len, reverse=True)) + r")(?![A-Za-z])")
_CODE = re.compile(r"(```.*?```|~~~.*?~~~|`[^`\n]+`)", re.DOTALL)


# ---------------------------------------------------------------------------
# LaTeX -> readable text
# ---------------------------------------------------------------------------
class _Reader:
    """
    Walks through a LaTeX string and rebuilds it as readable text.

    Inputs (constructor):
        source (str): The LaTeX.

    Output:
        An object whose read() returns the text.
    """

    def __init__(self, source):
        """
        Start at the beginning of the string.

        Inputs:
            source (str): The LaTeX.

        Returns:
            None.
        """
        self.s, self.i = source, 0

    def read(self, stop=None):
        """
        Convert until the end (or until the closing character `stop`).

        Inputs:
            stop (str | None): "}" or "]" when reading a group.

        Returns:
            str: The converted text.
        """
        out = []
        while self.i < len(self.s):
            ch = self.s[self.i]
            if stop and ch == stop:
                self.i += 1
                return "".join(out)
            if ch == "\\":
                out.append(self._command())
            elif ch == "{":
                self.i += 1
                out.append(self.read("}"))
            elif ch in "^_":
                self.i += 1
                out.append(self._script(ch))
            elif ch == "&":
                self.i += 1
                out.append(" ")
            elif ch == "~":
                self.i += 1
                out.append(" ")
            else:
                out.append(ch)
                self.i += 1
        return "".join(out)

    def _argument(self):
        """
        Read one argument: a {group}, a command, or a single character.

        Inputs:
            None.

        Returns:
            str: The converted argument ("" at the end of the string).
        """
        while self.i < len(self.s) and self.s[self.i] == " ":
            self.i += 1
        if self.i >= len(self.s):
            return ""
        ch = self.s[self.i]
        if ch == "{":
            self.i += 1
            return self.read("}")
        if ch == "\\":
            return self._command()
        self.i += 1
        return ch

    def _optional(self):
        """
        Read an optional [argument] (as in \\sqrt[3]{x}), if there is one.

        Inputs:
            None.

        Returns:
            str | None: The converted argument, or None.
        """
        if self.i < len(self.s) and self.s[self.i] == "[":
            self.i += 1
            return self.read("]")
        return None

    def _command(self):
        """
        Convert one command starting at a backslash.

        Inputs:
            None.

        Returns:
            str: Its readable form.
        """
        self.i += 1
        if self.i >= len(self.s):
            return ""
        match = re.match(r"[A-Za-z]+", self.s[self.i:])
        if match:
            name = match.group(0)
            self.i += len(name)
        else:
            name = self.s[self.i]
            self.i += 1
        if name == "\\":
            return "\n"
        if name in SPACES:
            return SPACES[name]
        if name in FRACTIONS:
            top, bottom = _wrap(self._argument().strip()), _wrap(self._argument().strip())
            return f"{top}/{bottom}"
        if name == "sqrt":
            degree = self._optional()
            body = self._argument().strip()
            root = "√" if not degree else ("∛" if degree.strip() == "3" else "∜" if degree.strip() == "4"
                                           else _script_text(degree.strip(), "^") + "√")
            return root + _wrap(body)
        if name in ("binom", "dbinom", "tbinom"):
            top, bottom = self._argument().strip(), self._argument().strip()
            return f"C({top}, {bottom})"
        if name in TEXT_COMMANDS:
            return self._argument()
        if name in ("begin", "end"):
            self._argument()                       # environment name (matrix, aligned, cases ...)
            return ""
        if name in SYMBOLS:
            return SYMBOLS[name]
        if name in NAMED_FUNCTIONS:
            return name
        return name                                # unknown command: keep its name, without the backslash

    def _script(self, kind):
        """
        Convert a superscript (^) or subscript (_) argument.

        Inputs:
            kind (str): "^" or "_".

        Returns:
            str: Unicode super/subscript characters when possible, otherwise "^(...)" / "_(...)".
        """
        return _script_text(self._argument().strip(), kind)


def _script_text(text, kind):
    """
    Turn text into superscript/subscript characters when every character has one.

    Inputs:
        text (str): The converted argument.
        kind (str): "^" or "_".

    Returns:
        str: E.g. "²", "₁", "°" (for ^\\circ), or "^(n+1)" when not every character can be raised.
    """
    if not text:
        return ""
    if kind == "^" and text in ("°", "∘"):
        return "°"
    if kind == "^" and text in ("′", "'"):
        return "′"
    allowed, table = (_SUPER_OK, SUPERSCRIPT) if kind == "^" else (_SUB_OK, SUBSCRIPT)
    if all(ch in allowed for ch in text):
        return text.translate(table)
    return f"{kind}{text}" if len(text) == 1 else f"{kind}({text})"


def _wrap(text):
    """
    Put brackets around a fraction part or root when it is more than one simple term.

    Inputs:
        text (str): The converted part.

    Returns:
        str: The text, in brackets when needed.
    """
    if not text or _SIMPLE.match(text) or (text.startswith("(") and text.endswith(")")):
        return text
    return f"({text})"


def latex_to_text(latex):
    """
    Convert a LaTeX formula into readable plain text with Unicode symbols.

    Inputs:
        latex (str): The formula (without $ or \\[ \\] delimiters).

    Returns:
        str: Readable text, e.g. "\\frac{a+b}{2}" -> "(a+b)/2", "x^{2}" -> "x²".
    """
    try:
        text = _Reader(str(latex)).read()
    except (RecursionError, ValueError, IndexError):
        return str(latex)
    text = re.sub(r"[ \t]{2,}", " ", text)
    return "\n".join(line.strip() for line in text.split("\n")).strip()


# ---------------------------------------------------------------------------
# Finding formulas in an answer
# ---------------------------------------------------------------------------
def _split_code(text):
    """
    Split text into (is_code, piece) parts so code blocks and `inline code` are never changed.

    Inputs:
        text (str): The answer.

    Returns:
        list[tuple[bool, str]]: The pieces in order.
    """
    parts, last = [], 0
    for match in _CODE.finditer(text):
        if match.start() > last:
            parts.append((False, text[last:match.start()]))
        parts.append((True, match.group(0)))
        last = match.end()
    if last < len(text):
        parts.append((False, text[last:]))
    return parts


def _looks_like_math(content):
    """
    Whether text inside brackets is a formula (it must contain a LaTeX command such as \\frac or \\times).

    Inputs:
        content (str): The text between the brackets.

    Returns:
        bool: True for formulas; plain words, links and checkboxes like "[ ]" or "[x]" give False.
    """
    return bool(_LATEX_HINT.search(content))


# Patterns, tried in this order. Each gives (kind, formula): kind "block" or "inline".
_PATTERNS = [
    ("block", re.compile(r"\$\$(.+?)\$\$", re.DOTALL)),
    ("block", re.compile(r"\\\[(.+?)\\\]", re.DOTALL)),
    ("inline", re.compile(r"\\\((.+?)\\\)", re.DOTALL)),
    ("block_guess", re.compile(r"^[ \t]*\[[ \t]*(.+?)[ \t]*\][ \t]*$", re.MULTILINE)),
    ("inline_guess", re.compile(r"\([ \t]([^()\n]+?)[ \t]\)")),
    ("inline", re.compile(r"(?<![\\$])\$(?![\s$])([^$\n]+?)(?<![\s\\])\$(?![\d$])")),
]


def _find_formulas(text):
    """
    Find every formula in a piece of (non-code) text.

    Inputs:
        text (str): The text.

    Returns:
        list[tuple[int, int, str, str]]: (start, end, kind "block" | "inline", formula), in order,
                                         never overlapping.
    """
    found = []
    taken = []
    for kind, pattern in _PATTERNS:
        for match in pattern.finditer(text):
            start, end = match.span()
            if any(start < t_end and t_start < end for t_start, t_end in taken):
                continue
            formula = match.group(1).strip()
            if not formula:
                continue
            if kind.endswith("_guess"):
                if not _looks_like_math(formula):
                    continue
                kind_used = kind[:-len("_guess")]
            else:
                kind_used = kind
            if kind_used == "inline" and pattern is _PATTERNS[-1][1] and not _inline_dollar_is_math(formula):
                continue
            found.append((start, end, kind_used, formula))
            taken.append((start, end))
    return sorted(found)


def _inline_dollar_is_math(formula):
    """
    Whether "$...$" holds a formula (and not two prices, as in "costs $5 or $6").

    Inputs:
        formula (str): The text between the dollar signs.

    Returns:
        bool: True when it looks like maths (a command, ^, _, =, or a single letter/number expression).
    """
    if _LATEX_HINT.search(formula) or re.search(r"[\^_=<>]|\\[A-Za-z]", formula):
        return True
    return bool(re.fullmatch(r"[A-Za-z](?:[A-Za-z0-9+\-*/(). ]{0,30})", formula))


# ---------------------------------------------------------------------------
# The two screens
# ---------------------------------------------------------------------------
def _clean_formula(formula):
    """
    Tidy a formula for KaTeX (line breaks inside an inline formula are joined).

    Inputs:
        formula (str): The LaTeX.

    Returns:
        str: The tidied LaTeX.
    """
    return " ".join(formula.split())


def _bare_latex_to_text(text):
    """
    Turn LaTeX commands that appear outside any formula into readable text (e.g. "\\frac{1}{2}" -> "1/2").

    Inputs:
        text (str): Plain (non-formula, non-code) text.

    Returns:
        str: The text with each LaTeX run converted; text without commands is returned unchanged.
    """
    if not _LATEX_HINT.search(text):
        return text
    group = r"\{[^{}\n]*(?:\{[^{}\n]*\}[^{}\n]*)*\}"
    run = re.compile(r"(?:\\[A-Za-z]+(?:\[[^\]\n]*\])?(?:" + group + r")*|[\^_](?:" + group + r"|\\[A-Za-z]+|\w))+")

    def convert(match):
        """
        Convert one run of LaTeX commands.

        Inputs:
            match (re.Match): The run.

        Returns:
            str: The readable text.
        """
        piece = match.group(0)
        return latex_to_text(piece) if _LATEX_HINT.search(piece) or piece[0] in "^_" else piece

    return run.sub(convert, text)


def _escape_dollars(text):
    """
    Escape every "$" that is not already escaped (so prices never start a formula on the web).

    Inputs:
        text (str): Plain (non-formula, non-code) text.

    Returns:
        str: The text with "$" replaced by "\\$".
    """
    return re.sub(r"(?<!\\)\$", r"\\$", text)


def for_streamlit(text):
    """
    Prepare an AI answer for st.markdown: formulas in the forms Streamlit draws, prices escaped.

    Inputs:
        text (str): The answer.

    Returns:
        str: Markdown for st.markdown(). Text without any maths or "$" comes back unchanged.
    """
    if not isinstance(text, str) or not text:
        return text if isinstance(text, str) else ""
    try:
        out = []
        for is_code, piece in _split_code(text):
            if is_code:
                out.append(piece)
                continue
            last = 0
            for start, end, kind, formula in _find_formulas(piece):
                out.append(_escape_dollars(_bare_latex_to_text(piece[last:start])))
                clean = _clean_formula(formula)
                out.append(f"\n\n$$\n{clean}\n$$\n\n" if kind == "block" else f"${clean}$")
                last = end
            out.append(_escape_dollars(_bare_latex_to_text(piece[last:])))
        result = "".join(out)
        return re.sub(r"\n{3,}", "\n\n", result).strip("\n") if result != text else text
    except Exception:                       # formatting must never lose an answer
        return text


def for_terminal(text):
    """
    Prepare an AI answer for the terminal: every formula becomes readable plain text.

    Inputs:
        text (str): The answer.

    Returns:
        str: The answer with formulas converted (code blocks unchanged).
    """
    if not isinstance(text, str) or not text:
        return text if isinstance(text, str) else ""
    try:
        out = []
        for is_code, piece in _split_code(text):
            if is_code:
                out.append(piece)
                continue
            last = 0
            for start, end, kind, formula in _find_formulas(piece):
                out.append(_bare_latex_to_text(piece[last:start]))
                converted = latex_to_text(formula)
                if kind == "block":
                    before = "" if not out or out[-1].endswith("\n") or not out[-1] else "\n"
                    out.append(f"{before}    {converted}\n" if "\n" not in converted else
                               before + "\n".join("    " + line for line in converted.split("\n")) + "\n")
                    if piece[end:end + 1] == "\n":
                        end += 1
                else:
                    out.append(converted)
                last = end
            out.append(_bare_latex_to_text(piece[last:]))
        result = "".join(out)
        return result if text.endswith("\n") else result.rstrip("\n")
    except Exception:                       # formatting must never lose an answer
        return text


def math_instruction(web):
    """
    The rule added to the AI's instructions so it writes maths in a form the screen can show.

    Inputs:
        web (bool): True for the web app (LaTeX is drawn), False for the terminal (plain text).

    Returns:
        str: One or two sentences for the system prompt.
    """
    if web:
        return ("Write mathematical formulas in LaTeX between dollar signs: $...$ inside a sentence and $$...$$ "
                "on their own lines for a displayed equation. Never use \\[ \\], \\( \\) or bare square brackets "
                "around formulas, and write money as plain text such as 'USD 5' or '5 dollars'.")
    return ("Write formulas as plain readable text, not LaTeX: for example 275625 / 525 = 525, x² + 3x, √16 = 4, "
            "a × b, π ≈ 3.14.")
