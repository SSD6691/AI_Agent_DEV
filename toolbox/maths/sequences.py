"""
toolbox/maths/sequences.py

Patterns, sequences and series.

    Primary      next_in_pattern - spot the rule in a number pattern and continue it.
    High school  arithmetic_progression, ap_from_two_terms, geometric_progression,
                 harmonic_progression, means (AM/GM/HM), insert_means,
                 series_sum (Σ with formulas and infinite series),
                 binomial_expansion, binomial_term, binomial_middle_terms,
                 coefficient_in_expansion, check_induction

All arithmetic is exact (fractions and surds stay exact).

Every public function is registered with @operation. All functions return
JSON-friendly values and raise ToolboxError on bad input.
"""

import ast
from fractions import Fraction

from ..errors import ToolboxError
from ._core import (brief, integer, number_list, operation, parse_expression, prepare_text, pretty, symbol,
                    sympy, sympy_number, time_limited)


def _plain(value):
    """
    Turn an exact Fraction into an int (if whole) or a float.

    Inputs:
        value (Fraction): The value.

    Returns:
        int | float: The tidy value.
    """
    return int(value) if value.denominator == 1 else round(float(value), 10)


@operation("primary", "Patterns", "next_in_pattern([2, 6, 12, 20, 30])")
def next_in_pattern(values, count=3):
    """
    Find the rule behind a number pattern and give the next terms.

    Detects, in this order:
      - arithmetic (add the same amount each time),
      - geometric (multiply by the same amount),
      - Fibonacci-like (each term is the sum of the previous two),
      - polynomial (the 2nd, 3rd or 4th differences are constant, e.g.
        square, cube and triangular numbers), with a formula for the n-th term.

    Inputs:
        values (list[number]): At least 3 terms of the pattern (up to 100).
        count (int):           How many next terms to give (1 to 20). Default 3.

    Returns:
        dict: {"rule": "polynomial of degree 2 (2nd differences are constant)",
               "nth_term": "n^2 + n", "next": [42, 56, 72]}

    Raises:
        ToolboxError: If no rule is found.
    """
    data = [Fraction(str(v)) for v in number_list(values, minimum=3, maximum=100)]
    integer(count, "count", 1, 20)

    differences = [b - a for a, b in zip(data, data[1:])]
    if len(set(differences)) == 1:
        d = differences[0]
        nxt = [data[-1] + d * (i + 1) for i in range(count)]
        first = data[0]
        return {"rule": f"arithmetic: add {_plain(d)} each time",
                "nth_term": f"{_plain(first)} + (n - 1) × {_plain(d)}", "next": [_plain(v) for v in nxt]}

    if all(v != 0 for v in data):
        ratios = [b / a for a, b in zip(data, data[1:])]
        if len(set(ratios)) == 1:
            r = ratios[0]
            nxt = [data[-1] * r ** (i + 1) for i in range(count)]
            return {"rule": f"geometric: multiply by {_plain(r)} each time",
                    "nth_term": f"{_plain(data[0])} × {_plain(r)}^(n - 1)", "next": [_plain(v) for v in nxt]}

    if all(data[i] == data[i - 1] + data[i - 2] for i in range(2, len(data))):
        sequence = list(data)
        for _ in range(count):
            sequence.append(sequence[-1] + sequence[-2])
        return {"rule": "Fibonacci-like: each term is the sum of the previous two",
                "nth_term": None, "next": [_plain(v) for v in sequence[len(data):]]}

    level = differences
    for degree in range(2, 5):
        level = [b - a for a, b in zip(level, level[1:])]
        if len(level) >= 2 and len(set(level)) == 1:
            sp = sympy()
            n = sp.Symbol("n")
            points = [(i + 1, sp.Rational(v.numerator, v.denominator)) for i, v in enumerate(data)]
            formula = sp.expand(sp.interpolate(points, n))
            nxt = [formula.subs(n, len(data) + i + 1) for i in range(count)]
            return {"rule": f"polynomial of degree {degree} ({degree}{'nd' if degree == 2 else 'th' if degree > 3 else 'rd'} differences are constant)",
                    "nth_term": str(formula).replace("**", "^"),
                    "next": [_plain(Fraction(str(v))) for v in nxt]}

    raise ToolboxError("No simple rule found (checked arithmetic, geometric, Fibonacci-like and "
                       "polynomial patterns). Try giving more terms.")


# ===========================================================================
# HIGH SCHOOL: progressions, series, binomial theorem, induction checking
# ===========================================================================



def _exact(value, name):
    """
    Read a number (or numeric text such as "1/2") exactly.

    Inputs:
        value (number | str): The number.
        name (str):           Name for error messages.

    Returns:
        sympy.Expr: The exact value.
    """
    return sympy_number(value, name)


@operation("high", "Sequences and series (AP, GP)", "arithmetic_progression(3, 4, 10)")
def arithmetic_progression(first, difference, n):
    """
    Arithmetic progression (AP): a, a+d, a+2d, ...

    Inputs:
        first (number | str):      First term a.
        difference (number | str): Common difference d.
        n (int):                   Which term / how many terms (1 to 100000).

    Returns:
        dict: {"nth_term": "39", "sum_of_n_terms": "210", "first_terms": [...up to 10],
               "nth_term_formula": "a + (n-1)d", "sum_formula": "n/2 × (2a + (n-1)d)"}
    """
    a, d = _exact(first, "first"), _exact(difference, "difference")
    integer(n, "n", 1, 100_000)
    nth = a + (n - 1) * d
    total = sympy().Rational(n, 2) * (2 * a + (n - 1) * d)
    return {"nth_term": str(nth), "sum_of_n_terms": str(total),
            "first_terms": [str(a + i * d) for i in range(min(n, 10))],
            "nth_term_formula": "a + (n-1)d", "sum_formula": "n/2 × (2a + (n-1)d)"}


@operation("high", "Sequences and series (AP, GP)", "ap_from_two_terms(3, 12, 10, 33)")
def ap_from_two_terms(m, term_m, n, term_n):
    """
    Find the first term and common difference of an AP from any two terms.

    Inputs:
        m (int):                 Position of the first known term.
        term_m (number | str):   Its value.
        n (int):                 Position of the second known term (different from m).
        term_n (number | str):   Its value.

    Returns:
        dict: {"first": "6", "difference": "3", "general_term": "3n + 3"}
    """
    integer(m, "m", 1)
    integer(n, "n", 1)
    if m == n:
        raise ToolboxError("The two positions must be different.")
    tm, tn = _exact(term_m, "term_m"), _exact(term_n, "term_n")
    d = (tn - tm) / (n - m)
    a = tm - (m - 1) * d
    k = sympy().Symbol("n")
    return {"first": str(a), "difference": str(d), "general_term": pretty(sympy().expand(a + (k - 1) * d))}


@operation("high", "Sequences and series (AP, GP)", "geometric_progression(2, 3, 6)")
def geometric_progression(first, ratio, n):
    """
    Geometric progression (GP): a, ar, ar², ...

    Inputs:
        first (number | str): First term a (not zero).
        ratio (number | str): Common ratio r (not zero).
        n (int):              Which term / how many terms (1 to 10000).

    Returns:
        dict: {"nth_term": "486", "sum_of_n_terms": "728", "first_terms": [...],
               "sum_to_infinity": "..." | None (only exists when |r| < 1)}
    """
    sp = sympy()
    a, r = _exact(first, "first"), _exact(ratio, "ratio")
    integer(n, "n", 1, 10_000)
    if a == 0 or r == 0:
        raise ToolboxError("In a GP the first term and the ratio must not be zero.")
    total = n * a if r == 1 else a * (1 - r ** n) / (1 - r)
    infinite = str(sp.simplify(a / (1 - r))) if abs(r) < 1 else None
    return {"nth_term": str(a * r ** (n - 1)), "sum_of_n_terms": str(sp.simplify(total)),
            "first_terms": [str(a * r ** i) for i in range(min(n, 10))], "sum_to_infinity": infinite,
            "nth_term_formula": "a·r^(n-1)", "sum_formula": "a(1 - rⁿ)/(1 - r)"}


@operation("high", "Sequences and series (AP, GP)", "harmonic_progression(2, 1, 5)")
def harmonic_progression(first_reciprocal, difference, n):
    """
    Harmonic progression (HP): the reciprocals of an AP, e.g. 1/2, 1/3, 1/4, ...

    Inputs:
        first_reciprocal (number | str): First term of the underlying AP
                                         (e.g. 2 for the HP 1/2, 1/3, ...).
        difference (number | str):       Common difference of that AP.
        n (int):                         Number of terms (1 to 1000).

    Returns:
        dict: {"terms": ["1/2", "1/3", ...], "nth_term": "1/6"}
    """
    a, d = _exact(first_reciprocal, "first_reciprocal"), _exact(difference, "difference")
    integer(n, "n", 1, 1000)
    terms = []
    for i in range(n):
        base = a + i * d
        if base == 0:
            raise ToolboxError(f"Term {i + 1} of the AP is zero, so the HP is undefined there.")
        terms.append(1 / base)
    return {"terms": [str(t) for t in terms[:20]], "nth_term": str(terms[-1])}


@operation("high", "Sequences and series (AP, GP)", "means(4, 16)")
def means(a, b):
    """
    Arithmetic, geometric and harmonic means of two positive numbers, which
    always satisfy AM ≥ GM ≥ HM (and GM² = AM × HM).

    Inputs:
        a (number | str): First positive number.
        b (number | str): Second positive number.

    Returns:
        dict: {"arithmetic_mean": {...}, "geometric_mean": {...}, "harmonic_mean": {...},
               "check": "AM ≥ GM ≥ HM"}
    """
    sp = sympy()
    x, y = _exact(a, "a"), _exact(b, "b")
    if not (x.is_positive and y.is_positive):
        raise ToolboxError("Both numbers must be positive.")
    return {"arithmetic_mean": brief((x + y) / 2), "geometric_mean": brief(sp.sqrt(x * y)),
            "harmonic_mean": brief(2 * x * y / (x + y)), "check": "AM ≥ GM ≥ HM, and GM² = AM × HM"}


@operation("high", "Sequences and series (AP, GP)", "insert_means(2, 162, 3, 'geometric')")
def insert_means(a, b, count, kind="arithmetic"):
    """
    Insert numbers between a and b so that the whole list is an AP or a GP.

    Inputs:
        a (number | str): Start.
        b (number | str): End.
        count (int):      How many numbers to insert (1 to 100).
        kind (str):       "arithmetic" or "geometric". Default "arithmetic".

    Returns:
        dict: {"sequence": ["2", "6", "18", "54", "162"], "inserted": ["6", "18", "54"],
               "difference_or_ratio": "3"}
    """
    sp = sympy()
    x, y = _exact(a, "a"), _exact(b, "b")
    integer(count, "count", 1, 100)
    if kind == "arithmetic":
        step = (y - x) / (count + 1)
        sequence = [x + i * step for i in range(count + 2)]
    elif kind == "geometric":
        if x == 0 or (y / x).is_negative and (count + 1) % 2 == 0:
            raise ToolboxError("No real geometric means exist for these values.")
        step = sp.real_root(y / x, count + 1)
        sequence = [sp.simplify(x * step ** i) for i in range(count + 2)]
    else:
        raise ToolboxError("'kind' must be 'arithmetic' or 'geometric'.")
    return {"sequence": [str(s) for s in sequence], "inserted": [str(s) for s in sequence[1:-1]],
            "difference_or_ratio": str(sp.simplify(step))}


@operation("high", "Sequences and series (AP, GP)", "series_sum('k^2', 1, 'n')")
@time_limited()
def series_sum(term, start, end, index="k"):
    """
    Sum of a series Σ term for index = start .. end. The end can be a number,
    a variable such as "n" (gives a formula) or "oo" (infinite series).

    Inputs:
        term (str):              The general term, e.g. "k^2", "1/2^k", "1/(k(k+1))".
        start (int | str):       First index value.
        end (int | str):         Last index value, "n", or "oo".
        index (str):             Name of the index variable. Default "k".

    Returns:
        dict: {"sum": "n*(n + 1)*(2*n + 1)/6", "decimal": float | None,
               "converges": True | False | None (only for infinite series)}
    """
    sp = sympy()
    k = symbol(index)
    expr = parse_expression(term)
    lower = parse_expression(str(start))
    upper = parse_expression(str(end))
    result = sp.summation(expr, (k, lower, upper))
    simplified = sp.factor(sp.simplify(result)) if result.free_symbols else sp.simplify(result)
    converges = None
    if upper == sp.oo:
        converges = bool(simplified.is_finite) if simplified.is_number else None
    return {"sum": str(simplified), "decimal": brief(simplified)["decimal"], "converges": converges}


def _binomial_parts(expression):
    """
    Split "(a + b)^n" text into its two terms and the power.

    Inputs:
        expression (str): e.g. "(2x + 3)^5" or "(x - 1/x)^6".

    Returns:
        tuple[sympy.Expr, sympy.Expr, int]: (first term, second term, n)

    Raises:
        ToolboxError: If the text is not a two-term bracket raised to a
                      whole-number power.
    """
    usage = "Write the binomial as (a + b)^n with a whole-number n, e.g. '(2x + 3)^5'."
    if not isinstance(expression, str) or len(expression) > 300:
        raise ToolboxError(usage)
    # Read the written structure so the two terms keep the order they were typed in
    try:
        tree = ast.parse(prepare_text(expression.strip()), mode="eval").body
    except SyntaxError:
        raise ToolboxError(usage)
    if not (isinstance(tree, ast.BinOp) and isinstance(tree.op, ast.Pow)
            and isinstance(tree.left, ast.BinOp) and isinstance(tree.left.op, (ast.Add, ast.Sub))):
        raise ToolboxError(usage)
    power = parse_expression(ast.unparse(tree.right), allow_symbols=False)
    if not (power.is_Integer and power >= 0):
        raise ToolboxError(usage)
    if power > 200:
        raise ToolboxError("The power is limited to 200.")
    first = parse_expression(ast.unparse(tree.left.left))
    second = parse_expression(ast.unparse(tree.left.right))
    if isinstance(tree.left.op, ast.Sub):
        second = -second
    return first, second, int(power)


@operation("high", "Binomial theorem", "binomial_expansion('(2x + 3)^4')")
@time_limited()
def binomial_expansion(expression):
    """
    Expand (a + b)ⁿ with the binomial theorem, listing every term
    T(r+1) = C(n, r)·a^(n-r)·b^r.

    Inputs:
        expression (str): e.g. "(2x + 3)^4" or "(x - 2/x)^6".

    Returns:
        dict: {"expanded": "16x^4 + 96x^3 + 216x^2 + 216x + 81",
               "terms": [{"r": 0, "coefficient_nCr": 1, "term": "16x^4"}, ...]}
    """
    sp = sympy()
    a, b, n = _binomial_parts(expression)
    terms = [{"r": r, "coefficient_nCr": int(sp.binomial(n, r)),
              "term": pretty(sp.expand(sp.binomial(n, r) * a ** (n - r) * b ** r))} for r in range(n + 1)]
    return {"expanded": pretty(sp.expand((a + b) ** n)), "terms": terms}


@operation("high", "Binomial theorem", "binomial_term('(x - 2/x)^6', 4)")
def binomial_term(expression, term_number):
    """
    One particular term of a binomial expansion: T(r+1) = C(n, r)·a^(n-r)·b^r.

    Inputs:
        expression (str):  e.g. "(x - 2/x)^6".
        term_number (int): Which term (1 = first).

    Returns:
        dict: {"term_number": 4, "r": 3, "term": "-160", "formula": "C(6,3)·x^3·(-2/x)^3"}
    """
    sp = sympy()
    a, b, n = _binomial_parts(expression)
    integer(term_number, "term_number", 1, n + 1)
    r = term_number - 1
    value = sp.expand(sp.binomial(n, r) * a ** (n - r) * b ** r)
    return {"term_number": term_number, "r": r, "term": pretty(value),
            "formula": f"C({n},{r})·({pretty(a)})^{n - r}·({pretty(b)})^{r}"}


@operation("high", "Binomial theorem", "binomial_middle_terms('(x + 1/x)^8')")
def binomial_middle_terms(expression):
    """
    The middle term(s) of (a + b)ⁿ: one middle term when n is even, two when odd.

    Inputs:
        expression (str): e.g. "(x + 1/x)^8".

    Returns:
        dict: {"middle_term_numbers": [5], "terms": ["70"]}
    """
    _, _, n = _binomial_parts(expression)
    numbers = [n // 2 + 1] if n % 2 == 0 else [(n + 1) // 2, (n + 3) // 2]
    return {"middle_term_numbers": numbers, "terms": [binomial_term(expression, k)["term"] for k in numbers]}


@operation("high", "Binomial theorem", "coefficient_in_expansion('(2x + 3)^5', 'x^3')")
@time_limited()
def coefficient_in_expansion(expression, term):
    """
    Coefficient of a given power in an expansion, e.g. the coefficient of x³
    in (2x + 3)⁵, or the term independent of x (term = "1").

    Inputs:
        expression (str): Any expression to expand, e.g. "(2x + 3)^5".
        term (str):       The power to find, e.g. "x^3", "x^-2", or "1" for
                          the constant term.

    Returns:
        dict: {"term": "x^3", "coefficient": "720"}
    """
    sp = sympy()
    expanded = sp.expand(parse_expression(expression))
    target = parse_expression(term)
    if target == 1:
        variables = expanded.free_symbols
        constant = sum((t for t in sp.Add.make_args(expanded) if not t.free_symbols & variables), sp.Integer(0))
        return {"term": "constant (independent term)", "coefficient": str(constant)}
    return {"term": term, "coefficient": str(expanded.coeff(target))}


@operation("high", "Mathematical induction", "check_induction('k^3', '(n(n+1)/2)^2')")
@time_limited()
def check_induction(term, formula, up_to=100, index="k", variable="n"):
    """
    Check a claimed formula for a sum, Σ(term, k = 1..n) = formula, the way
    induction would: test it for n = 1, 2, ..., up_to, then try to confirm
    it symbolically for all n.

    This CHECKS a formula; a written induction proof is still reasoning
    (base case + inductive step) that a person must present.

    Inputs:
        term (str):     The general term of the sum, e.g. "k^3".
        formula (str):  The claimed closed form in n, e.g. "(n(n+1)/2)^2".
        up_to (int):    How many values of n to test (1 to 1000). Default 100.
        index (str):    Index variable in the term. Default "k".
        variable (str): Variable in the formula. Default "n".

    Returns:
        dict: {"holds_for_tested_values": True, "tested_up_to": 100,
               "first_failure": None | n, "verified_symbolically": True | False,
               "base_case": "n = 1: 1 = 1",
               "note": "This is a check, not a written proof."}
    """
    sp = sympy()
    integer(up_to, "up_to", 1, 1000)
    k, n = symbol(index), symbol(variable)
    general = parse_expression(term)
    claim = parse_expression(formula)
    running = sp.Integer(0)
    failure = None
    for value in range(1, up_to + 1):
        running += general.subs(k, value)
        if sp.simplify(running - claim.subs(n, value)) != 0:
            failure = value
            break
    try:
        symbolic = sp.simplify(sp.summation(general, (k, 1, n)) - claim) == 0
    except Exception:
        symbolic = False
    base_left = general.subs(k, 1)
    return {"holds_for_tested_values": failure is None, "tested_up_to": up_to if failure is None else failure,
            "first_failure": failure, "verified_symbolically": bool(symbolic),
            "base_case": f"n = 1: {base_left} = {claim.subs(n, 1)}",
            "note": "This is a check, not a written proof."}
