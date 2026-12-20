"""
toolbox/maths/calculus.py

Calculus (high school), exact and symbolic. Later phases add multivariable
and vector calculus, and Taylor series.

    Limits        limit, continuity_check
    Derivatives   differentiate, derivative_at, implicit_derivative,
                  tangent_and_normal
    Applications  monotonicity (increasing/decreasing), extrema (maxima/minima),
                  concavity (and inflection points)
    Integrals     integrate_indefinite, integrate_definite, area_between_curves

Functions are written as text, e.g. "x^3 - 3x + 2" or "sin(x)/x". The
quick numeric derivative() and integral() from the original calculator are
still available too.

Every public function is registered with @operation. All functions return
JSON-friendly values and raise ToolboxError on bad input.
"""

from ..errors import ToolboxError
from ._core import (brief, integer, operation, parse_equation, parse_expression, pick_variable, pretty, text,
                    set_to_text, symbol, sympy, sympy_number, time_limited)


def _function(expression, variable):
    """
    Parse a function of one real variable.

    Inputs:
        expression (str):      The function, e.g. "x^2 sin(x)".
        variable (str | None): The variable. Default: the only one (or x).

    Returns:
        tuple[sympy.Expr, sympy.Symbol]: (expression using a real variable, the variable)
    """
    sp = sympy()
    expr = parse_expression(expression)
    var = pick_variable(expr, variable) if (expr.free_symbols or variable) else sp.Symbol("x")
    real = sp.Symbol(var.name, real=True)
    return expr.subs(var, real), real


def _point(value, name="point"):
    """
    Read a point that may be a number, a fraction, or infinity ("oo", "-oo").

    Inputs:
        value (number | str): The point.
        name (str):           Name for error messages.

    Returns:
        sympy.Expr: The exact point.
    """
    return sympy_number(value, name)


@operation("high", "Calculus: limits and continuity", "limit('sin(x)/x', 0)")
@time_limited()
def limit(expression, point, variable=None, direction="both"):
    """
    Limit of a function as the variable approaches a point (or infinity).

    Inputs:
        expression (str):       e.g. "sin(x)/x", "(x^2 - 1)/(x - 1)", "(1 + 1/n)^n".
        point (number | str):   The point, e.g. 0, "1/2", "oo" (∞) or "-oo".
        variable (str | None):  The variable. Default: the only one (or x).
        direction (str):        "both" (default), "left" (from below) or "right" (from above).

    Returns:
        dict: {"limit": {"exact": "1", "decimal": 1.0}, "exists": True,
               "left_limit": ..., "right_limit": ...}  (one-sided limits for "both")
    """
    sp = sympy()
    expr, x = _function(expression, variable)
    a = _point(point)
    if direction not in ("both", "left", "right"):
        raise ToolboxError("'direction' must be 'both', 'left' or 'right'.")
    if direction != "both" or a in (sp.oo, -sp.oo):
        side = "-" if direction == "left" else "+"
        value = sp.limit(expr, x, a, side) if a not in (sp.oo, -sp.oo) else sp.limit(expr, x, a)
        return {"limit": brief(value), "exists": bool(value.is_finite) if value.is_number else True}
    left, right = sp.limit(expr, x, a, "-"), sp.limit(expr, x, a, "+")
    exists = sp.simplify(left - right) == 0 if (left.is_finite and right.is_finite) else left == right
    return {"limit": brief(left) if exists else "does not exist (the one-sided limits differ)",
            "exists": bool(exists), "left_limit": brief(left), "right_limit": brief(right)}


@operation("high", "Calculus: limits and continuity", "continuity_check('(x^2 - 4)/(x - 2)', 2)")
@time_limited()
def continuity_check(expression, point, variable=None):
    """
    Check whether a function is continuous at a point: the function value
    and both one-sided limits must exist and be equal.

    Inputs:
        expression (str):      The function.
        point (number | str):  The point.
        variable (str | None): The variable. Default: the only one (or x).

    Returns:
        dict: {"continuous": False, "value_at_point": "undefined",
               "left_limit": {...}, "right_limit": {...},
               "discontinuity_type": "removable" | "jump" | "infinite" | None}
    """
    sp = sympy()
    expr, x = _function(expression, variable)
    a = _point(point)
    left, right = sp.limit(expr, x, a, "-"), sp.limit(expr, x, a, "+")
    value = expr.subs(x, a)
    defined = value.is_finite is True and value != sp.nan
    limits_equal = left.is_finite and right.is_finite and sp.simplify(left - right) == 0
    continuous = bool(defined and limits_equal and sp.simplify(value - left) == 0)
    kind = None
    if not continuous:
        if not (left.is_finite and right.is_finite):
            kind = "infinite"
        elif not limits_equal:
            kind = "jump"
        else:
            kind = "removable"
    return {"continuous": continuous, "value_at_point": brief(value) if defined else "undefined",
            "left_limit": brief(left), "right_limit": brief(right), "discontinuity_type": kind}


@operation("high", "Calculus: derivatives", "differentiate('x^3 sin(x)')")
@time_limited()
def differentiate(expression, variable=None, order=1):
    """
    Derivative of a function (exact, symbolic), any order.

    Inputs:
        expression (str):      e.g. "x^3 sin(x)", "e^(2x)", "log(x^2 + 1)".
        variable (str | None): Variable to differentiate with respect to.
                               Default: the only one (or x).
        order (int):           1 for f′, 2 for f″, ... (1 to 20). Default 1.

    Returns:
        dict: {"derivative": "x^3cos(x) + 3x^2sin(x)", "exact": str, "latex": str}
    """
    sp = sympy()
    expr = parse_expression(expression)
    var = pick_variable(expr, variable) if (expr.free_symbols or variable) else sp.Symbol("x")
    integer(order, "order", 1, 20)
    result = sp.simplify(sp.diff(expr, var, order))
    return {"derivative": pretty(result), "exact": str(result), "latex": sp.latex(result)}


@operation("high", "Calculus: derivatives", "derivative_at('x^3 - 3x', 2)")
@time_limited()
def derivative_at(expression, point, variable=None, order=1):
    """
    Value of the derivative at a point (the slope / rate of change there).

    Inputs:
        expression (str):      The function.
        point (number | str):  Where to evaluate, e.g. 2 or "pi/4".
        variable (str | None): The variable. Default: the only one (or x).
        order (int):           Which derivative (1 to 20). Default 1.

    Returns:
        dict: {"derivative": "3x^2 - 3", "value": {"exact": "9", "decimal": 9.0}}
    """
    sp = sympy()
    expr, x = _function(expression, variable)
    integer(order, "order", 1, 20)
    derivative = sp.diff(expr, x, order)
    return {"derivative": pretty(sp.simplify(derivative)),
            "value": brief(sp.simplify(derivative.subs(x, _point(point))))}


@operation("high", "Calculus: derivatives", "implicit_derivative('x^2 + y^2 = 25')")
@time_limited()
def implicit_derivative(equation, x_variable="x", y_variable="y", order=1):
    """
    dy/dx for a curve given implicitly, e.g. x² + y² = 25 gives dy/dx = −x/y.

    Inputs:
        equation (str):   The curve, e.g. "x^2 + y^2 = 25" or "x^3 + y^3 = 6xy"
                          (write products of x and y with *, e.g. 6*x*y).
        x_variable (str): Independent variable. Default "x".
        y_variable (str): Dependent variable. Default "y".
        order (int):      1 for dy/dx, 2 for d²y/dx². Default 1.

    Returns:
        dict: {"dy_dx": "-x/y"}
    """
    sp = sympy()
    lhs, rhs = parse_equation(equation)
    x, y = symbol(x_variable), symbol(y_variable)
    integer(order, "order", 1, 5)
    result = sp.simplify(sp.idiff(lhs - rhs, y, x, order))
    return {"dy_dx" if order == 1 else f"d{order}y_dx{order}": pretty(result)}


@operation("high", "Calculus: applications of derivatives", "tangent_and_normal('x^2 - 3x + 2', 3)")
@time_limited()
def tangent_and_normal(expression, point, variable=None):
    """
    Equations of the tangent and normal lines to y = f(x) at x = a.

    Inputs:
        expression (str):      f(x).
        point (number | str):  a.
        variable (str | None): The variable. Default: the only one (or x).

    Returns:
        dict: {"point": ["3", "2"], "slope": "3", "tangent": "y = 3x - 7",
               "normal": "y = 3 - x/3"}
    """
    sp = sympy()
    expr, x = _function(expression, variable)
    a = _point(point)
    y0 = sp.simplify(expr.subs(x, a))
    m = sp.simplify(sp.diff(expr, x).subs(x, a))
    if not (y0.is_finite and m.is_finite):
        raise ToolboxError("The function or its derivative is undefined at that point.")
    tangent = f"y = {pretty(sp.expand(m * (x - a) + y0))}"
    normal = f"x = {a}" if m == 0 else f"y = {pretty(sp.expand(-(x - a) / m + y0))}"
    return {"point": [str(a), str(y0)], "slope": str(m), "tangent": tangent, "normal": normal}


@operation("high", "Calculus: applications of derivatives", "monotonicity('x^3 - 3x')")
@time_limited()
def monotonicity(expression, variable=None):
    """
    Where a function is increasing and decreasing (from the sign of f′).

    Inputs:
        expression (str):      f(x).
        variable (str | None): The variable. Default: the only one (or x).

    Returns:
        dict: {"derivative": "3x^2 - 3", "increasing": "(-∞, -1) ∪ (1, ∞)",
               "decreasing": "(-1, 1)"}
    """
    sp = sympy()
    expr, x = _function(expression, variable)
    derivative = sp.simplify(sp.diff(expr, x))
    from sympy.calculus.util import continuous_domain
    domain = continuous_domain(expr, x, sp.S.Reals)
    increasing = sp.solveset(derivative > 0, x, domain)
    decreasing = sp.solveset(derivative < 0, x, domain)
    return {"derivative": pretty(derivative), "increasing": set_to_text(increasing),
            "decreasing": set_to_text(decreasing)}


@operation("high", "Calculus: applications of derivatives", "extrema('x^3 - 3x', interval=[-3, 2])")
@time_limited()
def extrema(expression, variable=None, interval=None):
    """
    Critical points, local maxima and minima (second-derivative test, with a
    first-derivative test fallback) and, on a closed interval, the absolute
    maximum and minimum.

    Inputs:
        expression (str):          f(x).
        variable (str | None):     The variable. Default: the only one (or x).
        interval (list | None):    [a, b] for absolute extrema on a closed interval.

    Returns:
        dict: {"critical_points": [{"x", "y", "type"}], "absolute_max": {...} | None,
               "absolute_min": {...} | None}
    """
    sp = sympy()
    expr, x = _function(expression, variable)
    first, second = sp.diff(expr, x), sp.diff(expr, x, 2)
    domain = sp.S.Reals
    if interval is not None:
        if not isinstance(interval, (list, tuple)) or len(interval) != 2:
            raise ToolboxError("'interval' must be [a, b].")
        a, b = _point(interval[0], "interval[0]"), _point(interval[1], "interval[1]")
        if not a < b:
            raise ToolboxError("The interval must have a < b.")
        domain = sp.Interval(a, b)
    critical = sp.solveset(sp.Eq(first, 0), x, domain)
    if not isinstance(critical, sp.FiniteSet):
        raise ToolboxError("This function has infinitely many critical points; give a closed interval.")
    points = []
    for c in sorted(critical, key=lambda v: float(v)):
        test = sp.simplify(second.subs(x, c))
        if test.is_positive:
            kind = "local minimum"
        elif test.is_negative:
            kind = "local maximum"
        else:
            left, right = first.subs(x, c - sp.Rational(1, 1000)), first.subs(x, c + sp.Rational(1, 1000))
            if left > 0 > right:
                kind = "local maximum"
            elif left < 0 < right:
                kind = "local minimum"
            else:
                kind = "neither (point of inflection or flat point)"
        points.append({"x": brief(c), "y": brief(sp.simplify(expr.subs(x, c))), "type": kind})
    result = {"derivative": pretty(sp.simplify(first)), "critical_points": points,
              "absolute_max": None, "absolute_min": None}
    if interval is not None:
        candidates = [domain.start, domain.end] + list(critical)
        values = [(sp.simplify(expr.subs(x, c)), c) for c in candidates]
        values = [(v, c) for v, c in values if v.is_finite]
        if values:
            high = max(values, key=lambda t: float(t[0]))
            low = min(values, key=lambda t: float(t[0]))
            result["absolute_max"] = {"x": brief(high[1]), "y": brief(high[0])}
            result["absolute_min"] = {"x": brief(low[1]), "y": brief(low[0])}
    return result


@operation("high", "Calculus: applications of derivatives", "concavity('x^3 - 6x^2 + 9x')")
@time_limited()
def concavity(expression, variable=None):
    """
    Where a function is concave up (f″ > 0) or concave down (f″ < 0), and
    its points of inflection.

    Inputs:
        expression (str):      f(x).
        variable (str | None): The variable. Default: the only one (or x).

    Returns:
        dict: {"second_derivative": "6x - 12", "concave_up": "(2, ∞)",
               "concave_down": "(-∞, 2)", "inflection_points": [{"x", "y"}]}
    """
    sp = sympy()
    expr, x = _function(expression, variable)
    second = sp.simplify(sp.diff(expr, x, 2))
    up = sp.solveset(second > 0, x, sp.S.Reals)
    down = sp.solveset(second < 0, x, sp.S.Reals)
    candidates = sp.solveset(sp.Eq(second, 0), x, sp.S.Reals)
    inflections = []
    if isinstance(candidates, sp.FiniteSet):
        for c in candidates:
            before = second.subs(x, c - sp.Rational(1, 1000))
            after = second.subs(x, c + sp.Rational(1, 1000))
            if (before > 0) != (after > 0):
                inflections.append({"x": brief(c), "y": brief(sp.simplify(expr.subs(x, c)))})
    return {"second_derivative": pretty(second), "concave_up": set_to_text(up),
            "concave_down": set_to_text(down), "inflection_points": inflections}


@operation("high", "Calculus: integrals", "integrate_indefinite('x^2 e^x')")
@time_limited()
def integrate_indefinite(expression, variable=None):
    """
    Indefinite integral (antiderivative) + C.

    Inputs:
        expression (str):      e.g. "x^2 e^x", "1/(x^2 + 1)", "sin(x)^2".
        variable (str | None): Variable of integration. Default: the only one (or x).

    Returns:
        dict: {"integral": "(x^2 - 2x + 2)e^x + C", "exact": str, "latex": str}

    Raises:
        ToolboxError: If no closed form can be found.
    """
    sp = sympy()
    expr = parse_expression(expression)
    var = pick_variable(expr, variable) if (expr.free_symbols or variable) else sp.Symbol("x")
    result = sp.integrate(expr, var)
    if result.has(sp.Integral):
        raise ToolboxError("No closed-form antiderivative was found for this function.")
    result = sp.simplify(result)
    return {"integral": f"{pretty(result)} + C", "exact": str(result), "latex": sp.latex(result) + " + C"}


@operation("high", "Calculus: integrals", "integrate_definite('x^2', 0, 3)")
@time_limited()
def integrate_definite(expression, lower, upper, variable=None):
    """
    Definite integral from lower to upper (exact when possible, otherwise a
    high-accuracy numeric value). Limits may be infinite ("oo").

    Inputs:
        expression (str):       The function.
        lower (number | str):   Lower limit, e.g. 0, "pi", "-oo".
        upper (number | str):   Upper limit.
        variable (str | None):  Variable of integration. Default: the only one (or x).

    Returns:
        dict: {"value": {"exact": "9", "decimal": 9.0}, "method": "exact" | "numeric",
               "converges": True}
    """
    sp = sympy()
    expr, x = _function(expression, variable)
    a, b = _point(lower, "lower"), _point(upper, "upper")
    result = sp.integrate(expr, (x, a, b))
    if result.has(sp.Integral):
        numeric = sp.N(sp.Integral(expr, (x, a, b)), 15)
        return {"value": {"exact": None, "decimal": brief(numeric)["decimal"]}, "method": "numeric",
                "converges": bool(numeric.is_finite)}
    result = sp.simplify(result)
    diverges = result.has(sp.oo, -sp.oo, sp.zoo, sp.nan)
    return {"value": brief(result), "method": "exact", "converges": not diverges}


@operation("high", "Calculus: integrals", "area_between_curves('x^2', 'x')")
@time_limited()
def area_between_curves(f, g, lower=None, upper=None, variable="x"):
    """
    Area enclosed between two curves y = f(x) and y = g(x). Without limits,
    the area between their first and last intersection points is found.

    Inputs:
        f (str):                       First curve, e.g. "x^2".
        g (str):                       Second curve, e.g. "x".
        lower (number | str | None):   Left limit (optional).
        upper (number | str | None):   Right limit (optional).
        variable (str):                The variable. Default "x".

    Returns:
        dict: {"area": {"exact": "1/6", "decimal": 0.1667}, "limits": ["0", "1"],
               "intersections": ["0", "1"]}
    """
    sp = sympy()
    x = sp.Symbol(variable, real=True)
    F = parse_expression(f).subs(sp.Symbol(variable), x)
    G = parse_expression(g).subs(sp.Symbol(variable), x)
    meets = sp.solveset(sp.Eq(F, G), x, sp.S.Reals)
    points = sorted(meets, key=lambda v: float(v)) if isinstance(meets, sp.FiniteSet) else []
    if lower is None or upper is None:
        if len(points) < 2:
            raise ToolboxError("The curves do not enclose a region; give lower and upper limits.")
        a, b = points[0], points[-1]
    else:
        a, b = _point(lower, "lower"), _point(upper, "upper")
    if not a < b:
        raise ToolboxError("'lower' must be less than 'upper'.")
    inside = sp.solveset(sp.Eq(F, G), x, sp.Interval(a, b))  # crossings within the limits
    if isinstance(inside, sp.FiniteSet):
        points = sorted(set(points) | set(inside), key=lambda v: float(v))
    cuts = [a] + [p for p in points if a < p < b] + [b]
    total = sum(abs(sp.integrate(F - G, (x, cuts[i], cuts[i + 1]))) for i in range(len(cuts) - 1))
    return {"area": brief(sp.simplify(total)), "limits": [str(a), str(b)], "intersections": [str(p) for p in points]}


# ===========================================================================
# UNIVERSITY: multivariable and vector calculus, Taylor series
# ===========================================================================

def _symbols(names, expr=None, default=("x", "y", "z")):
    """
    Turn variable names into SymPy symbols.

    Inputs:
        names (list[str] | str | None): e.g. ["x", "y"] or "x". None means
                                        the expression's own variables, or the defaults.
        expr (sympy.Expr | None):       Expression to take variables from.
        default (tuple):                Fallback names.

    Returns:
        list[sympy.Symbol]: The variables.
    """
    sp = sympy()
    if names is None:
        if expr is not None and expr.free_symbols:
            return sorted(expr.free_symbols, key=lambda s: s.name)
        return [sp.Symbol(n) for n in default]
    if isinstance(names, str):
        names = [names]
    if not isinstance(names, (list, tuple)) or not 1 <= len(names) <= 10:
        raise ToolboxError("'variables' must be a list of 1 to 10 variable names.")
    return [symbol(n) for n in names]


def _field(components, name="field"):
    """
    Parse a vector field given as a list of component formulas.

    Inputs:
        components (list[str]): e.g. ["x*y", "y^2", "z"].
        name (str):             Name for error messages.

    Returns:
        list[sympy.Expr]: The components.
    """
    if not isinstance(components, (list, tuple)) or not 2 <= len(components) <= 3:
        raise ToolboxError(f"'{name}' must be a list of 2 or 3 component formulas, e.g. ['x*y', 'y^2', 'z'].")
    return [parse_expression(str(c)) for c in components]


def _at(expr, variables, point):
    """
    Evaluate an expression at a point, if a point was given.

    Inputs:
        expr (sympy.Expr):            The expression.
        variables (list[sympy.Symbol]): Its variables, in order.
        point (list | None):          Coordinates, same order as variables.

    Returns:
        dict | None: brief() of the value, or None if no point.
    """
    if point is None:
        return None
    if not isinstance(point, (list, tuple)) or len(point) != len(variables):
        raise ToolboxError(f"'point' must have {len(variables)} coordinates ({', '.join(v.name for v in variables)}).")
    values = {v: sympy_number(p, "point") for v, p in zip(variables, point)}
    return brief(sympy().simplify(expr.subs(values)))


@operation("university", "Multivariable calculus", "partial_derivative('x^2 y^3 + sin(xy)', ['x', 'y'])")
@time_limited()
def partial_derivative(expression, variables):
    """
    Partial derivative, including mixed partials: ["x"] gives ∂f/∂x,
    ["x", "y"] gives ∂²f/∂y∂x (differentiate by x, then by y).

    Inputs:
        expression (str):          f, e.g. "x^2 y^3 + sin(x*y)" (write x*y for a product).
        variables (list[str] | str): Variables to differentiate by, in order.

    Returns:
        dict: {"partial_derivative": "2xy^3 + y*cos(xy)", "exact": str}
    """
    sp = sympy()
    f = parse_expression(expression)
    result = sp.simplify(sp.diff(f, *_symbols(variables)))
    return {"partial_derivative": pretty(result), "exact": str(result)}


@operation("university", "Multivariable calculus", "gradient('x^2 + y^2 z', point=[1, 2, 3])")
@time_limited()
def gradient(expression, variables=None, point=None):
    """
    Gradient ∇f: the vector of partial derivatives (direction of steepest increase).

    Inputs:
        expression (str):              f.
        variables (list[str] | None):  Variables in order. Default: f's variables.
        point (list | None):           Optional point to evaluate at.

    Returns:
        dict: {"gradient": ["2x", "2yz", "y^2"], "at_point": [...] | None,
               "magnitude_at_point": {...} | None}
    """
    sp = sympy()
    f = parse_expression(expression)
    xs = _symbols(variables, f)
    grad = [sp.simplify(sp.diff(f, v)) for v in xs]
    result = {"variables": [v.name for v in xs], "gradient": [pretty(g) for g in grad], "at_point": None,
              "magnitude_at_point": None}
    if point is not None:
        values = [_at(g, xs, point) for g in grad]
        result["at_point"] = values
        exact = [sympy_number(v["exact"]) for v in values]
        result["magnitude_at_point"] = brief(sp.sqrt(sum(e ** 2 for e in exact)))
    return result


@operation("university", "Multivariable calculus", "directional_derivative('x^2 y', [3, 4], [1, 2])")
@time_limited()
def directional_derivative(expression, direction, point, variables=None):
    """
    Directional derivative: the rate of change of f at a point in a given
    direction, D_u f = ∇f · u (u is the unit vector of the direction).

    Inputs:
        expression (str):              f.
        direction (list):              Direction vector (need not be a unit vector).
        point (list):                  The point.
        variables (list[str] | None):  Variables in order. Default: f's variables.

    Returns:
        dict: {"value": {"exact": "16/5", "decimal": 3.2}, "unit_direction": ["3/5", "4/5"]}
    """
    sp = sympy()
    f = parse_expression(expression)
    xs = _symbols(variables, f)
    if not isinstance(direction, (list, tuple)) or len(direction) != len(xs):
        raise ToolboxError(f"'direction' must have {len(xs)} components.")
    d = [sympy_number(v, "direction") for v in direction]
    length = sp.sqrt(sum(c ** 2 for c in d))
    if length == 0:
        raise ToolboxError("The direction cannot be the zero vector.")
    unit = [c / length for c in d]
    values = {v: sympy_number(p, "point") for v, p in zip(xs, point)} if isinstance(point, (list, tuple)) and len(point) == len(xs) else None
    if values is None:
        raise ToolboxError(f"'point' must have {len(xs)} coordinates.")
    value = sum(sp.diff(f, v).subs(values) * u for v, u in zip(xs, unit))
    return {"value": brief(sp.radsimp(sp.simplify(value))), "unit_direction": [str(sp.radsimp(u)) for u in unit]}


@operation("university", "Multivariable calculus", "jacobian(['r*cos(t)', 'r*sin(t)'], ['r', 't'])")
@time_limited()
def jacobian(functions, variables):
    """
    Jacobian matrix of several functions (matrix of all first partial
    derivatives) and, if square, its determinant.

    Inputs:
        functions (list[str]):  e.g. ["r*cos(t)", "r*sin(t)"].
        variables (list[str]):  e.g. ["r", "t"].

    Returns:
        dict: {"matrix": [["cos(t)", "-r*sin(t)"], ...], "determinant": "r" | None}
    """
    sp = sympy()
    if not isinstance(functions, (list, tuple)) or not 1 <= len(functions) <= 6:
        raise ToolboxError("'functions' must be a list of 1 to 6 formulas.")
    F = sp.Matrix([parse_expression(str(f)) for f in functions])
    xs = _symbols(variables)
    J = F.jacobian(xs)
    det = str(sp.simplify(J.det())) if J.is_square else None
    return {"matrix": [[str(sp.simplify(J[i, j])) for j in range(J.cols)] for i in range(J.rows)], "determinant": det}


@operation("university", "Multivariable calculus", "hessian('x^3 + y^3 - 3*x*y', point=[1, 1])")
@time_limited()
def hessian(expression, variables=None, point=None):
    """
    Hessian matrix (all second partial derivatives) and its determinant,
    optionally evaluated at a point.

    Inputs:
        expression (str):              f.
        variables (list[str] | None):  Variables in order. Default: f's variables.
        point (list | None):           Optional point.

    Returns:
        dict: {"matrix": [[...]], "determinant": str, "at_point": {"matrix", "determinant"} | None}
    """
    sp = sympy()
    f = parse_expression(expression)
    xs = _symbols(variables, f)
    H = sp.hessian(f, xs)
    result = {"variables": [v.name for v in xs],
              "matrix": [[pretty(sp.simplify(H[i, j])) for j in range(H.cols)] for i in range(H.rows)],
              "determinant": pretty(sp.simplify(H.det())), "at_point": None}
    if point is not None:
        if not isinstance(point, (list, tuple)) or len(point) != len(xs):
            raise ToolboxError(f"'point' must have {len(xs)} coordinates.")
        values = {v: sympy_number(p, "point") for v, p in zip(xs, point)}
        Hp = H.subs(values)
        result["at_point"] = {"matrix": [[str(sp.simplify(Hp[i, j])) for j in range(Hp.cols)] for i in range(Hp.rows)],
                              "determinant": str(sp.simplify(Hp.det()))}
    return result


def _classify_hessian(H):
    """
    Classify a critical point from the Hessian evaluated there.

    Inputs:
        H (sympy.Matrix): Numeric Hessian at the point.

    Returns:
        str: "local minimum", "local maximum", "saddle point" or "test inconclusive".
    """
    import numpy as np
    eigenvalues = np.linalg.eigvalsh(np.array(H.evalf(), dtype=float))
    if np.all(eigenvalues > 1e-12):
        return "local minimum"
    if np.all(eigenvalues < -1e-12):
        return "local maximum"
    if np.any(eigenvalues > 1e-12) and np.any(eigenvalues < -1e-12):
        return "saddle point"
    return "test inconclusive (Hessian is singular)"


@operation("university", "Multivariable calculus", "multivariable_extrema('x^3 + y^3 - 3*x*y')")
@time_limited(20)
def multivariable_extrema(expression, variables=None):
    """
    Critical points of f(x, y, ...) (where ∇f = 0) and their type by the
    second-derivative (Hessian) test: local minimum, local maximum or saddle point.

    Inputs:
        expression (str):              f, e.g. "x^3 + y^3 - 3*x*y".
        variables (list[str] | None):  Variables. Default: f's variables.

    Returns:
        dict: {"critical_points": [{"point": ["1", "1"], "value": {...}, "type": "local minimum"}, ...]}
    """
    sp = sympy()
    f = parse_expression(expression)
    xs = [sp.Symbol(v.name, real=True) for v in _symbols(variables, f)]
    f = f.subs({sp.Symbol(v.name): v for v in xs})
    grad = [sp.diff(f, v) for v in xs]
    solutions = sp.solve(grad, xs, dict=True)
    H = sp.hessian(f, xs)
    points = []
    for s in solutions:
        if len(s) < len(xs) or not all(s[v].is_real for v in xs):
            continue
        Hp = H.subs(s)
        points.append({"point": [str(s[v]) for v in xs], "value": brief(sp.simplify(f.subs(s))),
                       "type": _classify_hessian(Hp)})
    return {"variables": [v.name for v in xs], "critical_points": points}


@operation("university", "Multivariable calculus", "lagrange_multipliers('x*y', ['x + y - 10'])")
@time_limited(20)
def lagrange_multipliers(objective, constraints, variables=None):
    """
    Optimise f subject to equality constraints g = 0 with Lagrange
    multipliers: solve ∇f = Σ λᵢ∇gᵢ together with the constraints.

    Inputs:
        objective (str):              f, e.g. "x*y".
        constraints (list[str]):      Constraints, as "g" (meaning g = 0) or
                                      equations, e.g. ["x + y = 10"].
        variables (list[str] | None): Variables. Default: all in f and the constraints.

    Returns:
        dict: {"candidates": [{"point": {"x": "5", "y": "5"}, "value": {...}}],
               "maximum": {...}, "minimum": {...}}
    """
    sp = sympy()
    f = parse_expression(objective)
    if not isinstance(constraints, (list, tuple)) or not 1 <= len(constraints) <= 4:
        raise ToolboxError("'constraints' must be a list of 1 to 4 equations.")
    gs = []
    for c in constraints:
        lhs, rhs = parse_equation(str(c))
        gs.append(lhs - rhs)
    all_free = set(f.free_symbols).union(*(g.free_symbols for g in gs))
    xs = _symbols(variables) if variables else sorted(all_free, key=lambda s: s.name)
    lambdas = [sp.Symbol(f"lambda{i + 1}") for i in range(len(gs))]
    equations = [sp.diff(f, v) - sum(l * sp.diff(g, v) for l, g in zip(lambdas, gs)) for v in xs] + gs
    solutions = sp.solve(equations, xs + lambdas, dict=True)
    candidates = []
    for s in solutions:
        if not all(v in s and s[v].is_real for v in xs):
            continue
        value = sp.simplify(f.subs(s))
        candidates.append({"point": {v.name: str(s[v]) for v in xs}, "value": brief(value), "_v": value})
    if not candidates:
        raise ToolboxError("No real critical points were found.")
    best = max(candidates, key=lambda c: float(c["_v"]))
    worst = min(candidates, key=lambda c: float(c["_v"]))
    for c in candidates:
        c.pop("_v")
    return {"candidates": candidates,
            "maximum": {"point": best["point"], "value": best["value"]},
            "minimum": {"point": worst["point"], "value": worst["value"]},
            "note": "Max/min are among the candidates found; on an unbounded constraint one may not exist."}


@operation("university", "Multiple integrals", "multiple_integral('x*y', [['y', 0, 'x'], ['x', 0, 1]])")
@time_limited(20)
def multiple_integral(expression, limits):
    """
    Double or triple (or higher) integral. Limits are listed from the
    INNERMOST integral outwards and may depend on outer variables.

    Inputs:
        expression (str):   The integrand, e.g. "x*y".
        limits (list):      [[variable, lower, upper], ...] innermost first, e.g.
                            [["y", 0, "x"], ["x", 0, 1]] means ∫₀¹ ∫₀ˣ xy dy dx.

    Returns:
        dict: {"value": {"exact": "1/8", "decimal": 0.125}, "method": "exact" | "numeric"}
    """
    sp = sympy()
    f = parse_expression(expression)
    if not isinstance(limits, (list, tuple)) or not 1 <= len(limits) <= 4:
        raise ToolboxError("'limits' must be a list of 1 to 4 [variable, lower, upper] entries.")
    bounds = []
    for i, item in enumerate(limits):
        if not isinstance(item, (list, tuple)) or len(item) != 3:
            raise ToolboxError(f"limits[{i}] must be [variable, lower, upper].")
        bounds.append((symbol(item[0]), parse_expression(str(item[1])), parse_expression(str(item[2]))))
    result = sp.integrate(f, *bounds)
    if result.has(sp.Integral):
        numeric = sp.N(sp.Integral(f, *bounds), 12)
        return {"value": {"exact": None, "decimal": brief(numeric)["decimal"]}, "method": "numeric"}
    return {"value": brief(sp.simplify(result)), "method": "exact"}


@operation("university", "Multiple integrals", "coordinate_systems('spherical')")
def coordinate_systems(system):
    """
    Change-of-variables facts for polar, cylindrical and spherical
    coordinates: the transformation and the Jacobian factor to include in
    the integral (e.g. dA = r dr dθ).

    Inputs:
        system (str): "polar", "cylindrical" or "spherical".

    Returns:
        dict: {"transformation": [...], "jacobian_determinant": "r", "element": "dA = r dr dθ"}
    """
    sp = sympy()
    name = text(system, "system").lower()
    r, t, z, rho, phi = sp.symbols("r theta z rho phi", positive=True)
    if name == "polar":
        F, xs, element = [r * sp.cos(t), r * sp.sin(t)], [r, t], "dA = r dr dθ"
    elif name == "cylindrical":
        F, xs, element = [r * sp.cos(t), r * sp.sin(t), z], [r, t, z], "dV = r dr dθ dz"
    elif name == "spherical":
        F = [rho * sp.sin(phi) * sp.cos(t), rho * sp.sin(phi) * sp.sin(t), rho * sp.cos(phi)]
        xs, element = [rho, phi, t], "dV = ρ² sin φ dρ dφ dθ"
    else:
        raise ToolboxError("'system' must be 'polar', 'cylindrical' or 'spherical'.")
    det = sp.simplify(sp.Matrix(F).jacobian(xs).det())
    names = ["x", "y", "z"]
    return {"transformation": [f"{n} = {pretty(e)}" for n, e in zip(names, F)],
            "jacobian_determinant": pretty(det), "element": element}


@operation("university", "Vector calculus", "divergence(['x^2 y', 'y z', 'x z^2'])")
def divergence(field, variables=None):
    """
    Divergence ∇·F of a vector field (net outflow per unit volume).

    Inputs:
        field (list[str]):            Components [P, Q] or [P, Q, R].
        variables (list[str] | None): Default ["x", "y"] or ["x", "y", "z"].

    Returns:
        dict: {"divergence": "2xy + z + 2xz"}
    """
    sp = sympy()
    F = _field(field)
    xs = _symbols(variables, default=("x", "y", "z")[:len(F)])
    if len(xs) != len(F):
        raise ToolboxError("The number of variables must match the number of components.")
    return {"divergence": pretty(sp.simplify(sum(sp.diff(c, v) for c, v in zip(F, xs))))}


@operation("university", "Vector calculus", "curl(['y z', 'x z', 'x y'])")
def curl(field, variables=None):
    """
    Curl ∇×F of a 3D vector field (rotation). For a 2D field [P, Q] the
    scalar curl ∂Q/∂x − ∂P/∂y is given.

    Inputs:
        field (list[str]):            [P, Q, R] (or [P, Q] for 2D).
        variables (list[str] | None): Default ["x", "y", "z"].

    Returns:
        dict: {"curl": ["0", "0", "0"], "irrotational": True}
    """
    sp = sympy()
    F = _field(field)
    xs = _symbols(variables, default=("x", "y", "z")[:len(F)])
    if len(F) == 2:
        value = sp.simplify(sp.diff(F[1], xs[0]) - sp.diff(F[0], xs[1]))
        return {"curl": pretty(value), "irrotational": value == 0}
    x, y, z = xs
    P, Q, R = F
    components = [sp.simplify(sp.diff(R, y) - sp.diff(Q, z)), sp.simplify(sp.diff(P, z) - sp.diff(R, x)),
                  sp.simplify(sp.diff(Q, x) - sp.diff(P, y))]
    return {"curl": [pretty(c) for c in components], "irrotational": all(c == 0 for c in components)}


@operation("university", "Vector calculus", "laplacian('x^2 + y^2 + z^2')")
def laplacian(expression, variables=None):
    """
    Laplacian ∇²f = sum of the unmixed second partial derivatives.
    f is harmonic if ∇²f = 0.

    Inputs:
        expression (str):              f.
        variables (list[str] | None):  Default: f's variables.

    Returns:
        dict: {"laplacian": "6", "harmonic": False}
    """
    sp = sympy()
    f = parse_expression(expression)
    xs = _symbols(variables, f)
    value = sp.simplify(sum(sp.diff(f, v, 2) for v in xs))
    return {"laplacian": pretty(value), "harmonic": value == 0}


@operation("university", "Vector calculus", "line_integral(['-y', 'x'], ['cos(t)', 'sin(t)'], 0, '2pi')")
@time_limited(20)
def line_integral(field, curve, t_start, t_end, parameter="t"):
    """
    Line integral along a parametric curve r(t), t from t_start to t_end.

    If field is a LIST of components, computes the work ∫ F · dr.
    If field is a single formula f(x, y[, z]), computes ∫ f ds (arc length weighted).

    Inputs:
        field (list[str] | str): Vector field [P, Q(, R)] or scalar f.
        curve (list[str]):       Parametric curve [x(t), y(t)(, z(t))].
        t_start, t_end (number | str): Parameter range, e.g. 0 and "2pi".
        parameter (str):         Parameter name. Default "t".

    Returns:
        dict: {"value": {"exact": "2*pi", "decimal": 6.283...}, "type": "vector (work)" | "scalar (ds)"}
    """
    sp = sympy()
    t = symbol(parameter)
    if not isinstance(curve, (list, tuple)) or len(curve) not in (2, 3):
        raise ToolboxError("'curve' must be [x(t), y(t)] or [x(t), y(t), z(t)].")
    r = [parse_expression(str(c)) for c in curve]
    xs = [sp.Symbol(n) for n in ("x", "y", "z")[:len(r)]]
    sub = dict(zip(xs, r))
    dr = [sp.diff(c, t) for c in r]
    a, b = sympy_number(t_start, "t_start"), sympy_number(t_end, "t_end")
    if isinstance(field, (list, tuple)):
        F = _field(field)
        if len(F) != len(r):
            raise ToolboxError("The field and the curve must have the same dimension.")
        integrand, kind = sum(c.subs(sub) * d for c, d in zip(F, dr)), "vector (work) ∫F·dr"
    else:
        f = parse_expression(str(field))
        integrand, kind = f.subs(sub) * sp.sqrt(sum(d ** 2 for d in dr)), "scalar ∫f ds"
    result = sp.integrate(sp.simplify(integrand), (t, a, b))
    if result.has(sp.Integral):
        return {"value": {"exact": None, "decimal": brief(sp.N(sp.Integral(integrand, (t, a, b)), 12))["decimal"]},
                "type": kind}
    return {"value": brief(sp.simplify(result)), "type": kind}


@operation("university", "Vector calculus", "surface_flux(['x', 'y', 'z'], ['sin(u)cos(v)', 'sin(u)sin(v)', 'cos(u)'], [0, 'pi'], [0, '2pi'])")
@time_limited(30)
def surface_flux(field, surface, u_range, v_range, parameters=("u", "v")):
    """
    Flux of a vector field through a parametric surface:
    ∬ F · (r_u × r_v) du dv. The orientation follows r_u × r_v.

    Inputs:
        field (list[str]):    [P, Q, R].
        surface (list[str]):  Parametric surface [x(u,v), y(u,v), z(u,v)].
        u_range (list):       [u_min, u_max].
        v_range (list):       [v_min, v_max].
        parameters (list):    Names of the two parameters. Default ["u", "v"].

    Returns:
        dict: {"flux": {"exact": "4*pi", "decimal": 12.566...}}
    """
    sp = sympy()
    F = _field(field)
    if len(F) != 3 or not isinstance(surface, (list, tuple)) or len(surface) != 3:
        raise ToolboxError("Both the field and the surface need 3 components.")
    u, v = symbol(parameters[0]), symbol(parameters[1])
    r = sp.Matrix([parse_expression(str(c)) for c in surface])
    normal = r.diff(u).cross(r.diff(v))
    sub = dict(zip(sp.symbols("x y z"), list(r)))
    integrand = sp.simplify(sum(c.subs(sub) * n for c, n in zip(F, normal)))
    ua, ub = (sympy_number(x, "u_range") for x in u_range)
    va, vb = (sympy_number(x, "v_range") for x in v_range)
    result = sp.integrate(integrand, (u, ua, ub), (v, va, vb))
    if result.has(sp.Integral):
        return {"flux": {"exact": None, "decimal": brief(sp.N(sp.Integral(integrand, (u, ua, ub), (v, va, vb)), 12))["decimal"]}}
    return {"flux": brief(sp.simplify(result))}


@operation("university", "Vector calculus", "verify_greens_theorem('-y', 'x', 'circle', radius=1)")
@time_limited(30)
def verify_greens_theorem(P, Q, region="rectangle", x_range=(0, 1), y_range=(0, 1), radius=1):
    """
    Check Green's theorem on an example: ∮_C (P dx + Q dy) = ∬_D (∂Q/∂x − ∂P/∂y) dA,
    with C traversed anticlockwise. Both sides are computed separately.

    Inputs:
        P (str), Q (str):  Field components as functions of x and y.
        region (str):      "rectangle" (uses x_range, y_range) or "circle"
                           (centred at the origin, uses radius).
        x_range, y_range (list): Rectangle sides, e.g. [0, 2], [0, 1].
        radius (number | str):   Circle radius.

    Returns:
        dict: {"line_integral": {...}, "double_integral": {...}, "theorem_holds": True}
    """
    sp = sympy()
    x, y, t = sp.symbols("x y t")
    p, q = parse_expression(P), parse_expression(Q)
    integrand = sp.diff(q, x) - sp.diff(p, y)
    if region == "rectangle":
        x0, x1 = (sympy_number(v, "x_range") for v in x_range)
        y0, y1 = (sympy_number(v, "y_range") for v in y_range)
        double = sp.integrate(integrand, (x, x0, x1), (y, y0, y1))
        edges = [((x0 + (x1 - x0) * t, y0), (x1 - x0, 0)), ((x1, y0 + (y1 - y0) * t), (0, y1 - y0)),
                 ((x1 - (x1 - x0) * t, y1), (-(x1 - x0), 0)), ((x0, y1 - (y1 - y0) * t), (0, -(y1 - y0)))]
        line = sum(sp.integrate(p.subs({x: ex, y: ey}) * dx + q.subs({x: ex, y: ey}) * dy, (t, 0, 1))
                   for (ex, ey), (dx, dy) in edges)
    elif region == "circle":
        R = sympy_number(radius, "radius")
        r, th = sp.symbols("r theta", nonnegative=True)
        double = sp.integrate(integrand.subs({x: r * sp.cos(th), y: r * sp.sin(th)}) * r, (r, 0, R), (th, 0, 2 * sp.pi))
        cx, cy = R * sp.cos(t), R * sp.sin(t)
        line = sp.integrate(p.subs({x: cx, y: cy}) * sp.diff(cx, t) + q.subs({x: cx, y: cy}) * sp.diff(cy, t),
                            (t, 0, 2 * sp.pi))
    else:
        raise ToolboxError("'region' must be 'rectangle' or 'circle'.")
    line, double = sp.simplify(line), sp.simplify(double)
    return {"line_integral": brief(line), "double_integral": brief(double),
            "theorem_holds": sp.simplify(line - double) == 0}


@operation("university", "Vector calculus", "verify_divergence_theorem(['x', 'y', 'z'], [0, 1], [0, 1], [0, 1])")
@time_limited(30)
def verify_divergence_theorem(field, x_range, y_range, z_range):
    """
    Check Gauss's divergence theorem on a box: the outward flux through the
    six faces equals the triple integral of ∇·F over the box.

    Inputs:
        field (list[str]):           [P, Q, R] in x, y, z.
        x_range, y_range, z_range (list): Box sides, e.g. [0, 1].

    Returns:
        dict: {"surface_flux": {...}, "volume_integral": {...}, "theorem_holds": True}
    """
    sp = sympy()
    x, y, z = sp.symbols("x y z")
    P, Q, R = _field(field)
    (x0, x1), (y0, y1), (z0, z1) = ([sympy_number(v, "range") for v in r] for r in (x_range, y_range, z_range))
    div = sp.diff(P, x) + sp.diff(Q, y) + sp.diff(R, z)
    volume = sp.integrate(div, (x, x0, x1), (y, y0, y1), (z, z0, z1))
    flux = (sp.integrate(P.subs(x, x1) - P.subs(x, x0), (y, y0, y1), (z, z0, z1))
            + sp.integrate(Q.subs(y, y1) - Q.subs(y, y0), (x, x0, x1), (z, z0, z1))
            + sp.integrate(R.subs(z, z1) - R.subs(z, z0), (x, x0, x1), (y, y0, y1)))
    flux, volume = sp.simplify(flux), sp.simplify(volume)
    return {"surface_flux": brief(flux), "volume_integral": brief(volume),
            "theorem_holds": sp.simplify(flux - volume) == 0}


@operation("university", "Vector calculus", "verify_stokes_theorem(['-y', 'x', 'z'], radius=1)")
@time_limited(30)
def verify_stokes_theorem(field, radius=1):
    """
    Check Stokes' theorem on the upper hemisphere of radius R: the flux of
    curl F through the hemisphere equals the circulation of F around its
    boundary circle (radius R in the xy-plane, anticlockwise).

    Inputs:
        field (list[str]):     [P, Q, R] in x, y, z.
        radius (number | str): Hemisphere radius. Default 1.

    Returns:
        dict: {"circulation": {...}, "curl_flux": {...}, "theorem_holds": True}
    """
    sp = sympy()
    x, y, z, t, u, v = sp.symbols("x y z t u v")
    F = _field(field)
    if len(F) != 3:
        raise ToolboxError("The field needs 3 components.")
    Rr = sympy_number(radius, "radius")
    c = curl([str(f) for f in F])["curl"]
    curl_vec = [parse_expression(comp) for comp in c]
    surface = sp.Matrix([Rr * sp.sin(u) * sp.cos(v), Rr * sp.sin(u) * sp.sin(v), Rr * sp.cos(u)])
    normal = surface.diff(u).cross(surface.diff(v))
    sub = dict(zip((x, y, z), list(surface)))
    flux = sp.integrate(sp.simplify(sum(cv.subs(sub) * n for cv, n in zip(curl_vec, normal))), (u, 0, sp.pi / 2),
                        (v, 0, 2 * sp.pi))
    bx, by = Rr * sp.cos(t), Rr * sp.sin(t)
    bsub = {x: bx, y: by, z: 0}
    circulation = sp.integrate(F[0].subs(bsub) * sp.diff(bx, t) + F[1].subs(bsub) * sp.diff(by, t), (t, 0, 2 * sp.pi))
    flux, circulation = sp.simplify(flux), sp.simplify(circulation)
    return {"circulation": brief(circulation), "curl_flux": brief(flux),
            "theorem_holds": sp.simplify(flux - circulation) == 0}


@operation("university", "Series: Taylor and Maclaurin", "taylor_series('e^x sin(x)', 0, 6)")
@time_limited()
def taylor_series(expression, point=0, order=6, variable=None):
    """
    Taylor series of a function about a point (Maclaurin series when the point is 0).

    Inputs:
        expression (str):      f, e.g. "e^x sin(x)" or "log(1 + x)".
        point (number | str):  Centre a. Default 0.
        order (int):           Number of terms up to (x − a)^(order−1) (1 to 30). Default 6.
        variable (str | None): The variable. Default: the only one (or x).

    Returns:
        dict: {"series": "x + x^2 + x^3/3 - x^5/30 + O(x^6)", "polynomial": str,
               "coefficients": ["0", "1", "1", "1/3", "0", "-1/30"]}
    """
    sp = sympy()
    f = parse_expression(expression)
    var = pick_variable(f, variable) if (f.free_symbols or variable) else sp.Symbol("x")
    integer(order, "order", 1, 30)
    a = sympy_number(point, "point")
    series = sp.series(f, var, a, order)
    polynomial = series.removeO()
    shifted = sp.expand(polynomial.subs(var, var + a)) if a != 0 else sp.expand(polynomial)
    coefficients = [str(shifted.coeff(var, k)) for k in range(order)]
    return {"series": pretty(series), "polynomial": pretty(polynomial), "coefficients": coefficients}
