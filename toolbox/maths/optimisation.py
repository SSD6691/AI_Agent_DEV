"""
toolbox/maths/optimisation.py

Optimisation and operations research.

High school
    linear_programming_2d - two-variable LP by the corner-point (graphical)
                            method, with every corner and its objective value.
Advanced
    linear_programming    - LP in any number of variables (HiGHS solver), with
                            slack and shadow prices for every constraint
    integer_programming   - the same with whole-number (or 0/1) variables
    simplex_method        - the simplex method by hand: every tableau and pivot
    minimise_function     - nonlinear (constrained) optimisation, maximise too
    gradient_descent      - gradient descent / momentum / Newton's method with
                            the iterations shown
    convexity_check       - is a function convex / concave (Hessian test)?
    transportation_problem, assignment_problem, knapsack - classic OR problems

Every public function is registered with @operation. All functions return
JSON-friendly values and raise ToolboxError on bad input.
"""

import itertools
import math
import random
import re
from fractions import Fraction

from ..errors import ToolboxError
from ._core import (brief, clean, integer, number, number_list, operation, parse_equation, parse_expression,
                    parse_relation, pretty, symbol, sympy, text, time_limited)


MAX_VARIABLES = 50
MAX_CONSTRAINTS = 100


@operation("high", "Linear programming", "linear_programming_2d('3x + 2y', ['x + y <= 4', 'x + 3y <= 6', 'x >= 0', 'y >= 0'])")
@time_limited()
def linear_programming_2d(objective, constraints, goal="max"):
    """
    Solve a two-variable linear programming problem by the corner-point method.

    Steps: (1) find every intersection of two constraint boundary lines,
    (2) keep those that satisfy all constraints (the corners of the feasible
    region), (3) evaluate the objective at each corner, (4) pick the best.
    The result is cross-checked with SciPy's solver to detect an unbounded
    region or no feasible region.

    Inputs:
        objective (str):         Linear objective in x and y, e.g. "3x + 2y".
        constraints (list[str]): Linear inequalities, e.g. ["x + y <= 4", "x >= 0"].
        goal (str):              "max" (default) or "min".

    Returns:
        dict: {"status": "optimal" | "unbounded" | "infeasible",
               "optimal_value": {...}, "optimal_point": ["3", "1"],
               "corners": [{"point": [...], "objective": {...}}, ...]}
    """
    sp = sympy()
    x, y = sp.Symbol("x"), sp.Symbol("y")
    goal = text(goal, "goal").lower()
    if goal not in ("max", "min", "maximise", "maximize", "minimise", "minimize"):
        raise ToolboxError("'goal' must be 'max' or 'min'.")
    maximise = goal.startswith("max")
    z = parse_expression(objective)
    if not z.free_symbols <= {x, y} or sp.Poly(z, x, y).total_degree() > 1:
        raise ToolboxError("The objective must be linear in x and y, e.g. '3x + 2y'.")
    if not isinstance(constraints, (list, tuple)) or not 1 <= len(constraints) <= 50:
        raise ToolboxError("'constraints' must be a list of 1 to 50 inequalities.")

    relations, lines = [], []
    for i, c in enumerate(constraints):
        rel = parse_relation(c)
        expr = sp.expand(rel.lhs - rel.rhs)
        if not expr.free_symbols <= {x, y} or sp.Poly(expr, x, y).total_degree() != 1:
            raise ToolboxError(f"Constraint {i + 1} ('{c}') must be linear in x and y.")
        relations.append(rel)
        lines.append(sp.Eq(rel.lhs, rel.rhs))

    corners = []
    for first, second in itertools.combinations(lines, 2):
        solution = sp.solve([first, second], [x, y], dict=True)
        if len(solution) == 1 and x in solution[0] and y in solution[0]:
            point = (solution[0][x], solution[0][y])
            if point not in corners and all(bool(r.subs({x: point[0], y: point[1]})) for r in relations):
                corners.append(point)

    # Cross-check boundedness / feasibility with SciPy
    status = "optimal" if corners else "infeasible"
    try:
        from scipy.optimize import linprog
        a_ub, b_ub = [], []
        for rel in relations:
            expr = sp.expand(rel.lhs - rel.rhs)
            row = [float(expr.coeff(x)), float(expr.coeff(y))]
            const = float(expr.subs({x: 0, y: 0}))
            if isinstance(rel, (sp.LessThan, sp.StrictLessThan)):
                a_ub.append(row)
                b_ub.append(-const)
            else:
                a_ub.append([-row[0], -row[1]])
                b_ub.append(const)
        cost = [float(z.coeff(x)), float(z.coeff(y))]
        cost = [-c for c in cost] if maximise else cost
        check = linprog(cost, A_ub=a_ub, b_ub=b_ub, bounds=[(None, None), (None, None)], method="highs")
        if check.status == 3:
            status = "unbounded"
        elif check.status == 2:
            status = "infeasible"
    except ImportError:
        pass

    table = [{"point": [str(px), str(py)], "objective": brief(sp.simplify(z.subs({x: px, y: py})))}
             for px, py in corners]
    if status != "optimal":
        message = {"unbounded": f"The objective can be made arbitrarily {'large' if maximise else 'small'}; "
                                "there is no optimal value.",
                   "infeasible": "No point satisfies all the constraints."}[status]
        return {"status": status, "optimal_value": None, "optimal_point": None, "corners": table, "note": message}
    values = [sp.simplify(z.subs({x: px, y: py})) for px, py in corners]
    best = max(values) if maximise else min(values)
    best_points = [table[i]["point"] for i, v in enumerate(values) if v == best]
    return {"status": "optimal", "goal": "maximise" if maximise else "minimise", "optimal_value": brief(best),
            "optimal_point": best_points[0], "all_optimal_corners": best_points, "corners": table}


# ===========================================================================
# Advanced: linear and integer programming in many variables
# ===========================================================================

def _variables(names, expressions):
    """
    Decide the variable order: the given names, or every letter used, sorted
    naturally (x1, x2, ..., x10).

    Inputs:
        names (list[str] | None):       Given variable names.
        expressions (list[sympy.Expr]): Everything parsed so far.

    Returns:
        list[sympy.Symbol]: The variables.
    """
    if names is not None:
        if not isinstance(names, (list, tuple)) or not 1 <= len(names) <= MAX_VARIABLES:
            raise ToolboxError(f"'variables' must be a list of 1 to {MAX_VARIABLES} names.")
        return [symbol(n) for n in names]
    found = set()
    for e in expressions:
        found |= e.free_symbols
    if not found:
        raise ToolboxError("No variables found.")
    if len(found) > MAX_VARIABLES:
        raise ToolboxError(f"At most {MAX_VARIABLES} variables are allowed.")
    return sorted(found, key=lambda v: (re.sub(r"\d+", "", v.name), int(re.sub(r"\D", "", v.name) or 0), v.name))


def _linear_constraints(constraints):
    """
    Parse constraints written as text with <=, >=, <, > or =.

    Inputs:
        constraints (list[str]): e.g. ["x + y + z <= 10", "x - y = 2"].

    Returns:
        list[tuple[str, sympy.Expr, str]]: (original text, expression e, kind) meaning
            e <= 0 ("le"), e >= 0 ("ge") or e = 0 ("eq").
    """
    sp = sympy()
    if not isinstance(constraints, (list, tuple)) or len(constraints) > MAX_CONSTRAINTS:
        raise ToolboxError(f"'constraints' must be a list of up to {MAX_CONSTRAINTS} inequalities/equations.")
    parsed = []
    for i, c in enumerate(constraints):
        c = text(c, f"constraints[{i}]")
        if re.search(r"<|>|≤|≥", c):
            rel = parse_relation(c)
            kind = "le" if isinstance(rel, (sp.LessThan, sp.StrictLessThan)) else "ge"
            parsed.append((c, sp.expand(rel.lhs - rel.rhs), kind))
        else:
            lhs, rhs = parse_equation(c)
            parsed.append((c, sp.expand(lhs - rhs), "eq"))
    return parsed


def _linear_model(objective, constraints, variables):
    """
    Turn a text linear programme into coefficient arrays.

    Inputs:
        objective (str):          Linear objective, e.g. "3x + 2y + 4z".
        constraints (list[str]):  Linear constraints.
        variables (list | None):  Variable order.

    Returns:
        dict: {"vars", "c", "constant", "A_ub", "b_ub", "A_eq", "b_eq",
               "rows": [(text, kind, index)]}  with A_ub·x <= b_ub and A_eq·x = b_eq.
    """
    sp = sympy()
    z = sp.expand(parse_expression(objective))
    parsed = _linear_constraints(constraints)
    xs = _variables(variables, [z] + [e for _, e, _ in parsed])

    def coefficients(expr, where):
        """
        Coefficients of a linear expression in the model's variables.

        Inputs:
            expr (sympy.Expr): The linear expression.
            where (str):       Description for error messages.

        Returns:
            tuple[list[float], float]: (coefficient of each variable, constant term).
        """
        unknown = expr.free_symbols - set(xs)
        if unknown:
            raise ToolboxError(f"{where} uses unknown names: {', '.join(sorted(s.name for s in unknown))}.")
        if expr.free_symbols and sp.Poly(expr, *xs).total_degree() > 1:
            raise ToolboxError(f"{where} must be linear (no powers or products of variables).")
        return [float(expr.coeff(x)) for x in xs], float(expr.subs({x: 0 for x in xs}))

    c, constant = coefficients(z, "The objective")
    model = {"vars": xs, "c": c, "constant": constant, "A_ub": [], "b_ub": [], "A_eq": [], "b_eq": [], "rows": []}
    for original, expr, kind in parsed:
        row, k = coefficients(expr, f"Constraint '{original}'")
        if kind == "eq":
            model["rows"].append((original, "eq", len(model["A_eq"])))
            model["A_eq"].append(row)
            model["b_eq"].append(-k)
        else:
            sign = 1 if kind == "le" else -1          # turn "e >= 0" into "-e <= 0"
            model["rows"].append((original, kind, len(model["A_ub"])))
            model["A_ub"].append([sign * v for v in row])
            model["b_ub"].append(-sign * k)
    return model


def _goal(goal):
    """
    Check the optimisation goal.

    Inputs:
        goal (str): "max"/"maximise"/"maximize" or "min"/"minimise"/"minimize".

    Returns:
        bool: True for maximise.
    """
    goal = text(goal, "goal").lower()
    if goal not in ("max", "min", "maximise", "maximize", "minimise", "minimize"):
        raise ToolboxError("'goal' must be 'max' or 'min'.")
    return goal.startswith("max")


def _tidy(value):
    """
    Tidy a solver's floating-point answer: 2.3333333331 -> 2.333333333,
    1e-10 -> 0.0, and values within 1e-9 of a whole number become that number.

    Inputs:
        value (float): The number.

    Returns:
        float: The tidied number.
    """
    if abs(value - round(value)) < 1e-9:
        return float(round(value)) + 0.0
    return clean(round(value, 9))


def _solve_lp(objective, constraints, goal, variables, nonnegative, integers):
    """
    Shared solver for linear_programming and integer_programming.

    Inputs:
        objective, constraints, goal, variables: as in linear_programming.
        nonnegative (bool):     True adds x >= 0 for every variable.
        integers (str | None):  None (continuous), "integer" or "binary".

    Returns:
        dict: The JSON-friendly result.
    """
    try:
        import numpy as np
        from scipy.optimize import Bounds, LinearConstraint, linprog, milp
    except ImportError:
        raise ToolboxError("This operation needs SciPy. Install it with: pip install scipy")
    maximise = _goal(goal)
    m = _linear_model(objective, constraints, variables)
    n = len(m["vars"])
    cost = np.array([-v for v in m["c"]] if maximise else m["c"])
    if integers == "binary":
        lower, upper = [0] * n, [1] * n
    else:
        lower, upper = [0 if nonnegative else -np.inf] * n, [np.inf] * n

    if integers is None:
        res = linprog(cost, A_ub=m["A_ub"] or None, b_ub=m["b_ub"] or None, A_eq=m["A_eq"] or None,
                      b_eq=m["b_eq"] or None, bounds=list(zip(lower, upper)), method="highs")
    else:
        parts = []
        if m["A_ub"]:
            parts.append(LinearConstraint(np.array(m["A_ub"]), -np.inf, np.array(m["b_ub"])))
        if m["A_eq"]:
            parts.append(LinearConstraint(np.array(m["A_eq"]), np.array(m["b_eq"]), np.array(m["b_eq"])))
        res = milp(cost, constraints=parts, integrality=np.ones(n), bounds=Bounds(lower, upper))
    status = {0: "optimal", 2: "infeasible", 3: "unbounded"}.get(res.status, "failed")
    if status == "failed" and "unbounded" in str(res.message).lower():
        status = "unbounded"
    names = [v.name for v in m["vars"]]
    if status != "optimal":
        notes = {"infeasible": "No point satisfies all the constraints.",
                 "unbounded": f"The objective can be made arbitrarily {'large' if maximise else 'small'}.",
                 "failed": f"The solver stopped: {res.message}"}
        return {"status": status, "note": notes[status], "variables": names}
    raw = [float(v) for v in res.x]
    if integers:
        raw = [float(round(v)) for v in raw]
    x = [int(v) for v in raw] if integers else [_tidy(v) for v in raw]
    value = _tidy(float(np.dot(m["c"], raw)) + m["constant"])
    report = []
    for original, kind, index in m["rows"]:
        if kind == "eq":
            entry = {"constraint": original, "slack": 0.0, "binding": True}
            if integers is None and getattr(res, "eqlin", None) is not None:
                dual = float(res.eqlin.marginals[index])
                entry["shadow_price"] = _tidy(-dual if maximise else dual)
        else:
            slack = m["b_ub"][index] - float(np.dot(m["A_ub"][index], raw))
            entry = {"constraint": original, "slack": _tidy(slack), "binding": abs(slack) < 1e-7}
            if integers is None and getattr(res, "ineqlin", None) is not None:
                # SciPy's marginal = change in the minimised cost per unit increase of b_ub
                dual = float(res.ineqlin.marginals[index]) * (1 if kind == "le" else -1)
                entry["shadow_price"] = _tidy(-dual if maximise else dual)
        report.append(entry)
    return {"status": "optimal", "goal": "maximise" if maximise else "minimise", "optimal_value": value,
            "solution": dict(zip(names, x)), "constraints": report}


@operation("advanced", "Optimisation: linear programming",
           "linear_programming('3x + 2y + 4z', ['x + y + 2z <= 4', '2x + z <= 5', '2x + 2y + z <= 7'])")
@time_limited(20)
def linear_programming(objective, constraints, goal="max", variables=None, nonnegative=True):
    """
    Linear programming in any number of variables (HiGHS solver), with the
    slack and shadow price of every constraint.

    Inputs:
        objective (str):              Linear objective, e.g. "3x + 2y + 4z" or "5x1 + 4x2".
        constraints (list[str]):      Linear constraints with <=, >= or =, e.g. ["x + y <= 4", "x - z = 1"].
        goal (str):                   "max" (default) or "min".
        variables (list[str] | None): Variable order (default: all names used, sorted).
        nonnegative (bool):           True (default) adds "every variable >= 0".

    Returns:
        dict: {"status": "optimal" | "infeasible" | "unbounded", "optimal_value",
               "solution": {"x": 1, ...}, "constraints": [{"constraint", "slack",
               "binding", "shadow_price"}]}
               The shadow price is how much the optimal value changes per extra
               unit on that constraint's right-hand side.
    """
    return _solve_lp(objective, constraints, goal, variables, bool(nonnegative), None)


@operation("advanced", "Optimisation: integer programming",
           "integer_programming('5x + 4y', ['6x + 4y <= 24', 'x + 2y <= 6'])")
@time_limited(30)
def integer_programming(objective, constraints, goal="max", variables=None, binary=False):
    """
    Integer linear programming (branch and bound): like linear_programming,
    but every variable must be a whole number ≥ 0, or 0/1 when binary=True.

    Inputs:
        objective (str):              Linear objective.
        constraints (list[str]):      Linear constraints with <=, >= or =.
        goal (str):                   "max" (default) or "min".
        variables (list[str] | None): Variable order.
        binary (bool):                True for yes/no (0/1) decisions.

    Returns:
        dict: {"status", "optimal_value", "solution": {"x": 4, "y": 0}, "constraints": [...]}
    """
    return _solve_lp(objective, constraints, goal, variables, True, "binary" if binary else "integer")


@operation("advanced", "Optimisation: simplex method",
           "simplex_method('3x + 5y', ['x <= 4', '2y <= 12', '3x + 2y <= 18'])")
@time_limited(20)
def simplex_method(objective, constraints, goal="max", variables=None):
    """
    The simplex method done by hand, showing every tableau, for problems in
    standard form: all constraints "≤" with right-hand sides ≥ 0 and all
    variables ≥ 0. Exact fractions are used throughout; Bland's rule
    prevents cycling.

    Inputs:
        objective (str):          Linear objective.
        constraints (list[str]):  Constraints "linear expression <= number (≥ 0)".
        goal (str):               "max" (default) or "min" (solved as max of -z).
        variables (list | None):  Variable order.

    Returns:
        dict: {"status", "optimal_value", "solution", "columns": [...],
               "tableaux": [{"iteration", "basis", "entering", "leaving", "table"}]}
               (the last row of each table is the objective row).
    """
    sp = sympy()
    maximise = _goal(goal)
    z = sp.expand(parse_expression(objective))
    parsed = _linear_constraints(constraints)
    if not 1 <= len(parsed) <= 15:
        raise ToolboxError("The hand simplex method takes 1 to 15 constraints; use linear_programming for more.")
    xs = _variables(variables, [z] + [e for _, e, _ in parsed])
    if len(xs) > 15:
        raise ToolboxError("The hand simplex method is limited to 15 variables; use linear_programming.")

    def exact(value):
        """
        Convert a SymPy number into an exact Fraction for the tableau.

        Inputs:
            value (sympy.Expr): A rational number.

        Returns:
            fractions.Fraction: The same value.
        """
        value = sp.nsimplify(value)
        if not value.is_Rational:
            raise ToolboxError("The simplex tableau needs rational coefficients.")
        return Fraction(int(value.p), int(value.q))

    rows = []
    for original, expr, kind in parsed:
        if kind != "le":
            raise ToolboxError(f"'{original}': the hand simplex method needs '≤' constraints; use linear_programming.")
        if expr.free_symbols - set(xs) or (expr.free_symbols and sp.Poly(expr, *xs).total_degree() > 1):
            raise ToolboxError(f"'{original}' must be linear in {', '.join(x.name for x in xs)}.")
        rhs = -exact(expr.subs({x: 0 for x in xs}))
        if rhs < 0:
            raise ToolboxError(f"'{original}' has a negative right-hand side; use linear_programming.")
        rows.append([exact(expr.coeff(x)) for x in xs] + [rhs])
    c = [exact(z.coeff(x)) * (1 if maximise else -1) for x in xs]
    nv, nc = len(xs), len(rows)
    columns = [x.name for x in xs] + [f"s{i + 1}" for i in range(nc)] + ["RHS"]
    table = [r[:nv] + [Fraction(int(i == j)) for j in range(nc)] + [r[nv]] for i, r in enumerate(rows)]
    table.append([-v for v in c] + [Fraction(0)] * nc + [Fraction(0)])
    basis = [nv + i for i in range(nc)]

    def snapshot(iteration, entering=None, leaving=None):
        """
        Record the current simplex tableau.

        Inputs:
            iteration (int):        Iteration number.
            entering (int | None):  Index of the entering column.
            leaving (int | None):   Index of the leaving column.

        Returns:
            dict: {"iteration", "basis", "entering", "leaving", "table"} with values as text.
        """
        return {"iteration": iteration, "basis": [columns[b] for b in basis],
                "entering": columns[entering] if entering is not None else None,
                "leaving": columns[leaving] if leaving is not None else None,
                "table": [[str(v) for v in row] for row in table]}

    tableaux, status = [snapshot(0)], "optimal"
    for iteration in range(1, 100):
        entering = next((j for j in range(nv + nc) if table[-1][j] < 0), None)   # Bland's rule
        if entering is None:
            break
        ratios = [(table[i][-1] / table[i][entering], basis[i], i) for i in range(nc) if table[i][entering] > 0]
        if not ratios:
            status = "unbounded"
            break
        _, leaving, pivot_row = min(ratios)
        pivot = table[pivot_row][entering]
        table[pivot_row] = [v / pivot for v in table[pivot_row]]
        for i in range(nc + 1):
            if i != pivot_row and table[i][entering] != 0:
                factor = table[i][entering]
                table[i] = [a - factor * b for a, b in zip(table[i], table[pivot_row])]
        basis[pivot_row] = entering
        tableaux.append(snapshot(iteration, entering, leaving))
    if status == "unbounded":
        return {"status": "unbounded", "columns": columns, "tableaux": tableaux,
                "note": "The entering column has no positive entry: the objective can grow without limit."}
    solution = {x.name: Fraction(0) for x in xs}
    for i, b in enumerate(basis):
        if b < nv:
            solution[xs[b].name] = table[i][-1]
    value = table[-1][-1] * (1 if maximise else -1)
    total = sp.Rational(value.numerator, value.denominator) + sp.nsimplify(z.subs({x: 0 for x in xs}))
    return {"status": "optimal", "goal": "maximise" if maximise else "minimise", "optimal_value": brief(total),
            "solution": {k: str(v) for k, v in solution.items()}, "columns": columns,
            "iterations": len(tableaux) - 1, "tableaux": tableaux}


# ===========================================================================
# Advanced: nonlinear optimisation
# ===========================================================================

def _numeric_function(expr, xs):
    """
    Fast numeric version of a SymPy expression built by the safe parser.
    (lambdify only translates the already-validated SymPy tree into Python;
    no user text is ever executed.)

    Inputs:
        expr (sympy.Expr):        The expression.
        xs (list[sympy.Symbol]):  Its variables, in order.

    Returns:
        callable: f(list_of_numbers) -> float. Raises ValueError where f is not real.
    """
    sp = sympy()
    compiled = sp.lambdify([xs], expr, modules=["math"])

    def f(point):
        """
        Evaluate the compiled function at a point.

        Inputs:
            point (list[float]): Values of the variables, in order.

        Returns:
            float: The real value (ValueError if it is complex).
        """
        value = compiled(list(point))
        if isinstance(value, complex):
            if abs(value.imag) > 1e-12:
                raise ValueError("the function is not real-valued here")
            value = value.real
        return float(value)
    return f


@operation("advanced", "Optimisation: nonlinear",
           "minimise_function('(x - 1)^2 + (y - 2)^2', constraints=['x + y <= 2'])")
@time_limited(30)
def minimise_function(expression, variables=None, start=None, constraints=None, goal="min", bounds=None):
    """
    Nonlinear optimisation (SLSQP method): minimise or maximise f subject to
    inequality and equality constraints. Several starting points are tried
    and the best local optimum is reported.

    Inputs:
        expression (str):               f, e.g. "x^2 + y^2 - 4x" or "x*y".
        variables (list[str] | None):   Variable order (default: all names, sorted).
        start (list[float] | None):     A starting point to try first.
        constraints (list[str] | None): e.g. ["x + y <= 2", "x^2 + y^2 = 1"].
        goal (str):                     "min" (default) or "max".
        bounds (list | None):           [low, high] per variable (None = no limit),
                                        e.g. [[0, None], [0, 5]].

    Returns:
        dict: {"status", "optimal_value", "solution": {"x": 0.5, "y": 1.5},
               "gradient_at_solution", "active_constraints", "note"}
    """
    try:
        from scipy.optimize import minimize
    except ImportError:
        raise ToolboxError("This operation needs SciPy. Install it with: pip install scipy")
    sp = sympy()
    maximise = _goal(goal)
    f_expr = parse_expression(expression)
    parsed = _linear_constraints(constraints or [])
    xs = _variables(variables, [f_expr] + [e for _, e, _ in parsed])
    n = len(xs)
    sign = -1 if maximise else 1
    f = _numeric_function(sign * f_expr, xs)
    grad_parts = [_numeric_function(sign * sp.diff(f_expr, x), xs) for x in xs]
    cons = []
    for original, expr, kind in parsed:
        g = _numeric_function(-expr if kind == "le" else expr, xs)       # SciPy wants g(x) >= 0 or = 0
        cons.append({"type": "eq" if kind == "eq" else "ineq", "fun": g})
    box = None
    if bounds is not None:
        if not isinstance(bounds, (list, tuple)) or len(bounds) != n:
            raise ToolboxError(f"'bounds' must give [low, high] for each of the {n} variables.")
        box = []
        for b in bounds:
            if not isinstance(b, (list, tuple)) or len(b) != 2:
                raise ToolboxError("Each bound must be [low, high] (use None for no limit).")
            box.append(tuple(None if v is None else number(v, "bound") for v in b))
    starts = [number_list(start, "start", n, n)] if start is not None else []
    rng = random.Random(0)
    starts += [[0.5] * n] + [[rng.uniform(-5, 5) for _ in range(n)] for _ in range(6)]
    best = None
    for s0 in starts:
        try:
            res = minimize(f, s0, jac=lambda p: [g(p) for g in grad_parts], method="SLSQP",
                           constraints=cons, bounds=box, options={"maxiter": 1000, "ftol": 1e-12})
        except (ValueError, ZeroDivisionError, OverflowError):
            continue
        if res.success and math.isfinite(res.fun) and (best is None or res.fun < best.fun - 1e-12):
            best = res
    if best is None:
        return {"status": "failed", "note": "No starting point converged: the problem may be unbounded or "
                                            "infeasible. Try giving 'start' or 'bounds'."}
    point = [clean(round(float(v), 8)) for v in best.x]
    active = [original for (original, expr, kind) in parsed
              if abs(float(expr.subs(dict(zip(xs, best.x))))) < 1e-6]
    return {"status": "optimal (local)", "goal": "maximise" if maximise else "minimise",
            "optimal_value": clean(round(sign * float(best.fun), 8)), "solution": dict(zip([x.name for x in xs], point)),
            "gradient_at_solution": [clean(round(sign * g(best.x), 6)) for g in grad_parts],
            "active_constraints": active,
            "note": "Numerical local optimum (best of several starts). It is the global optimum when the "
                    "problem is convex (see convexity_check)."}


@operation("advanced", "Optimisation: gradient descent", "gradient_descent('x^2 + 3y^2', [4, 2], learning_rate=0.1)")
@time_limited(30)
def gradient_descent(expression, start, learning_rate=0.1, steps=100, method="gradient", momentum=0.9,
                     tolerance=1e-8, variables=None):
    """
    Minimise a function by iteration, showing the path:
        gradient:  x ← x - η ∇f(x)
        momentum:  v ← βv - η ∇f(x),  x ← x + v
        newton:    x ← x - H(x)⁻¹ ∇f(x)

    Inputs:
        expression (str):         f, e.g. "x^2 + 3y^2".
        start (list[float]):      Starting point, one value per variable.
        learning_rate (float):    η (> 0). Default 0.1 (not used by newton).
        steps (int):              Most iterations (1 to 10 000).
        method (str):             "gradient" (default), "momentum" or "newton".
        momentum (float):         β for the momentum method (0 to <1). Default 0.9.
        tolerance (float):        Stop when the gradient's size is below this.
        variables (list | None):  Variable order.

    Returns:
        dict: {"final_point", "final_value", "gradient_norm", "converged",
               "iterations", "path": [{"step", "point", "f", "gradient_norm"}]
               (all rows if ≤ 20, else the first 15 and last 5)}
    """
    sp = sympy()
    f_expr = parse_expression(expression)
    xs = _variables(variables, [f_expr])
    n = len(xs)
    x = [float(v) for v in number_list(start, "start", n, n)]
    if number(learning_rate, "learning_rate") <= 0:
        raise ToolboxError("'learning_rate' must be greater than zero.")
    integer(steps, "steps", 1, 10_000)
    method = text(method, "method").lower()
    if method not in ("gradient", "momentum", "newton"):
        raise ToolboxError("'method' must be 'gradient', 'momentum' or 'newton'.")
    if not 0 <= number(momentum, "momentum") < 1:
        raise ToolboxError("'momentum' must be from 0 up to (not including) 1.")
    if number(tolerance, "tolerance") <= 0:
        raise ToolboxError("'tolerance' must be greater than zero.")
    f = _numeric_function(f_expr, xs)
    grad = [_numeric_function(sp.diff(f_expr, v), xs) for v in xs]
    hess = [[_numeric_function(sp.diff(f_expr, a, b), xs) for b in xs] for a in xs] if method == "newton" else None
    velocity = [0.0] * n
    path, converged, note = [], False, None
    for k in range(steps + 1):
        try:
            g = [gi(x) for gi in grad]
            value = f(x)
        except (ValueError, ZeroDivisionError, OverflowError):
            note = "The iterates left the function's domain."
            break
        norm = math.sqrt(sum(v * v for v in g))
        if not math.isfinite(value) or not math.isfinite(norm) or abs(value) > 1e100:
            note = "The iterates blew up (diverged): try a smaller learning rate."
            break
        path.append({"step": k, "point": [clean(round(v, 10)) for v in x], "f": clean(round(value, 12)),
                     "gradient_norm": clean(round(norm, 12))})
        if norm < tolerance:
            converged = True
            break
        if k == steps:
            break
        if method == "gradient":
            x = [xi - learning_rate * gi for xi, gi in zip(x, g)]
        elif method == "momentum":
            velocity = [momentum * vi - learning_rate * gi for vi, gi in zip(velocity, g)]
            x = [xi + vi for xi, vi in zip(x, velocity)]
        else:
            import numpy as np
            H = np.array([[h(x) for h in row] for row in hess])
            try:
                step = np.linalg.solve(H, np.array(g))
            except np.linalg.LinAlgError:
                note = "The Hessian became singular, so Newton's method cannot continue."
                break
            x = [xi - float(si) for xi, si in zip(x, step)]
    if not path:
        raise ToolboxError("The function cannot be evaluated at the starting point.")
    shown = path if len(path) <= 20 else path[:15] + path[-5:]
    last = path[-1]
    result = {"method": method, "variables": [v.name for v in xs], "final_point": last["point"],
              "final_value": last["f"], "gradient_norm": last["gradient_norm"], "converged": converged,
              "iterations": last["step"], "path": shown}
    if not note and not converged and len(path) > 2 and last["gradient_norm"] > 10 * path[0]["gradient_norm"]:
        note = "The iterates are moving away from the minimum (diverging): try a smaller learning rate."
    if note:
        result["note"] = note
    elif not converged:
        result["note"] = f"Not converged after {steps} steps; try more steps or a different learning rate."
    return result


@operation("advanced", "Optimisation: convexity", "convexity_check('x^2 + x*y + y^2')")
@time_limited(20)
def convexity_check(expression, variables=None):
    """
    Decide whether a function is convex, concave or neither, from the
    Hessian matrix H of second derivatives:
        convex  ⇔ H positive semi-definite everywhere,
        concave ⇔ H negative semi-definite everywhere.
    A constant Hessian is decided exactly; otherwise H is tested at up to 300
    sample points (one counter-example proves "not convex").

    Inputs:
        expression (str):         f, e.g. "x^2 + x*y + y^2", "exp(x) + y^4".
        variables (list | None):  Variable order.

    Returns:
        dict: {"hessian", "classification": "strictly convex" | "convex" | "concave" | ...,
               "method": "exact ..." | "sampled ...", "counter_examples": {...} | None}
    """
    import numpy as np
    sp = sympy()
    f_expr = parse_expression(expression)
    xs = _variables(variables, [f_expr])
    if len(xs) > 10:
        raise ToolboxError("At most 10 variables are allowed.")
    H = sp.hessian(f_expr, xs)
    result = {"variables": [x.name for x in xs],
              "hessian": [[pretty(sp.simplify(H[i, j])) for j in range(len(xs))] for i in range(len(xs))]}
    if not H.free_symbols:
        eig = sorted(float(v) for v in np.linalg.eigvalsh(np.array(H.tolist(), dtype=float)))
        lo, hi = eig[0], eig[-1]
        if lo > 1e-12:
            kind = "strictly convex"
        elif hi < -1e-12:
            kind = "strictly concave"
        elif abs(lo) <= 1e-12 and abs(hi) <= 1e-12:
            kind = "both convex and concave (linear/affine)"
        elif lo >= -1e-12:
            kind = "convex"
        elif hi <= 1e-12:
            kind = "concave"
        else:
            kind = "neither convex nor concave"
        result.update({"classification": kind, "method": "exact (constant Hessian)",
                       "hessian_eigenvalues": [clean(round(e, 10)) for e in eig]})
        return result
    entries = [[_numeric_function(H[i, j], xs) for j in range(len(xs))] for i in range(len(xs))]
    rng = random.Random(1)
    convex = concave = True
    counter, checked = {}, 0
    for _ in range(300):
        point = [rng.choice([rng.uniform(-10, 10), rng.uniform(-1, 1), rng.uniform(0.01, 5)]) for _ in xs]
        try:
            M = np.array([[e(point) for e in row] for row in entries])
        except (ValueError, ZeroDivisionError, OverflowError):
            continue
        if not np.all(np.isfinite(M)):
            continue
        checked += 1
        w = np.linalg.eigvalsh((M + M.T) / 2)
        if w.min() < -1e-9 and convex:
            convex = False
            counter["not_convex_at"] = dict(zip([x.name for x in xs], [round(p, 4) for p in point]))
        if w.max() > 1e-9 and concave:
            concave = False
            counter["not_concave_at"] = dict(zip([x.name for x in xs], [round(p, 4) for p in point]))
    if checked == 0:
        raise ToolboxError("The Hessian could not be evaluated at any sample point.")
    kind = ("convex (at every point tested)" if convex and not concave else
            "concave (at every point tested)" if concave and not convex else
            "both convex and concave" if convex and concave else "neither convex nor concave")
    result.update({"classification": kind, "method": f"sampled at {checked} points where f is defined",
                   "counter_examples": counter or None,
                   "note": "A counter-example is a proof; 'at every point tested' is strong evidence, not a proof."})
    return result


# ===========================================================================
# Advanced: classic operations-research problems
# ===========================================================================

def _number_matrix(rows, name):
    """
    Check a rectangular table of numbers (for OR problems, up to 100 × 100).

    Inputs:
        rows (list[list[float]]): The table.
        name (str):               Name for error messages.

    Returns:
        list[list[float]]: The table.
    """
    if not isinstance(rows, (list, tuple)) or not 1 <= len(rows) <= 100 or not isinstance(rows[0], (list, tuple)):
        raise ToolboxError(f"'{name}' must be a list of 1 to 100 rows of numbers.")
    width = len(rows[0])
    out = []
    for i, r in enumerate(rows):
        if not isinstance(r, (list, tuple)) or len(r) != width or not 1 <= width <= 100:
            raise ToolboxError(f"Every row of '{name}' must have the same length (1 to 100).")
        out.append(number_list(list(r), f"{name}[{i}]"))
    return out


@operation("advanced", "Operations research: transportation",
           "transportation_problem([20, 30, 25], [10, 25, 40], [[8, 6, 10], [9, 12, 13], [14, 9, 16]])")
@time_limited(20)
def transportation_problem(supply, demand, costs):
    """
    Transportation problem: ship goods from sources (with supplies) to
    destinations (with demands) at the lowest total cost. If total supply
    and demand differ, a dummy source or destination with zero cost is added.

    Inputs:
        supply (list[float]):      Amount available at each source.
        demand (list[float]):      Amount needed at each destination.
        costs (list[list[float]]): costs[i][j] = cost per unit from source i to destination j.

    Returns:
        dict: {"plan": [[...]], "total_cost", "balanced", "dummy", "routes_used": [...]}
    """
    try:
        import numpy as np
        from scipy.optimize import linprog
    except ImportError:
        raise ToolboxError("This operation needs SciPy. Install it with: pip install scipy")
    s = number_list(supply, "supply", 1, 100)
    d = number_list(demand, "demand", 1, 100)
    c = _number_matrix(costs, "costs")
    if len(c) != len(s) or len(c[0]) != len(d):
        raise ToolboxError(f"'costs' must have {len(s)} rows (sources) and {len(d)} columns (destinations).")
    if any(v < 0 for v in s + d):
        raise ToolboxError("Supplies and demands cannot be negative.")
    dummy = None
    if abs(sum(s) - sum(d)) > 1e-9:
        if sum(s) > sum(d):
            d, c, dummy = d + [sum(s) - sum(d)], [row + [0] for row in c], "destination"
        else:
            s, c, dummy = s + [sum(d) - sum(s)], c + [[0] * len(d)], "source"
    m, n = len(s), len(d)
    A_eq = [[1 if k // n == i else 0 for k in range(m * n)] for i in range(m)]
    A_eq += [[1 if k % n == j else 0 for k in range(m * n)] for j in range(n)]
    res = linprog(np.array(c).flatten(), A_eq=A_eq, b_eq=s + d, bounds=[(0, None)] * (m * n), method="highs")
    if res.status != 0:
        raise ToolboxError(f"The transportation problem could not be solved: {res.message}")
    plan = [[clean(round(float(res.x[i * n + j]), 9)) for j in range(n)] for i in range(m)]
    routes = [{"from": f"source {i + 1}" + (" (dummy)" if dummy == "source" and i == m - 1 else ""),
               "to": f"destination {j + 1}" + (" (dummy)" if dummy == "destination" and j == n - 1 else ""),
               "amount": plan[i][j], "unit_cost": c[i][j]}
              for i in range(m) for j in range(n) if plan[i][j] > 1e-9]
    return {"plan": plan, "total_cost": clean(round(float(res.fun), 9)), "balanced": dummy is None,
            "dummy": dummy, "routes_used": routes}


@operation("advanced", "Operations research: assignment", "assignment_problem([[9, 2, 7], [6, 4, 3], [5, 8, 1]])")
def assignment_problem(costs, maximise=False, workers=None, jobs=None):
    """
    Assignment problem (Hungarian algorithm): give each worker one job so the
    total cost is as small as possible (or the total profit as large as
    possible). Rectangular tables are allowed; the extra rows or columns stay
    unassigned.

    Inputs:
        costs (list[list[float]]): costs[i][j] = cost of worker i doing job j.
        maximise (bool):           True if the numbers are profits. Default False.
        workers (list | None):     Row names.
        jobs (list | None):        Column names.

    Returns:
        dict: {"assignment": [{"worker", "job", "value"}], "total", "goal"}
    """
    try:
        from scipy.optimize import linear_sum_assignment
    except ImportError:
        raise ToolboxError("This operation needs SciPy. Install it with: pip install scipy")
    c = _number_matrix(costs, "costs")
    rows = [str(w) for w in workers] if workers else [f"worker {i + 1}" for i in range(len(c))]
    cols = [str(j) for j in jobs] if jobs else [f"job {j + 1}" for j in range(len(c[0]))]
    if len(rows) != len(c) or len(cols) != len(c[0]):
        raise ToolboxError("'workers' and 'jobs' must match the table's rows and columns.")
    r, k = linear_sum_assignment(c, maximize=bool(maximise))
    pairs = [{"worker": rows[i], "job": cols[j], "value": c[i][j]} for i, j in zip(r, k)]
    return {"assignment": pairs, "total": clean(sum(p["value"] for p in pairs)),
            "goal": "maximise" if maximise else "minimise"}


@operation("advanced", "Operations research: knapsack", "knapsack([60, 100, 120], [10, 20, 30], 50)")
def knapsack(values, weights, capacity, fractional=False, items=None):
    """
    Knapsack problem: choose items with the largest total value whose total
    weight fits the capacity.
        0/1 (default): each item is taken whole or not at all (dynamic programming).
        fractional:    parts of items may be taken (greedy by value per weight).

    Inputs:
        values (list[float]):        Value of each item.
        weights (list[int | float]): Weight of each item (whole numbers for 0/1).
        capacity (int | float):      The knapsack's capacity.
        fractional (bool):           True for the fractional version.
        items (list | None):         Item names.

    Returns:
        dict: {"chosen": [{"item", "fraction", "value", "weight"}], "total_value", "total_weight"}
    """
    v = number_list(values, "values", 1, 500)
    w = number_list(weights, "weights", len(v), len(v))
    names = [str(i) for i in items] if items else [f"item {i + 1}" for i in range(len(v))]
    if len(names) != len(v):
        raise ToolboxError("'items' must name every item.")
    if any(x <= 0 for x in w) or any(x < 0 for x in v):
        raise ToolboxError("Weights must be positive and values not negative.")
    if number(capacity, "capacity") < 0:
        raise ToolboxError("'capacity' cannot be negative.")
    chosen = []
    if fractional:
        room = capacity
        for i in sorted(range(len(v)), key=lambda i: v[i] / w[i], reverse=True):
            if room <= 1e-12:
                break
            take = min(1.0, room / w[i])
            chosen.append({"item": names[i], "fraction": clean(take), "value": clean(v[i] * take),
                           "weight": clean(w[i] * take)})
            room -= w[i] * take
    else:
        if not all(isinstance(x, int) and not isinstance(x, bool) for x in w) or not isinstance(capacity, int):
            raise ToolboxError("For the 0/1 knapsack, weights and capacity must be whole numbers.")
        if len(v) * (capacity + 1) > 5_000_000:
            raise ToolboxError("The problem is too large (items × capacity must be at most 5 000 000).")
        best = [[0] * (capacity + 1) for _ in range(len(v) + 1)]
        for i in range(1, len(v) + 1):
            for room in range(capacity + 1):
                best[i][room] = best[i - 1][room]
                if w[i - 1] <= room and best[i - 1][room - w[i - 1]] + v[i - 1] > best[i][room]:
                    best[i][room] = best[i - 1][room - w[i - 1]] + v[i - 1]
        room = capacity
        for i in range(len(v), 0, -1):
            if best[i][room] != best[i - 1][room]:
                chosen.append({"item": names[i - 1], "fraction": 1, "value": v[i - 1], "weight": w[i - 1]})
                room -= w[i - 1]
        chosen.reverse()
    return {"type": "fractional" if fractional else "0/1", "chosen": chosen,
            "total_value": clean(sum(x["value"] for x in chosen)),
            "total_weight": clean(sum(x["weight"] for x in chosen)), "capacity": capacity}
