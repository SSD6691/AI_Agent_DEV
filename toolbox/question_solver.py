"""
toolbox/question_solver.py

Answers questions in maths, physics, chemistry and computer science - typed, pasted or read from an uploaded
file - one by one, with steps. The toolbox's own calculators (toolbox/maths, toolbox/physics,
toolbox/chemistry, toolbox/compsci: 1,070 of them) answer first; only a question they cannot answer goes to an
AI model: the local Ollama model first (with a time limit), then OpenAI.

What happens in this file:
  1. split_questions(text) cuts the text into questions: numbered lines ("1.", "Q2)", "(a)", "iii."), blank
     lines, one question per line in a spreadsheet, or several "?" sentences in one paragraph.
  2. detect_subject(question, allowed) picks the subject from keywords, units and formulas (H₂SO₄, m/s, 0b1010,
     x²); a set of questions may mix subjects. The visitor may limit the choice ("Physics" only).
  3. solve_with_rules(question, subject) tries, in this order:
       - patterns for the common kinds of question, each mapped to one calculator with its inputs read from the
         text: equations (solve 3x + 5 = 20), derivatives, integrals (with bounds), limits, simplify / expand /
         factorise, mean / median / mode / standard deviation / variance, HCF / LCM, prime factors, factorials,
         "is n prime", percentages, simple and compound interest, unit conversion, matrices (inverse,
         determinant), plain arithmetic; balancing equations, molar mass, moles; number bases and binary sums;
       - physics and other formulas from the values in the question: "a 5 kg ball at 3 m/s", "voltage = 12 V,
         current = 2 A" - numbers with units or names are matched to a calculator's inputs (only when every
         input it needs is there, so a wrong calculator is never forced);
     Every calculation runs in a worker thread with a time limit; nothing typed is ever run as code (the
     calculators parse their own text safely). The last CACHE_SIZE toolbox answers are kept, so a question
     asked again is answered at once.
  4. solve_with_ai(question, subject, chain) asks the AI for numbered steps with LaTeX and a final
     "**Answer:**" line, through the visitor's provider chain (token allowance, usage records), Ollama first
     (OLLAMA_TIMEOUT seconds) then OpenAI, temperature 0.
  5. solve_stream(questions, ...) solves all questions at the same time in threads and yields the answers in
     question order, each as soon as it and the ones before it are ready (the page shows them one by one).
     Each answer carries its own token usage and time (ai_provider.capture_usage).
  The chemistry safety guardrail (toolbox/chemistry/safety.py) is checked before anything else.

What this file provides:
    split_questions(text, kind) / detect_subject(question, allowed) / solve_with_rules(question, subject)
    solve_with_ai(question, subject, chain) / solve_one(question, number, allowed, chain)
    solve_stream(questions, allowed, chain, workers) / answer_text(answer) / SUBJECT_NAMES
"""

import collections
import concurrent.futures
import contextvars
import inspect
import math
import re
import threading
import time

from toolbox import ai_provider
from toolbox.errors import ToolboxError

SUBJECT_NAMES = {"math": "Mathematics", "physics": "Physics", "chemistry": "Chemistry", "cs": "Computer science"}
MAX_QUESTIONS = 30
MAX_QUESTION_CHARS = 2000
RULE_TIME_LIMIT = 20                              # seconds for one calculator
OLLAMA_TIMEOUT = 45                               # seconds before the local model is skipped for OpenAI
AI_ORDER = ["ollama", "openai"]                   # the Calculator page asks the local model first
DEFAULT_WORKERS = 4
_POOL = concurrent.futures.ThreadPoolExecutor(max_workers=8, thread_name_prefix="question-rules")
CACHE_SIZE = 256                                  # toolbox answers kept (the same question gives the same answer)
_CACHE = collections.OrderedDict()
_CACHE_LOCK = threading.Lock()

# ---------------------------------------------------------------------------
# 1. Splitting
# ---------------------------------------------------------------------------
_NUMBERED = re.compile(r"^\s*(?:(?:Q(?:uestion)?\.?\s*)?\d{1,3}\s*[.):]|\(?[a-hj-z]\)|\(?[ivx]{1,4}[.)])\s+",
                       re.IGNORECASE | re.MULTILINE)


def split_questions(text, kind=None):
    """
    Cut a text into separate questions.

    Inputs:
        text (str):        Typed or pasted text, or the text of an uploaded file.
        kind (str | None): The document reader's kind ("spreadsheet" = one question per line).

    Returns:
        list[str]: The questions (at most MAX_QUESTIONS, each at most MAX_QUESTION_CHARS characters, numbering
                   removed; a header line such as "Questions" in a spreadsheet is dropped).
    """
    text = str(text or "").replace("\r\n", "\n").replace("\r", "\n").strip()
    if not text:
        return []
    if kind == "spreadsheet":
        parts = [line.strip(" \t|,;") for line in text.split("\n")]
        parts = [p for p in parts if p and not re.fullmatch(r"(?i)(questions?|problems?|requests?|texts?|sentences?|"
                                                           r"phrases?|q|no\.?|#)", p)]
    elif len(_NUMBERED.findall(text)) >= 2:
        starts = [m.start() for m in _NUMBERED.finditer(text)]
        parts = [text[a:b] for a, b in zip(starts, starts[1:] + [len(text)])]
        lead = text[:starts[0]].strip()
        parts = ([lead] if lead and len(lead) > 3 else []) + [_NUMBERED.sub("", p, count=1) for p in parts]
    elif re.search(r"\n\s*\n", text):
        parts = re.split(r"\n\s*\n", text)
    elif text.count("?") >= 2 and "\n" not in text:
        parts = re.split(r"(?<=\?)\s+", text)
    elif "\n" in text and all(len(line) < 300 for line in text.split("\n")):
        parts = text.split("\n")
    else:
        parts = [text]
    cleaned = [re.sub(r"\s+", " ", p).strip() for p in parts]
    return [p[:MAX_QUESTION_CHARS] for p in cleaned if p][:MAX_QUESTIONS]


# ---------------------------------------------------------------------------
# 2. Subject
# ---------------------------------------------------------------------------
_SUBJECT_WORDS = {
    "math": r"solve|equation|derivative|differentiate|integra|limit|simplif|factori|expand|matrix|determinant|"
            r"mean|median|mode|variance|standard deviation|probabilit|percent|interest|hcf|gcd|lcm|prime|factorial|"
            r"square root|sqrt|cube root|sin|cos|tan|log|area|perimeter|triangle|circle|angle|polynomial|fraction|"
            r"ratio|sequence|series|vector|calculate|evaluate|average",
    "physics": r"velocity|speed|acceleration|force|energy|power|work done|momentum|gravit|newton|joule|watt|volt|"
               r"current|resistance|ohm|charge|electric|magnetic|field|wave|frequency|wavelength|projectile|"
               r"pressure|density|friction|kinetic|potential energy|circuit|lens|mirror|refraction|photon|"
               r"nuclear|half[- ]life|heat|temperature|thermal|orbit|pendulum|oscillat",
    "chemistry": r"balance|reaction|molar|moles?\b|molarity|\bph\b|acid|alkali|element|\bcompounds?\b(?!\s+interest)|atom|"
                 r"concentration|oxidation|redox|titration|stoichiometr|reagent|yield|electron configuration|"
                 r"periodic|isotope|bond|enthalpy|gas law|solution|ion\b|valency|chemical",
    "cs": r"binary|hexadecimal|\bhex\b|octal|\bbits?\b|bytes?|algorithm|complexity|big[- ]o|boolean|logic gate|"
          r"\bxor\b|array|sort|stack|queue|graph traversal|ip address|subnet|hash|python|code|program|"
          r"base \d+|recursion|data structure|compiler|cpu|cache|network",
}
_UNIT_HINTS = {"physics": r"\d\s*(?:m/s|km/h|N\b|kN|J\b|kJ|W\b|kW|V\b|mA|A\b|Ω|ohms?|Hz|Pa\b|kg\b)",
               "chemistry": r"[A-Z][a-z]?[₂₃₄₅₆₇₈₉]|[A-Z][a-z]?\d+[A-Z(]|[A-Z][a-z]?\d*\s*(?:->|→|⇌)|\bmol\b|\bM\b",
               "cs": r"\b0[bx][0-9a-fA-F]+\b|\b[01]{6,}\b",
               "math": r"[a-z]\s*\^|[a-z]²|∫|√|\d\s*[x]\s*[+\-=]|=\s*0\b"}


def detect_subject(question, allowed=None):
    """
    The subject of one question (from keywords, units and formulas).

    Inputs:
        question (str):              The question.
        allowed (list[str] | None):  The subjects the visitor chose ("math", "physics", "chemistry", "cs");
                                     None or empty = any.

    Returns:
        str: A SUBJECT_NAMES key (the best allowed one; "math" when nothing points anywhere).
    """
    text = str(question or "")
    lower = text.lower()
    choices = [s for s in (allowed or []) if s in SUBJECT_NAMES] or list(SUBJECT_NAMES)
    scores = {}
    for subject in choices:
        score = 2 * len(re.findall(_SUBJECT_WORDS[subject], lower))
        score += 3 * len(re.findall(_UNIT_HINTS[subject], text))
        scores[subject] = score
    best = max(choices, key=lambda s: (scores[s], -choices.index(s)))
    return best if scores[best] > 0 else ("math" if "math" in choices else choices[0])


# ---------------------------------------------------------------------------
# Running one calculator safely
# ---------------------------------------------------------------------------
def _registry():
    """
    The shared calculator registry with every subject loaded.

    Inputs:
        None.

    Returns:
        dict: name -> {"function", "subject", "example", ...}.
    """
    from toolbox import calculator_forms
    calculator_forms.load_subjects()
    from toolbox.maths._core import REGISTRY
    return REGISTRY


def run_calculator(name, *args, **kwargs):
    """
    Run one calculator in a worker thread with a time limit.

    Inputs:
        name (str):       The calculator.
        *args, **kwargs:  Its inputs.

    Returns:
        any: Its answer.

    Raises:
        ToolboxError: For an unknown calculator, a calculator error or a time-out.
    """
    entry = _registry().get(name)
    if not entry:
        raise ToolboxError(f"No calculator called '{name}'.")
    future = _POOL.submit(entry["function"], *args, **kwargs)
    try:
        return future.result(timeout=RULE_TIME_LIMIT)
    except concurrent.futures.TimeoutError:
        raise ToolboxError(f"{name} took longer than {RULE_TIME_LIMIT} s.") from None
    except ToolboxError:
        raise
    except Exception as error:                         # a calculator that cannot use these inputs
        raise ToolboxError(f"{name}: {type(error).__name__}: {str(error)[:200]}") from None


# ---------------------------------------------------------------------------
# 3a. Patterns for common questions
# ---------------------------------------------------------------------------
_NUMBER = r"-?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?"
_LEAD = re.compile(r"^(?:please\s+)?(?:can you\s+)?(?:what\s+is|what's|find|calculate|compute|evaluate|work out|"
                   r"determine|give|show|get)\s+(?:me\s+)?(?:the\s+)?(?:value\s+of\s+)?", re.IGNORECASE)
_SUBSCRIPT_DIGITS = str.maketrans("₀₁₂₃₄₅₆₇₈₉", "0123456789")
_BASES = {"binary": 2, "bin": 2, "octal": 8, "oct": 8, "decimal": 10, "denary": 10, "dec": 10, "hexadecimal": 16,
          "hex": 16}


def _numbers(text):
    """All numbers in a text. Inputs: text (str). Returns: list[float | int]."""
    out = []
    for raw in re.findall(_NUMBER, text.replace(",", " ")):
        value = float(raw)
        out.append(int(value) if value == int(value) and "." not in raw and "e" not in raw.lower() else value)
    return out


def _clean_expression(text):
    """
    A maths expression from a question: trailing "?", "." and words such as "with respect to x" removed,
    × ÷ − written as * / -.

    Inputs:
        text (str): The part of the question that holds the expression.

    Returns:
        str: The expression.
    """
    text = text.strip().rstrip("?.!;:").strip()
    text = text.replace("×", "*").replace("÷", "/").replace("−", "-").replace("–", "-")
    text = re.sub(r"\s+(?:with respect to|wrt|w\.r\.t\.?)\s+[a-z]\s*$", "", text, flags=re.IGNORECASE)
    return text.strip()


def _pattern_rules(question):
    """
    Match a question against the common patterns.

    Inputs:
        question (str): The question.

    Returns:
        list[tuple[str, tuple, dict]]: Candidate (calculator, args, kwargs), best first (may be empty).
    """
    q = question.strip()
    low = q.lower()
    body = _LEAD.sub("", q).strip()
    found = []

    # ---- chemistry
    match = re.search(r"balance(?:\s+the)?(?:\s+(?:chemical|following))?(?:\s+equation)?\s*[:\-]?\s*(.+)", q,
                      re.IGNORECASE)
    if match and re.search(r"->|→|=|⟶", match.group(1)):
        equation = match.group(1).translate(_SUBSCRIPT_DIGITS).replace("→", "->").replace("⟶", "->").rstrip("?. ")
        found.append(("balance_equation", (equation,), {}))
    match = re.search(r"(?:molar|molecular|formula)\s+(?:mass|weight)\s+of\s+([A-Za-z0-9()₀-₉\[\]·.]+)", q,
                      re.IGNORECASE)
    if match:
        found.append(("molar_mass", (match.group(1).translate(_SUBSCRIPT_DIGITS).rstrip("."),), {}))
    match = re.search(rf"how many moles?(?:\s+are)?(?:\s+there)?\s+in\s+({_NUMBER})\s*(?:g|grams?)\s+of\s+"
                      r"([A-Za-z0-9()₀-₉]+)", q, re.IGNORECASE)
    if match:
        found.append(("mole_conversions", (match.group(2).translate(_SUBSCRIPT_DIGITS),),
                      {"mass": float(match.group(1))}))
    match = re.search(rf"mass\s+of\s+({_NUMBER})\s*mol(?:es?)?\s+of\s+([A-Za-z0-9()₀-₉]+)", q, re.IGNORECASE)
    if match:
        found.append(("mole_conversions", (match.group(2).translate(_SUBSCRIPT_DIGITS),),
                      {"moles": float(match.group(1))}))

    # ---- computer science: number bases
    match = re.search(r"\b(?:convert\s+)?(0[bx][0-9a-f]+|[0-9a-f]+)\s*(?:\((?:base\s*)?(\d+)\)|"
                      r"(?:from\s+)?(?:base\s*(\d+)|(binary|octal|decimal|denary|hexadecimal|hex)))?\s+"
                      r"(?:to|into|in)\s+(?:base\s*(\d+)|(binary|octal|decimal|denary|hexadecimal|hex))\b", low)
    if match:
        value = match.group(1)
        source = int(match.group(2) or match.group(3) or _BASES.get(match.group(4) or "", 0) or 0)
        if value.startswith("0b"):
            value, source = value[2:], 2
        elif value.startswith("0x"):
            value, source = value[2:], 16
        if not source:
            source = 16 if re.search(r"[a-f]", value) else 10
        target = int(match.group(5) or _BASES[match.group(6)])
        found.append(("base_convert", (value.upper(), source, target), {}))
    match = re.search(r"(?:binary\s+)?([01]+)\s*([+\-])\s*([01]+)\s*(?:in\s+binary)?", low)
    if match and ("binary" in low) and len(match.group(1)) >= 2:
        found.append(("binary_arithmetic", (match.group(1), match.group(3), "add" if match.group(2) == "+" else
                                            "subtract"), {"bits": max(8, len(match.group(1)), len(match.group(3)) + 1)}))

    # ---- calculus and algebra
    match = re.search(r"(?:derivative|differentiate|d/d([a-z]))\s*(?:of\s+)?(.+?)(?:\s+at\s+([a-z])\s*=\s*"
                      rf"({_NUMBER}))?\s*[?.]?$", q, re.IGNORECASE)
    if match:
        expression = _clean_expression(match.group(2))
        variable = match.group(1) or (re.search(r"with respect to\s+([a-z])", q, re.IGNORECASE) or [None, None])[1]
        if match.group(4) is not None:
            found.append(("derivative", (expression, float(match.group(4))), {"variable": match.group(3)}))
        else:
            found.append(("differentiate", (expression,), {"variable": variable} if variable else {}))
    match = re.search(r"(?:integrate|integral\s+of|∫)\s*(.+?)(?:\s*d([a-z]))?(?:\s+(?:from|between)\s+"
                      rf"({_NUMBER}|pi|π)\s+(?:to|and)\s+({_NUMBER}|pi|π))?\s*[?.]?$", q, re.IGNORECASE)
    if match:
        expression = _clean_expression(match.group(1))
        variable = match.group(2)
        if match.group(3) is not None:
            bounds = [math.pi if b in ("pi", "π") else float(b) for b in (match.group(3), match.group(4))]
            found.append(("integrate_definite", (expression, *bounds), {"variable": variable} if variable else {}))
        else:
            found.append(("integrate_indefinite", (expression,), {"variable": variable} if variable else {}))
    match = re.search(r"limit\s+(?:of\s+)?(.+?)\s+as\s+([a-z])\s*(?:->|→|approaches|tends to)\s*"
                      rf"({_NUMBER}|infinity|∞|oo)", q, re.IGNORECASE)
    if match:
        point = match.group(3)
        point = "oo" if point in ("infinity", "∞", "oo") else float(point)
        found.append(("limit", (_clean_expression(match.group(1)), point), {"variable": match.group(2)}))
    for verb, name in (("simplify", "simplify_expression"), ("expand", "expand_expression"),
                       ("factori[sz]e|factor", "factorise")):
        match = re.search(rf"\b(?:{verb})\s*:?\s*(.+)$", q, re.IGNORECASE)
        if match and re.search(r"[a-z]", match.group(1)) and not re.search(r"\bof\s+\d+\s*$", match.group(1)):
            found.append((name, (_clean_expression(match.group(1)),), {}))

    # ---- number facts and statistics
    values = _numbers(q)
    for words, name in (("standard deviation", "standard_deviation"), ("variance", "variance"),
                        ("median", "median"), ("mode", "mode"), ("mean|average", "mean")):
        if re.search(rf"\b(?:{words})\b", low) and len(values) >= 2:
            found.append((name, (values,), {"sample": "sample" in low} if name in ("standard_deviation", "variance")
                          else {}))
    if re.search(r"\b(?:hcf|gcd|highest common factor|greatest common divisor)\b", low) and len(values) >= 2:
        found.append(("gcd", tuple(int(v) for v in values), {}))
    if re.search(r"\b(?:lcm|least common multiple|lowest common multiple)\b", low) and len(values) >= 2:
        found.append(("lcm", tuple(int(v) for v in values), {}))
    if re.search(r"prime factor", low) and len(values) == 1:
        found.append(("prime_factors", (int(values[0]),), {}))
    if re.search(r"\bis\s+\d+\s+(?:a\s+)?prime\b", low) and len(values) == 1:
        found.append(("is_prime", (int(values[0]),), {}))
    match = re.search(r"(?:factorial\s+of\s+(\d+)|\b(\d+)\s*!)", low)
    if match:
        found.append(("factorial", (int(match.group(1) or match.group(2)),), {}))
    match = re.search(rf"({_NUMBER})\s*%\s*of\s*(?:₹|\$|rs\.?|inr|usd)?\s*({_NUMBER})", low)
    if match:
        found.append(("percentage_of", (float(match.group(1)), float(match.group(2))), {}))
    match = re.search(rf"what\s+percent(?:age)?\s+(?:is|of)\s+({_NUMBER})\s+(?:of|out of)\s+({_NUMBER})", low)
    if match:
        found.append(("percentage", (float(match.group(1)), float(match.group(2))), {}))
    match = re.search(rf"percent(?:age)?\s+(?:change|increase|decrease)\s+from\s+({_NUMBER})\s+to\s+({_NUMBER})", low)
    if match:
        found.append(("percentage_change", (float(match.group(1)), float(match.group(2))), {}))
    if re.search(r"\b(?:simple|compound)\s+interest\b", low):
        principal = re.search(rf"(?:principal|sum|amount|₹|\$|rs\.?|inr|usd|deposit(?:ed)?|invest(?:ed)?)\s*"
                              rf"(?:of\s+)?(?:₹|\$|rs\.?)?\s*({_NUMBER})", low)
        rate = re.search(rf"({_NUMBER})\s*%", low)
        years = re.search(rf"({_NUMBER})\s*(?:years?|yrs?)", low)
        if principal and rate and years:
            args = (float(principal.group(1)), float(rate.group(1)), float(years.group(1)))
            if "compound" in low:
                per_year = {"monthly": 12, "quarterly": 4, "half-yearly": 2, "half yearly": 2, "semi-annually": 2,
                            "daily": 365, "annually": 1, "yearly": 1}
                times = next((n for word, n in per_year.items() if word in low), 1)
                found.append(("compound_interest", args, {"compounds_per_year": times,
                                                          "continuous": "continuous" in low}))
            else:
                found.append(("simple_interest", args, {}))
    match = re.search(rf"(?:convert\s+)?({_NUMBER})\s*([a-zA-Z°µμ/²³^0-9]+(?:\s+per\s+[a-z]+)?)\s+(?:to|into|in)\s+"
                      r"([a-zA-Z°µμ/²³^0-9]+)\s*[?.]?$", q)
    if match and not re.search(r"binary|octal|hex|decimal|base", low):
        found.append(("convert_units", (float(match.group(1)), match.group(2), match.group(3)), {}))
    match = re.search(rf"how many\s+([a-zA-Z°/²³]+)\s+(?:are\s+)?(?:there\s+)?in\s+({_NUMBER})\s*([a-zA-Z°/²³]+)", q,
                      re.IGNORECASE)
    if match:
        found.append(("convert_units", (float(match.group(2)), match.group(3), match.group(1)), {}))

    # ---- matrices
    match = re.search(r"(inverse|determinant|transpose|rank|eigenvalues?)\s+of\s+(\[\[.+\]\])", q, re.IGNORECASE)
    if match:
        from toolbox import calculator_forms
        matrix = calculator_forms.literal(match.group(2))
        if isinstance(matrix, list):
            name = {"inverse": "matrix_inverse", "determinant": "determinant"}.get(match.group(1).lower())
            if name:
                found.append((name, (matrix,), {}))

    # ---- equations
    if "=" in q and not found:
        equation = re.sub(r"^(?:solve|find\s+[a-z](?:\s+if|\s+when|\s+such that)?|for\s+[a-z])\s*:?\s*", "",
                          body, flags=re.IGNORECASE)
        equation = _clean_expression(re.sub(r"\s+for\s+[a-z]\s*$", "", equation, flags=re.IGNORECASE))
        equations = [e.strip() for e in re.split(r"\s*(?:,|;|\band\b)\s*", equation) if "=" in e]
        letters = set(re.findall(r"(?<![a-z])[a-z](?![a-z])", equation.lower()))
        if len(equations) >= 2 and len(letters) >= 2:
            found.append(("solve_simultaneous", (equations,), {}))
        elif len(equations) == 1 and letters and not re.search(r"[a-z]{3,}", re.sub(
                r"sqrt|sin|cos|tan|log|ln|exp|pi", "", equations[0].lower())):
            found.append(("solve_equation", (equations[0],), {}))

    # ---- plain arithmetic
    expression = _clean_expression(body)
    expression = re.sub(r"\s*=\s*\??\s*$", "", expression)
    if not found and re.fullmatch(r"[\d\s.+\-*/^()%!,epiπsqrtsincoatlgxb√]+", expression.lower()) and \
            re.search(r"\d", expression) and re.search(r"[+\-*/^%!√]|sqrt|sin|cos|tan|log", expression.lower()):
        found.append(("evaluate", (expression.replace("√", "sqrt").replace("π", "pi"),), {}))
    return found


# ---------------------------------------------------------------------------
# 3b. Formulas from the values in the question
# ---------------------------------------------------------------------------
# unit -> (quantity words it can fill, factor to SI)
UNITS = {"m/s²": (["acceleration", "a", "g"], 1), "m/s^2": (["acceleration", "a", "g"], 1),
         "m/s2": (["acceleration", "a", "g"], 1), "km/h": (["speed", "velocity", "u", "v"], 1 / 3.6),
         "m/s": (["speed", "velocity", "initial_velocity", "final_velocity", "u", "v"], 1),
         "kg": (["mass", "m"], 1), "g": (["mass", "m"], 0.001), "mg": (["mass", "m"], 1e-6),
         "km": (["distance", "s", "height", "radius"], 1000), "cm": (["distance", "s", "height", "radius",
                                                                       "wavelength"], 0.01),
         "mm": (["distance", "s", "height", "radius", "wavelength"], 0.001), "nm": (["wavelength"], 1e-9),
         "m": (["distance", "s", "height", "radius", "wavelength", "length"], 1),
         "s": (["time", "t"], 1), "min": (["time", "t"], 60), "h": (["time", "t"], 3600), "hr": (["time", "t"], 3600),
         "kN": (["force"], 1000), "N": (["force"], 1), "kJ": (["energy", "work"], 1000), "J": (["energy", "work"], 1),
         "kW": (["power"], 1000), "W": (["power"], 1), "mV": (["voltage"], 0.001), "V": (["voltage"], 1),
         "mA": (["current"], 0.001), "A": (["current"], 1), "kΩ": (["resistance"], 1000), "Ω": (["resistance"], 1),
         "ohm": (["resistance"], 1), "ohms": (["resistance"], 1), "kHz": (["frequency"], 1000),
         "Hz": (["frequency"], 1), "°": (["angle"], 1), "degrees": (["angle"], 1), "kPa": (["pressure"], 1000),
         "Pa": (["pressure"], 1), "K": (["temperature"], 1), "mol": (["moles"], 1), "L": (["volume"], 0.001),
         "m³": (["volume"], 1), "m^3": (["volume"], 1), "kg/m³": (["density"], 1), "kg/m^3": (["density"], 1)}
_UNIT_PATTERN = "|".join(sorted((re.escape(u) for u in UNITS), key=len, reverse=True))
_VALUE_WITH_UNIT = re.compile(rf"({_NUMBER})\s*({_UNIT_PATTERN})(?![A-Za-z])")
_NAMED_VALUE = re.compile(rf"\b([A-Za-z][A-Za-z_ ]{{0,30}}?)\s*(?:=|:|\bis\b|\bof\b|\bas\b)\s*({_NUMBER})")
SYNONYMS = {"velocity": ["speed", "velocity"], "speed": ["speed", "velocity"], "mass": ["mass"], "weight": ["mass"],
            "height": ["height", "distance"], "distance": ["distance", "s", "height"], "time": ["time", "t"],
            "voltage": ["voltage"], "potential difference": ["voltage"], "current": ["current"],
            "resistance": ["resistance"], "force": ["force"], "acceleration": ["acceleration", "a"],
            "initial velocity": ["initial_velocity", "u"], "final velocity": ["final_velocity", "v"],
            "angle": ["angle"], "power": ["power"], "work": ["work"], "energy": ["energy"], "volume": ["volume"],
            "density": ["density"], "pressure": ["pressure"], "temperature": ["temperature"], "moles": ["moles"],
            "frequency": ["frequency"], "wavelength": ["wavelength"], "radius": ["radius"]}
SI_NOTE = ("The values were changed into SI units (metres, seconds, kilograms, newtons, joules ...) before "
           "calculating, so the answer is in SI units too.")
FORMULA_CALCULATORS = {                          # calculator -> words in the question that point to it
    "ohms_law": r"ohm|resistance|voltage|current",
    "speed_distance_time": r"speed|distance|how (?:long|far|fast)",
    "newtons_second_law": r"force|acceleration|newton",
    "mechanical_energy": r"kinetic|potential energy|mechanical energy",
    "work_done": r"work done|work",
    "power_work_time": r"power",
    "density_mass_volume": r"density",
    "suvat": r"accelerat|initial|final velocity|decelerat|uniform",
    "gravitational_force": r"gravitational",
    "photon_energy": r"photon",
    "ideal_gas": r"ideal gas|gas",
    "projectile": r"projectile|launched|thrown",
}


def _quantities(question):
    """
    The values in a question with the quantities they can stand for.

    Inputs:
        question (str): The question.

    Returns:
        list[dict]: {"value": float (in SI units), "names": [quantity words], "named": bool (a word named it),
                     "converted": bool (the value was changed into SI units, e.g. km -> m)}.
    """
    found, taken = [], set()
    for match in _NAMED_VALUE.finditer(question):
        words = match.group(1).strip().lower()
        key = next((name for name in sorted(SYNONYMS, key=len, reverse=True) if words.endswith(name)), None)
        if key:
            value = float(match.group(2))
            unit = _VALUE_WITH_UNIT.match(question, match.start(2))
            factor = UNITS[unit.group(2)][1] if unit else 1
            found.append({"value": value * factor, "names": SYNONYMS[key], "named": True, "converted": factor != 1})
            taken.add(match.start(2))
    for match in _VALUE_WITH_UNIT.finditer(question):
        if match.start(1) in taken:
            continue
        names, factor = UNITS[match.group(2)]
        found.append({"value": float(match.group(1)) * factor, "names": names, "named": False,
                      "converted": factor != 1})
    return found


def _fill(name, quantities):
    """
    Fill a calculator's inputs from the quantities, when every input it needs is there.

    Inputs:
        name (str):         The calculator.
        quantities (list):  From _quantities().

    Returns:
        dict | None: The keyword inputs, or None when they are not all there.
    """
    entry = _registry().get(name)
    if not entry:
        return None
    parameters = [p for p in inspect.signature(entry["function"]).parameters.values()
                  if p.kind in (p.POSITIONAL_OR_KEYWORD, p.KEYWORD_ONLY)]
    used, inputs = set(), {}
    for parameter in parameters:
        for index, quantity in enumerate(quantities):
            if index in used:
                continue
            base = parameter.name.lower()
            if base in quantity["names"] or any(base.startswith(n + "_") or base == n for n in quantity["names"]):
                inputs[parameter.name] = quantity["value"]
                used.add(index)
                break
    required = [p.name for p in parameters if p.default is inspect.Parameter.empty]
    optional_none = [p.name for p in parameters if p.default is None]
    if any(r not in inputs for r in required):
        return None
    if not required:                                    # "give two of three" calculators (ohms_law, suvat ...)
        needed = len(optional_none) - 1 if len(optional_none) <= 4 else 3
        if sum(1 for n in optional_none if n in inputs) < max(needed, 1):
            return None
    return inputs if inputs else None


def _formula_rules(question, subject):
    """
    Calculators whose inputs are all in the question (named values or numbers with units).

    Inputs:
        question (str): The question.
        subject (str):  The subject.

    Returns:
        list[tuple[str, tuple, dict]]: Candidate (calculator, args, kwargs), best first.
    """
    quantities = _quantities(question)
    if not quantities:
        return []
    low = question.lower()
    names = [name for name, words in FORMULA_CALCULATORS.items() if re.search(words, low)]
    try:
        from toolbox.maths import catalog
        names += [hit["name"] for hit in catalog.find_operations(question, limit=6, subject=subject)
                  if hit["name"] not in names]
    except Exception:                                  # the search is a help, not a must
        pass
    out = []
    converted = any(q["converted"] for q in quantities)
    for name in names:
        inputs = _fill(name, quantities)
        if inputs:
            out.append((name, (), inputs, SI_NOTE if converted else ""))
    return out


def solve_with_rules(question, subject):
    """
    Answer a question with the toolbox's calculators.

    Inputs:
        question (str): The question.
        subject (str):  A SUBJECT_NAMES key.

    Returns:
        dict | None: {"operation", "inputs" (readable text), "result", "note" (e.g. the SI-units note, or "")}
                     for the first calculator that answered, or None when no calculator could.
    """
    key = (re.sub(r"\s+", " ", question.strip().lower()), subject)
    with _CACHE_LOCK:
        if key in _CACHE:                               # asked before: the toolbox's answer is always the same
            _CACHE.move_to_end(key)
            return _CACHE[key]
    found = _solve_uncached(question, subject)
    with _CACHE_LOCK:
        _CACHE[key] = found
        while len(_CACHE) > CACHE_SIZE:
            _CACHE.popitem(last=False)
    return found


def _solve_uncached(question, subject):
    """
    Try the calculators for one question (see solve_with_rules).

    Inputs:
        question (str): The question.
        subject (str):  A SUBJECT_NAMES key.

    Returns:
        dict | None: As solve_with_rules().
    """
    candidates = [(*c, "") for c in _pattern_rules(question)] + _formula_rules(question, subject)
    seen = set()
    for name, args, kwargs, note in candidates:
        signature = (name, repr(args), repr(sorted(kwargs.items())))
        if signature in seen:
            continue
        seen.add(signature)
        try:
            result = run_calculator(name, *args, **kwargs)
        except ToolboxError:
            continue
        if result is None or (isinstance(result, dict) and result.get("error")):
            continue
        shown = ", ".join([repr(a) for a in args] + [f"{k}={v!r}" for k, v in kwargs.items()])
        return {"operation": name, "inputs": f"{name}({shown})", "result": result, "note": note}
    return None


# ---------------------------------------------------------------------------
# 4. AI
# ---------------------------------------------------------------------------
def ai_messages(question, subject):
    """
    The messages for the AI: a careful tutor, numbered steps, LaTeX, a final answer line.

    Inputs:
        question (str): The question.
        subject (str):  A SUBJECT_NAMES key.

    Returns:
        list[dict]: Chat messages.
    """
    system = (f"You are a careful {SUBJECT_NAMES.get(subject, 'science')} teacher. Solve the question step by step. "
              "Number the steps. Write every formula in LaTeX between dollar signs: $...$ inside a sentence and "
              "$$...$$ on its own line for a displayed equation; never use \\[ \\] or \\( \\). Keep units in every "
              "step. End with one line that starts with '**Answer:**' and gives the final result with its unit. "
              "If the question cannot be answered because data is missing, say exactly what is missing.")
    return [{"role": "system", "content": system}, {"role": "user", "content": question}]


def solve_with_ai(question, subject, chain):
    """
    Answer a question with an AI model: Ollama first (OLLAMA_TIMEOUT seconds), then OpenAI.

    Inputs:
        question (str):              The question.
        subject (str):               A SUBJECT_NAMES key.
        chain (ProviderChain | None): The visitor's AI chain.

    Returns:
        dict: {"text": the answer (Markdown with LaTeX), "provider": label or ""}.

    Raises:
        ToolboxError: When no AI is configured, the token allowance is used up, or every provider failed.
    """
    if chain is None:
        raise ToolboxError("The toolbox could not answer this question, and no AI is configured on this server.")
    try:
        response = chain.complete(ai_messages(question, subject), temperature=0, provider_order=list(AI_ORDER),
                                  provider_timeouts={"ollama": OLLAMA_TIMEOUT})
    except ToolboxError:
        raise
    except Exception as error:                         # every provider failed: say so plainly
        raise ToolboxError(f"The AI could not answer: {type(error).__name__}: "
                           f"{ai_provider.mask_secrets(str(error))[:200]}") from None
    text = (response.choices[0].message.content or "").strip()
    if not text:
        raise ToolboxError("The AI gave an empty answer.")
    return {"text": text, "provider": getattr(response, "provider_label", "")}


# ---------------------------------------------------------------------------
# 5. One question, all questions
# ---------------------------------------------------------------------------
def solve_one(question, number=1, allowed=None, chain=None, use_ai=True):
    """
    Answer one question: safety check, subject, toolbox calculators, then the AI.

    Inputs:
        question (str):               The question.
        number (int):                 Its number in the set (1, 2 ...).
        allowed (list[str] | None):   The subjects the visitor chose (None = automatic).
        chain (ProviderChain | None): The visitor's AI chain.
        use_ai (bool):                False = toolbox only.

    Returns:
        dict: {"number", "question", "subject", "layer" ("rules" / "openai" / "ollama" / "safety" / "error"),
               "operation", "inputs", "result" (toolbox answer) or None, "text" (AI answer or message),
               "provider", "ok", "seconds", "usage" (capture_usage box)}.
    """
    started = time.perf_counter()
    answer = {"number": number, "question": question, "subject": detect_subject(question, allowed), "layer": "error",
              "operation": None, "inputs": None, "result": None, "note": "", "text": "", "provider": "", "ok": False,
              "seconds": 0.0, "usage": {}}
    with ai_provider.capture_usage() as usage:
        try:
            from toolbox.chemistry import safety
            refusal = safety.screen(question)
            if refusal:
                answer.update(layer="safety", text=refusal)
            else:
                found = solve_with_rules(question, answer["subject"])
                if found:
                    answer.update(layer="rules", ok=True, **found)
                elif use_ai:
                    reply = solve_with_ai(question, answer["subject"], chain)
                    layer = usage["providers"][-1] if usage.get("providers") else "ai"
                    answer.update(layer=layer, ok=True, text=reply["text"], provider=reply["provider"])
                else:
                    answer.update(text="The toolbox's calculators could not answer this question.")
        except ToolboxError as error:
            answer.update(text=str(error))
        except Exception as error:                     # one question must never stop the others
            answer.update(text=f"This question could not be answered: {type(error).__name__}: {str(error)[:200]}")
    answer["usage"] = dict(usage)
    answer["seconds"] = round(time.perf_counter() - started, 2)
    return answer


def solve_stream(questions, allowed=None, chain=None, workers=DEFAULT_WORKERS, use_ai=True):
    """
    Answer all questions at the same time and give the answers back in question order, each as soon as it (and
    every one before it) is ready.

    Inputs:
        questions (list[str]):        The questions.
        allowed (list[str] | None):   The subjects the visitor chose.
        chain (ProviderChain | None): The visitor's AI chain.
        workers (int):                Questions worked on at once.
        use_ai (bool):                False = toolbox only.

    Returns:
        generator of dict: solve_one() answers, in order.
    """
    questions = [q for q in questions if str(q).strip()][:MAX_QUESTIONS]
    if not questions:
        return
    count = max(1, min(int(workers or 1), len(questions)))
    with concurrent.futures.ThreadPoolExecutor(max_workers=count, thread_name_prefix="question") as pool:
        futures = [pool.submit(contextvars.copy_context().run, solve_one, q, n, allowed, chain, use_ai)
                   for n, q in enumerate(questions, 1)]
        for future in futures:
            yield future.result()


def answer_text(answer):
    """
    An answer as plain text (for the PDF download and the history).

    Inputs:
        answer (dict): A solve_one() answer.

    Returns:
        str: The answer with its steps; a toolbox answer names its calculator.
    """
    if answer.get("layer") != "rules":
        return answer.get("text") or ""
    from toolbox import math_latex
    parts = math_latex.answer_parts(answer.get("result"))
    lines = [f"Worked out by the toolbox: {answer.get('inputs')}"] + ([answer["note"]] if answer.get("note") else [])
    if parts["final"]:
        lines.append(f"{parts['final']['label']}: {parts['final']['text']}")
    lines += [f"{item['label']}: {item['text']}" for item in parts["items"]]
    if parts["steps"]:
        lines.append("Steps:")
        lines += [f"{n}. {step}" for n, step in enumerate(parts["steps"], 1)]
    for table in parts["tables"]:
        lines.append(f"{table['label']}: " + "; ".join(", ".join(f"{k} {v}" for k, v in row.items())
                                                     for row in table["rows"][:20]))
    if parts["details"]:
        lines.append(str(parts["details"])[:1500])
    return "\n".join(lines)
