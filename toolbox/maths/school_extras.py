"""
toolbox/maths/school_extras.py

School topics from the study roadmap that the maths library did not cover yet (primary, middle and high
school):

    Primary      estimate (rounding before calculating), day_of_week, days_between_dates, is_leap_year,
                 month_calendar
    Middle       transform_points (reflect, rotate, translate, enlarge), tessellation_check (which regular
                 polygons tile the plane, alone or meeting at a vertex)
    High         factor_theorem, parametric_curve (points and the Cartesian equation), locus_equation
                 (perpendicular bisector, circle, Apollonius circle, parabola from focus and directrix),
                 polar_area (area enclosed by r = f(θ))

Every public function is registered with @operation; all return JSON-friendly values and raise ToolboxError on
bad input.
"""

import calendar
import datetime
import math
from fractions import Fraction
from itertools import combinations_with_replacement

from ..errors import ToolboxError
from ._core import clean, integer, number, operation, parse_expression, sympy, text

DATE_FORMAT_HELP = "Give dates as YYYY-MM-DD, e.g. 2026-12-22."


def _date(value, name="date"):
    """
    Read a date.

    Inputs:
        value (str | datetime.date): "YYYY-MM-DD" or a date.
        name (str):                  The input's name (for errors).

    Returns:
        datetime.date: The date.

    Raises:
        ToolboxError: For anything that is not a real date.
    """
    if isinstance(value, datetime.date):
        return value
    try:
        return datetime.date.fromisoformat(text(value, name))
    except ValueError as error:
        raise ToolboxError(f"'{name}' is not a valid date ({error}). {DATE_FORMAT_HELP}") from None


# ---------------------------------------------------------------------------
# Primary
# ---------------------------------------------------------------------------
@operation("primary", "Estimation", "estimate([487, 312, 96], operation='add', nearest=100)")
def estimate(numbers, operation="add", nearest=10):
    """
    Estimate a calculation by first rounding every number, and compare with the exact answer.

    Inputs:
        numbers (list[float]): The numbers (2 or more).
        operation (str):       "add", "subtract" (first minus the rest), "multiply" or "divide" (first by the rest).
        nearest (float):       Round each number to the nearest this (10, 100, 1000, 0.1 ...).

    Returns:
        dict: {"rounded", "estimate", "exact", "difference"}.

    Raises:
        ToolboxError: For fewer than 2 numbers, an unknown operation, or division by zero.
    """
    if not isinstance(numbers, (list, tuple)) or len(numbers) < 2:
        raise ToolboxError("Give at least two numbers to estimate with.")
    values = [number(v, "numbers") for v in numbers]
    step = number(nearest, "nearest")
    if step <= 0:
        raise ToolboxError("'nearest' must be greater than 0.")
    rounded = [clean(round(v / step) * step) for v in values]

    def apply(items):
        """Do the operation. Inputs: list of numbers. Returns: the result."""
        result = items[0]
        for item in items[1:]:
            if operation == "add":
                result += item
            elif operation == "subtract":
                result -= item
            elif operation == "multiply":
                result *= item
            elif operation == "divide":
                if item == 0:
                    raise ToolboxError("Cannot divide by zero (a rounded number became 0 - round to a smaller 'nearest').")
                result /= item
            else:
                raise ToolboxError("operation must be add, subtract, multiply or divide.")
        return result

    estimate_value, exact = apply(rounded), apply(values)
    return {"rounded": rounded, "estimate": clean(estimate_value), "exact": clean(exact),
            "difference": clean(abs(exact - estimate_value))}


@operation("primary", "Calendar", "day_of_week('2026-12-22')")
def day_of_week(date):
    """
    The day of the week of a date.

    Inputs:
        date (str): "YYYY-MM-DD".

    Returns:
        dict: {"date", "day", "day_number" (Monday = 1), "day_of_year"}.
    """
    d = _date(date)
    return {"date": d.isoformat(), "day": calendar.day_name[d.weekday()], "day_number": d.isoweekday(),
            "day_of_year": d.timetuple().tm_yday}


@operation("primary", "Calendar", "days_between_dates('2026-01-26', '2026-08-15')")
def days_between_dates(start, end, include_end=False):
    """
    The number of days (and whole weeks) from one date to another.

    Inputs:
        start (str):        "YYYY-MM-DD".
        end (str):          "YYYY-MM-DD".
        include_end (bool): Count the last day too (for "from ... to ... inclusive").

    Returns:
        dict: {"days", "weeks", "extra_days"} (negative when end is before start).
    """
    days = (_date(end, "end") - _date(start, "start")).days + (1 if include_end else 0)
    weeks, extra = divmod(abs(days), 7)
    return {"days": days, "weeks": weeks if days >= 0 else -weeks, "extra_days": extra}


@operation("primary", "Calendar", "is_leap_year(2028)")
def is_leap_year(year):
    """
    Whether a year is a leap year (divisible by 4, except century years not divisible by 400).

    Inputs:
        year (int): The year.

    Returns:
        dict: {"year", "leap", "days", "reason"}.
    """
    y = integer(year, "year", minimum=1)
    leap = calendar.isleap(y)
    reason = ("divisible by 400" if y % 400 == 0 else "a century year not divisible by 400" if y % 100 == 0
              else "divisible by 4" if y % 4 == 0 else "not divisible by 4")
    return {"year": y, "leap": leap, "days": 366 if leap else 365, "reason": reason}


@operation("primary", "Calendar", "month_calendar(2026, 12)")
def month_calendar(year, month):
    """
    A month's calendar as weeks (Monday first).

    Inputs:
        year (int):  The year.
        month (int): 1-12.

    Returns:
        dict: {"month", "weeks": [[day or 0 for each weekday]], "days", "text"}.
    """
    y, m = integer(year, "year", minimum=1, maximum=9999), integer(month, "month", minimum=1, maximum=12)
    weeks = calendar.monthcalendar(y, m)
    return {"month": f"{calendar.month_name[m]} {y}", "weeks": weeks, "days": calendar.monthrange(y, m)[1],
            "text": calendar.month(y, m)}


# ---------------------------------------------------------------------------
# Middle
# ---------------------------------------------------------------------------
def _point(value, name="point"):
    """
    Read a point (x, y).

    Inputs:
        value (list | tuple): Two numbers.
        name (str):           The input's name.

    Returns:
        tuple[float, float]: The point.

    Raises:
        ToolboxError: For anything else.
    """
    if not isinstance(value, (list, tuple)) or len(value) != 2:
        raise ToolboxError(f"'{name}' must be a point [x, y].")
    return number(value[0], name), number(value[1], name)


@operation("middle", "Transformations", "transform_points([[1, 2], [3, 2], [3, 5]], 'rotate', angle=90)")
def transform_points(points, kind, axis="x", angle=90, centre=(0, 0), vector=(0, 0), factor=2):
    """
    Reflect, rotate, translate or enlarge a shape given by its corner points.

    Inputs:
        points (list[[x, y]]): The points (1 or more).
        kind (str):            "reflect", "rotate", "translate" or "enlarge".
        axis (str):            For reflect: "x" (the x-axis), "y", "y=x", "y=-x" or "origin".
        angle (float):         For rotate: degrees, anticlockwise (90, 180, 270 or any angle).
        centre ([x, y]):       For rotate and enlarge: the centre.
        vector ([dx, dy]):     For translate: the move.
        factor (float):        For enlarge: the scale factor (negative turns the shape through the centre).

    Returns:
        dict: {"kind", "image": [[x, y]], "rule"}.

    Raises:
        ToolboxError: For an unknown kind or axis.
    """
    pts = [_point(p, "points") for p in (points or [])]
    if not pts:
        raise ToolboxError("Give at least one point.")
    cx, cy = _point(centre, "centre")
    if kind == "reflect":
        rules = {"x": (lambda x, y: (x, -y), "(x, y) → (x, −y)"), "y": (lambda x, y: (-x, y), "(x, y) → (−x, y)"),
                 "y=x": (lambda x, y: (y, x), "(x, y) → (y, x)"), "y=-x": (lambda x, y: (-y, -x), "(x, y) → (−y, −x)"),
                 "origin": (lambda x, y: (-x, -y), "(x, y) → (−x, −y)")}
        if axis not in rules:
            raise ToolboxError("axis must be x, y, y=x, y=-x or origin.")
        move, rule = rules[axis]
        image = [move(x, y) for x, y in pts]
    elif kind == "rotate":
        a = math.radians(number(angle, "angle"))
        cos, sin = math.cos(a), math.sin(a)
        image = [(cx + (x - cx) * cos - (y - cy) * sin, cy + (x - cx) * sin + (y - cy) * cos) for x, y in pts]
        rule = f"rotate {clean(number(angle, 'angle'))}° anticlockwise about ({clean(cx)}, {clean(cy)})"
    elif kind == "translate":
        dx, dy = _point(vector, "vector")
        image = [(x + dx, y + dy) for x, y in pts]
        rule = f"(x, y) → (x + {clean(dx)}, y + {clean(dy)})"
    elif kind == "enlarge":
        k = number(factor, "factor")
        image = [(cx + k * (x - cx), cy + k * (y - cy)) for x, y in pts]
        rule = f"enlarge by {clean(k)} about ({clean(cx)}, {clean(cy)})"
    else:
        raise ToolboxError("kind must be reflect, rotate, translate or enlarge.")
    return {"kind": kind, "image": [[clean(round(x, 10)), clean(round(y, 10))] for x, y in image], "rule": rule}


@operation("middle", "Tessellations", "tessellation_check([3, 3, 3, 4, 4])")
def tessellation_check(polygons):
    """
    Whether regular polygons can meet at one vertex without gaps (their interior angles must add to 360°), and
    which single regular polygons tile the plane on their own.

    Inputs:
        polygons (int | list[int]): One number of sides (does it tile alone?) or the polygons meeting at a vertex.

    Returns:
        dict: {"interior_angles", "angle_sum", "fits", "note"}.
    """
    items = polygons if isinstance(polygons, (list, tuple)) else [polygons]
    sides = [integer(n, "polygons", minimum=3, maximum=1000) for n in items]
    angles = [Fraction(180 * (n - 2), n) for n in sides]
    if len(sides) == 1:
        n = sides[0]
        fits = 360 % angles[0] == 0
        note = (f"{int(360 / angles[0])} meet at each vertex" if fits else
                "this regular polygon cannot tile the plane on its own (only triangles, squares and hexagons can)")
        return {"interior_angles": [float(angles[0])], "angle_sum": float(angles[0]), "fits": fits, "note": note}
    total = sum(angles)
    fits = total == 360
    note = "they fit exactly around a vertex" if fits else f"the angles add to {float(total):g}°, not 360°"
    return {"interior_angles": [clean(float(a)) for a in angles], "angle_sum": clean(float(total)), "fits": fits,
            "note": note}


# ---------------------------------------------------------------------------
# High school
# ---------------------------------------------------------------------------
@operation("high", "Polynomials", "factor_theorem('x^3 - 6x^2 + 11x - 6', 2)")
def factor_theorem(polynomial, value):
    """
    The factor theorem: (x - a) is a factor of p(x) exactly when p(a) = 0; when it is, the other factor too.

    Inputs:
        polynomial (str): A polynomial in x.
        value (float):    a.

    Returns:
        dict: {"p(a)", "is_factor", "factor", "quotient"}.
    """
    sp = sympy()
    x = sp.Symbol("x")
    expr = parse_expression(polynomial)
    if expr.free_symbols - {x}:
        raise ToolboxError("Use x as the only variable.")
    a = sp.nsimplify(number(value, "value"))
    remainder = sp.simplify(expr.subs(x, a))
    is_factor = remainder == 0
    quotient = sp.div(sp.Poly(expr, x), sp.Poly(x - a, x))[0].as_expr() if is_factor else None
    return {"p(a)": str(remainder), "is_factor": bool(is_factor), "factor": f"x - {a}" if a >= 0 else f"x + {-a}",
            "quotient": str(sp.expand(quotient)) if quotient is not None else None}


def _tidy_polynomial(sp, expr, variables):
    """
    Drop a common factor and make the leading coefficient positive (8x + 4y - 20 -> 2x + y - 5).

    Inputs:
        sp (module):        sympy.
        expr (Expr):        A polynomial expression.
        variables (tuple):  Its variables.

    Returns:
        Expr: The tidied polynomial (unchanged when it is not a polynomial).
    """
    try:
        poly = sp.Poly(expr, *variables).primitive()[1]
        return (-poly if poly.LC() < 0 else poly).as_expr()
    except Exception:                                  # not a polynomial: leave it
        return expr


def _implicit(sp, fx, fy, t, x, y):
    """
    The implicit equation of a parametric curve (all branches), by eliminating t with a Gröbner basis. sin(t)
    and cos(t) are treated as unknowns S and C with S² + C² = 1.

    Inputs:
        sp (module):  sympy.
        fx, fy (Expr): x(t) and y(t).
        t, x, y (Symbol): The symbols.

    Returns:
        str | None: "x**2 + y**2 - 1 = 0" or None when the elimination does not work.
    """
    try:
        S, C = sp.symbols("S C")
        gx = fx.subs({sp.sin(t): S, sp.cos(t): C})
        gy = fy.subs({sp.sin(t): S, sp.cos(t): C})
        equations, eliminate = [x - gx, y - gy], [t]
        if {S, C} & (gx.free_symbols | gy.free_symbols):
            if t in gx.free_symbols | gy.free_symbols:
                return None                            # mixed t and sin(t): not a polynomial system
            equations.append(S ** 2 + C ** 2 - 1)
            eliminate = [S, C]
        if not all(sp.expand(e).is_polynomial(*eliminate, x, y) for e in equations):
            return None
        basis = sp.groebner(equations, *eliminate, x, y, order="lex")
        free = [g for g in basis.exprs if not (set(eliminate) & g.free_symbols)]
        if not free:
            return None
        return f"{sp.sstr(_tidy_polynomial(sp, min(free, key=sp.count_ops), (x, y)))} = 0"
    except Exception:                                  # elimination is a bonus
        return None


@operation("high", "Parametric and polar curves", "parametric_curve('t^2', '2t', points=5)")
def parametric_curve(x_of_t, y_of_t, t_start=-2, t_end=2, points=9):
    """
    Points of a parametric curve x = f(t), y = g(t), and its Cartesian equation when t can be eliminated.

    Inputs:
        x_of_t (str):     x as an expression in t.
        y_of_t (str):     y as an expression in t.
        t_start (float):  First t.
        t_end (float):    Last t.
        points (int):     How many points (2-200).

    Returns:
        dict: {"points": [[t, x, y]], "cartesian": "y^2 = 4*x" or None}.
    """
    sp = sympy()
    t, x, y = sp.symbols("t x y")
    fx, fy = parse_expression(x_of_t), parse_expression(y_of_t)
    if (fx.free_symbols | fy.free_symbols) - {t}:
        raise ToolboxError("Use t as the only variable.")
    n = integer(points, "points", minimum=2, maximum=200)
    a, b = number(t_start, "t_start"), number(t_end, "t_end")
    rows = []
    for i in range(n):
        tv = a + (b - a) * i / (n - 1)
        try:
            rows.append([clean(tv), clean(float(fx.subs(t, tv))), clean(float(fy.subs(t, tv)))])
        except (TypeError, ValueError):                # undefined at this t
            continue
    cartesian = _implicit(sp, fx, fy, t, x, y)
    try:                                               # else: solve x = f(t) for t, put it into y (or the reverse)
        options = []
        for solved, known, unknown, other in ((fx, x, y, fy), (fy, y, x, fx)):
            solutions = sp.solve(sp.Eq(known, solved), t)
            if solutions:                              # one solution for t keeps the whole curve (no lost branch)
                options.append((len(solutions), f"{unknown} = {sp.sstr(sp.simplify(other.subs(t, solutions[0])))}"))
        if options and cartesian is None:
            cartesian = min(options)[1]
    except Exception:                                  # elimination is a bonus
        cartesian = None
    return {"points": rows, "cartesian": cartesian}


@operation("high", "Loci", "locus_equation('bisector', a=[0, 0], b=[4, 2])")
def locus_equation(kind, a=None, b=None, distance=None, ratio=None, directrix=None):
    """
    The equation of a locus.

    Inputs:
        kind (str):          "bisector" (points equally far from a and b), "circle" (at distance from a),
                             "apollonius" (distance to a = ratio x distance to b) or "parabola" (equally far
                             from the focus a and the line directrix).
        a ([x, y]):          First point (focus for a parabola).
        b ([x, y]):          Second point.
        distance (float):    For circle: the radius.
        ratio (float):       For apollonius: the ratio (not 1).
        directrix (str):     For parabola: a line such as "y = -1" or "x + y = 2".

    Returns:
        dict: {"kind", "equation", "description"}.
    """
    sp = sympy()
    x, y = sp.symbols("x y")
    if a is None:
        raise ToolboxError("Give the point a.")
    ax, ay = (sp.nsimplify(v) for v in _point(a, "a"))
    if kind == "bisector":
        bx, by = (sp.nsimplify(v) for v in _point(b, "b"))
        expr = sp.expand((x - ax) ** 2 + (y - ay) ** 2 - (x - bx) ** 2 - (y - by) ** 2)
        desc = "the perpendicular bisector of a and b"
    elif kind == "circle":
        r = sp.nsimplify(number(distance, "distance"))
        expr = sp.expand((x - ax) ** 2 + (y - ay) ** 2 - r ** 2)
        desc = f"a circle with centre a and radius {r}"
    elif kind == "apollonius":
        bx, by = (sp.nsimplify(v) for v in _point(b, "b"))
        k = sp.nsimplify(number(ratio, "ratio"))
        if k == 1 or k <= 0:
            raise ToolboxError("ratio must be positive and not 1 (ratio 1 gives the perpendicular bisector).")
        expr = sp.expand((x - ax) ** 2 + (y - ay) ** 2 - k ** 2 * ((x - bx) ** 2 + (y - by) ** 2))
        desc = "a circle of Apollonius"
    elif kind == "parabola":
        lhs, rhs = text(directrix, "directrix").split("=", 1) if "=" in str(directrix) else (None, None)
        if lhs is None:
            raise ToolboxError("directrix must be a line such as 'y = -1'.")
        line = sp.expand(parse_expression(lhs) - parse_expression(rhs))
        p, q = line.coeff(x), line.coeff(y)
        if p == 0 and q == 0:
            raise ToolboxError("The directrix must contain x or y.")
        expr = sp.expand(((x - ax) ** 2 + (y - ay) ** 2) * (p ** 2 + q ** 2) - line ** 2)
        desc = "a parabola with focus a and the given directrix"
    else:
        raise ToolboxError("kind must be bisector, circle, apollonius or parabola.")
    expr = _tidy_polynomial(sp, expr, (x, y))
    return {"kind": kind, "equation": f"{sp.sstr(sp.expand(expr))} = 0", "description": desc}


@operation("high", "Parametric and polar curves", "polar_area('2*cos(theta)', 0, 'pi')")
def polar_area(r_of_theta, start, end):
    """
    The area swept by a polar curve r = f(θ) between two angles: ½ ∫ r² dθ.

    Inputs:
        r_of_theta (str):      r as an expression in theta.
        start (str | float):   First angle in radians ("0", "pi/2").
        end (str | float):     Last angle in radians.

    Returns:
        dict: {"exact", "value"}.
    """
    sp = sympy()
    theta = sp.Symbol("theta")
    r = parse_expression(r_of_theta)
    if r.free_symbols - {theta}:
        raise ToolboxError("Use theta as the only variable.")
    lo, hi = parse_expression(str(start)), parse_expression(str(end))
    area = sp.simplify(sp.Rational(1, 2) * sp.integrate(r ** 2, (theta, lo, hi)))
    return {"exact": sp.sstr(area), "value": clean(float(area))}


@operation("middle", "Tessellations", "regular_tilings()")
def regular_tilings():
    """
    Every combination of regular polygons that fits exactly around a point - the starting point of all regular
    and semi-regular tilings. There are 17 such combinations (21 if the order round the point counts); only
    some of them extend to a whole tiling, for example [5, 5, 10] does not.

    Inputs:
        None.

    Returns:
        list[list[int]]: Side counts that meet exactly at a vertex (for example [3, 3, 3, 3, 3, 3], [4, 8, 8],
        [3, 7, 42]).
    """
    found = []
    # Three polygons can include one with up to 42 sides (3, 7, 42); with four or more polygons no polygon
    # has more than 12 sides (3, 3, 4, 12), so the search stays small.
    for size, largest in ((3, 42), (4, 12), (5, 12), (6, 12)):
        for combo in combinations_with_replacement(range(3, largest + 1), size):
            if sum(Fraction(180 * (n - 2), n) for n in combo) == 360:
                found.append(list(combo))
    return found
