"""
toolbox/maths/numerical.py

Numerical methods (university): approximate answers by iteration, with the
working shown as tables so the methods can be learned, not just used.

    Root finding    root_bisection, root_newton, root_secant, fixed_point_iteration
    Interpolation   interpolate (Lagrange / Newton divided differences), cubic_spline
    Integration     numerical_integration (trapezoid, Simpson, Gauss–Legendre)
    Differentiation numerical_differentiation (forward, backward, central)
    Errors          error_analysis, error_propagation

Functions are text in x, evaluated with the fast safe numeric evaluator.

Every public function is registered with @operation. All functions return
JSON-friendly values and raise ToolboxError on bad input.
"""

import math

from ..errors import ToolboxError
from ._core import (brief, clean, integer, number, number_list, operation, parse_expression, prepare_text, sympy,
                    sympy_number, text, time_limited)
from .basic import evaluate


MAX_ITERATIONS = 1000


def _f(expression):
    """
    Turn a formula in x into a fast Python function.

    Inputs:
        expression (str): f(x).

    Returns:
        callable: f(x) -> float. Raises ToolboxError if f is complex or undefined.
    """
    formula = prepare_text(text(expression, "expression"))

    def f(x):
        """
        Evaluate the user's function at x.

        Inputs:
            x (float): The point.

        Returns:
            float: f(x) (ToolboxError if it is not a real number).
        """
        value = evaluate(formula, {"x": x})
        if isinstance(value, dict):
            raise ToolboxError(f"f({x}) is not a real number.")
        return value

    f(0.123456789)  # validate the formula early (catches syntax / unknown names)
    return f


def _tolerance(tolerance, max_iterations):
    """
    Check the stopping settings.

    Inputs:
        tolerance (number):    Stop when the change is smaller than this (> 0).
        max_iterations (int):  Most iterations allowed (1 to 1000).

    Returns:
        None.
    """
    if number(tolerance, "tolerance") <= 0:
        raise ToolboxError("'tolerance' must be greater than zero.")
    integer(max_iterations, "max_iterations", 1, MAX_ITERATIONS)


@operation("university", "Numerical methods: root finding", "root_bisection('x^3 - x - 2', 1, 2)")
def root_bisection(expression, a, b, tolerance=1e-8, max_iterations=100):
    """
    Bisection method: repeatedly halve an interval [a, b] where f changes sign.
    Slow but always converges.

    Inputs:
        expression (str):      f(x).
        a, b (number):         Interval ends with f(a) and f(b) of opposite signs.
        tolerance (number):    Stop when the interval is smaller than this. Default 1e-8.
        max_iterations (int):  Default 100.

    Returns:
        dict: {"root": 1.52138, "iterations": 27, "table": [{"n", "a", "b", "midpoint", "f_mid"}, ...]}
    """
    f = _f(expression)
    lo, hi = number(a, "a"), number(b, "b")
    _tolerance(tolerance, max_iterations)
    f_lo, f_hi = f(lo), f(hi)
    if f_lo == 0:
        return {"root": lo, "iterations": 0, "table": []}
    if f_hi == 0:
        return {"root": hi, "iterations": 0, "table": []}
    if f_lo * f_hi > 0:
        raise ToolboxError("f(a) and f(b) must have opposite signs for bisection.")
    table = []
    for n in range(1, max_iterations + 1):
        mid = (lo + hi) / 2
        f_mid = f(mid)
        table.append({"n": n, "a": clean(lo, 12), "b": clean(hi, 12), "midpoint": clean(mid, 12), "f_mid": clean(f_mid, 12)})
        if f_mid == 0 or (hi - lo) / 2 < tolerance:
            break
        if f_lo * f_mid < 0:
            hi = mid
        else:
            lo, f_lo = mid, f_mid
    return {"root": clean(mid, 12), "iterations": len(table), "table": table[:50]}


@operation("university", "Numerical methods: root finding", "root_newton('x^3 - x - 2', 1.5)")
@time_limited()
def root_newton(expression, x0, tolerance=1e-12, max_iterations=50):
    """
    Newton–Raphson method: x₍ₙ₊₁₎ = xₙ − f(xₙ)/f′(xₙ). Very fast near a
    simple root; may fail with a poor starting value.

    Inputs:
        expression (str):      f(x).
        x0 (number):           Starting guess.
        tolerance (number):    Stop when |x₍ₙ₊₁₎ − xₙ| is below this. Default 1e-12.
        max_iterations (int):  Default 50.

    Returns:
        dict: {"root": 1.52137970680457, "converged": True, "iterations": 5,
               "derivative": "3x^2 - 1", "table": [{"n", "x", "f_x"}, ...]}
    """
    sp = sympy()
    f = _f(expression)
    _tolerance(tolerance, max_iterations)
    x_sym = sp.Symbol("x")
    derivative = sp.diff(parse_expression(expression), x_sym)
    df = _f(str(derivative))
    x = number(x0, "x0")
    table = [{"n": 0, "x": x, "f_x": clean(f(x), 14)}]
    for n in range(1, max_iterations + 1):
        slope = df(x)
        if slope == 0:
            raise ToolboxError(f"f′(x) = 0 at x = {x}; Newton's method cannot continue. Try another start.")
        new = x - f(x) / slope
        table.append({"n": n, "x": clean(new, 15), "f_x": clean(f(new), 14)})
        if abs(new - x) < tolerance:
            return {"root": clean(new, 15), "converged": True, "iterations": n, "derivative": str(derivative),
                    "table": table}
        x = new
    return {"root": clean(x, 15), "converged": False, "iterations": max_iterations, "derivative": str(derivative),
            "table": table[-20:]}


@operation("university", "Numerical methods: root finding", "root_secant('cos(x) - x', 0, 1)")
def root_secant(expression, x0, x1, tolerance=1e-12, max_iterations=100):
    """
    Secant method: like Newton's method but the derivative is replaced by
    the slope through the last two points (no derivative needed).

    Inputs:
        expression (str):      f(x).
        x0, x1 (number):       Two starting values.
        tolerance (number):    Default 1e-12.
        max_iterations (int):  Default 100.

    Returns:
        dict: {"root": 0.739085133215, "converged": True, "iterations": 6, "table": [...]}
    """
    f = _f(expression)
    _tolerance(tolerance, max_iterations)
    a, b = number(x0, "x0"), number(x1, "x1")
    table = []
    for n in range(1, max_iterations + 1):
        fa, fb = f(a), f(b)
        if fb == fa:
            raise ToolboxError("f(x₀) = f(x₁), so the secant line is flat; choose other starting values.")
        c = b - fb * (b - a) / (fb - fa)
        table.append({"n": n, "x": clean(c, 15), "f_x": clean(f(c), 14)})
        if abs(c - b) < tolerance:
            return {"root": clean(c, 15), "converged": True, "iterations": n, "table": table}
        a, b = b, c
    return {"root": clean(b, 15), "converged": False, "iterations": max_iterations, "table": table[-20:]}


@operation("university", "Numerical methods: root finding", "fixed_point_iteration('cos(x)', 1)")
def fixed_point_iteration(expression, x0, tolerance=1e-10, max_iterations=500):
    """
    Fixed-point iteration x₍ₙ₊₁₎ = g(xₙ): finds x with g(x) = x (converges
    when |g′(x)| < 1 near the fixed point).

    Inputs:
        expression (str):      g(x), e.g. "cos(x)".
        x0 (number):           Starting value.
        tolerance (number):    Default 1e-10.
        max_iterations (int):  Default 500.

    Returns:
        dict: {"fixed_point": 0.739085133, "converged": True, "iterations": 58, "last_steps": [...]}
    """
    g = _f(expression)
    _tolerance(tolerance, max_iterations)
    x = number(x0, "x0")
    steps = [x]
    for n in range(1, max_iterations + 1):
        new = g(x)
        if not math.isfinite(new) or abs(new) > 1e100:
            raise ToolboxError("The iteration diverged.")
        steps.append(new)
        if abs(new - x) < tolerance:
            return {"fixed_point": clean(new, 12), "converged": True, "iterations": n,
                    "last_steps": [clean(s, 12) for s in steps[-10:]]}
        x = new
    return {"fixed_point": clean(x, 12), "converged": False, "iterations": max_iterations,
            "last_steps": [clean(s, 12) for s in steps[-10:]]}


@operation("university", "Numerical methods: interpolation", "interpolate([1, 2, 4], [1, 4, 16], at=3)")
@time_limited()
def interpolate(x_values, y_values, at=None, method="lagrange"):
    """
    Polynomial interpolation through data points: the unique polynomial of
    degree ≤ n−1 through n points. Lagrange and Newton (divided differences)
    give the same polynomial; Newton also shows the divided-difference table.

    Inputs:
        x_values (list[number | str]): Distinct x values (2 to 20).
        y_values (list[number | str]): Matching y values.
        at (number | list | None):     Point(s) to evaluate the polynomial at.
        method (str):                  "lagrange" (default) or "newton".

    Returns:
        dict: {"polynomial": "x^2", "values": [{"x": 3, "y": "9"}],
               "divided_differences": [[...]] (newton)}
    """
    sp = sympy()
    if not isinstance(x_values, (list, tuple)) or not isinstance(y_values, (list, tuple)):
        raise ToolboxError("'x_values' and 'y_values' must be lists.")
    if len(x_values) != len(y_values) or not 2 <= len(x_values) <= 20:
        raise ToolboxError("Give 2 to 20 points, with as many y values as x values.")
    xs = [sympy_number(v, "x_values") for v in x_values]
    ys = [sympy_number(v, "y_values") for v in y_values]
    if len(set(xs)) != len(xs):
        raise ToolboxError("The x values must all be different.")
    x = sp.Symbol("x")
    polynomial = sp.expand(sp.interpolate(list(zip(xs, ys)), x))
    result = {"polynomial": str(polynomial).replace("**", "^"), "method": method}
    if method == "newton":
        table = [list(ys)]
        for level in range(1, len(xs)):
            previous = table[-1]
            table.append([(previous[i + 1] - previous[i]) / (xs[i + level] - xs[i]) for i in range(len(previous) - 1)])
        result["divided_differences"] = [[str(v) for v in row] for row in table]
    elif method != "lagrange":
        raise ToolboxError("'method' must be 'lagrange' or 'newton'.")
    if at is not None:
        points = at if isinstance(at, (list, tuple)) else [at]
        result["values"] = [{"x": p, **brief(polynomial.subs(x, sympy_number(p, "at")))} for p in points[:100]]
    return result


@operation("university", "Numerical methods: interpolation", "cubic_spline([0, 1, 2, 3], [0, 1, 8, 27], at=[1.5, 2.5])")
def cubic_spline(x_values, y_values, at, boundary="natural"):
    """
    Cubic spline interpolation: a smooth piecewise-cubic curve through the
    points (avoids the wild wiggles of one high-degree polynomial).

    Inputs:
        x_values (list[number]):  Strictly increasing x values (3 to 10000).
        y_values (list[number]):  Matching y values.
        at (number | list):       Where to evaluate.
        boundary (str):           "natural" (default), "not-a-knot" or "clamped".

    Returns:
        dict: {"values": [{"x": 1.5, "y": 3.375...}, ...]}
    """
    xs = number_list(x_values, "x_values", minimum=3, maximum=10000)
    ys = number_list(y_values, "y_values", minimum=3, maximum=10000)
    if len(xs) != len(ys):
        raise ToolboxError("'x_values' and 'y_values' must have the same length.")
    if any(b <= a for a, b in zip(xs, xs[1:])):
        raise ToolboxError("'x_values' must be strictly increasing.")
    if boundary not in ("natural", "not-a-knot", "clamped"):
        raise ToolboxError("'boundary' must be 'natural', 'not-a-knot' or 'clamped'.")
    from scipy.interpolate import CubicSpline
    spline = CubicSpline(xs, ys, bc_type=boundary)
    points = at if isinstance(at, (list, tuple)) else [at]
    return {"values": [{"x": number(p, "at"), "y": clean(float(spline(p)), 12)} for p in points[:1000]],
            "boundary": boundary}


@operation("university", "Numerical methods: integration", "numerical_integration('exp(-x^2)', 0, 1, 'simpson', 10)")
def numerical_integration(expression, a, b, method="simpson", n=10):
    """
    Numerical integration of ∫ₐᵇ f(x) dx with a classic rule, plus the error
    against a high-accuracy reference value.

    Inputs:
        expression (str): f(x).
        a, b (number):    Limits.
        method (str):     "trapezoid", "simpson" (default) or "gauss" (Gauss–Legendre).
        n (int):          Strips (trapezoid/Simpson; Simpson rounds up to even)
                          or nodes (Gauss, 1 to 100). Default 10.

    Returns:
        dict: {"approximation": 0.746824..., "reference": 0.746824132812,
               "absolute_error": 3.1e-7, "method": "simpson"}
    """
    f = _f(expression)
    lo, hi = number(a, "a"), number(b, "b")
    integer(n, "n", 1, 1_000_000)
    if method == "trapezoid":
        h = (hi - lo) / n
        total = h * (sum(f(lo + i * h) for i in range(1, n)) + (f(lo) + f(hi)) / 2)
    elif method == "simpson":
        n += n % 2
        h = (hi - lo) / n
        total = h / 3 * (f(lo) + f(hi) + sum((4 if i % 2 else 2) * f(lo + i * h) for i in range(1, n)))
    elif method == "gauss":
        import numpy as np
        integer(n, "n", 1, 100)
        nodes, weights = np.polynomial.legendre.leggauss(n)
        total = (hi - lo) / 2 * sum(w * f((hi - lo) / 2 * t + (hi + lo) / 2) for t, w in zip(nodes, weights))
    else:
        raise ToolboxError("'method' must be 'trapezoid', 'simpson' or 'gauss'.")
    from scipy.integrate import quad
    reference, _ = quad(f, lo, hi, limit=200)
    return {"approximation": clean(float(total), 14), "reference": clean(float(reference), 14),
            "absolute_error": float(f"{abs(total - reference):.3g}"), "method": method}


@operation("university", "Numerical methods: differentiation", "numerical_differentiation('sin(x)', 1, 0.01)")
def numerical_differentiation(expression, x, h=0.001):
    """
    Finite-difference approximations of f′(x) (forward, backward, central)
    and f″(x), compared with the exact derivative.

    Inputs:
        expression (str): f(x).
        x (number):       The point.
        h (number):       Step size (> 0). Default 0.001.

    Returns:
        dict: {"forward": ..., "backward": ..., "central": ..., "second_derivative": ...,
               "exact": 0.5403023, "errors": {...}}
    """
    f = _f(expression)
    x0, step = number(x, "x"), number(h, "h")
    if step <= 0:
        raise ToolboxError("'h' must be greater than zero.")
    forward = (f(x0 + step) - f(x0)) / step
    backward = (f(x0) - f(x0 - step)) / step
    central = (f(x0 + step) - f(x0 - step)) / (2 * step)
    second = (f(x0 + step) - 2 * f(x0) + f(x0 - step)) / step ** 2
    sp = sympy()
    exact = float(sp.diff(parse_expression(expression), sp.Symbol("x")).subs(sp.Symbol("x"), x0))
    return {"forward": clean(forward, 12), "backward": clean(backward, 12), "central": clean(central, 12),
            "second_derivative": clean(second, 10), "exact": clean(exact, 12),
            "errors": {k: float(f"{abs(v - exact):.3g}") for k, v in
                       (("forward", forward), ("backward", backward), ("central", central))}}


@operation("university", "Numerical methods: error analysis", "error_analysis(3.14159265, 3.14)")
def error_analysis(true_value, approximate_value):
    """
    Absolute, relative and percentage error of an approximation, and the
    number of correct significant figures.

    Inputs:
        true_value (number):        The exact value.
        approximate_value (number): The approximation.

    Returns:
        dict: {"absolute_error": 0.00159265, "relative_error": 0.000507,
               "percentage_error": 0.0507, "significant_figures_correct": 3}
    """
    t, a = number(true_value, "true_value"), number(approximate_value, "approximate_value")
    absolute = abs(t - a)
    relative = absolute / abs(t) if t != 0 else None
    figures = None
    if relative is not None:
        figures = 0 if relative >= 0.5 else (20 if relative == 0 else int(math.floor(-math.log10(2 * relative))))
    return {"absolute_error": clean(absolute, 14), "relative_error": clean(relative, 14) if relative is not None else None,
            "percentage_error": clean(relative * 100, 12) if relative is not None else None,
            "significant_figures_correct": figures}


@operation("university", "Numerical methods: error analysis", "error_propagation('x*y', {'x': [2, 0.1], 'y': [3, 0.2]})")
@time_limited()
def error_propagation(formula, measurements):
    """
    Propagate measurement uncertainties through a formula (first-order,
    independent errors): σ_f = √(Σ (∂f/∂xᵢ · σᵢ)²).

    Inputs:
        formula (str):        f, e.g. "x*y" or "g*t^2/2".
        measurements (dict):  {variable: [value, uncertainty]}, e.g.
                              {"x": [2, 0.1], "y": [3, 0.2]}.

    Returns:
        dict: {"value": 6.0, "uncertainty": 0.5, "relative_uncertainty_percent": 8.33,
               "contributions": {"x": 0.3, "y": 0.4}}
    """
    sp = sympy()
    f = parse_expression(formula)
    if not isinstance(measurements, dict) or not measurements:
        raise ToolboxError("'measurements' must be a dict like {'x': [2, 0.1]}.")
    values, sigmas = {}, {}
    for name, pair in measurements.items():
        if not isinstance(pair, (list, tuple)) or len(pair) != 2:
            raise ToolboxError(f"measurements['{name}'] must be [value, uncertainty].")
        s = sp.Symbol(str(name))
        values[s] = sp.nsimplify(number(pair[0], f"{name} value"))
        sigmas[s] = abs(number(pair[1], f"{name} uncertainty"))
    missing = f.free_symbols - set(values)
    if missing:
        raise ToolboxError(f"No measurement given for: {', '.join(sorted(m.name for m in missing))}.")
    value = float(f.subs(values))
    contributions = {s.name: abs(float(sp.diff(f, s).subs(values))) * sigmas[s] for s in values}
    sigma = math.sqrt(sum(c ** 2 for c in contributions.values()))
    return {"value": clean(value, 12), "uncertainty": clean(sigma, 12),
            "relative_uncertainty_percent": clean(sigma / abs(value) * 100, 6) if value else None,
            "contributions": {k: clean(v, 12) for k, v in contributions.items()}}
