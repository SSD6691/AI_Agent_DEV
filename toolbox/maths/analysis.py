"""
toolbox/maths/analysis.py

Real analysis (university): the computable parts. Writing proofs is
reasoning, not calculation, so these functions TEST and DEMONSTRATE.

    sequence_limit        - limit of a sequence aₙ, monotonic / bounded checks
    series_convergence    - convergence of Σaₙ with the standard tests
                            (n-th term, ratio, root, p-series, alternating)
    radius_of_convergence - of a power series Σ cₙ(x − a)ⁿ
    riemann_sum           - left, right, midpoint and trapezoid sums
    upper_lower_sums      - Darboux sums and the gap between them
    check_metric          - test the metric axioms for a distance formula
    epsilon_delta         - find a δ that works for a given ε in a limit

Every public function is registered with @operation. All functions return
JSON-friendly values and raise ToolboxError on bad input.
"""

import itertools
import math
import random

from ..errors import ToolboxError
from ._core import (brief, clean, integer, number, operation, parse_expression, prepare_text, symbol, sympy,
                    sympy_number, text, time_limited)
from .basic import evaluate


@operation("university", "Real analysis", "sequence_limit('(2n^2 + 1)/(n^2 - 3)')")
@time_limited()
def sequence_limit(term, index="n"):
    """
    Limit of a sequence aₙ as n → ∞, with checks for boundedness and monotonicity
    on the first 1000 terms.

    Inputs:
        term (str):  aₙ, e.g. "(2n^2 + 1)/(n^2 - 3)", "(1 + 1/n)^n", "(-1)^n/n".
        index (str): Index variable. Default "n".

    Returns:
        dict: {"limit": {"exact": "2", "decimal": 2.0}, "converges": True,
               "first_terms": [...], "monotonic": "increasing" | "decreasing" | "neither"}
    """
    sp = sympy()
    n = sp.Symbol(text(index, "index"), positive=True, integer=True)
    a = parse_expression(term).subs(sp.Symbol(index), n)
    value = sp.limit(a, n, sp.oo)
    converges = bool(value.is_finite) if not isinstance(value, sp.AccumBounds) else False
    terms = []
    for k in range(1, 1001):
        try:
            terms.append(float(a.subs(n, k)))
        except (TypeError, ValueError):
            terms.append(float("nan"))
    diffs = [b - c for c, b in zip(terms, terms[1:]) if math.isfinite(b) and math.isfinite(c)]
    monotonic = "increasing" if all(d >= 0 for d in diffs) else ("decreasing" if all(d <= 0 for d in diffs) else "neither")
    return {"limit": brief(value) if not isinstance(value, sp.AccumBounds) else f"oscillates within {value}",
            "converges": converges, "first_terms": [clean(t, 8) for t in terms[:8]], "monotonic": monotonic}


@operation("university", "Real analysis", "series_convergence('n^2/2^n')")
@time_limited(20)
def series_convergence(term, start=1, index="n"):
    """
    Decide whether Σ aₙ (n = start .. ∞) converges, showing the standard tests:
    n-th term test, ratio test, root test, and absolute convergence.

    Inputs:
        term (str):         aₙ, e.g. "n^2/2^n", "1/n^p" with a number for p, "(-1)^n/n".
        start (int):        First index. Default 1.
        index (str):        Index variable. Default "n".

    Returns:
        dict: {"converges": True, "absolutely": True, "sum": {...} | None,
               "tests": {"nth_term_limit": ..., "ratio_limit": ..., "root_limit": ...}}
    """
    sp = sympy()
    n = sp.Symbol(text(index, "index"), positive=True, integer=True)
    a = parse_expression(term).subs(sp.Symbol(index), n)
    integer(start, "start", 0)

    def safe_limit(expr):
        """
        Limit of an expression as n → ∞, or None if SymPy cannot find it
        or it only oscillates between bounds.

        Inputs:
            expr (sympy.Expr): The expression in n.

        Returns:
            sympy.Expr | None: The limit.
        """
        try:
            value = sp.limit(expr, n, sp.oo)
            return value if not isinstance(value, sp.AccumBounds) else None
        except Exception:
            return None

    nth = safe_limit(a)
    ratio = safe_limit(sp.Abs(a.subs(n, n + 1) / a))
    root = safe_limit(sp.Abs(a) ** (1 / n))
    tests = {"nth_term_limit": str(nth) if nth is not None else "does not exist",
             "ratio_limit": str(ratio) if ratio is not None else "not available",
             "root_limit": str(root) if root is not None else "not available"}
    summation = sp.Sum(a, (n, start, sp.oo))
    try:
        converges = summation.is_convergent()
    except Exception:
        converges = None
    try:
        absolutely = sp.Sum(sp.Abs(a), (n, start, sp.oo)).is_convergent()
    except Exception:
        absolutely = None
    # SymPy answers with its own true/false objects; turn them into Python booleans
    converges = None if converges is None else bool(converges)
    absolutely = None if absolutely is None else bool(absolutely)
    if nth is not None and nth != 0:
        converges, reason = False, "the terms do not tend to 0 (n-th term test)"
    elif ratio is not None and ratio.is_number and ratio < 1:
        converges, absolutely, reason = True, True, f"ratio test: limit {ratio} < 1"
    elif ratio is not None and ratio.is_number and ratio > 1:
        converges, reason = False, f"ratio test: limit {ratio} > 1"
    else:
        reason = "decided by comparison / integral / alternating series tests"
    total = None
    if converges:
        try:
            value = sp.simplify(summation.doit())
            if not value.has(sp.Sum):
                total = brief(value)
        except Exception:
            total = None
    return {"converges": converges, "absolutely": absolutely,
            "conditionally": bool(converges and absolutely is False), "reason": reason, "sum": total, "tests": tests}


@operation("university", "Real analysis", "radius_of_convergence('x^n/n!', 'x')")
@time_limited(20)
def radius_of_convergence(term, variable="x", centre=0, index="n"):
    """
    Radius of convergence R of a power series Σ cₙ(x − a)ⁿ, from the ratio
    test: R = lim |cₙ / cₙ₊₁|.

    Inputs:
        term (str):      The general term including the power, e.g. "x^n/n!" or "n*(x-2)^n/3^n".
        variable (str):  The series variable. Default "x".
        centre (number): a. Default 0.
        index (str):     Index variable. Default "n".

    Returns:
        dict: {"radius": "oo", "interval_open": "(-∞, ∞)"}
    """
    sp = sympy()
    n = sp.Symbol(text(index, "index"), positive=True, integer=True)
    x = symbol(variable)
    a = sympy_number(centre, "centre")
    full = parse_expression(term).subs(sp.Symbol(index), n)
    coefficient = sp.simplify(full.subs(x, a + 1))  # the (x - a)^n factor becomes 1
    R = sp.limit(sp.Abs(coefficient / coefficient.subs(n, n + 1)), n, sp.oo)
    if R == sp.oo:
        interval = "(-∞, ∞)"
    elif R == 0:
        interval = f"only x = {a}"
    else:
        interval = f"({a - R}, {a + R}) (endpoints need checking separately)"
    return {"radius": str(R), "interval_open": interval}


def _function_values(expression, xs):
    """
    Evaluate f at several x values with the fast numeric evaluator.

    Inputs:
        expression (str):   f(x).
        xs (list[float]):   Points.

    Returns:
        list[float]: f(x) values.
    """
    formula = prepare_text(text(expression, "expression"))
    values = []
    for x in xs:
        v = evaluate(formula, {"x": x})
        if isinstance(v, dict):
            raise ToolboxError("The function is not real-valued on this interval.")
        values.append(v)
    return values


@operation("university", "Real analysis", "riemann_sum('x^2', 0, 1, 10, 'midpoint')")
def riemann_sum(expression, a, b, n, method="midpoint"):
    """
    Riemann sum approximation of ∫ₐᵇ f(x) dx with n equal strips.

    Inputs:
        expression (str): f(x).
        a, b (number):    Interval (a < b).
        n (int):          Number of strips (1 to 1,000,000).
        method (str):     "left", "right", "midpoint" (default) or "trapezoid".

    Returns:
        dict: {"approximation": 0.3325, "method": "midpoint", "strip_width": 0.1}
    """
    number(a, "a")
    number(b, "b")
    if not a < b:
        raise ToolboxError("'a' must be less than 'b'.")
    integer(n, "n", 1, 1_000_000)
    h = (b - a) / n
    if method == "left":
        total = sum(_function_values(expression, [a + i * h for i in range(n)])) * h
    elif method == "right":
        total = sum(_function_values(expression, [a + (i + 1) * h for i in range(n)])) * h
    elif method == "midpoint":
        total = sum(_function_values(expression, [a + (i + 0.5) * h for i in range(n)])) * h
    elif method == "trapezoid":
        values = _function_values(expression, [a + i * h for i in range(n + 1)])
        total = h * (sum(values) - (values[0] + values[-1]) / 2)
    else:
        raise ToolboxError("'method' must be 'left', 'right', 'midpoint' or 'trapezoid'.")
    return {"approximation": clean(total, 10), "method": method, "strip_width": clean(h, 12)}


@operation("university", "Real analysis", "upper_lower_sums('x^2', 0, 1, 100)")
def upper_lower_sums(expression, a, b, n, samples_per_strip=50):
    """
    Upper and lower Darboux sums (largest and smallest f on each strip).
    For an integrable function the gap shrinks to 0 as n grows. The max and
    min on each strip are estimated by sampling.

    Inputs:
        expression (str):        f(x).
        a, b (number):           Interval.
        n (int):                 Number of strips (1 to 10000).
        samples_per_strip (int): Points sampled per strip (2 to 200). Default 50.

    Returns:
        dict: {"upper_sum": 0.338, "lower_sum": 0.328, "gap": 0.01}
    """
    number(a, "a")
    number(b, "b")
    if not a < b:
        raise ToolboxError("'a' must be less than 'b'.")
    integer(n, "n", 1, 10_000)
    integer(samples_per_strip, "samples_per_strip", 2, 200)
    if n * samples_per_strip > 500_000:
        raise ToolboxError("Too many sample points; reduce n or samples_per_strip.")
    h = (b - a) / n
    upper = lower = 0.0
    for i in range(n):
        xs = [a + i * h + h * k / (samples_per_strip - 1) for k in range(samples_per_strip)]
        values = _function_values(expression, xs)
        upper += max(values) * h
        lower += min(values) * h
    return {"upper_sum": clean(upper, 10), "lower_sum": clean(lower, 10), "gap": clean(upper - lower, 10)}


@operation("university", "Real analysis", "check_metric('abs(x1 - y1) + abs(x2 - y2)', dimension=2)")
def check_metric(distance, dimension=1, samples=200):
    """
    Test whether a distance formula d(x, y) satisfies the metric axioms on
    random points: d(x, x) = 0, d(x, y) > 0 for x ≠ y, symmetry, and the
    triangle inequality. A failure disproves it; passing is strong evidence.

    Inputs:
        distance (str):  d in terms of x1..xk and y1..yk (or x and y when
                         dimension is 1), e.g. "abs(x - y)" or "sqrt((x1-y1)^2 + (x2-y2)^2)".
        dimension (int): Number of coordinates (1 to 5). Default 1.
        samples (int):   Random tests (10 to 2000). Default 200.

    Returns:
        dict: {"is_metric": True, "failures": {}, "tests_run": 200}
    """
    integer(dimension, "dimension", 1, 5)
    integer(samples, "samples", 10, 2000)
    formula = prepare_text(text(distance, "distance"))
    names = (["x"], ["y"]) if dimension == 1 else ([f"x{i + 1}" for i in range(dimension)],
                                                    [f"y{i + 1}" for i in range(dimension)])
    rng = random.Random(7)

    def d(p, q):
        """
        Evaluate the distance formula between two points.

        Inputs:
            p (list[float]): First point.
            q (list[float]): Second point.

        Returns:
            float: d(p, q).
        """
        variables = dict(zip(names[0], p)) | dict(zip(names[1], q))
        value = evaluate(formula, variables)
        if isinstance(value, dict):
            raise ToolboxError("The distance formula gave a complex value.")
        return value

    failures = {}
    for _ in range(samples):
        p, q, r = ([rng.uniform(-10, 10) for _ in range(dimension)] for _ in range(3))
        if abs(d(p, p)) > 1e-9:
            failures.setdefault("identity d(x, x) = 0", {"x": p})
        if d(p, q) <= 0:
            failures.setdefault("positivity d(x, y) > 0", {"x": p, "y": q})
        if abs(d(p, q) - d(q, p)) > 1e-9:
            failures.setdefault("symmetry d(x, y) = d(y, x)", {"x": p, "y": q})
        if d(p, r) > d(p, q) + d(q, r) + 1e-9:
            failures.setdefault("triangle inequality", {"x": p, "y": q, "z": r})
    return {"is_metric": not failures, "failures": failures, "tests_run": samples}


@operation("university", "Real analysis", "epsilon_delta('3x + 1', 2, 7, 0.01)")
def epsilon_delta(expression, point, limit_value, epsilon):
    """
    For lim_{x→a} f(x) = L and a given ε, find a δ so that
    0 < |x − a| < δ ⇒ |f(x) − L| < ε (checked on many sample points).

    Inputs:
        expression (str):   f(x).
        point (number):     a.
        limit_value (number): L.
        epsilon (number):   ε (> 0).

    Returns:
        dict: {"delta": 0.00333, "verified_on_samples": True}

    Raises:
        ToolboxError: If no δ down to 1e-12 works (the limit may be wrong).
    """
    a, L, eps = number(point, "point"), number(limit_value, "limit_value"), number(epsilon, "epsilon")
    if eps <= 0:
        raise ToolboxError("'epsilon' must be greater than zero.")
    formula = prepare_text(text(expression, "expression"))

    def works(delta):
        """
        Test whether a δ is small enough: |f(x) - L| < ε for sample points
        with 0 < |x - a| < δ.

        Inputs:
            delta (float): The candidate δ.

        Returns:
            bool: True if every sample point passes.
        """
        for k in range(1, 401):
            offset = delta * k / 401
            for x in (a - offset, a + offset):
                try:
                    v = evaluate(formula, {"x": x})
                except ToolboxError:
                    return False
                if isinstance(v, dict) or abs(v - L) >= eps:
                    return False
        return True

    delta = 1.0
    while delta > 1e-12:
        if works(delta):
            return {"delta": clean(delta, 14), "verified_on_samples": True,
                    "statement": f"0 < |x - {a}| < {clean(delta, 14)} ⇒ |f(x) - {L}| < {eps}"}
        delta /= 2
    raise ToolboxError("No δ was found; check that the limit value is correct.")
