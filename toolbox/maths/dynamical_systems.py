"""
toolbox/maths/dynamical_systems.py

Dynamical systems, chaos and the calculus of variations (advanced).

    fixed_points        fixed points of a 1D map x → f(x) or flow x' = f(x), and their stability
    logistic_map        orbit of x → r·x(1 - x): fixed point, period-k cycle or chaos
    lyapunov_exponent   average exponential rate of separation for a 1D map (> 0 means chaos)
    phase_plane         equilibria of a 2D system x' = f(x, y), y' = g(x, y) and their
                        type (node, saddle, spiral, centre) from the Jacobian
    euler_lagrange      Euler-Lagrange equation of a functional ∫ L(x, y, y') dx,
                        solved when possible (with boundary conditions)

Every public function is registered with @operation. All functions return
JSON-friendly values and raise ToolboxError on bad input.
"""

import math
import re

from ..errors import ToolboxError
from ._core import (brief, clean, integer, number, operation, parse_equation, parse_expression, pretty, symbol,
                    sympy, sympy_number, text, time_limited)


MAX_ITERATIONS = 100_000


def _map(expression, variable):
    """
    Parse a one-variable map and build a fast numeric version.

    Inputs:
        expression (str): f(x).
        variable (str):   The variable name.

    Returns:
        tuple: (x symbol, f expression, numeric f, numeric f')
    """
    sp = sympy()
    x = symbol(variable)
    f = parse_expression(expression)
    if f.free_symbols - {x}:
        raise ToolboxError(f"The map may only use the variable {x.name}.")
    fn = sp.lambdify(x, f, modules=["math"])
    dfn = sp.lambdify(x, sp.diff(f, x), modules=["math"])
    return x, f, fn, dfn


def _numeric_roots(expr, x, low=-20, high=20, samples=4000):
    """
    Find the real roots of expr in [low, high] numerically: look for sign
    changes on a fine grid, then polish each with Newton's method (nsolve).

    Inputs:
        expr (sympy.Expr):  Expression in x.
        x (sympy.Symbol):   The variable.
        low, high (float):  Search interval.
        samples (int):      Grid points.

    Returns:
        list[sympy.Float]: The distinct roots found, in order.
    """
    sp = sympy()
    f = sp.lambdify(x, expr, modules=["math"])
    roots, previous = [], None
    for i in range(samples + 1):
        point = low + (high - low) * i / samples
        try:
            value = float(f(point))
        except (ValueError, ZeroDivisionError, OverflowError, TypeError):
            previous = None
            continue
        if previous is not None and previous[1] * value <= 0:
            try:
                root = sp.nsolve(expr, x, (previous[0] + point) / 2)
                if low <= root <= high and all(abs(root - r) > 1e-9 for r in roots):
                    roots.append(sp.Float(root, 15))
            except (ValueError, ZeroDivisionError, TypeError):
                pass
        previous = (point, value)
    return sorted(roots)


@operation("advanced", "Dynamical systems", "fixed_points('3x(1 - x)', kind='map')")
@time_limited(20)
def fixed_points(expression, kind="map", variable="x"):
    """
    Fixed points and their stability.

        map  x_{n+1} = f(x_n):  fixed point where f(x*) = x*;
             stable if |f'(x*)| < 1, unstable if |f'(x*)| > 1.
        flow dx/dt = f(x):      equilibrium where f(x*) = 0;
             stable if f'(x*) < 0, unstable if f'(x*) > 0.

    Inputs:
        expression (str): f(x), e.g. "3x(1 - x)" or "x - x^3".
        kind (str):       "map" (default) or "flow".
        variable (str):   The variable. Default "x".

    Returns:
        dict: {"fixed_points": [{"point", "derivative", "stability"}], "kind"}
    """
    sp = sympy()
    kind = text(kind, "kind").lower()
    if kind not in ("map", "flow"):
        raise ToolboxError("'kind' must be 'map' or 'flow'.")
    x = symbol(variable)
    f = parse_expression(expression)
    if f.free_symbols - {x}:
        raise ToolboxError(f"The function may only use the variable {x.name}.")
    xr = sp.Symbol(x.name, real=True)
    f = f.subs(x, xr)
    equation = f - xr if kind == "map" else f
    points = sp.solveset(equation, xr, domain=sp.S.Reals)
    method = "exact"
    if not isinstance(points, sp.FiniteSet):
        points = _numeric_roots(equation, xr)
        method = "numerical (searched -20 ≤ x ≤ 20)"
        if not points:
            raise ToolboxError("No fixed points were found (none exactly, none numerically in [-20, 20]).")
    df = sp.diff(f, xr)
    out = []
    for p in sorted(points, key=lambda v: float(sp.N(v))):
        slope = sp.simplify(df.subs(xr, p))
        s = float(sp.N(slope))
        if kind == "map":
            stability = ("stable (attracting)" if abs(s) < 1 - 1e-12 else
                         "unstable (repelling)" if abs(s) > 1 + 1e-12 else "neutral (|f'| = 1, test is inconclusive)")
        else:
            stability = ("stable" if s < -1e-12 else "unstable" if s > 1e-12 else
                         "semi-stable / inconclusive (f' = 0)")
        out.append({"point": brief(p), "derivative": brief(slope), "stability": stability})
    return {"kind": kind, "fixed_points": out, "method": method,
            "rule": "|f'(x*)| < 1 means stable" if kind == "map" else "f'(x*) < 0 means stable"}


@operation("advanced", "Dynamical systems: chaos", "logistic_map(3.2, 0.2)")
def logistic_map(r, x0=0.5, iterations=1000, show=20):
    """
    Iterate the logistic map x_{n+1} = r·x_n·(1 - x_n) and describe the
    long-run behaviour: settles to a fixed point, a period-k cycle, or chaos
    (positive Lyapunov exponent).

    Inputs:
        r (float):        Growth parameter, 0 to 4.
        x0 (float):       Starting value, 0 to 1.
        iterations (int): Iterations to run (100 to 100 000).
        show (int):       How many first values to list (0 to 200).

    Returns:
        dict: {"first_values", "long_run_values", "behaviour": "fixed point" | "period 2 cycle"
               | "chaotic", "period", "lyapunov_exponent"}
    """
    number(r, "r")
    number(x0, "x0")
    if not 0 <= r <= 4:
        raise ToolboxError("'r' must be between 0 and 4 (otherwise the orbit escapes [0, 1]).")
    if not 0 <= x0 <= 1:
        raise ToolboxError("'x0' must be between 0 and 1.")
    integer(iterations, "iterations", 100, MAX_ITERATIONS)
    integer(show, "show", 0, 200)
    x, orbit, lyap, counted = float(x0), [float(x0)], 0.0, 0
    for n in range(iterations):
        derivative = abs(r * (1 - 2 * x))
        if n >= iterations // 2 and derivative > 0:
            lyap += math.log(derivative)
            counted += 1
        x = r * x * (1 - x)
        orbit.append(x)
    exponent = lyap / counted if counted else float("-inf")
    tail = orbit[-64:]
    period = None
    for p in (1, 2, 4, 8, 16, 32, 3, 5, 6, 7):
        if all(abs(tail[-1 - i] - tail[-1 - i - p]) < 1e-6 for i in range(32)):
            period = p
            break
    if period == 1:
        behaviour = "converges to a fixed point"
    elif period:
        behaviour = f"settles into a period-{period} cycle"
    elif exponent > 0:
        behaviour = "chaotic (positive Lyapunov exponent: nearby starts separate exponentially)"
    else:
        behaviour = "not settled yet (slow convergence or long period)"
    result = {"r": r, "x0": x0, "first_values": [clean(round(v, 10)) for v in orbit[:show]],
              "behaviour": behaviour, "period": period,
              "lyapunov_exponent": clean(round(exponent, 6)) if math.isfinite(exponent) else None,
              "fixed_point": clean(1 - 1 / r) if r > 1 else 0.0}
    if period:
        result["cycle_values"] = sorted({round(v, 8) for v in tail[-period:]})
    else:
        result["long_run_values"] = [clean(round(v, 8)) for v in tail[-10:]]
    return result


@operation("advanced", "Dynamical systems: chaos", "lyapunov_exponent('4x(1 - x)', 0.3)")
def lyapunov_exponent(expression, x0, iterations=10_000, transient=1000, variable="x"):
    """
    Lyapunov exponent of a 1D map: λ = average of ln|f'(x_n)| along the orbit.
    λ < 0: orbits converge (stable); λ > 0: chaos (sensitive dependence).

    Inputs:
        expression (str): f(x), e.g. "4x(1 - x)", "2x mod 1" is not supported (use smooth maps).
        x0 (float):       Starting point.
        iterations (int): Iterations averaged (100 to 100 000).
        transient (int):  Iterations discarded first (0 to 100 000).
        variable (str):   The variable. Default "x".

    Returns:
        dict: {"lyapunov_exponent", "interpretation", "final_value"}
    """
    number(x0, "x0")
    integer(iterations, "iterations", 100, MAX_ITERATIONS)
    integer(transient, "transient", 0, MAX_ITERATIONS)
    _, _, f, df = _map(expression, variable)
    x = float(x0)
    try:
        for _ in range(transient):
            x = float(f(x))
        total, used = 0.0, 0
        for _ in range(iterations):
            d = abs(float(df(x)))
            if d > 0:
                total += math.log(d)
                used += 1
            x = float(f(x))
            if not math.isfinite(x) or abs(x) > 1e100:
                raise ToolboxError("The orbit escapes to infinity; the exponent is not defined.")
    except (ValueError, ZeroDivisionError, OverflowError, TypeError):
        raise ToolboxError("The orbit left the map's domain.")
    if not used:
        return {"lyapunov_exponent": None, "interpretation": "f'(x) = 0 along the orbit (super-stable)."}
    lam = total / used
    return {"lyapunov_exponent": clean(round(lam, 6)),
            "interpretation": ("chaotic (λ > 0)" if lam > 1e-3 else
                               "stable / periodic (λ < 0)" if lam < -1e-3 else "borderline (λ ≈ 0)"),
            "final_value": clean(round(x, 10))}


@operation("advanced", "Dynamical systems", "phase_plane(['y', '-x - y'])")
@time_limited(20)
def phase_plane(system, variables=("x", "y")):
    """
    Phase-plane analysis of x' = f(x, y), y' = g(x, y): find the equilibria
    and classify each from the eigenvalues of the Jacobian matrix there.

    Inputs:
        system (list[str]): [f, g], e.g. ["y", "-x - y"] or ["x(3 - x - 2y)", "y(2 - x - y)"].
        variables (list):   The two variable names. Default ["x", "y"].

    Returns:
        dict: {"equilibria": [{"point", "jacobian", "eigenvalues", "type", "stable"}]}
    """
    sp = sympy()
    if not isinstance(system, (list, tuple)) or len(system) != 2:
        raise ToolboxError("'system' must be two formulas [f, g] for x' and y'.")
    if not isinstance(variables, (list, tuple)) or len(variables) != 2:
        raise ToolboxError("'variables' must be two names.")
    x, y = sp.Symbol(symbol(variables[0]).name, real=True), sp.Symbol(symbol(variables[1]).name, real=True)
    exprs = [parse_expression(str(e)).subs({sp.Symbol(x.name): x, sp.Symbol(y.name): y}) for e in system]
    if any(e.free_symbols - {x, y} for e in exprs):
        raise ToolboxError(f"The formulas may only use {x.name} and {y.name}.")
    J = sp.Matrix(exprs).jacobian([x, y])
    solutions = sp.solve(exprs, [x, y], dict=True)
    if not solutions:
        return {"equilibria": [], "note": "No equilibrium points were found."}
    out = []
    for sol in solutions[:20]:
        px, py = sol.get(x, x), sol.get(y, y)
        if px.free_symbols or py.free_symbols:
            out.append({"point": [str(px), str(py)], "type": "a whole curve of equilibria"})
            continue
        if not (px.is_real and py.is_real):
            continue
        Jp = J.subs({x: px, y: py})
        tr, det = sp.simplify(Jp.trace()), sp.simplify(Jp.det())
        eigen = [sp.simplify(e) for e, m in Jp.eigenvals().items() for _ in range(m)]
        t, d = float(tr), float(det)
        disc = t * t - 4 * d
        if abs(d) < 1e-12:
            kind, stable = "degenerate (zero eigenvalue): linearisation is inconclusive", None
        elif d < 0:
            kind, stable = "saddle point", False
        elif abs(t) < 1e-12:
            kind, stable = "centre (for the linearisation; nonlinear terms may change it)", None
        elif disc < -1e-12:
            kind, stable = ("stable spiral" if t < 0 else "unstable spiral"), t < 0
        elif abs(disc) <= 1e-12:
            kind, stable = ("stable degenerate node" if t < 0 else "unstable degenerate node"), t < 0
        else:
            kind, stable = ("stable node" if t < 0 else "unstable node"), t < 0
        out.append({"point": [str(px), str(py)], "jacobian": [[pretty(v) for v in Jp.row(i)] for i in range(2)],
                    "trace": brief(tr), "determinant": brief(det), "eigenvalues": [str(e) for e in eigen],
                    "type": kind, "stable": stable})
    return {"system": [f"{x.name}' = {pretty(exprs[0])}", f"{y.name}' = {pretty(exprs[1])}"],
            "jacobian": [[pretty(v) for v in J.row(i)] for i in range(2)], "equilibria": out}


@operation("advanced", "Calculus of variations", "euler_lagrange(\"y'^2\", boundary={'y(0)': 0, 'y(1)': 2})")
@time_limited(30)
def euler_lagrange(lagrangian, function="y", variable="x", boundary=None):
    """
    Euler-Lagrange equation of the functional J[y] = ∫ L(x, y, y') dx:
        ∂L/∂y - d/dx (∂L/∂y') = 0,
    whose solutions are the curves that make J stationary (e.g. shortest
    paths, brachistochrone, least action). The ODE is solved when possible.

    Inputs:
        lagrangian (str): L in terms of x, y and y' (write y' or yp), e.g. "y'^2",
                          "sqrt(1 + y'^2)" (arc length), "y'^2/2 - y^2/2" (oscillator).
        function (str):   Name of the unknown function. Default "y".
        variable (str):   Independent variable. Default "x".
        boundary (dict | None): Boundary values like {"y(0)": 0, "y(1)": 2}.

    Returns:
        dict: {"dL/dy", "dL/dy'", "euler_lagrange_equation", "solution" | None}
    """
    sp = sympy()
    fname, xname = symbol(function).name, symbol(variable).name
    source = text(lagrangian, "lagrangian")
    source = re.sub(rf"(?<![A-Za-z_]){re.escape(fname)}(?:'|′)", f"{fname}p", source)
    L = parse_expression(source)
    x, Y, Yp = sp.Symbol(xname), sp.Symbol(fname), sp.Symbol(f"{fname}p")
    if L.free_symbols - {x, Y, Yp}:
        raise ToolboxError(f"L may only use {xname}, {fname} and {fname}'.")
    yfun = sp.Function(fname)(x)
    dLdy, dLdyp = sp.diff(L, Y), sp.diff(L, Yp)
    swap = {Y: yfun, Yp: yfun.diff(x)}
    equation = sp.simplify(dLdy.subs(swap) - sp.diff(dLdyp.subs(swap), x))
    result = {"lagrangian": pretty(lagrangian), "dL/dy": pretty(dLdy).replace(f"{fname}p", f"{fname}'"),
              "dL/dy'": pretty(dLdyp).replace(f"{fname}p", f"{fname}'"),
              "euler_lagrange_equation": f"{pretty(equation)} = 0".replace(f"Derivative({fname}({xname}), ({xname}, 2))",
                                                                          f"{fname}''").replace(
                  f"Derivative({fname}({xname}), {xname})", f"{fname}'").replace(f"{fname}({xname})", fname),
              "solution": None}
    if equation == 0:
        result["note"] = "The Euler-Lagrange equation is an identity: every curve makes J stationary."
        return result
    ics = None
    if boundary:
        if not isinstance(boundary, dict):
            raise ToolboxError("'boundary' must be a dict such as {'y(0)': 0, 'y(1)': 2}.")
        ics = {}
        for key, value in boundary.items():
            match = re.match(rf"^\s*{re.escape(fname)}\(\s*(.+?)\s*\)\s*$", str(key))
            if not match:
                raise ToolboxError(f"Boundary condition '{key}' must look like {fname}(0).")
            ics[yfun.subs(x, sympy_number(match.group(1), "boundary point"))] = sympy_number(value, str(key))
    try:
        solution = sp.dsolve(sp.Eq(equation, 0), yfun, ics=ics)
        solutions = solution if isinstance(solution, list) else [solution]
        result["solution"] = [f"{fname} = {pretty(sp.simplify(s.rhs))}" for s in solutions]
    except (NotImplementedError, ValueError) as error:
        result["note"] = f"The equation could not be solved in closed form ({error})."
    return result
