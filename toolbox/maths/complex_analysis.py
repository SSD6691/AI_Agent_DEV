"""
toolbox/maths/complex_analysis.py

Complex analysis (university).

    cauchy_riemann      - is f(z) = u + iv analytic? (Cauchy–Riemann equations)
    singularities       - isolated singularities of f(z), their type and residues
    residue             - residue of f at a point
    contour_integral    - ∮ f(z) dz around a circle, by the residue theorem
    laurent_series      - Laurent expansion about a point
    mobius_transform    - images of points under w = (az + b)/(cz + d)

Functions of z are written with z and the imaginary unit I (or i), e.g.
"1/(z^2 + 1)" or "exp(z)/(z - i)^2".

Every public function is registered with @operation. All functions return
JSON-friendly values and raise ToolboxError on bad input.
"""

import re

from ..errors import ToolboxError
from ._core import brief, integer, operation, parse_expression, prepare_text, pretty, sympy, text, time_limited
from .complex_numbers import parse_complex


def _function_of_z(expression):
    """
    Parse f(z), allowing i or j as the imaginary unit.

    Inputs:
        expression (str): e.g. "1/(z^2 + 1)".

    Returns:
        tuple[sympy.Expr, sympy.Symbol]: (f, z)
    """
    sp = sympy()
    raw = prepare_text(text(expression, "expression"))
    raw = re.sub(r"(?<![A-Za-z_])[ij](?![A-Za-z_0-9])", "I", raw)
    f = parse_expression(raw)
    z = sp.Symbol("z")
    extra = f.free_symbols - {z}
    if extra:
        raise ToolboxError(f"Use only z as the variable (found {', '.join(s.name for s in extra)}).")
    return f, z


@operation("university", "Complex analysis", "cauchy_riemann('z^2')")
@time_limited()
def cauchy_riemann(expression):
    """
    Check whether f(z) is analytic using the Cauchy–Riemann equations
    u_x = v_y and u_y = −v_x, where f(x + iy) = u(x, y) + i·v(x, y).

    Inputs:
        expression (str): f(z), e.g. "z^2", "conjugate(z)", "exp(z)".

    Returns:
        dict: {"u": "x^2 - y^2", "v": "2xy", "u_x_equals_v_y": True,
               "u_y_equals_minus_v_x": True, "analytic": True}
    """
    sp = sympy()
    f, z = _function_of_z(expression)
    x, y = sp.symbols("x y", real=True)
    w = sp.expand_complex(f.subs(z, x + sp.I * y))
    u, v = sp.simplify(sp.re(w)), sp.simplify(sp.im(w))
    first = sp.simplify(sp.diff(u, x) - sp.diff(v, y)) == 0
    second = sp.simplify(sp.diff(u, y) + sp.diff(v, x)) == 0
    return {"u": pretty(u), "v": pretty(v), "u_x_equals_v_y": first, "u_y_equals_minus_v_x": second,
            "analytic": first and second,
            "note": "Analytic wherever the partial derivatives are continuous and both equations hold."}


def _classify(f, z, point):
    """
    Type and residue of an isolated singularity.

    Inputs:
        f (sympy.Expr):     The function.
        z (sympy.Symbol):   The variable.
        point (sympy.Expr): The singular point.

    Returns:
        dict: {"point", "type", "order" (for poles), "residue"}
    """
    sp = sympy()
    kind, order = "essential singularity", None
    limit = sp.limit(f, z, point)
    if limit.is_finite:
        kind = "removable singularity"
    else:
        for k in range(1, 21):
            value = sp.limit(f * (z - point) ** k, z, point)
            if value.is_finite and value != 0:
                kind, order = "pole", k
                break
    return {"point": brief(point), "type": kind, "order": order, "residue": brief(sp.simplify(sp.residue(f, z, point)))}


@operation("university", "Complex analysis", "singularities('1/(z^2 + 1)')")
@time_limited(20)
def singularities(expression):
    """
    Find the isolated singularities of a rational-type function f(z), classify
    each (removable, pole of order k, essential) and give its residue.

    Inputs:
        expression (str): f(z), e.g. "1/(z^2 + 1)", "exp(z)/z^3", "sin(z)/z".

    Returns:
        dict: {"singularities": [{"point", "type", "order", "residue"}, ...]}
    """
    sp = sympy()
    f, z = _function_of_z(expression)
    numerator, denominator = sp.fraction(sp.together(f))
    candidates = sp.solveset(sp.Eq(denominator, 0), z, sp.S.Complexes)
    if not isinstance(candidates, sp.FiniteSet):
        raise ToolboxError("The singularities could not be listed (infinitely many or not found).")
    return {"singularities": [_classify(f, z, p) for p in candidates]}


@operation("university", "Complex analysis", "residue('exp(z)/z^3', 0)")
@time_limited()
def residue(expression, point):
    """
    Residue of f(z) at a point (the coefficient of 1/(z − a) in its Laurent series).

    Inputs:
        expression (str):     f(z).
        point (number | str): a, e.g. 0, "I", "1 + 2i".

    Returns:
        dict: {"residue": {"exact": "1/2", "decimal": 0.5}}
    """
    sp = sympy()
    f, z = _function_of_z(expression)
    a = parse_complex(point, "point")
    return {"residue": brief(sp.simplify(sp.residue(f, z, a)))}


@operation("university", "Complex analysis", "contour_integral('1/(z^2 + 1)', centre='I', radius=1)")
@time_limited(20)
def contour_integral(expression, centre=0, radius=1):
    """
    ∮ f(z) dz anticlockwise around the circle |z − centre| = radius, by the
    residue theorem: 2πi × (sum of residues inside the circle).

    Inputs:
        expression (str):        f(z).
        centre (number | str):   Circle centre, e.g. 0 or "I". Default 0.
        radius (number):         Circle radius (> 0). Default 1.

    Returns:
        dict: {"value": {"exact": "pi", ...}, "singularities_inside": [...]}

    Raises:
        ToolboxError: If a singularity lies on the circle itself.
    """
    sp = sympy()
    f, z = _function_of_z(expression)
    c = parse_complex(centre, "centre")
    r = sp.nsimplify(radius)
    if not r.is_positive:
        raise ToolboxError("'radius' must be greater than zero.")
    found = singularities(expression)["singularities"]
    inside, total = [], 0
    for s in found:
        p = parse_complex(s["point"]["exact"])
        distance = sp.simplify(sp.Abs(p - c))
        if sp.simplify(distance - r) == 0:
            raise ToolboxError(f"The singularity at {s['point']['exact']} lies on the contour.")
        if distance < r:
            inside.append(s["point"]["exact"])
            total += sp.residue(f, z, p)
    return {"value": brief(sp.simplify(2 * sp.pi * sp.I * total)), "singularities_inside": inside}


@operation("university", "Complex analysis", "laurent_series('exp(z)/z^2', 0, 4)")
@time_limited()
def laurent_series(expression, point=0, terms=6):
    """
    Laurent series of f(z) about a point (includes negative powers at a pole).

    Inputs:
        expression (str):      f(z).
        point (number | str):  Centre. Default 0.
        terms (int):           How many orders to include (1 to 20). Default 6.

    Returns:
        dict: {"series": "z^(-2) + 1/z + 1/2 + z/6 + O(z^4)", "principal_part": "1/z + z^(-2)"}
    """
    sp = sympy()
    f, z = _function_of_z(expression)
    a = parse_complex(point, "point")
    integer(terms, "terms", 1, 20)
    series = sp.series(f, z, a, terms)
    expansion = series.removeO()
    w = sp.Symbol("w")
    shifted = sp.expand(expansion.subs(z, w + a))
    principal = sum((t for t in sp.Add.make_args(shifted) if t.has(w) and t.as_powers_dict().get(w, 0) < 0),
                    sp.Integer(0))
    return {"series": pretty(series), "principal_part": pretty(principal.subs(w, z - a))}


@operation("university", "Complex analysis", "mobius_transform(1, 0, 0, 1, ['1', 'I', '2'])")
def mobius_transform(a, b, c, d, points):
    """
    Möbius (fractional linear) transformation w = (az + b)/(cz + d): images
    of points, the fixed points, and whether it is a valid transformation
    (ad − bc ≠ 0). Möbius maps send circles and lines to circles and lines.

    Inputs:
        a, b, c, d (number | str): Coefficients (may be complex, e.g. "I").
        points (list):             Points z to map.

    Returns:
        dict: {"images": [{"z": "2", "w": "1/2"}, ...], "fixed_points": [...], "determinant": "1"}
    """
    sp = sympy()
    A, B, C, D = (parse_complex(v, n) for v, n in ((a, "a"), (b, "b"), (c, "c"), (d, "d")))
    det = sp.simplify(A * D - B * C)
    if det == 0:
        raise ToolboxError("ad − bc = 0, so this is not a Möbius transformation.")
    if not isinstance(points, (list, tuple)) or len(points) > 100:
        raise ToolboxError("'points' must be a list of up to 100 points.")
    images = []
    for p in points:
        zv = parse_complex(p, "point")
        bottom = C * zv + D
        w = sp.oo if sp.simplify(bottom) == 0 else sp.simplify((A * zv + B) / bottom)
        images.append({"z": str(zv), "w": "∞" if w == sp.oo else str(sp.expand_complex(w))})
    z = sp.Symbol("z")
    fixed = sp.solve(sp.Eq(C * z ** 2 + (D - A) * z - B, 0), z) if (C != 0 or D != A or B != 0) else ["every point"]
    return {"images": images, "fixed_points": [str(f) for f in fixed], "determinant": str(det)}
