"""
toolbox/maths/coordinate.py

Coordinate geometry basics (middle school):

    distance, midpoint            - between two points in 2D or 3D
    slope                         - gradient of the line through two points
    line_through_points           - y = mx + c and ax + by + c = 0 forms
    quadrant                      - which quadrant (or axis) a point lies in
    graph_points                  - (x, y) table for plotting any y = f(x)

Points are lists or tuples: [x, y] or [x, y, z].

Every public function is registered with @operation. All functions return
JSON-friendly values and raise ToolboxError on bad input.
"""

import math
import re
from fractions import Fraction

from ..errors import ToolboxError
from ._core import (brief, clean, integer, number, operation, parse_equation, prepare_text, pretty, sympy,
                    sympy_number, text, time_limited)
from .basic import evaluate


def point(value, name="point", dimensions=(2, 3)):
    """
    Check that a value is a point [x, y] or [x, y, z].

    Inputs:
        value (list | tuple): The point.
        name (str):           Name for error messages.
        dimensions (tuple):   Allowed numbers of coordinates.

    Returns:
        list[float]: The coordinates.

    Raises:
        ToolboxError: If it is not a list of 2 or 3 numbers.
    """
    if not isinstance(value, (list, tuple)) or len(value) not in dimensions:
        allowed = " or ".join(f"{d} numbers" for d in dimensions)
        raise ToolboxError(f"'{name}' must be a list of {allowed}, e.g. [3, 4].")
    return [number(v, f"{name}[{i}]") for i, v in enumerate(value)]


def _same_size(p1, p2):
    """
    Check that two points have the same number of coordinates.

    Inputs:
        p1, p2 (list): The points.

    Returns:
        None.

    Raises:
        ToolboxError: If one is 2D and the other 3D.
    """
    if len(p1) != len(p2):
        raise ToolboxError("Both points must be 2D, or both 3D.")


@operation("middle", "Coordinate geometry basics", "distance([1, 2], [4, 6])")
def distance(point1, point2):
    """
    Straight-line distance between two points: √((x2−x1)² + (y2−y1)² [+ (z2−z1)²]).

    Inputs:
        point1 (list[number]): [x, y] or [x, y, z].
        point2 (list[number]): Same size as point1.

    Returns:
        float: The distance, e.g. 5.0.
    """
    p1, p2 = point(point1, "point1"), point(point2, "point2")
    _same_size(p1, p2)
    return clean(math.dist(p1, p2))


@operation("middle", "Coordinate geometry basics", "midpoint([1, 2], [5, 8])")
def midpoint(point1, point2):
    """
    Midpoint of the segment joining two points.

    Inputs:
        point1 (list[number]): [x, y] or [x, y, z].
        point2 (list[number]): Same size as point1.

    Returns:
        list[float]: The midpoint, e.g. [3.0, 5.0].
    """
    p1, p2 = point(point1, "point1"), point(point2, "point2")
    _same_size(p1, p2)
    return [clean((a + b) / 2) for a, b in zip(p1, p2)]


@operation("middle", "Coordinate geometry basics", "slope([1, 2], [3, 8])")
def slope(point1, point2):
    """
    Slope (gradient) of the line through two points: (y2 − y1) / (x2 − x1).

    Inputs:
        point1 (list[number]): [x1, y1].
        point2 (list[number]): [x2, y2].

    Returns:
        dict: {"slope": 3.0 | None, "exact": "3" | "undefined",
               "description": "rising" | "falling" | "horizontal" | "vertical"}
    """
    (x1, y1), (x2, y2) = point(point1, "point1", (2,)), point(point2, "point2", (2,))
    if x1 == x2 and y1 == y2:
        raise ToolboxError("The two points are the same, so they do not define a line.")
    if x1 == x2:
        return {"slope": None, "exact": "undefined", "description": "vertical"}
    m = Fraction(str(y2)) - Fraction(str(y1))
    m /= Fraction(str(x2)) - Fraction(str(x1))
    description = "rising" if m > 0 else ("falling" if m < 0 else "horizontal")
    return {"slope": clean(float(m)), "exact": str(m), "description": description}


@operation("middle", "Coordinate geometry basics", "line_through_points([1, 2], [3, 8])")
def line_through_points(point1, point2):
    """
    Equation of the straight line through two points.

    Inputs:
        point1 (list[number]): [x1, y1].
        point2 (list[number]): [x2, y2].

    Returns:
        dict: {"slope": 3.0 | None, "y_intercept": -1.0 | None,
               "slope_intercept_form": "y = 3x - 1",
               "general_form": "3x - y - 1 = 0"}
    """
    (x1, y1), (x2, y2) = point(point1, "point1", (2,)), point(point2, "point2", (2,))
    if x1 == x2 and y1 == y2:
        raise ToolboxError("The two points are the same, so they do not define a line.")
    fx1, fy1, fx2, fy2 = (Fraction(str(v)) for v in (x1, y1, x2, y2))
    # General form a x + b y + c = 0 with whole-number coefficients
    a, b = fy2 - fy1, fx1 - fx2
    c = -(a * fx1 + b * fy1)
    scale = 1
    for value in (a, b, c):
        scale = scale * value.denominator // math.gcd(scale, value.denominator)
    a, b, c = int(a * scale), int(b * scale), int(c * scale)
    divisor = math.gcd(math.gcd(a, b), c) or 1
    a, b, c = a // divisor, b // divisor, c // divisor
    if a < 0 or (a == 0 and b < 0):
        a, b, c = -a, -b, -c

    def term(coefficient, name, first=False):
        """
        Write one term of a line equation, e.g. "- 3x " or "+ y ".

        Inputs:
            coefficient (number): The coefficient.
            name (str):           Variable name ("" for the constant).
            first (bool):         True for the first term (no leading +).

        Returns:
            str: The term ("" if the coefficient is 0).
        """
        if coefficient == 0:
            return ""
        sign = "-" if coefficient < 0 else ("" if first else "+")
        size = abs(coefficient)
        body = (name if size == 1 and name else f"{size}{name}")
        return f"{sign} {body} " if not first else f"{sign}{body} "

    general = (term(a, "x", True) + term(b, "y", a == 0) + term(c, "")).strip() + " = 0"
    if x1 == x2:
        return {"slope": None, "y_intercept": None, "slope_intercept_form": f"x = {clean(x1)}",
                "general_form": general}
    m = (fy2 - fy1) / (fx2 - fx1)
    k = fy1 - m * fx1
    m_text = "" if m == 1 else ("-" if m == -1 else str(m))
    slope_form = "y = " + (f"{m_text}x" if m != 0 else "") + (
        f" {'+' if k >= 0 else '-'} {abs(k)}" if k != 0 and m != 0 else ("" if m != 0 else str(k)))
    return {"slope": clean(float(m)), "y_intercept": clean(float(k)), "slope_intercept_form": slope_form,
            "general_form": general}


@operation("middle", "Coordinate geometry basics", "quadrant([-3, 5])")
def quadrant(point_xy):
    """
    Which quadrant a point is in (or which axis it lies on).

    Inputs:
        point_xy (list[number]): [x, y].

    Returns:
        str: "Quadrant I" (+,+), "Quadrant II" (−,+), "Quadrant III" (−,−),
             "Quadrant IV" (+,−), "origin", "x-axis" or "y-axis".
    """
    x, y = point(point_xy, "point_xy", (2,))
    if x == 0 and y == 0:
        return "origin"
    if y == 0:
        return "x-axis"
    if x == 0:
        return "y-axis"
    if x > 0:
        return "Quadrant I" if y > 0 else "Quadrant IV"
    return "Quadrant II" if y > 0 else "Quadrant III"


@operation("middle", "Coordinate geometry basics", "graph_points('2x + 3', -2, 2, points=5)")
def graph_points(expression, x_from, x_to, points=11):
    """
    Table of (x, y) values for plotting y = f(x), e.g. a linear graph.

    Inputs:
        expression (str):      f(x), e.g. "2x + 3" or "x^2 - 4".
        x_from (int | float):  First x value.
        x_to (int | float):    Last x value.
        points (int):          How many points (2 to 1000). Default 11.

    Returns:
        list[dict]: [{"x": -2.0, "y": -1.0}, ...]. Points where f is undefined
                    (e.g. division by zero) have "y": None.
    """
    formula = text(expression, "expression").replace("^", "**")
    number(x_from, "x_from")
    number(x_to, "x_to")
    integer(points, "points", 2, 1000)
    formula = prepare_text(formula)
    step = (x_to - x_from) / (points - 1)
    table = []
    for i in range(points):
        x = clean(x_from + i * step)
        try:
            y = evaluate(formula, {"x": x})
            y = None if isinstance(y, dict) else y
        except ToolboxError as error:
            if "allowed" in str(error) or "not valid" in str(error) or "Unknown name" in str(error):
                raise
            y = None
        table.append({"x": x, "y": y})
    return table


# ===========================================================================
# HIGH SCHOOL: section formula, triangle centres, lines, circles, conics, 3D
# ===========================================================================

def _exact_point(value, name, dimensions=(2,)):
    """
    Read a point exactly (coordinates may be numbers or text like "1/2").

    Inputs:
        value (list):       The point.
        name (str):         Name for error messages.
        dimensions (tuple): Allowed numbers of coordinates.

    Returns:
        list[sympy.Expr]: Exact coordinates.
    """
    if not isinstance(value, (list, tuple)) or len(value) not in dimensions:
        allowed = " or ".join(str(d) for d in dimensions)
        raise ToolboxError(f"'{name}' must be a list of {allowed} coordinates.")
    return [sympy_number(v, f"{name}[{i}]") for i, v in enumerate(value)]


def _point_text(p):
    """
    Exact point coordinates as text.

    Inputs:
        p (list[sympy.Expr]): The point.

    Returns:
        list[str]: Coordinates as text.
    """
    return [str(sympy().simplify(v)) for v in p]


@operation("high", "Coordinate geometry: lines", "section_formula([1, 2], [7, 8], 1, 2)")
def section_formula(point1, point2, m, n, external=False):
    """
    Point dividing the segment from point1 to point2 in the ratio m : n.

    Internal: ((m·x2 + n·x1)/(m + n), ...). External: ((m·x2 − n·x1)/(m − n), ...).

    Inputs:
        point1 (list): [x1, y1] or [x1, y1, z1].
        point2 (list): Same size as point1.
        m (number | str), n (number | str): The ratio parts.
        external (bool): True for external division. Default False.

    Returns:
        list[str]: The point, exact, e.g. ["3", "4"].
    """
    p1, p2 = _exact_point(point1, "point1", (2, 3)), _exact_point(point2, "point2", (2, 3))
    if len(p1) != len(p2):
        raise ToolboxError("Both points must have the same number of coordinates.")
    a, b = sympy_number(m, "m"), sympy_number(n, "n")
    if external:
        if a == b:
            raise ToolboxError("External division needs m ≠ n.")
        return _point_text([(a * q - b * p) / (a - b) for p, q in zip(p1, p2)])
    if a + b == 0:
        raise ToolboxError("m + n cannot be zero.")
    return _point_text([(a * q + b * p) / (a + b) for p, q in zip(p1, p2)])


@operation("high", "Coordinate geometry: lines", "polygon_area_coordinates([[0, 0], [4, 0], [4, 3]])")
def polygon_area_coordinates(points):
    """
    Area of a polygon from its corner coordinates (shoelace formula).
    Corners must be listed in order around the polygon.

    Inputs:
        points (list[list]): Corners [[x, y], ...], at least 3.

    Returns:
        dict: {"area": {"exact": "6", "decimal": 6.0}, "orientation": "anticlockwise" |
               "clockwise" | "collinear"}
    """
    if not isinstance(points, (list, tuple)) or not 3 <= len(points) <= 1000:
        raise ToolboxError("'points' must list 3 to 1000 corners.")
    pts = [_exact_point(p, f"points[{i}]") for i, p in enumerate(points)]
    twice = sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1]
                for i in range(len(pts)))
    twice = sympy().simplify(twice)
    orientation = "collinear" if twice == 0 else ("anticlockwise" if twice > 0 else "clockwise")
    return {"area": brief(abs(twice) / 2), "orientation": orientation}


@operation("high", "Coordinate geometry: lines", "are_collinear([[1, 2], [3, 6], [5, 10]])")
def are_collinear(points):
    """
    Check whether points all lie on one straight line.

    Inputs:
        points (list[list]): Two or more points [[x, y], ...].

    Returns:
        bool: True if collinear.
    """
    if not isinstance(points, (list, tuple)) or len(points) < 2:
        raise ToolboxError("Give at least two points.")
    pts = [_exact_point(p, f"points[{i}]") for i, p in enumerate(points)]
    (x1, y1), (x2, y2) = pts[0], next((p for p in pts[1:] if p != pts[0]), pts[0])
    return all(sympy().simplify((x2 - x1) * (y - y1) - (y2 - y1) * (x - x1)) == 0 for x, y in pts)


@operation("high", "Coordinate geometry: lines", "triangle_centres([0, 0], [6, 0], [0, 8])")
def triangle_centres(a, b, c):
    """
    The four classic centres of a triangle from its vertices: centroid
    (medians meet), circumcentre (centre of the circle through the vertices),
    incentre (centre of the inscribed circle) and orthocentre (altitudes meet).

    Inputs:
        a, b, c (list): Vertices [x, y].

    Returns:
        dict: {"centroid", "circumcentre", "circumradius", "incentre", "inradius",
               "orthocentre", "area"}
    """
    sp = sympy()
    A, B, C = (sp.Point(*_exact_point(p, n)) for p, n in ((a, "a"), (b, "b"), (c, "c")))
    if sp.Point.is_collinear(A, B, C):
        raise ToolboxError("The three points are collinear, so they do not form a triangle.")
    t = sp.Triangle(A, B, C)
    return {"centroid": _point_text(t.centroid), "circumcentre": _point_text(t.circumcenter),
            "circumradius": brief(sp.simplify(t.circumradius)), "incentre": _point_text(t.incenter),
            "inradius": brief(sp.simplify(t.inradius)), "orthocentre": _point_text(t.orthocenter),
            "area": brief(abs(t.area))}


def _split_xy(equation):
    """
    In coordinate-geometry equations, read "xy" (or "yx") as x times y
    rather than as one variable named "xy".

    Inputs:
        equation (str): The equation text.

    Returns:
        str: The text with xy written as x*y.
    """
    if not isinstance(equation, str):
        return equation
    return re.sub(r"(?<![A-Za-z_])(xy|yx)(?![A-Za-z_0-9])", "x*y", equation)


def _leading_positive(expr):
    """
    Write a line's expression so its first term is positive
    (−3x − 4y + 25 becomes 3x + 4y − 25; both mean the same line).

    Inputs:
        expr (sympy.Expr): The expression equal to zero.

    Returns:
        str: Readable text.
    """
    sp = sympy()
    first = sp.Poly(expr, *sorted(expr.free_symbols, key=lambda s: s.name)).coeffs()[0] if expr.free_symbols else expr
    return pretty(-expr if first.could_extract_minus_sign() else expr)


def _line(equation, name="line"):
    """
    Read a straight-line equation into coefficients of a·x + b·y + c = 0.

    Inputs:
        equation (str): e.g. "2x + 3y = 6", "y = 2x - 1", "x = 4".
        name (str):     Name for error messages.

    Returns:
        tuple[sympy.Expr, sympy.Expr, sympy.Expr]: (a, b, c)

    Raises:
        ToolboxError: If it is not a straight line in x and y.
    """
    sp = sympy()
    x, y = sp.Symbol("x"), sp.Symbol("y")
    lhs, rhs = parse_equation(_split_xy(equation))
    expr = sp.expand(lhs - rhs)
    if not expr.free_symbols <= {x, y}:
        raise ToolboxError(f"'{name}' must use only x and y.")
    try:
        poly = sp.Poly(expr, x, y)
    except sp.PolynomialError:
        raise ToolboxError(f"'{name}' is not a straight line.")
    if poly.total_degree() != 1:
        raise ToolboxError(f"'{name}' is not a straight line (it must be of the form ax + by + c = 0).")
    return poly.coeff_monomial(x), poly.coeff_monomial(y), poly.coeff_monomial(1)


@operation("high", "Coordinate geometry: lines", "line_analysis('2x + 3y = 6')")
def line_analysis(equation):
    """
    Slope, intercepts and standard forms of a straight line.

    Inputs:
        equation (str): e.g. "2x + 3y = 6", "y = 2x - 1", "x = 4".

    Returns:
        dict: {"slope", "x_intercept", "y_intercept", "general_form",
               "slope_intercept_form", "intercept_form"}
    """
    sp = sympy()
    a, b, c = _line(equation)
    x, y = sp.Symbol("x"), sp.Symbol("y")
    slope = "undefined (vertical)" if b == 0 else str(sp.simplify(-a / b))
    y_int = None if b == 0 else str(sp.simplify(-c / b))
    x_int = None if a == 0 else str(sp.simplify(-c / a))
    if b == 0:
        slope_form = f"x = {sp.simplify(-c / a)}"
    else:
        m, k = sp.simplify(-a / b), sp.simplify(-c / b)
        slope_form = "y = " + (pretty(m * x) if m != 0 else "") + (
            "" if k == 0 else (f" {'-' if k.is_negative else '+'} {abs(k)}" if m != 0 else str(k)))
    intercept_form = f"x/{x_int} + y/{y_int} = 1" if (x_int not in (None, "0") and y_int not in (None, "0")) else None
    return {"slope": slope, "x_intercept": x_int, "y_intercept": y_int,
            "general_form": f"{pretty(a * x + b * y + c)} = 0", "slope_intercept_form": slope_form,
            "intercept_form": intercept_form}


@operation("high", "Coordinate geometry: lines", "lines_relationship('2x + 3y = 6', 'x - y = 1')")
def lines_relationship(line1, line2):
    """
    How two lines relate: parallel, perpendicular, coincident or
    intersecting; their angle, intersection point, and the distance
    between them if parallel.

    Inputs:
        line1 (str): First line, e.g. "2x + 3y = 6".
        line2 (str): Second line.

    Returns:
        dict: {"relationship", "angle_degrees", "intersection", "distance_between"}
    """
    sp = sympy()
    a1, b1, c1 = _line(line1, "line1")
    a2, b2, c2 = _line(line2, "line2")
    det = sp.simplify(a1 * b2 - a2 * b1)
    cos_angle = sp.simplify(abs(a1 * a2 + b1 * b2) / (sp.sqrt(a1 ** 2 + b1 ** 2) * sp.sqrt(a2 ** 2 + b2 ** 2)))
    angle = brief(sp.simplify(sp.acos(cos_angle) * 180 / sp.pi))
    if det == 0:
        # parallel: compare c after scaling
        k = a1 / a2 if a2 != 0 else b1 / b2
        if sp.simplify(c1 - k * c2) == 0:
            return {"relationship": "coincident (the same line)", "angle_degrees": brief(sp.Integer(0)),
                    "intersection": "every point of the line", "distance_between": brief(sp.Integer(0))}
        distance = sp.simplify(abs(c1 / k - c2) / sp.sqrt(a2 ** 2 + b2 ** 2))
        return {"relationship": "parallel", "angle_degrees": brief(sp.Integer(0)), "intersection": None,
                "distance_between": brief(distance)}
    x0 = sp.simplify((b1 * c2 - b2 * c1) / det)
    y0 = sp.simplify((c1 * a2 - c2 * a1) / det)
    perpendicular = sp.simplify(a1 * a2 + b1 * b2) == 0
    return {"relationship": "perpendicular" if perpendicular else "intersecting", "angle_degrees": angle,
            "intersection": [str(x0), str(y0)], "distance_between": None}


@operation("high", "Coordinate geometry: lines", "distance_point_to_line([3, 4], '3x + 4y - 5 = 0')")
def distance_point_to_line(point_xy, line):
    """
    Perpendicular distance from a point to a line: |a·x0 + b·y0 + c| / √(a² + b²).

    Inputs:
        point_xy (list): [x0, y0].
        line (str):      e.g. "3x + 4y - 5 = 0".

    Returns:
        dict: {"distance": {"exact": "4", "decimal": 4.0}, "foot_of_perpendicular": ["...", "..."]}
    """
    sp = sympy()
    x0, y0 = _exact_point(point_xy, "point_xy")
    a, b, c = _line(line)
    value = a * x0 + b * y0 + c
    norm = a ** 2 + b ** 2
    foot = [sp.simplify(x0 - a * value / norm), sp.simplify(y0 - b * value / norm)]
    return {"distance": brief(sp.radsimp(abs(value) / sp.sqrt(norm))), "foot_of_perpendicular": _point_text(foot)}


@operation("high", "Coordinate geometry: circles", "circle_equation([2, -3], 4)")
def circle_equation(centre, radius):
    """
    Equation of a circle from its centre and radius.

    Inputs:
        centre (list):           [h, k].
        radius (number | str):   r (greater than zero).

    Returns:
        dict: {"standard_form": "(x - 2)^2 + (y + 3)^2 = 16",
               "general_form": "x^2 + y^2 - 4x + 6y - 3 = 0"}
    """
    sp = sympy()
    h, k = _exact_point(centre, "centre")
    r = sympy_number(radius, "radius")
    if not r.is_positive:
        raise ToolboxError("'radius' must be greater than zero.")
    x, y = sp.Symbol("x"), sp.Symbol("y")
    return {"standard_form": f"({pretty(x - h)})^2 + ({pretty(y - k)})^2 = {pretty(r ** 2)}",
            "general_form": f"{pretty(sp.expand((x - h) ** 2 + (y - k) ** 2 - r ** 2))} = 0"}


@operation("high", "Coordinate geometry: circles", "circle_from_equation('x^2 + y^2 - 4x + 6y - 3 = 0')")
def circle_from_equation(equation):
    """
    Centre and radius of a circle from its equation (general or standard form).

    Inputs:
        equation (str): e.g. "x^2 + y^2 - 4x + 6y - 3 = 0" or "(x-1)^2 + y^2 = 9".

    Returns:
        dict: {"centre": ["2", "-3"], "radius": {"exact": "4", "decimal": 4.0}}

    Raises:
        ToolboxError: If the equation is not a real circle.
    """
    sp = sympy()
    x, y = sp.Symbol("x"), sp.Symbol("y")
    lhs, rhs = parse_equation(equation)
    poly = sp.Poly(sp.expand(lhs - rhs), x, y)
    A, C = poly.coeff_monomial(x ** 2), poly.coeff_monomial(y ** 2)
    if A == 0 or A != C or poly.coeff_monomial(x * y) != 0 or poly.total_degree() != 2:
        raise ToolboxError("That is not the equation of a circle (x² and y² need equal coefficients and no xy term).")
    D, E, F = (poly.coeff_monomial(m) / A for m in (x, y, 1))
    h, k = -D / 2, -E / 2
    r2 = sp.simplify(h ** 2 + k ** 2 - F)
    if not r2.is_positive:
        raise ToolboxError("This equation has no real circle (the radius² is not positive).")
    return {"centre": [str(h), str(k)], "radius": brief(sp.sqrt(r2))}


@operation("high", "Coordinate geometry: circles", "circle_through_points([0, 0], [4, 0], [0, 6])")
def circle_through_points(point1, point2, point3):
    """
    The circle through three points (the circumcircle).

    Inputs:
        point1, point2, point3 (list): Three non-collinear points [x, y].

    Returns:
        dict: {"centre", "radius", "standard_form", "general_form"}
    """
    sp = sympy()
    pts = [sp.Point(*_exact_point(p, n)) for p, n in ((point1, "point1"), (point2, "point2"), (point3, "point3"))]
    if sp.Point.is_collinear(*pts):
        raise ToolboxError("The points are collinear, so no circle passes through all three.")
    circle = sp.Circle(*pts)
    result = circle_equation(_point_text(circle.center), str(circle.radius))
    return {"centre": _point_text(circle.center), "radius": brief(sp.simplify(circle.radius)), **result}


@operation("high", "Coordinate geometry: circles", "tangent_to_circle('x^2 + y^2 = 25', [3, 4])")
def tangent_to_circle(circle, point_xy):
    """
    Tangent(s) to a circle from a point. A point ON the circle has one
    tangent; a point OUTSIDE has two (and a tangent length); a point inside has none.

    Inputs:
        circle (str):     Circle equation, e.g. "x^2 + y^2 = 25".
        point_xy (list):  [x0, y0].

    Returns:
        dict: {"position": "on" | "outside" | "inside", "tangents": ["3x + 4y - 25 = 0", ...],
               "tangent_length": {...} | None}
    """
    sp = sympy()
    info = circle_from_equation(circle)
    h, k = (sympy_number(v) for v in info["centre"])
    r = sympy_number(info["radius"]["exact"])
    x0, y0 = _exact_point(point_xy, "point_xy")
    power = sp.simplify((x0 - h) ** 2 + (y0 - k) ** 2 - r ** 2)
    x, y = sp.Symbol("x"), sp.Symbol("y")
    if power == 0:
        line = sp.expand((x0 - h) * (x - h) + (y0 - k) * (y - k) - r ** 2)
        return {"position": "on", "tangents": [f"{pretty(line)} = 0"], "tangent_length": brief(sp.Integer(0))}
    if power.is_negative:
        return {"position": "inside", "tangents": [], "tangent_length": None}
    tangents = sp.Circle(sp.Point(h, k), r).tangent_lines(sp.Point(x0, y0))
    lines = [f"{_leading_positive(sp.expand(t.equation(x, y)))} = 0" for t in tangents]
    return {"position": "outside", "tangents": lines, "tangent_length": brief(sp.sqrt(power))}


@operation("high", "Coordinate geometry: conic sections", "conic_analysis('9x^2 + 4y^2 - 36 = 0')")
@time_limited()
def conic_analysis(equation):
    """
    Identify and fully describe a conic section (circle, parabola, ellipse
    or hyperbola) from its equation: standard form, centre/vertex, foci,
    vertices, axes, eccentricity, directrices, latus rectum and asymptotes.

    Works for conics with axes parallel to the x and y axes (no xy term).
    Rotated conics (with an xy term) are classified but not fully described.

    Inputs:
        equation (str): e.g. "y^2 = 8x", "x^2/25 + y^2/9 = 1",
                        "9x^2 + 4y^2 - 36 = 0", "x^2 - y^2 - 4x = 5".

    Returns:
        dict: {"type": "ellipse", "standard_form": str, "centre", "vertices",
               "foci", "eccentricity", "directrices", "latus_rectum", ...}
    """
    sp = sympy()
    x, y = sp.Symbol("x"), sp.Symbol("y")
    lhs, rhs = parse_equation(_split_xy(equation))
    expr = sp.expand(lhs - rhs)
    if not expr.free_symbols <= {x, y}:
        raise ToolboxError("The equation must use only x and y.")
    poly = sp.Poly(expr, x, y)
    if poly.total_degree() != 2:
        raise ToolboxError("A conic section has degree 2 in x and y.")
    A, B, C = poly.coeff_monomial(x ** 2), poly.coeff_monomial(x * y), poly.coeff_monomial(y ** 2)
    D, E, F = poly.coeff_monomial(x), poly.coeff_monomial(y), poly.coeff_monomial(1)
    if B != 0:
        disc = sp.simplify(B ** 2 - 4 * A * C)
        kind = "ellipse (rotated)" if disc < 0 else ("parabola (rotated)" if disc == 0 else "hyperbola (rotated)")
        return {"type": kind, "discriminant_B2_minus_4AC": str(disc),
                "note": "The xy term means the axes are rotated; full details are given only for unrotated conics."}

    def s(v):
        """
        Exact, simplified text of a value.

        Inputs:
            v (sympy.Expr): The value.

        Returns:
            str: Its text.
        """
        return str(sp.radsimp(sp.simplify(v)))

    def pt(px, py):
        """
        A point as two exact texts.

        Inputs:
            px, py (sympy.Expr): Coordinates.

        Returns:
            list[str]: [x, y].
        """
        return [s(px), s(py)]

    def sq(e):
        """
        Write e squared, adding brackets when e is a sum.

        Inputs:
            e (sympy.Expr): The expression.

        Returns:
            str: e.g. "(x - 2)^2".
        """
        return f"({pretty(e)})^2" if isinstance(e, sp.Add) else f"{pretty(e)}^2"

    def times(coefficient, e):
        """
        Write coefficient × e, adding brackets when e is a sum.

        Inputs:
            coefficient (sympy.Expr): The multiplier.
            e (sympy.Expr):           The expression.

        Returns:
            str: e.g. "4(y - 1)".
        """
        return pretty(coefficient * e) if not isinstance(e, sp.Add) else f"{pretty(coefficient)}({pretty(e)})"

    if A == 0 or C == 0:  # parabola
        if A == 0 and C == 0:
            raise ToolboxError("This is not a conic (no squared terms).")
        if C == 0:  # (x - h)^2 = 4p (y - k)
            if E == 0:
                raise ToolboxError("This parabola degenerates into straight lines.")
            h = -D / (2 * A)
            p4 = -E / A
            k = sp.simplify((D ** 2 / (4 * A) - F) / E)
            p = p4 / 4
            return {"type": "parabola", "opens": "up" if p > 0 else "down",
                    "standard_form": f"{sq(x - h)} = {times(p4, y - k)}",
                    "vertex": pt(h, k), "focus": pt(h, k + p), "directrix": f"y = {s(k - p)}",
                    "axis": f"x = {s(h)}", "latus_rectum": s(abs(p4)), "eccentricity": "1"}
        if D == 0:
            raise ToolboxError("This parabola degenerates into straight lines.")
        k = -E / (2 * C)
        p4 = -D / C
        h = sp.simplify((E ** 2 / (4 * C) - F) / D)
        p = p4 / 4
        return {"type": "parabola", "opens": "right" if p > 0 else "left",
                "standard_form": f"{sq(y - k)} = {times(p4, x - h)}",
                "vertex": pt(h, k), "focus": pt(h + p, k), "directrix": f"x = {s(h - p)}",
                "axis": f"y = {s(k)}", "latus_rectum": s(abs(p4)), "eccentricity": "1"}

    h, k = -D / (2 * A), -E / (2 * C)
    R = sp.simplify(A * h ** 2 + C * k ** 2 - F)  # A(x-h)^2 + C(y-k)^2 = R
    if R == 0:
        return {"type": "degenerate (a single point or a pair of lines)", "centre": pt(h, k)}
    X, Y = sp.simplify(R / A), sp.simplify(R / C)  # (x-h)^2/X + (y-k)^2/Y = 1
    form = f"{sq(x - h)}/{pretty(X)} + {sq(y - k)}/{pretty(Y)} = 1"
    if X.is_negative and Y.is_negative:
        return {"type": "imaginary ellipse (no real points)"}
    if X.is_positive and Y.is_positive:
        if X == Y:
            return {"type": "circle", "standard_form": f"{sq(x - h)} + {sq(y - k)} = {pretty(X)}",
                    "centre": pt(h, k), "radius": s(sp.sqrt(X)),
                    "eccentricity": "0"}
        horizontal = X > Y
        a2, b2 = (X, Y) if horizontal else (Y, X)
        a, b = sp.sqrt(a2), sp.sqrt(b2)
        c = sp.sqrt(a2 - b2)
        e = sp.simplify(c / a)
        if horizontal:
            vertices, foci = [pt(h - a, k), pt(h + a, k)], [pt(h - c, k), pt(h + c, k)]
            directrices = [f"x = {s(h - a / e)}", f"x = {s(h + a / e)}"]
            minor = [pt(h, k - b), pt(h, k + b)]
        else:
            vertices, foci = [pt(h, k - a), pt(h, k + a)], [pt(h, k - c), pt(h, k + c)]
            directrices = [f"y = {s(k - a / e)}", f"y = {s(k + a / e)}"]
            minor = [pt(h - b, k), pt(h + b, k)]
        return {"type": "ellipse", "standard_form": form, "centre": pt(h, k),
                "major_axis": "horizontal" if horizontal else "vertical",
                "semi_major_axis": s(a), "semi_minor_axis": s(b), "vertices": vertices,
                "co_vertices": minor, "foci": foci, "eccentricity": s(e), "directrices": directrices,
                "latus_rectum": s(2 * b2 / a)}
    # hyperbola: one of X, Y is negative
    horizontal = X.is_positive
    a2, b2 = (X, -Y) if horizontal else (Y, -X)
    a, b = sp.sqrt(a2), sp.sqrt(b2)
    c = sp.sqrt(a2 + b2)
    e = sp.simplify(c / a)
    slope = sp.simplify(b / a if horizontal else a / b)
    if horizontal:
        vertices, foci = [pt(h - a, k), pt(h + a, k)], [pt(h - c, k), pt(h + c, k)]
        directrices = [f"x = {s(h - a / e)}", f"x = {s(h + a / e)}"]
        form = f"{sq(x - h)}/{pretty(a2)} - {sq(y - k)}/{pretty(b2)} = 1"
    else:
        vertices, foci = [pt(h, k - a), pt(h, k + a)], [pt(h, k - c), pt(h, k + c)]
        directrices = [f"y = {s(k - a / e)}", f"y = {s(k + a / e)}"]
        form = f"{sq(y - k)}/{pretty(a2)} - {sq(x - h)}/{pretty(b2)} = 1"
    asymptotes = [f"y = {pretty(sp.expand(k + slope * (x - h)))}", f"y = {pretty(sp.expand(k - slope * (x - h)))}"]
    return {"type": "hyperbola", "standard_form": form, "centre": pt(h, k),
            "transverse_axis": "horizontal" if horizontal else "vertical", "a": s(a), "b": s(b),
            "vertices": vertices, "foci": foci, "eccentricity": s(e), "directrices": directrices,
            "asymptotes": asymptotes, "latus_rectum": s(2 * b2 / a),
            "rectangular": bool(sp.simplify(a - b) == 0)}


@operation("high", "Three-dimensional geometry", "direction_cosines([1, 2, 2])")
def direction_cosines(vector, point2=None):
    """
    Direction ratios and direction cosines of a 3D line (cos α, cos β, cos γ),
    from a direction vector or from two points.

    Inputs:
        vector (list):        A direction [a, b, c], or the first point if point2 is given.
        point2 (list | None): Second point (then the direction is point2 − vector).

    Returns:
        dict: {"direction_ratios": ["1", "2", "2"], "direction_cosines": ["1/3", "2/3", "2/3"],
               "angles_degrees": [70.53, 48.19, 48.19]}
    """
    sp = sympy()
    v = _exact_point(vector, "vector", (3,))
    if point2 is not None:
        p2 = _exact_point(point2, "point2", (3,))
        v = [q - p for p, q in zip(v, p2)]
    length = sp.sqrt(sum(c ** 2 for c in v))
    if length == 0:
        raise ToolboxError("The direction vector cannot be zero.")
    cosines = [sp.radsimp(c / length) for c in v]
    return {"direction_ratios": _point_text(v), "direction_cosines": [str(c) for c in cosines],
            "angles_degrees": [clean(math.degrees(math.acos(float(c))), 6) for c in cosines]}


@operation("high", "Three-dimensional geometry", "line_3d([1, 2, 3], [4, 6, 8])")
def line_3d(point1, point2):
    """
    Equations of the 3D line through two points: vector, parametric and
    symmetric (Cartesian) forms.

    Inputs:
        point1 (list): [x1, y1, z1].
        point2 (list): [x2, y2, z2] (different from point1).

    Returns:
        dict: {"direction": ["3", "4", "5"], "vector_form": "r = (1, 2, 3) + t(3, 4, 5)",
               "parametric": ["x = 1 + 3t", ...], "symmetric": "(x - 1)/3 = (y - 2)/4 = (z - 3)/5"}
    """
    sp = sympy()
    p1, p2 = _exact_point(point1, "point1", (3,)), _exact_point(point2, "point2", (3,))
    d = [b - a for a, b in zip(p1, p2)]
    if all(c == 0 for c in d):
        raise ToolboxError("The two points must be different.")
    t = sp.Symbol("t")
    names = ["x", "y", "z"]
    parametric = [f"{n} = {pretty(p + c * t)}" for n, p, c in zip(names, p1, d)]
    symmetric = " = ".join(f"({pretty(sp.Symbol(n) - p)})/{c}" if c != 0 else f"[{n} = {p}]"
                           for n, p, c in zip(names, p1, d))
    return {"direction": _point_text(d), "vector_form": f"r = ({', '.join(_point_text(p1))}) + t({', '.join(_point_text(d))})",
            "parametric": parametric, "symmetric": symmetric}


@operation("high", "Three-dimensional geometry", "plane_through_points([1, 0, 0], [0, 1, 0], [0, 0, 1])")
def plane_through_points(point1, point2, point3):
    """
    Equation of the plane through three points: a·x + b·y + c·z = d.

    Inputs:
        point1, point2, point3 (list): Three non-collinear 3D points.

    Returns:
        dict: {"normal": ["1", "1", "1"], "equation": "x + y + z = 1"}
    """
    sp = sympy()
    p1, p2, p3 = (sp.Matrix(_exact_point(p, n, (3,))) for p, n in
                  ((point1, "point1"), (point2, "point2"), (point3, "point3")))
    normal = (p2 - p1).cross(p3 - p1)
    if all(c == 0 for c in normal):
        raise ToolboxError("The three points are collinear, so they do not define a single plane.")
    divisor = sp.gcd_list(list(normal)) if all(c.is_Integer for c in normal) else 1
    normal = normal / divisor
    d = normal.dot(p1)
    x, y, z = sp.symbols("x y z")
    return {"normal": _point_text(normal), "equation": f"{pretty(normal[0] * x + normal[1] * y + normal[2] * z)} = {d}"}


@operation("high", "Three-dimensional geometry", "distance_point_to_plane([1, 2, 3], '2x - y + 2z = 3')")
def distance_point_to_plane(point_xyz, plane):
    """
    Perpendicular distance from a point to a plane: |a·x0 + b·y0 + c·z0 − d| / √(a² + b² + c²).

    Inputs:
        point_xyz (list): [x0, y0, z0].
        plane (str):      e.g. "2x - y + 2z = 3".

    Returns:
        dict: {"distance": {"exact": "1", "decimal": 1.0}}
    """
    sp = sympy()
    x, y, z = sp.symbols("x y z")
    x0, y0, z0 = _exact_point(point_xyz, "point_xyz", (3,))
    lhs, rhs = parse_equation(plane)
    expr = sp.expand(lhs - rhs)
    poly = sp.Poly(expr, x, y, z)
    if poly.total_degree() != 1:
        raise ToolboxError("The plane must be of the form ax + by + cz = d.")
    a, b, c = (poly.coeff_monomial(v) for v in (x, y, z))
    value = expr.subs({x: x0, y: y0, z: z0})
    return {"distance": brief(sp.radsimp(abs(value) / sp.sqrt(a ** 2 + b ** 2 + c ** 2)))}
