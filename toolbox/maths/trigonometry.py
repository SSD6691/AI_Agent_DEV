"""
toolbox/maths/trigonometry.py

Trigonometry (high school), with EXACT values where they exist
(sin 60° = √3/2, not 0.866...).

    Ratios       trig_ratios (all six, exact), ratios_from_one (given sin θ = 3/5 ...),
                 inverse_trig (principal values)
    Identities   verify_identity, simplify_trig, expand_trig_expression
    Equations    solve_trig_equation (solutions in an interval), general_solution
    Triangles    solve_triangle (SSS, SAS, ASA, AAS and the ambiguous SSA case,
                 using the sine and cosine rules)
    Heights and distances   elevation_problem, two_angle_height
    Graphs       trig_graph_info (amplitude, period, phase shift of y = A·f(Bx + C) + D)

Angles are in DEGREES unless a function says otherwise (most take unit=
"degrees" or "radians"). The quick numeric sin/cos/tan functions from the
original calculator are still available too.

Every public function is registered with @operation. All functions return
JSON-friendly values and raise ToolboxError on bad input.
"""

import math
import random

from ..errors import ToolboxError
from ._core import (brief, clean, integer, number, operation, parse_equation, parse_expression, pick_variable,
                    positive, pretty, set_to_text, sympy, sympy_number, text, time_limited)


_FUNCTIONS = ("sin", "cos", "tan", "cot", "sec", "csc")


def _angle(value, unit):
    """
    Turn an angle (number or text like "pi/6") into exact radians.

    Inputs:
        value (number | str): The angle.
        unit (str):           "degrees" or "radians".

    Returns:
        sympy.Expr: The angle in radians, exact.
    """
    sp = sympy()
    if unit not in ("degrees", "radians"):
        raise ToolboxError("'unit' must be 'degrees' or 'radians'.")
    angle = sympy_number(value, "angle")
    return angle * sp.pi / 180 if unit == "degrees" else angle


def _ratio_value(name, angle):
    """
    Exact value of one trig ratio, or None where it is undefined.

    Inputs:
        name (str):          "sin", "cos", "tan", "cot", "sec" or "csc".
        angle (sympy.Expr):  Angle in radians.

    Returns:
        sympy.Expr | None: The exact value, or None if undefined (e.g. tan 90°).
    """
    sp = sympy()
    s, c = sp.sin(angle), sp.cos(angle)
    s, c = sp.nsimplify(sp.simplify(s)), sp.nsimplify(sp.simplify(c))
    table = {"sin": (s, 1), "cos": (c, 1), "tan": (s, c), "cot": (c, s), "sec": (1, c), "csc": (1, s)}
    top, bottom = table[name]
    if sp.simplify(bottom) == 0:
        return None
    return sp.radsimp(sp.simplify(top / bottom))


@operation("high", "Trigonometry", "trig_ratios(60)")
def trig_ratios(angle, unit="degrees"):
    """
    All six trigonometric ratios of an angle, exact where possible.

    Inputs:
        angle (number | str): The angle, e.g. 60, 135, "pi/6".
        unit (str):           "degrees" (default) or "radians".

    Returns:
        dict: {"sin": {"exact": "sqrt(3)/2", "decimal": 0.866...}, "cos": {...},
               "tan": {...}, "cot": {...}, "sec": {...}, "csc": {...}}
               Undefined ratios (e.g. tan 90°) are given as "undefined".
    """
    rad = _angle(angle, unit)
    result = {}
    for name in _FUNCTIONS:
        value = _ratio_value(name, rad)
        result[name] = brief(value) if value is not None else "undefined"
    return result


@operation("high", "Trigonometry", "ratios_from_one('sin', '3/5', quadrant=2)")
def ratios_from_one(ratio, value, quadrant=1):
    """
    Given one trig ratio and the quadrant, find all the others, e.g.
    sin θ = 3/5 in quadrant II gives cos θ = −4/5, tan θ = −3/4.

    Inputs:
        ratio (str):          "sin", "cos", "tan", "cot", "sec" or "csc".
        value (number | str): Its value, e.g. "3/5".
        quadrant (int):       1, 2, 3 or 4 (decides the signs). Default 1.

    Returns:
        dict: {"sin": {...}, "cos": {...}, "tan": {...}, "cot": {...},
               "sec": {...}, "csc": {...}, "angle_degrees": 143.13...}
    """
    sp = sympy()
    name = text(ratio, "ratio").lower().replace("cosec", "csc")
    if name not in _FUNCTIONS:
        raise ToolboxError(f"'ratio' must be one of {', '.join(_FUNCTIONS)}.")
    integer(quadrant, "quadrant", 1, 4)
    v = sympy_number(value, "value")
    sign_sin = 1 if quadrant in (1, 2) else -1
    sign_cos = 1 if quadrant in (1, 4) else -1
    if name in ("sin", "csc"):
        s = v if name == "sin" else 1 / v
        if abs(s) > 1 or (s != 0 and sp.sign(s) != sign_sin):
            raise ToolboxError("That sine value is impossible in that quadrant.")
        c = sign_cos * sp.sqrt(1 - s ** 2)
    elif name in ("cos", "sec"):
        c = v if name == "cos" else 1 / v
        if abs(c) > 1 or (c != 0 and sp.sign(c) != sign_cos):
            raise ToolboxError("That cosine value is impossible in that quadrant.")
        s = sign_sin * sp.sqrt(1 - c ** 2)
    else:
        t = v if name == "tan" else 1 / v
        if t != 0 and sp.sign(t) != sign_sin * sign_cos:
            raise ToolboxError("That tangent value has the wrong sign for that quadrant.")
        c = sign_cos / sp.sqrt(1 + t ** 2)
        s = t * c
    s, c = sp.radsimp(sp.simplify(s)), sp.radsimp(sp.simplify(c))
    values = {"sin": s, "cos": c, "tan": s / c if c != 0 else None, "cot": c / s if s != 0 else None,
              "sec": 1 / c if c != 0 else None, "csc": 1 / s if s != 0 else None}
    result = {k: brief(sp.radsimp(sp.simplify(val))) if val is not None else "undefined" for k, val in values.items()}
    result["angle_degrees"] = clean(math.degrees(math.atan2(float(s), float(c))) % 360, 6)
    return result


@operation("high", "Trigonometry", "inverse_trig('asin', '1/2')")
def inverse_trig(function, value, unit="degrees"):
    """
    Principal value of an inverse trigonometric function, exact where possible.

    Principal ranges: asin [−90°, 90°], acos [0°, 180°], atan (−90°, 90°),
    acot (0°, 180°), asec [0°, 180°] except 90°, acsc [−90°, 90°] except 0°.

    Inputs:
        function (str):       "asin", "acos", "atan", "acot", "asec" or "acsc"
                              ("arcsin" etc. also accepted).
        value (number | str): The ratio value, e.g. "1/2" or "sqrt(3)/2".
        unit (str):           "degrees" (default) or "radians" for the answer.

    Returns:
        dict: {"exact": "30" (or "pi/6" in radians), "decimal": 30.0, "principal_range": str}
    """
    sp = sympy()
    name = text(function, "function").lower().replace("arc", "a").replace("cosec", "csc")
    funcs = {"asin": (sp.asin, "[-90°, 90°]", (-1, 1)), "acos": (sp.acos, "[0°, 180°]", (-1, 1)),
             "atan": (sp.atan, "(-90°, 90°)", None), "acot": (sp.acot, "(0°, 180°)", None),
             "asec": (sp.asec, "[0°, 180°], not 90°", "outside"), "acsc": (sp.acsc, "[-90°, 90°], not 0°", "outside")}
    if name not in funcs:
        raise ToolboxError(f"'function' must be one of {', '.join(funcs)}.")
    if unit not in ("degrees", "radians"):
        raise ToolboxError("'unit' must be 'degrees' or 'radians'.")
    v = sympy_number(value, "value")
    func, principal, allowed = funcs[name]
    if allowed == (-1, 1) and not -1 <= v <= 1:
        raise ToolboxError(f"{name} is only defined for values from -1 to 1.")
    if allowed == "outside" and -1 < v < 1:
        raise ToolboxError(f"{name} is only defined for values ≤ -1 or ≥ 1.")
    result = sp.simplify(func(v))
    if name == "acot" and result.is_negative:
        result += sp.pi  # principal value of acot is in (0, pi)
    if unit == "degrees":
        result = sp.simplify(result * 180 / sp.pi)
    return {**brief(result), "principal_range": principal}


@operation("high", "Trigonometric identities", "verify_identity('sin(x)^2/(1 - cos(x))', '1 + cos(x)')")
@time_limited()
def verify_identity(lhs, rhs):
    """
    Check whether a trigonometric (or any) identity is true for all values.

    It first tries to show lhs − rhs simplifies to 0, then also tests 20
    random values (a quick check that catches false identities).

    Inputs:
        lhs (str): Left side, e.g. "sin(x)^2/(1 - cos(x))".
        rhs (str): Right side, e.g. "1 + cos(x)".

    Returns:
        dict: {"is_identity": True, "proved_symbolically": True,
               "numeric_check_passed": True, "difference_simplifies_to": "0"}
    """
    sp = sympy()
    left, right = parse_expression(lhs), parse_expression(rhs)
    difference = sp.simplify(sp.trigsimp(left - right))
    proved = difference == 0
    variables = sorted((left - right).free_symbols, key=lambda s: s.name)
    generator = random.Random(12345)
    numeric_ok = True
    for _ in range(20):
        point = {v: generator.uniform(0.1, 1.4) for v in variables}
        try:
            a, b = complex(left.evalf(subs=point)), complex(right.evalf(subs=point))
        except (TypeError, ValueError):
            continue
        if abs(a - b) > 1e-8 * max(1, abs(a)):
            numeric_ok = False
            break
    return {"is_identity": bool(proved or numeric_ok), "proved_symbolically": bool(proved),
            "numeric_check_passed": numeric_ok, "difference_simplifies_to": str(difference)}


@operation("high", "Trigonometric identities", "simplify_trig('sin(x)^4 - cos(x)^4')")
@time_limited()
def simplify_trig(expression):
    """
    Simplify a trigonometric expression.

    Inputs:
        expression (str): e.g. "sin(x)^4 - cos(x)^4" or "tan(x)*cos(x)".

    Returns:
        dict: {"simplified": "-cos(2*x)"}
    """
    sp = sympy()
    return {"simplified": str(sp.trigsimp(sp.simplify(parse_expression(expression))))}


@operation("high", "Trigonometric identities", "expand_trig_expression('sin(2x) + cos(a + b)')")
def expand_trig_expression(expression):
    """
    Expand multiple-angle and compound-angle formulas, e.g.
    sin(2x) = 2 sin x cos x, cos(a + b) = cos a cos b − sin a sin b.

    Inputs:
        expression (str): e.g. "sin(2x) + cos(a + b)".

    Returns:
        dict: {"expanded": "2*sin(x)*cos(x) - sin(a)*sin(b) + cos(a)*cos(b)"}
    """
    return {"expanded": str(sympy().expand_trig(parse_expression(expression)))}


@operation("high", "Trigonometric equations", "solve_trig_equation('2sin(x) = 1', 0, 360)")
@time_limited()
def solve_trig_equation(equation, start=0, end=360, unit="degrees", variable=None):
    """
    Solve a trigonometric equation within an interval.

    With unit="degrees" the variable in the equation is treated as an angle
    in degrees, so "2sin(x) = 1" on [0, 360] gives 30 and 150.

    Inputs:
        equation (str):          e.g. "2sin(x) = 1", "cos(2x) = cos(x)", "tan(x)^2 = 3".
        start (number | str):    Start of the interval. Default 0.
        end (number | str):      End of the interval. Default 360.
        unit (str):              "degrees" (default) or "radians" (use e.g. end="2pi").
        variable (str | None):   The variable. Default: the only one (or x).

    Returns:
        dict: {"solutions": [{"exact": "30", "decimal": 30.0}, ...], "count": 2,
               "interval": "[0, 360]", "unit": "degrees"}
    """
    sp = sympy()
    lhs, rhs = parse_equation(equation)
    var = pick_variable(sp.Tuple(lhs, rhs), variable)
    t = sp.Symbol(var.name, real=True)
    low, high = sympy_number(start, "start"), sympy_number(end, "end")
    if not low < high:
        raise ToolboxError("'start' must be less than 'end'.")
    if unit not in ("degrees", "radians"):
        raise ToolboxError("'unit' must be 'degrees' or 'radians'.")
    scale = sp.pi / 180 if unit == "degrees" else 1
    equation_t = sp.Eq(lhs.subs(var, t * scale), rhs.subs(var, t * scale))
    solutions = sp.solveset(equation_t, t, domain=sp.Interval(low, high))
    if not isinstance(solutions, sp.FiniteSet):
        return {"solutions": None, "count": "infinite or not found", "solution_set": set_to_text(solutions),
                "interval": f"[{low}, {high}]", "unit": unit}
    ordered = sorted(solutions, key=lambda v: float(v))
    return {"solutions": [brief(sp.nsimplify(s)) for s in ordered], "count": len(ordered),
            "interval": f"[{low}, {high}]", "unit": unit}


@operation("high", "Trigonometric equations", "general_solution('sin', '1/2')")
def general_solution(ratio, value):
    """
    General solution of sin θ = k, cos θ = k or tan θ = k (all solutions,
    n being any integer).

    Inputs:
        ratio (str):          "sin", "cos" or "tan".
        value (number | str): k, e.g. "1/2" or "sqrt(3)".

    Returns:
        dict: {"principal_value": "pi/6", "general_solution_radians":
               "θ = nπ + (-1)^n·(pi/6)", "general_solution_degrees":
               "θ = 180°·n + (-1)^n·30°"}
    """
    sp = sympy()
    name = text(ratio, "ratio").lower()
    k = sympy_number(value, "value")
    if name in ("sin", "cos") and not -1 <= k <= 1:
        raise ToolboxError(f"{name} θ = {k} has no solution (|k| must be at most 1).")
    if name == "sin":
        alpha = sp.asin(k)
        rad, deg = "θ = nπ + (-1)^n·({a})", "θ = 180°·n + (-1)^n·{d}°"
    elif name == "cos":
        alpha = sp.acos(k)
        rad, deg = "θ = 2nπ ± {a}", "θ = 360°·n ± {d}°"
    elif name == "tan":
        alpha = sp.atan(k)
        rad, deg = "θ = nπ + {a}", "θ = 180°·n + {d}°"
    else:
        raise ToolboxError("'ratio' must be 'sin', 'cos' or 'tan'.")
    alpha = sp.simplify(alpha)
    degrees = sp.simplify(alpha * 180 / sp.pi)
    return {"principal_value": str(alpha), "general_solution_radians": rad.format(a=alpha),
            "general_solution_degrees": deg.format(d=degrees), "n": "any integer"}


# ---------------------------------------------------------------------------
# Solving triangles
# ---------------------------------------------------------------------------

def _triangle_result(a, b, c, A, B, C):
    """
    Package a solved triangle (sides and angles in degrees) with its area
    and perimeter.

    Inputs:
        a, b, c (float): Sides.
        A, B, C (float): Opposite angles in degrees.

    Returns:
        dict: {"a", "b", "c", "A", "B", "C", "area", "perimeter"}
    """
    area = 0.5 * a * b * math.sin(math.radians(C))
    return {"a": clean(a, 6), "b": clean(b, 6), "c": clean(c, 6), "A": clean(A, 6), "B": clean(B, 6),
            "C": clean(C, 6), "area": clean(area, 6), "perimeter": clean(a + b + c, 6)}


def _cosine_angle(opposite, side1, side2):
    """
    Angle opposite a side from three sides (cosine rule).

    Inputs:
        opposite (float):     Side opposite the angle.
        side1, side2 (float): The other two sides.

    Returns:
        float: The angle in degrees.
    """
    value = (side1 ** 2 + side2 ** 2 - opposite ** 2) / (2 * side1 * side2)
    return math.degrees(math.acos(max(-1.0, min(1.0, value))))


@operation("high", "Trigonometry: solving triangles", "solve_triangle(a=7, b=9, C=60)")
def solve_triangle(a=None, b=None, c=None, A=None, B=None, C=None):
    """
    Solve a triangle: find all sides and angles from any three facts that
    fix it, using the sine rule (a/sin A = b/sin B = c/sin C) and the cosine
    rule (c² = a² + b² − 2ab·cos C). Side a is opposite angle A, and so on.

    Supported cases: SSS, SAS, ASA, AAS and SSA (the "ambiguous case",
    which can have 0, 1 or 2 triangles).

    Inputs:
        a, b, c (number | None): Side lengths.
        A, B, C (number | None): Angles in degrees.
        Give exactly three values including at least one side.

    Returns:
        dict: {"case": "SAS", "rule_used": str, "solutions": [{"a", "b", "c",
               "A", "B", "C", "area", "perimeter"}, ...], "count": 1}
    """
    sides = {"a": a, "b": b, "c": c}
    angles = {"A": A, "B": B, "C": C}
    given_sides = {k: positive(v, k) for k, v in sides.items() if v is not None}
    given_angles = {k: positive(v, k) for k, v in angles.items() if v is not None}
    if len(given_sides) + len(given_angles) != 3 or not given_sides:
        raise ToolboxError("Give exactly three values (sides a, b, c and angles A, B, C), including at least one side.")
    if sum(given_angles.values()) >= 180:
        raise ToolboxError("The angles of a triangle must add up to less than 180°.")
    pair = {"a": "A", "b": "B", "c": "C"}
    rad = math.radians

    if len(given_sides) == 3:  # SSS
        x, y, z = a, b, c
        if x + y <= z or x + z <= y or y + z <= x:
            raise ToolboxError("These sides cannot form a triangle.")
        AA, BB = _cosine_angle(x, y, z), _cosine_angle(y, x, z)
        return {"case": "SSS", "rule_used": "cosine rule", "count": 1,
                "solutions": [_triangle_result(x, y, z, AA, BB, 180 - AA - BB)]}

    if len(given_angles) >= 2:  # ASA / AAS: the third angle is known, then the sine rule
        known = dict(given_angles)
        missing = next(k for k in angles if k not in known)
        known[missing] = 180 - sum(known.values())
        side_name, side = next(iter(given_sides.items()))
        ratio = side / math.sin(rad(known[pair[side_name]]))
        s = {k: ratio * math.sin(rad(known[pair[k]])) for k in sides}
        return {"case": "ASA/AAS", "rule_used": "angle sum + sine rule", "count": 1,
                "solutions": [_triangle_result(s["a"], s["b"], s["c"], known["A"], known["B"], known["C"])]}

    angle_name, angle_value = next(iter(given_angles.items()))
    opposite_side = angle_name.lower()
    if opposite_side not in given_sides:  # SAS: the angle is between the two sides
        s1, s2 = (given_sides[k] for k in sorted(given_sides))
        third = math.sqrt(s1 ** 2 + s2 ** 2 - 2 * s1 * s2 * math.cos(rad(angle_value)))
        full = dict(given_sides)
        full[opposite_side] = third
        AA = _cosine_angle(full["a"], full["b"], full["c"])
        BB = _cosine_angle(full["b"], full["a"], full["c"])
        return {"case": "SAS", "rule_used": "cosine rule, then cosine rule for the angles", "count": 1,
                "solutions": [_triangle_result(full["a"], full["b"], full["c"], AA, BB, 180 - AA - BB)]}

    # SSA (ambiguous case): angle, its opposite side, and one other side
    other_side = next(k for k in given_sides if k != opposite_side)
    known_side, other = given_sides[opposite_side], given_sides[other_side]
    sine_other = other * math.sin(rad(angle_value)) / known_side
    solutions = []
    if sine_other <= 1 + 1e-12:
        base = math.degrees(math.asin(min(1.0, sine_other)))
        for candidate in sorted({round(base, 10), round(180 - base, 10)}):
            third_angle = 180 - angle_value - candidate
            if third_angle > 1e-9:
                found = {angle_name: angle_value, pair[other_side]: candidate}
                last_angle = next(k for k in angles if k not in found)
                found[last_angle] = third_angle
                ratio = known_side / math.sin(rad(angle_value))
                s = {k: ratio * math.sin(rad(found[pair[k]])) for k in sides}
                solutions.append(_triangle_result(s["a"], s["b"], s["c"], found["A"], found["B"], found["C"]))
    return {"case": "SSA (ambiguous case)", "rule_used": "sine rule", "count": len(solutions),
            "solutions": solutions,
            "note": {0: "No triangle fits these measurements.", 1: "Exactly one triangle fits.",
                     2: "Two different triangles fit these measurements."}[len(solutions)]}


# ---------------------------------------------------------------------------
# Heights and distances
# ---------------------------------------------------------------------------

@operation("high", "Heights and distances", "elevation_problem(angle=30, distance=50)")
def elevation_problem(angle, distance=None, height=None, line_of_sight=None):
    """
    Angle of elevation/depression problems with one right triangle:
    tan(angle) = height / distance. Give the angle and ONE of the lengths.

    Inputs:
        angle (number):                  Angle of elevation (or depression) in degrees (0-90).
        distance (number | None):        Horizontal distance.
        height (number | None):          Vertical height.
        line_of_sight (number | None):   Slant distance (hypotenuse).

    Returns:
        dict: {"distance", "height", "line_of_sight", "working": str}
    """
    if not 0 < number(angle, "angle") < 90:
        raise ToolboxError("'angle' must be between 0 and 90 degrees.")
    given = {k: v for k, v in (("distance", distance), ("height", height), ("line_of_sight", line_of_sight))
             if v is not None}
    if len(given) != 1:
        raise ToolboxError("Give the angle and exactly one of distance, height or line_of_sight.")
    t = math.radians(angle)
    key, value = next(iter(given.items()))
    positive(value, key)
    if key == "distance":
        d, h = value, value * math.tan(t)
        working = f"height = distance × tan {angle}°"
    elif key == "height":
        d, h = value / math.tan(t), value
        working = f"distance = height ÷ tan {angle}°"
    else:
        d, h = value * math.cos(t), value * math.sin(t)
        working = f"height = line_of_sight × sin {angle}°, distance = line_of_sight × cos {angle}°"
    return {"distance": clean(d, 6), "height": clean(h, 6), "line_of_sight": clean(math.hypot(d, h), 6),
            "working": working}


@operation("high", "Heights and distances", "two_angle_height(30, 60, 40)")
def two_angle_height(angle_far, angle_near, distance_between):
    """
    Classic problem: from two points in line with a tower, the angles of
    elevation to the top are angle_far (further point) and angle_near
    (nearer point). Find the height and the distances.

    h = d·tan(α)·tan(β) / (tan(β) − tan(α)), α = angle_far, β = angle_near.

    Inputs:
        angle_far (number):        Angle from the further point (degrees).
        angle_near (number):       Angle from the nearer point (degrees, larger).
        distance_between (number): Distance between the two points.

    Returns:
        dict: {"height": 34.641016, "distance_from_near_point": 20.0,
               "distance_from_far_point": 60.0}
    """
    for name, v in (("angle_far", angle_far), ("angle_near", angle_near)):
        if not 0 < number(v, name) < 90:
            raise ToolboxError(f"'{name}' must be between 0 and 90 degrees.")
    positive(distance_between, "distance_between")
    if angle_near <= angle_far:
        raise ToolboxError("The angle from the nearer point must be larger than from the further point.")
    ta, tb = math.tan(math.radians(angle_far)), math.tan(math.radians(angle_near))
    h = distance_between * ta * tb / (tb - ta)
    return {"height": clean(h, 6), "distance_from_near_point": clean(h / tb, 6),
            "distance_from_far_point": clean(h / ta, 6)}


@operation("high", "Trigonometry", "trig_graph_info('sin', amplitude=3, b=2, c='pi/2', d=1)")
def trig_graph_info(function, amplitude=1, b=1, c=0, d=0):
    """
    Features of the graph y = A·f(Bx + C) + D for f = sin, cos or tan.

    Inputs:
        function (str):           "sin", "cos" or "tan".
        amplitude (number | str): A (default 1).
        b (number | str):         B (not zero, default 1).
        c (number | str):         C, in radians (default 0).
        d (number | str):         D, the vertical shift (default 0).

    Returns:
        dict: {"amplitude", "period", "phase_shift", "vertical_shift", "range",
               "equation"}
    """
    sp = sympy()
    name = text(function, "function").lower()
    if name not in ("sin", "cos", "tan"):
        raise ToolboxError("'function' must be 'sin', 'cos' or 'tan'.")
    A, B, C, D = (sympy_number(v, n) for v, n in ((amplitude, "amplitude"), (b, "b"), (c, "c"), (d, "d")))
    if B == 0:
        raise ToolboxError("'b' cannot be zero.")
    period = sp.pi / abs(B) if name == "tan" else 2 * sp.pi / abs(B)
    x = sp.Symbol("x")
    func = {"sin": sp.sin, "cos": sp.cos, "tan": sp.tan}[name]
    value_range = "all real numbers" if name == "tan" else f"[{D - abs(A)}, {D + abs(A)}]"
    return {"amplitude": "none (tan has no amplitude)" if name == "tan" else str(abs(A)),
            "period": str(period), "period_degrees": str(sp.simplify(period * 180 / sp.pi)),
            "phase_shift": str(sp.simplify(-C / B)), "vertical_shift": str(D), "range": value_range,
            "equation": "y = " + pretty(A * func(B * x + C) + D)}
