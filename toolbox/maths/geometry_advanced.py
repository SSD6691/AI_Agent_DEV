"""
toolbox/maths/geometry_advanced.py

Topology, differential geometry, tensors and functional analysis (advanced).

    Topology            euler_characteristic (V - E + F, genus, named surfaces)
    Curves              curve_geometry (tangent, normal, binormal, curvature, torsion, arc length)
    Surfaces            surface_curvature (fundamental forms, Gaussian and mean curvature)
    Riemannian geometry christoffel_symbols (Γ, Ricci tensor and scalar curvature of a metric)
    Tensors             tensor_operation (Einstein summation: contraction, outer products, ...)
    Function spaces     lp_norm (vectors and functions, p = 1, 2, ..., ∞),
                        function_inner_product (⟨f, g⟩ = ∫ f g w dx, orthogonality, angle)

Every public function is registered with @operation. All functions return
JSON-friendly values and raise ToolboxError on bad input.
"""

import math
import re

from ..errors import ToolboxError
from ._core import (brief, clean, integer, number, number_list, operation, parse_expression, pretty, symbol, sympy,
                    sympy_number, text, time_limited)


_SURFACES = {
    "sphere": (2, True, 0), "torus": (0, True, 1), "double torus": (-2, True, 2), "triple torus": (-4, True, 3),
    "disc": (1, True, None), "disk": (1, True, None), "cylinder": (0, True, None), "annulus": (0, True, None),
    "mobius strip": (0, False, None), "möbius strip": (0, False, None),
    "projective plane": (1, False, None), "klein bottle": (0, False, None),
    "tetrahedron": (2, True, 0), "cube": (2, True, 0), "octahedron": (2, True, 0),
    "dodecahedron": (2, True, 0), "icosahedron": (2, True, 0),
}


@operation("advanced", "Topology", "euler_characteristic(vertices=8, edges=12, faces=6)")
def euler_characteristic(vertices=None, edges=None, faces=None, surface=None, genus=None):
    """
    Euler characteristic χ, a topological invariant.

    * From a polyhedron/graph on a surface: χ = V - E + F; for a closed
      orientable surface the genus (number of holes) is g = (2 - χ)/2.
    * From a named surface ("sphere", "torus", "klein bottle", "projective plane", ...).
    * From the genus g of a closed orientable surface: χ = 2 - 2g.

    Inputs:
        vertices, edges, faces (int | None): Counts V, E, F.
        surface (str | None):                A surface name.
        genus (int | None):                  Number of holes.

    Returns:
        dict: {"chi", "genus" (if orientable closed), "orientable", "interpretation"}
    """
    if surface is not None:
        name = text(surface, "surface").lower()
        if name not in _SURFACES:
            raise ToolboxError(f"Unknown surface. Known: {', '.join(sorted(_SURFACES))}.")
        chi, orientable, g = _SURFACES[name]
        return {"surface": name, "chi": chi, "orientable": orientable, "genus": g}
    if genus is not None:
        integer(genus, "genus", 0, 10 ** 6)
        return {"genus": genus, "chi": 2 - 2 * genus, "formula": "χ = 2 - 2g (closed orientable surface)"}
    if None in (vertices, edges, faces):
        raise ToolboxError("Give vertices, edges and faces, or a 'surface' name, or a 'genus'.")
    for value, name in ((vertices, "vertices"), (edges, "edges"), (faces, "faces")):
        integer(value, name, 0, 10 ** 12)
    chi = vertices - edges + faces
    result = {"V": vertices, "E": edges, "F": faces, "chi": chi, "formula": f"{vertices} - {edges} + {faces} = {chi}"}
    if chi <= 2 and chi % 2 == 0:
        g = (2 - chi) // 2
        result["genus_if_closed_orientable"] = g
        result["interpretation"] = ("a sphere-like surface (Euler's polyhedron formula V - E + F = 2)" if g == 0 else
                                    f"a surface with {g} hole{'s' if g > 1 else ''} (e.g. a torus for 1)")
    else:
        result["interpretation"] = "not a closed orientable surface (odd χ or χ > 2): e.g. a disc or projective plane"
    return result


# ---------------------------------------------------------------------------
# Differential geometry of curves and surfaces
# ---------------------------------------------------------------------------

def _components(components, count, name):
    """
    Parse a list of component formulas.

    Inputs:
        components (list[str]): The formulas.
        count (tuple[int]):     Allowed lengths.
        name (str):             Name for error messages.

    Returns:
        list[sympy.Expr]: The expressions.
    """
    if not isinstance(components, (list, tuple)) or len(components) not in count:
        raise ToolboxError(f"'{name}' must be a list of {' or '.join(map(str, count))} formulas.")
    return [parse_expression(str(c)) for c in components]


@operation("advanced", "Differential geometry: curves", "curve_geometry(['cos(t)', 'sin(t)', 't'], at=0)")
@time_limited(30)
def curve_geometry(curve, variable="t", at=None, start=None, end=None):
    """
    Frenet-Serret geometry of a parametric curve r(t) in 2D or 3D:
        unit tangent T = r'/|r'|, curvature κ = |r' × r''|/|r'|³,
        torsion τ = (r' × r'')·r''' / |r' × r''|² (3D), normal N, binormal B = T × N,
        and the arc length ∫|r'(t)| dt between start and end.

    Inputs:
        curve (list[str]):  [x(t), y(t)] or [x(t), y(t), z(t)], e.g. a helix ["cos(t)", "sin(t)", "t"].
        variable (str):     The parameter. Default "t".
        at (number | str | None): Parameter value where T, N, B, κ, τ are evaluated.
        start, end (number | str | None): Limits for the arc length.

    Returns:
        dict: {"curvature", "torsion" (3D), "speed", "at_point": {...}, "arc_length"}
    """
    sp = sympy()
    t = sp.Symbol(symbol(variable).name, real=True)
    r = [c.subs(sp.Symbol(t.name), t) for c in _components(curve, (2, 3), "curve")]
    if any(c.free_symbols - {t} for c in r):
        raise ToolboxError(f"The curve may only use the parameter {t.name}.")
    planar = len(r) == 2
    R = sp.Matrix(r + [0] if planar else r)
    d1, d2, d3 = R.diff(t), R.diff(t, 2), R.diff(t, 3)
    speed = sp.simplify(sp.sqrt(d1.dot(d1)))
    cross = d1.cross(d2)
    cross_norm = sp.simplify(sp.sqrt(cross.dot(cross)))
    kappa = sp.simplify(cross_norm / speed ** 3)
    result = {"curve": [pretty(c) for c in r], "speed |r'|": pretty(speed), "curvature": pretty(kappa)}
    tau = None
    if not planar:
        tau = sp.simplify(cross.dot(d3) / cross.dot(cross)) if sp.simplify(cross.dot(cross)) != 0 else sp.Integer(0)
        result["torsion"] = pretty(tau)
    else:
        signed = sp.simplify((d1[0] * d2[1] - d1[1] * d2[0]) / speed ** 3)
        result["signed_curvature"] = pretty(signed)
    if at is not None:
        t0 = sympy_number(at, "at")
        v = [sp.simplify(e.subs(t, t0)) for e in (d1, d2)]
        s0 = sp.sqrt(v[0].dot(v[0]))
        if s0 == 0:
            raise ToolboxError("The curve is not regular here (r'(t) = 0), so T, N, B are undefined.")
        T = sp.simplify(v[0] / s0)
        c0 = v[0].cross(v[1])
        point = {"t": str(t0), "position": [str(sp.simplify(c.subs(t, t0))) for c in r],
                 "tangent_T": [str(x) for x in (T[:2] if planar else T)],
                 "curvature": brief(sp.simplify(kappa.subs(t, t0)))}
        if sp.simplify(c0.dot(c0)) != 0:
            B = sp.simplify(c0 / sp.sqrt(c0.dot(c0)))
            N = sp.simplify(B.cross(T))
            point["normal_N"] = [str(x) for x in (N[:2] if planar else N)]
            if not planar:
                point["binormal_B"] = [str(x) for x in B]
                point["torsion"] = brief(sp.simplify(tau.subs(t, t0)))
            if point["curvature"]["decimal"] not in (0, 0.0, None):
                point["radius_of_curvature"] = brief(sp.simplify(1 / kappa.subs(t, t0)))
        else:
            point["note"] = "Curvature is 0 here (straight), so N and B are undefined."
        result["at_point"] = point
    if start is not None and end is not None:
        a, b = sympy_number(start, "start"), sympy_number(end, "end")
        length = sp.integrate(speed, (t, a, b))
        if length.has(sp.Integral):
            from scipy.integrate import quad
            f = sp.lambdify(t, speed, modules=["math"])
            value, _ = quad(f, float(a), float(b), limit=200)
            result["arc_length"] = {"exact": None, "decimal": clean(value)}
        else:
            result["arc_length"] = brief(sp.simplify(length))
    return result


@operation("advanced", "Differential geometry: surfaces", "surface_curvature('x^2 + y^2', at=[0, 0])")
@time_limited(30)
def surface_curvature(surface, variables=None, at=None):
    """
    Curvature of a surface, from the first fundamental form (E, F, G) and
    the second fundamental form (L, M, N):
        Gaussian curvature K = (LN - M²)/(EG - F²),
        mean curvature     H = (EN - 2FM + GL) / (2(EG - F²)).
    K > 0: dome-like (elliptic), K < 0: saddle-like (hyperbolic), K = 0: flat in one direction.

    Inputs:
        surface (str | list[str]): A graph z = f(x, y) as one formula, e.g. "x^2 + y^2",
                                   or a parametrisation [x(u,v), y(u,v), z(u,v)].
        variables (list | None):   The two parameters (default x, y for a graph; u, v otherwise).
        at (list | None):          A parameter point where K and H are evaluated.

    Returns:
        dict: {"E", "F", "G", "L", "M", "N", "gaussian_curvature", "mean_curvature", "at_point"}
    """
    sp = sympy()
    if isinstance(surface, str):
        names = variables or ["x", "y"]
        u, v = [sp.Symbol(symbol(n).name, real=True) for n in names]
        f = parse_expression(surface).subs({sp.Symbol(u.name): u, sp.Symbol(v.name): v})
        X = sp.Matrix([u, v, f])
    else:
        names = variables or ["u", "v"]
        if not isinstance(names, (list, tuple)) or len(names) != 2:
            raise ToolboxError("'variables' must be two names.")
        u, v = [sp.Symbol(symbol(n).name, real=True) for n in names]
        X = sp.Matrix([c.subs({sp.Symbol(u.name): u, sp.Symbol(v.name): v})
                       for c in _components(surface, (3,), "surface")])
    if any(c.free_symbols - {u, v} for c in X):
        raise ToolboxError(f"The surface may only use {u.name} and {v.name}.")
    Xu, Xv = X.diff(u), X.diff(v)
    normal = Xu.cross(Xv)
    length = sp.sqrt(sp.simplify(normal.dot(normal)))
    if length == 0:
        raise ToolboxError("The parametrisation is degenerate (Xu × Xv = 0 everywhere).")
    n = normal / length
    E, F, G = [sp.simplify(e) for e in (Xu.dot(Xu), Xu.dot(Xv), Xv.dot(Xv))]
    L, M, N = [sp.simplify(e) for e in (X.diff(u, 2).dot(n), X.diff(u, v).dot(n), X.diff(v, 2).dot(n))]
    denominator = sp.simplify(E * G - F ** 2)
    K = sp.simplify((L * N - M ** 2) / denominator)
    H = sp.simplify((E * N - 2 * F * M + G * L) / (2 * denominator))
    result = {"first_fundamental_form": {"E": pretty(E), "F": pretty(F), "G": pretty(G)},
              "second_fundamental_form": {"L": pretty(L), "M": pretty(M), "N": pretty(N)},
              "gaussian_curvature": pretty(K), "mean_curvature": pretty(H)}
    if at is not None:
        if not isinstance(at, (list, tuple)) or len(at) != 2:
            raise ToolboxError("'at' must be two parameter values.")
        point = {u: sympy_number(at[0], "at"), v: sympy_number(at[1], "at")}
        k0, h0 = sp.simplify(K.subs(point)), sp.simplify(H.subs(point))
        disc = sp.simplify(h0 ** 2 - k0)
        k1, k2 = sp.simplify(h0 + sp.sqrt(disc)), sp.simplify(h0 - sp.sqrt(disc))
        k0v = float(sp.N(k0))
        result["at_point"] = {"point": [str(x) for x in at], "gaussian_curvature": brief(k0),
                              "mean_curvature": brief(h0), "principal_curvatures": [brief(k1), brief(k2)],
                              "type": ("elliptic (dome-like)" if k0v > 1e-12 else
                                       "hyperbolic (saddle-like)" if k0v < -1e-12 else "parabolic or flat")}
    return result


@operation("advanced", "Differential geometry: Riemannian", "christoffel_symbols([['r^2', 0], [0, 'r^2*sin(theta)^2']], ['theta', 'phi'])")
@time_limited(40)
def christoffel_symbols(metric, coordinates):
    """
    Christoffel symbols of a metric g_ij, and its curvature:
        Γ^k_ij = ½ g^kl (∂_i g_jl + ∂_j g_il - ∂_l g_ij),
        Ricci tensor R_ij and scalar curvature R = g^ij R_ij.
    (For a sphere of radius r, R = 2/r².)

    Inputs:
        metric (list[list[str]]): Symmetric n × n metric (n = 2 to 4), entries as formulas.
        coordinates (list[str]):  The n coordinate names, e.g. ["theta", "phi"].

    Returns:
        dict: {"christoffel": {"Γ^θ_φφ": "-sin(θ)cos(θ)", ...} (non-zero only),
               "ricci_tensor", "scalar_curvature", "flat": bool}
    """
    sp = sympy()
    if not isinstance(coordinates, (list, tuple)) or not 2 <= len(coordinates) <= 4:
        raise ToolboxError("'coordinates' must list 2 to 4 names.")
    xs = [symbol(c) for c in coordinates]
    n = len(xs)
    if not isinstance(metric, (list, tuple)) or len(metric) != n or any(
            not isinstance(r, (list, tuple)) or len(r) != n for r in metric):
        raise ToolboxError(f"'metric' must be a {n} × {n} table.")
    g = sp.Matrix([[parse_expression(str(v)) for v in row] for row in metric])
    if g != g.T:
        raise ToolboxError("The metric must be symmetric.")
    if sp.simplify(g.det()) == 0:
        raise ToolboxError("The metric is degenerate (determinant 0).")
    ginv = sp.simplify(g.inv())
    gamma = [[[sp.simplify(sum(ginv[k, l] * (sp.diff(g[j, l], xs[i]) + sp.diff(g[i, l], xs[j]) -
                                              sp.diff(g[i, j], xs[l])) for l in range(n)) / 2)
               for j in range(n)] for i in range(n)] for k in range(n)]
    shown = {}
    for k in range(n):
        for i in range(n):
            for j in range(i, n):
                if gamma[k][i][j] != 0:
                    shown[f"Γ^{xs[k].name}_{xs[i].name}{xs[j].name}"] = pretty(gamma[k][i][j])

    def riemann(r, s, m, v):   # R^r_{s m v}
        """
        One component R^r_{s m v} of the Riemann curvature tensor.

        Inputs:
            r, s, m, v (int): Index positions.

        Returns:
            sympy.Expr: The component.
        """
        value = sp.diff(gamma[r][v][s], xs[m]) - sp.diff(gamma[r][m][s], xs[v])
        value += sum(gamma[r][m][l] * gamma[l][v][s] - gamma[r][v][l] * gamma[l][m][s] for l in range(n))
        return value

    ricci = sp.Matrix(n, n, lambda s, v: sp.trigsimp(sp.simplify(sum(riemann(r, s, r, v) for r in range(n)))))
    scalar = sp.simplify(sum(ginv[s, v] * ricci[s, v] for s in range(n) for v in range(n)))
    return {"coordinates": [x.name for x in xs], "christoffel": shown or "all zero",
            "ricci_tensor": [[pretty(ricci[i, j]) for j in range(n)] for i in range(n)],
            "scalar_curvature": pretty(scalar),
            "flat": all(sp.simplify(riemann(r, s, m, v)) == 0 for r in range(n) for s in range(n)
                        for m in range(n) for v in range(n))}


# ---------------------------------------------------------------------------
# Tensors
# ---------------------------------------------------------------------------

_EINSUM_PATTERN = re.compile(r"^[a-z]*(,[a-z]*)*(->[a-z]*)?$")


@operation("advanced", "Tensor analysis", "tensor_operation('ii', [[[1, 2], [3, 4]]])")
def tensor_operation(spec, tensors):
    """
    Tensor algebra with Einstein's summation convention (repeated indices are
    summed). Examples:
        "ii"          trace of a matrix
        "ij->ji"      transpose
        "ij,jk->ik"   matrix product
        "i,j->ij"     outer product of two vectors
        "ijk,k->ij"   contract a 3-tensor with a vector
        "i,i"         dot product

    Inputs:
        spec (str):     Index specification (lowercase letters, commas, optional "->").
        tensors (list): The tensors as nested lists of numbers, one per comma-separated term.

    Returns:
        dict: {"result": number or nested list, "shape": [...]}
    """
    import numpy as np
    spec = text(spec, "spec").replace(" ", "")
    if not _EINSUM_PATTERN.match(spec):
        raise ToolboxError("'spec' may only use lowercase index letters, commas and '->', e.g. 'ij,jk->ik'.")
    if not isinstance(tensors, (list, tuple)) or not 1 <= len(tensors) <= 6:
        raise ToolboxError("'tensors' must be a list of 1 to 6 tensors (nested lists of numbers).")
    terms = spec.split("->")[0].split(",")
    if len(terms) != len(tensors):
        raise ToolboxError(f"The spec names {len(terms)} tensor(s) but {len(tensors)} were given.")
    arrays = []
    for i, (t, term) in enumerate(zip(tensors, terms)):
        try:
            a = np.array(t, dtype=float)
        except (ValueError, TypeError):
            raise ToolboxError(f"Tensor {i + 1} must be a (rectangular) nested list of numbers.")
        if a.size > 1_000_000 or a.ndim != len(term):
            raise ToolboxError(f"Tensor {i + 1} must have {len(term)} indices ('{term}') and at most 1 000 000 entries.")
        if not np.all(np.isfinite(a)):
            raise ToolboxError(f"Tensor {i + 1} contains a non-finite number.")
        arrays.append(a)
    out = np.einsum(spec, *arrays)
    if np.ndim(out) == 0:
        return {"spec": spec, "result": clean(float(out)), "shape": []}
    if out.size > 1_000_000:
        raise ToolboxError("The result is too large.")
    rounded = np.vectorize(lambda v: clean(float(v)))(out).tolist()
    return {"spec": spec, "result": rounded, "shape": list(out.shape)}


# ---------------------------------------------------------------------------
# Function spaces
# ---------------------------------------------------------------------------

def _numeric(expr, x):
    """
    Numeric version of a one-variable expression built by the safe parser.

    Inputs:
        expr (sympy.Expr):  The expression.
        x (sympy.Symbol):   Its variable.

    Returns:
        callable: f(float) -> float.
    """
    f = sympy().lambdify(x, expr, modules=["math"])
    return lambda value: float(f(value))


@operation("advanced", "Functional analysis", "lp_norm([3, 4], p=2)")
@time_limited(20)
def lp_norm(values, p=2, interval=None, variable="x"):
    """
    The Lp norm.
        vector:   ‖x‖_p = (Σ|x_i|^p)^(1/p),   ‖x‖_∞ = max|x_i|
        function: ‖f‖_p = (∫_a^b |f(x)|^p dx)^(1/p),   ‖f‖_∞ = max|f| on [a, b]

    Inputs:
        values (list | str): A vector of numbers, or a function of x as text.
        p (number | str):    p ≥ 1, or "inf". Default 2.
        interval (list | None): [a, b] for a function (required for functions).
        variable (str):      The function's variable. Default "x".

    Returns:
        dict: {"norm", "p", "exact" (for functions when found)}
    """
    sp = sympy()
    infinite = isinstance(p, str) and p.lower() in ("inf", "infinity", "oo", "∞")
    if not infinite:
        number(p, "p")
        if p < 1:
            raise ToolboxError("'p' must be at least 1 (or 'inf'); below 1 it is not a norm.")
    if isinstance(values, (list, tuple)):
        v = number_list(values, "values", 1, 1_000_000)
        if infinite:
            norm = max(abs(a) for a in v)
        else:
            biggest = max(abs(a) for a in v) or 1.0
            norm = biggest * sum((abs(a) / biggest) ** p for a in v) ** (1 / p)
        return {"type": "vector", "p": "∞" if infinite else p, "norm": clean(float(norm))}
    x = symbol(variable, real=True)
    f = parse_expression(text(values, "values")).subs(sp.Symbol(x.name), x)
    if f.free_symbols - {x}:
        raise ToolboxError(f"The function may only use {x.name}.")
    if not isinstance(interval, (list, tuple)) or len(interval) != 2:
        raise ToolboxError("Give 'interval' as [a, b] for a function.")
    a, b = sympy_number(interval[0], "interval"), sympy_number(interval[1], "interval")
    if not (a < b):
        raise ToolboxError("The interval must have a < b.")
    fn = _numeric(f, x)
    if infinite:
        from scipy.optimize import minimize_scalar
        grid = [float(a) + (float(b) - float(a)) * i / 2000 for i in range(2001)]
        best = max(grid, key=lambda s: abs(fn(s)))
        step = (float(b) - float(a)) / 2000
        res = minimize_scalar(lambda s: -abs(fn(s)), bounds=(max(float(a), best - step), min(float(b), best + step)),
                              method="bounded")
        return {"type": "function", "p": "∞", "norm": clean(max(abs(fn(best)), -res.fun)),
                "attained_near": clean(round(float(res.x), 8))}
    result = {"type": "function", "p": p, "interval": [str(a), str(b)]}
    exact = None
    if isinstance(p, int) and p <= 6:
        integrand = f ** p if p % 2 == 0 else sp.Abs(f) ** p
        integral = sp.integrate(integrand, (x, a, b))
        if not integral.has(sp.Integral):
            exact = sp.simplify(integral ** sp.Rational(1, p))
    if exact is not None:
        result.update({"norm": brief(exact)["decimal"], "exact": str(exact)})
    else:
        from scipy.integrate import quad
        value, _ = quad(lambda s: abs(fn(s)) ** p, float(a), float(b), limit=200)
        result["norm"] = clean(value ** (1 / p))
    return result


@operation("advanced", "Functional analysis", "function_inner_product('sin(x)', 'cos(x)', ['-pi', 'pi'])")
@time_limited(30)
def function_inner_product(f, g, interval, weight="1", variable="x"):
    """
    Inner product of two functions in L²: ⟨f, g⟩ = ∫_a^b f(x)·g(x)·w(x) dx,
    with the norms ‖f‖, ‖g‖, the angle between them, and whether they are
    orthogonal (e.g. sin and cos on [-π, π], or Legendre polynomials on [-1, 1]).

    Inputs:
        f (str):          First function.
        g (str):          Second function.
        interval (list):  [a, b].
        weight (str):     Weight function w(x) ≥ 0. Default "1".
        variable (str):   The variable. Default "x".

    Returns:
        dict: {"inner_product", "norm_f", "norm_g", "orthogonal", "angle_degrees", "cauchy_schwarz_holds"}
    """
    sp = sympy()
    x = symbol(variable, real=True)
    exprs = [parse_expression(text(e, name)).subs(sp.Symbol(x.name), x) for e, name in ((f, "f"), (g, "g"),
                                                                                          (weight, "weight"))]
    if any(e.free_symbols - {x} for e in exprs):
        raise ToolboxError(f"The functions may only use {x.name}.")
    F, G, W = exprs
    if not isinstance(interval, (list, tuple)) or len(interval) != 2:
        raise ToolboxError("'interval' must be [a, b].")
    a, b = sympy_number(interval[0], "interval"), sympy_number(interval[1], "interval")
    if not (a < b):
        raise ToolboxError("The interval must have a < b.")

    def integral(expr):
        """
        Integrate over [a, b], exactly if possible, otherwise numerically.

        Inputs:
            expr (sympy.Expr): The integrand in x.

        Returns:
            sympy.Expr: The value.
        """
        value = sp.integrate(sp.expand(expr), (x, a, b))
        if value.has(sp.Integral):
            from scipy.integrate import quad
            numeric, _ = quad(_numeric(expr, x), float(a), float(b), limit=200)
            return sp.Float(numeric)
        return sp.simplify(value)

    fg, ff, gg = integral(F * G * W), integral(F * F * W), integral(G * G * W)
    nf, ng = sp.sqrt(ff), sp.sqrt(gg)
    result = {"inner_product": brief(fg), "norm_f": brief(nf), "norm_g": brief(ng),
              "orthogonal": abs(float(sp.N(fg))) < 1e-12}
    if float(sp.N(nf)) > 0 and float(sp.N(ng)) > 0:
        cosine = max(-1.0, min(1.0, float(sp.N(fg / (nf * ng)))))
        result["angle_degrees"] = clean(math.degrees(math.acos(cosine)))
        result["cauchy_schwarz_holds"] = abs(float(sp.N(fg))) <= float(sp.N(nf * ng)) + 1e-12
    return result
