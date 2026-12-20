"""
toolbox/maths/differential_eq.py

Differential equations.

High school
    solve_ode             solve an ODE symbolically (separable, linear first-order,
                          homogeneous, exact, Bernoulli, constant-coefficient higher
                          order, ...), with optional initial conditions, and report
                          which type it is.
University
    solve_ode_system      systems of linear ODEs
    ode_numeric           Euler, Heun and Runge-Kutta 4 with a table of values
    solve_pde_first_order, heat_equation_1d, wave_equation_1d, laplace_equation_2d
Advanced (numerical PDEs)
    advection_equation_1d         upwind / Lax-Wendroff schemes, error vs. the exact solution
    heat_equation_crank_nicolson  implicit, unconditionally stable heat-equation solver

Writing ODEs: use y' and y'' (or dy/dx and d2y/dx2) for derivatives, e.g.
    "y' = x*y", "dy/dx + 2y = e^x", "y'' + 4y = 0", "y'' - 3y' + 2y = x".
The function is y and the independent variable is x unless you say otherwise.

Every public function is registered with @operation. All functions return
JSON-friendly values and raise ToolboxError on bad input.
"""

import math
import re

from ..errors import ToolboxError
from ._core import (brief, clean, integer, number, operation, parse_equation, parse_expression, pretty, sympy,
                    sympy_number, text, time_limited)


_MAX_ORDER = 6


def _rewrite_derivatives(equation, function, variable):
    """
    Replace derivative notation (y', y'', dy/dx, d2y/dx2) with helper names
    the safe parser can read: y' -> ydiff1, y'' -> ydiff2.

    Inputs:
        equation (str): The ODE text.
        function (str): Name of the unknown function, e.g. "y".
        variable (str): Independent variable, e.g. "x".

    Returns:
        str: The rewritten text.
    """
    f, v = re.escape(function), re.escape(variable)
    result = equation
    for order in range(_MAX_ORDER, 0, -1):
        # (?<![A-Za-z_]) instead of \b, so "3y'" (a number right before y) is matched too
        result = re.sub(rf"(?<![A-Za-z_]){f}(?:{'′' * order}|{chr(39) * order})", f"{function}diff{order}", result)
        result = re.sub(rf"(?<![A-Za-z_])d\^?{order}{f}/d{v}\^?{order}(?![A-Za-z_0-9])" if order > 1
                        else rf"(?<![A-Za-z_])d{f}/d{v}(?![A-Za-z_0-9])", f"{function}diff{order}", result)
    return result


@operation("high", "Differential equations (basic)", "solve_ode(\"y' = x*y\", initial_conditions={'y(0)': 1})")
@time_limited(20)
def solve_ode(equation, function="y", variable="x", initial_conditions=None):
    """
    Solve an ordinary differential equation.

    Inputs:
        equation (str):  e.g. "y' = x*y", "dy/dx + 2y = e^x", "y'' + 4y = 0".
        function (str):  The unknown function's name. Default "y".
        variable (str):  The independent variable. Default "x".
        initial_conditions (dict | None): e.g. {"y(0)": 1, "y'(0)": 0}.

    Returns:
        dict: {"solution": "y = C1*exp(x^2/2)" (or with constants found),
               "order": 1, "types": ["separable", "1st_linear", ...]}

    Raises:
        ToolboxError: If the equation cannot be read or solved.
    """
    sp = sympy()
    fname, vname = text(function, "function"), text(variable, "variable")
    x = sp.Symbol(vname)
    y = sp.Function(fname)(x)
    rewritten = _rewrite_derivatives(text(equation, "equation"), fname, vname)
    lhs, rhs = parse_equation(rewritten)
    replacements = {sp.Symbol(fname): y}
    order = 0
    for k in range(1, _MAX_ORDER + 1):
        helper = sp.Symbol(f"{fname}diff{k}")
        if helper in (lhs - rhs).free_symbols:
            replacements[helper] = y.diff(x, k)
            order = max(order, k)
    if order == 0:
        raise ToolboxError(f"No derivative of {fname} found. Write derivatives as {fname}' or d{fname}/d{vname}.")
    ode = sp.Eq(lhs.subs(replacements), rhs.subs(replacements))
    extra = (lhs - rhs).free_symbols - set(replacements) - {x}
    if extra:
        names = ", ".join(sorted(s.name for s in extra))
        raise ToolboxError(f"Unknown names in the equation: {names}. The function is {fname}({vname}).")

    ics = None
    if initial_conditions:
        if not isinstance(initial_conditions, dict):
            raise ToolboxError("'initial_conditions' must be a dict such as {'y(0)': 1, \"y'(0)\": 0}.")
        ics = {}
        pattern = re.compile(rf"^\s*{re.escape(fname)}('*)\(\s*(.+?)\s*\)\s*$")
        for key, value in initial_conditions.items():
            match = pattern.match(str(key))
            if not match:
                raise ToolboxError(f"Initial condition '{key}' must look like {fname}(0) or {fname}'(0).")
            k = len(match.group(1))
            point = sympy_number(match.group(2), "initial point")
            target = y if k == 0 else y.diff(x, k)
            ics[target.subs(x, point)] = sympy_number(value, str(key))
    types = [t for t in sp.classify_ode(ode, y) if not t.endswith("_Integral")][:5]
    solution = sp.dsolve(ode, y, ics=ics)
    solutions = solution if isinstance(solution, list) else [solution]
    return {"solution": [f"{fname} = {pretty(sp.simplify(s.rhs))}" for s in solutions] if len(solutions) > 1
            else f"{fname} = {pretty(sp.simplify(solutions[0].rhs))}",
            "order": order, "types": types,
            "note": "C1, C2, ... are arbitrary constants." if not ics else ""}


# ===========================================================================
# UNIVERSITY: systems of ODEs, numeric solvers, partial differential equations
# ===========================================================================




@operation("university", "Differential equations: systems and numerics", "solve_ode_system([\"x' = 3x + 4y\", \"y' = -4x + 3y\"])")
@time_limited(30)
def solve_ode_system(equations, functions=("x", "y"), variable="t", initial_conditions=None):
    """
    Solve a system of first-order linear ODEs, e.g. x' = 3x + 4y, y' = −4x + 3y.

    Inputs:
        equations (list[str]):  One equation per function, using x' (or dx/dt) for derivatives.
        functions (list[str]):  Names of the unknown functions. Default ["x", "y"].
        variable (str):         Independent variable. Default "t".
        initial_conditions (dict | None): e.g. {"x(0)": 1, "y(0)": 0}.

    Returns:
        dict: {"solution": ["x = ...", "y = ..."]}
    """
    sp = sympy()
    if not isinstance(equations, (list, tuple)) or not 1 <= len(equations) <= 4:
        raise ToolboxError("'equations' must be a list of 1 to 4 equations.")
    if not isinstance(functions, (list, tuple)) or len(functions) != len(equations):
        raise ToolboxError("Give one function name per equation.")
    t = sp.Symbol(text(variable, "variable"))
    funcs = {name: sp.Function(text(name, "function"))(t) for name in functions}
    system = []
    for eq in equations:
        rewritten = text(eq, "equation")
        for name in functions:
            rewritten = _rewrite_derivatives(rewritten, name, variable)
        lhs, rhs = parse_equation(rewritten)
        replacements = {}
        for name, f in funcs.items():
            replacements[sp.Symbol(name)] = f
            for k in range(1, _MAX_ORDER + 1):
                replacements[sp.Symbol(f"{name}diff{k}")] = f.diff(t, k)
        system.append(sp.Eq(lhs.subs(replacements), rhs.subs(replacements)))
    ics = None
    if initial_conditions:
        ics = {}
        for key, value in initial_conditions.items():
            match = re.match(r"^\s*([A-Za-z]\w*)\(\s*(.+?)\s*\)\s*$", str(key))
            if not match or match.group(1) not in funcs:
                raise ToolboxError(f"Initial condition '{key}' must look like x(0) for one of {list(funcs)}.")
            ics[funcs[match.group(1)].subs(t, sympy_number(match.group(2)))] = sympy_number(value, str(key))
    solution = sp.dsolve(system, list(funcs.values()), ics=ics)
    return {"solution": [f"{s.lhs.func.__name__} = {pretty(sp.simplify(s.rhs))}" for s in solution]}


@operation("university", "Differential equations: systems and numerics", "ode_numeric('x*y', 0, 1, 1, steps=10, method='rk4')")
def ode_numeric(derivative, x0, y0, x_end, steps=10, method="rk4"):
    """
    Solve y' = f(x, y) numerically from (x0, y0) to x_end, showing the table
    of values. Methods: Euler, improved Euler (Heun) and Runge–Kutta 4.

    Inputs:
        derivative (str): f(x, y), the right-hand side of y' = f(x, y), e.g. "x*y".
        x0 (number):      Starting x.
        y0 (number):      Starting y.
        x_end (number):   Final x.
        steps (int):      Number of steps (1 to 10000). Default 10.
        method (str):     "euler", "heun" or "rk4" (default).

    Returns:
        dict: {"final_y": 1.648721, "step_size": 0.1, "table": [{"x": 0, "y": 1}, ...] (up to 101 rows)}
    """
    from .basic import evaluate
    from ._core import prepare_text
    formula = prepare_text(text(derivative, "derivative"))
    a, y, b = number(x0, "x0"), number(y0, "y0"), number(x_end, "x_end")
    integer(steps, "steps", 1, 10000)
    if method not in ("euler", "heun", "rk4"):
        raise ToolboxError("'method' must be 'euler', 'heun' or 'rk4'.")
    h = (b - a) / steps

    def f(xv, yv):
        """
        Evaluate f(x, y) for the numeric solver.

        Inputs:
            x (float): Independent variable.
            y (float): Current value of y.

        Returns:
            float: The slope.
        """
        value = evaluate(formula, {"x": xv, "y": yv})
        if isinstance(value, dict):
            raise ToolboxError("The derivative became complex.")
        return value

    x = a
    table = [{"x": clean(x, 10), "y": clean(y, 10)}]
    for _ in range(steps):
        if method == "euler":
            y = y + h * f(x, y)
        elif method == "heun":
            k1 = f(x, y)
            y = y + h / 2 * (k1 + f(x + h, y + h * k1))
        else:
            k1 = f(x, y)
            k2 = f(x + h / 2, y + h / 2 * k1)
            k3 = f(x + h / 2, y + h / 2 * k2)
            k4 = f(x + h, y + h * k3)
            y = y + h / 6 * (k1 + 2 * k2 + 2 * k3 + k4)
        x = x + h
        if not math.isfinite(y):
            raise ToolboxError("The solution blew up (became infinite).")
        table.append({"x": clean(x, 10), "y": clean(y, 10)})
    stride = max(1, len(table) // 100)
    return {"final_y": clean(y, 10), "step_size": clean(h, 12), "method": method, "table": table[::stride]}


@operation("university", "Partial differential equations", "solve_pde_first_order('2*u_x + 3*u_y = 0')")
@time_limited(30)
def solve_pde_first_order(equation):
    """
    Solve a first-order linear PDE in u(x, y), e.g. a·u_x + b·u_y + c·u = G(x, y),
    by the method of characteristics. Write u_x and u_y for the partial derivatives.

    Inputs:
        equation (str): e.g. "2*u_x + 3*u_y = 0" or "u_x + u_y + u = exp(x + 2*y)".

    Returns:
        dict: {"solution": "u = F(3x - 2y)"}  - F is an arbitrary function.
    """
    sp = sympy()
    x, y = sp.symbols("x y")
    u = sp.Function("u")(x, y)
    lhs, rhs = parse_equation(text(equation, "equation"))
    replacements = {sp.Symbol("u_x"): u.diff(x), sp.Symbol("u_y"): u.diff(y), sp.Symbol("u"): u}
    pde = sp.Eq(lhs.subs(replacements), rhs.subs(replacements))
    extra = (lhs - rhs).free_symbols - set(replacements) - {x, y}
    if extra:
        raise ToolboxError(f"Unknown names: {', '.join(s.name for s in extra)}. Use u, u_x, u_y, x and y.")
    solution = sp.pdsolve(pde)
    return {"solution": f"u = {pretty(sp.simplify(solution.rhs))}", "note": "F is an arbitrary function."}


@operation("university", "Partial differential equations", "heat_equation_1d('sin(pi*x)', length=1, alpha=1, time=0.1)")
def heat_equation_1d(initial, length=1, alpha=1, time=0.1, points=21, time_steps=None):
    """
    Numerically solve the 1D heat equation u_t = α·u_xx on 0 ≤ x ≤ L with the
    ends held at 0, starting from u(x, 0) = f(x) (explicit finite differences).

    Inputs:
        initial (str):        f(x), e.g. "sin(pi*x)".
        length (number):      L. Default 1.
        alpha (number):       Diffusivity α (> 0). Default 1.
        time (number):        Time to simulate to (> 0). Default 0.1.
        points (int):         Grid points in x (5 to 401). Default 21.
        time_steps (int | None): Steps in time (chosen automatically for stability if None).

    Returns:
        dict: {"x": [...], "u": [...] at the final time, "time_steps": int,
               "stability_ratio": r (must be ≤ 0.5)}
    """
    from .basic import evaluate
    from ._core import prepare_text
    formula = prepare_text(text(initial, "initial"))
    L, a, T = number(length, "length"), number(alpha, "alpha"), number(time, "time")
    if L <= 0 or a <= 0 or T <= 0:
        raise ToolboxError("'length', 'alpha' and 'time' must be greater than zero.")
    integer(points, "points", 5, 401)
    dx = L / (points - 1)
    if time_steps is None:
        time_steps = max(1, math.ceil(T * a / (0.4 * dx * dx)))
    integer(time_steps, "time_steps", 1, 2_000_000)
    dt = T / time_steps
    r = a * dt / (dx * dx)
    if r > 0.5:
        raise ToolboxError(f"Unstable: α·Δt/Δx² = {r:.3f} > 0.5. Use more time_steps.")
    if time_steps * points > 20_000_000:
        raise ToolboxError("Too much work; use fewer points or a shorter time.")
    xs = [i * dx for i in range(points)]
    u = [evaluate(formula, {"x": x}) for x in xs]
    u[0] = u[-1] = 0.0
    for _ in range(time_steps):
        u = [0.0] + [u[i] + r * (u[i + 1] - 2 * u[i] + u[i - 1]) for i in range(1, points - 1)] + [0.0]
    return {"x": [clean(x, 10) for x in xs], "u": [clean(v, 10) for v in u], "time_steps": time_steps,
            "stability_ratio": clean(r, 6)}


@operation("university", "Partial differential equations", "wave_equation_1d('sin(pi*x)', length=1, speed=1, time=0.5)")
def wave_equation_1d(initial, length=1, speed=1, time=0.5, points=41):
    """
    Numerically solve the 1D wave equation u_tt = c²·u_xx (a vibrating
    string fixed at both ends), starting at rest from shape u(x, 0) = f(x).

    Inputs:
        initial (str):   Initial shape f(x).
        length (number): L. Default 1.
        speed (number):  Wave speed c (> 0). Default 1.
        time (number):   Time to simulate to. Default 0.5.
        points (int):    Grid points in x (5 to 401). Default 41.

    Returns:
        dict: {"x": [...], "u": [...], "time_steps": int, "courant_number": 0.9}
    """
    from .basic import evaluate
    from ._core import prepare_text
    formula = prepare_text(text(initial, "initial"))
    L, c, T = number(length, "length"), number(speed, "speed"), number(time, "time")
    if L <= 0 or c <= 0 or T <= 0:
        raise ToolboxError("'length', 'speed' and 'time' must be greater than zero.")
    integer(points, "points", 5, 401)
    dx = L / (points - 1)
    steps = max(1, math.ceil(T * c / (0.9 * dx)))
    dt = T / steps
    s = (c * dt / dx) ** 2
    xs = [i * dx for i in range(points)]
    previous = [evaluate(formula, {"x": x}) for x in xs]
    previous[0] = previous[-1] = 0.0
    current = [0.0] + [previous[i] + s / 2 * (previous[i + 1] - 2 * previous[i] + previous[i - 1])
                       for i in range(1, points - 1)] + [0.0]
    for _ in range(steps - 1):
        nxt = [0.0] + [2 * current[i] - previous[i] + s * (current[i + 1] - 2 * current[i] + current[i - 1])
                       for i in range(1, points - 1)] + [0.0]
        previous, current = current, nxt
    return {"x": [clean(x, 10) for x in xs], "u": [clean(v, 10) for v in current], "time_steps": steps,
            "courant_number": clean(math.sqrt(s), 6)}


@operation("university", "Partial differential equations", "laplace_equation_2d(top=100, bottom=0, left=0, right=0)")
def laplace_equation_2d(top=0, bottom=0, left=0, right=0, grid=21, tolerance=1e-6):
    """
    Steady-state temperature in a square plate (Laplace's equation ∇²u = 0)
    with fixed temperatures on the four edges, by Gauss–Seidel iteration.

    Inputs:
        top, bottom, left, right (number): Edge temperatures.
        grid (int):        Grid points per side (5 to 101). Default 21.
        tolerance (number): Stop when the biggest change is below this. Default 1e-6.

    Returns:
        dict: {"centre_value": 25.0, "iterations": int, "grid": [[...]] (rows, top first)}
    """
    for name, v in (("top", top), ("bottom", bottom), ("left", left), ("right", right)):
        number(v, name)
    integer(grid, "grid", 5, 101)
    tol = number(tolerance, "tolerance")
    n = grid
    u = [[0.0] * n for _ in range(n)]
    for j in range(n):
        u[0][j], u[n - 1][j] = float(top), float(bottom)
    for i in range(1, n - 1):
        u[i][0], u[i][n - 1] = float(left), float(right)
    iterations = 0
    while iterations < 20000:
        biggest = 0.0
        for i in range(1, n - 1):
            for j in range(1, n - 1):
                new = (u[i - 1][j] + u[i + 1][j] + u[i][j - 1] + u[i][j + 1]) / 4
                biggest = max(biggest, abs(new - u[i][j]))
                u[i][j] = new
        iterations += 1
        if biggest < tol:
            break
    return {"centre_value": clean(u[n // 2][n // 2], 6), "iterations": iterations,
            "grid": [[clean(v, 4) for v in row] for row in u]}


# ===========================================================================
# Advanced: numerical PDE schemes
# ===========================================================================

@operation("advanced", "Numerical PDEs", "advection_equation_1d('exp(-100(x - 0.3)^2)', speed=1, time=0.4)")
def advection_equation_1d(initial, speed=1, time=0.5, length=1, points=101, scheme="lax-wendroff", courant=0.8):
    """
    Numerically solve the advection (transport) equation u_t + c·u_x = 0 on
    0 ≤ x < L with periodic ends. The exact solution is the starting shape
    moved a distance c·t, so the numerical error is reported too.

    Schemes: "upwind" (first order, smears the wave) or "lax-wendroff"
    (second order, can wiggle). Both are stable when the Courant number
    |c|·Δt/Δx ≤ 1 (CFL condition).

    Inputs:
        initial (str):    Starting shape f(x), e.g. "exp(-100(x - 0.3)^2)" or "sin(2pi x)".
        speed (number):   Wave speed c (non-zero). Default 1.
        time (number):    Time to simulate to (> 0). Default 0.5.
        length (number):  L. Default 1.
        points (int):     Grid points (10 to 2001). Default 101.
        scheme (str):     "upwind" or "lax-wendroff" (default).
        courant (number): Courant number to use (0 < C ≤ 1). Default 0.8.

    Returns:
        dict: {"x", "u" (final), "exact" (final), "max_error", "time_steps", "courant_number"}
    """
    from .basic import evaluate
    from ._core import prepare_text
    formula = prepare_text(text(initial, "initial"))
    c, T, L = number(speed, "speed"), number(time, "time"), number(length, "length")
    if c == 0 or T <= 0 or L <= 0:
        raise ToolboxError("'speed' must be non-zero and 'time', 'length' greater than zero.")
    integer(points, "points", 10, 2001)
    if not 0 < number(courant, "courant") <= 1:
        raise ToolboxError("'courant' must be between 0 and 1 (the CFL stability condition).")
    scheme = text(scheme, "scheme").lower()
    if scheme not in ("upwind", "lax-wendroff"):
        raise ToolboxError("'scheme' must be 'upwind' or 'lax-wendroff'.")
    dx = L / points
    steps = max(1, math.ceil(abs(c) * T / (courant * dx)))
    if steps * points > 20_000_000:
        raise ToolboxError("Too much work; use fewer points or a shorter time.")
    dt = T / steps
    C = c * dt / dx
    xs = [i * dx for i in range(points)]
    u = [evaluate(formula, {"x": x}) for x in xs]
    if any(isinstance(v, dict) for v in u):
        raise ToolboxError("The starting shape must be real-valued.")
    n = points
    for _ in range(steps):
        if scheme == "upwind":
            if c > 0:
                u = [u[i] - C * (u[i] - u[i - 1]) for i in range(n)]
            else:
                u = [u[i] - C * (u[(i + 1) % n] - u[i]) for i in range(n)]
        else:
            u = [u[i] - C / 2 * (u[(i + 1) % n] - u[i - 1]) + C * C / 2 * (u[(i + 1) % n] - 2 * u[i] + u[i - 1])
                 for i in range(n)]
    exact = [evaluate(formula, {"x": (x - c * T) % L}) for x in xs]
    error = max(abs(a - b) for a, b in zip(u, exact))
    return {"scheme": scheme, "x": [clean(x, 10) for x in xs], "u": [clean(v, 8) for v in u],
            "exact": [clean(v, 8) for v in exact], "max_error": clean(error, 10), "time_steps": steps,
            "courant_number": clean(abs(C), 6)}


@operation("advanced", "Numerical PDEs", "heat_equation_crank_nicolson('sin(pi*x)', time=0.1)")
def heat_equation_crank_nicolson(initial, length=1, alpha=1, time=0.1, points=51, time_steps=50):
    """
    Solve the 1D heat equation u_t = α·u_xx (ends held at 0) with the
    Crank-Nicolson scheme: implicit, second order in time and space, and
    stable for ANY time step (unlike the explicit method). Each step solves a
    tridiagonal system with the Thomas algorithm. For starts of the form
    "sin(k*pi*x)" on [0, 1] the exact solution e^(-α(kπ)²t)·sin(kπx) is compared.

    Inputs:
        initial (str):    f(x), e.g. "sin(pi*x)".
        length (number):  L. Default 1.
        alpha (number):   Diffusivity α (> 0). Default 1.
        time (number):    Final time (> 0). Default 0.1.
        points (int):     Grid points (5 to 2001). Default 51.
        time_steps (int): Steps in time (1 to 100 000). Default 50.

    Returns:
        dict: {"x", "u", "ratio r = αΔt/Δx²", "max_error_vs_exact" (sine starts)}
    """
    from .basic import evaluate
    from ._core import prepare_text
    source = text(initial, "initial")
    formula = prepare_text(source)
    L, a, T = number(length, "length"), number(alpha, "alpha"), number(time, "time")
    if L <= 0 or a <= 0 or T <= 0:
        raise ToolboxError("'length', 'alpha' and 'time' must be greater than zero.")
    integer(points, "points", 5, 2001)
    integer(time_steps, "time_steps", 1, 100_000)
    if points * time_steps > 50_000_000:
        raise ToolboxError("Too much work; use fewer points or time steps.")
    dx, dt = L / (points - 1), T / time_steps
    r = a * dt / (dx * dx)
    xs = [i * dx for i in range(points)]
    u = [evaluate(formula, {"x": x}) for x in xs]
    if any(isinstance(v, dict) for v in u):
        raise ToolboxError("The starting temperature must be real-valued.")
    u[0] = u[-1] = 0.0
    m = points - 2                         # interior unknowns
    lower, diag, upper = -r / 2, 1 + r, -r / 2
    for _ in range(time_steps):
        rhs = [r / 2 * u[i - 1] + (1 - r) * u[i] + r / 2 * u[i + 1] for i in range(1, points - 1)]
        # Thomas algorithm for the constant tridiagonal system
        c_prime, d_prime = [0.0] * m, [0.0] * m
        c_prime[0], d_prime[0] = upper / diag, rhs[0] / diag
        for i in range(1, m):
            denominator = diag - lower * c_prime[i - 1]
            c_prime[i] = upper / denominator
            d_prime[i] = (rhs[i] - lower * d_prime[i - 1]) / denominator
        interior = [0.0] * m
        interior[-1] = d_prime[-1]
        for i in range(m - 2, -1, -1):
            interior[i] = d_prime[i] - c_prime[i] * interior[i + 1]
        u = [0.0] + interior + [0.0]
    result = {"scheme": "Crank-Nicolson", "x": [clean(x, 10) for x in xs], "u": [clean(v, 10) for v in u],
              "ratio r = αΔt/Δx²": clean(r, 6), "time_steps": time_steps,
              "note": "Unconditionally stable: r may exceed 0.5."}
    match = re.fullmatch(r"\s*sin\(\s*(\d*)\s*\*?\s*pi\s*\*?\s*x\s*\)\s*", source)
    if match and abs(L - 1) < 1e-12:
        w = int(match.group(1) or 1) * math.pi
        exact = [math.exp(-a * w * w * T) * math.sin(w * x) for x in xs]
        result["max_error_vs_exact"] = clean(max(abs(p - q) for p, q in zip(u, exact)), 12)
    return result
