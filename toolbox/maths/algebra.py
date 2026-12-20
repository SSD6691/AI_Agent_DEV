"""
toolbox/maths/algebra.py

Algebra basics (middle school). Later phases add polynomials,
factorisation, quadratics and simultaneous equations to this module.

    simplify_expression, expand_expression, collect_terms, substitute,
    solve_linear (with steps), solve_inequality

Formulas are written as text, e.g. "3x + 5 = 20" or "2(x + 3) - 4x".
Implicit multiplication ("3x", "2(x+1)") and "^" for powers are accepted.
All text is read with the SAFE parser in _core.py (never Python's eval()).
Answers are exact (fractions and surds), with a decimal value too.

Every public function is registered with @operation. All functions return
JSON-friendly values and raise ToolboxError on bad input.
"""

from ..errors import ToolboxError
from ._core import (as_real, brief, integer, number, operation, parse_equation, parse_expression,
                    parse_relation, pick_variable, pretty, set_to_text, symbol, sympy, sympy_number,
                    text, time_limited, to_result)


def _show(expr):
    """
    Write an expression the way people write maths: x**2 -> x^2, 3*x -> 3x.

    Inputs:
        expr (sympy.Expr): The expression.

    Returns:
        str: Readable text (see _core.pretty).
    """
    return pretty(expr)


@operation("middle", "Algebra basics", "simplify_expression('2(x + 3) - 4x + x^2/x')")
@time_limited()
def simplify_expression(expression):
    """
    Simplify an algebraic expression.

    Inputs:
        expression (str): e.g. "2(x + 3) - 4x" or "(x^2 - 1)/(x - 1)".

    Returns:
        dict: {"input": str, "simplified": "6 - 2x", ...to_result() fields}
    """
    sp = sympy()
    expr = parse_expression(expression)
    result = sp.simplify(expr)
    return {"input": expression, "simplified": _show(result), **to_result(result)}


@operation("middle", "Algebra basics", "expand_expression('(x + 2)(x - 3)')")
@time_limited()
def expand_expression(expression):
    """
    Expand (multiply out) brackets.

    Inputs:
        expression (str): e.g. "(x + 2)(x - 3)" or "(a + b)^3".

    Returns:
        dict: {"input": str, "expanded": "x^2 - x - 6", ...to_result() fields}
    """
    sp = sympy()
    expr = parse_expression(expression)
    result = sp.expand(expr)
    return {"input": expression, "expanded": _show(result), **to_result(result)}


@operation("middle", "Algebra basics", "collect_terms('3x + 2y - x + 5y + 4', 'x')")
def collect_terms(expression, variable=None):
    """
    Collect like terms, grouping by a variable.

    Inputs:
        expression (str):      e.g. "3x + 2y - x + 5y + 4".
        variable (str | None): Variable to group by. Default: all like terms combined.

    Returns:
        dict: {"input": str, "collected": "2x + 7y + 4", ...to_result() fields}
    """
    sp = sympy()
    expr = sp.expand(parse_expression(expression))
    if variable is not None:
        expr = sp.collect(expr, sp.Symbol(text(variable, "variable")))
    return {"input": expression, "collected": _show(expr), **to_result(expr)}


@operation("middle", "Algebra basics", "substitute('3x^2 + 2y', {'x': 2, 'y': -1})")
def substitute(expression, values):
    """
    Substitute numbers (or other expressions) for variables and evaluate.

    Inputs:
        expression (str): e.g. "3x^2 + 2y".
        values (dict):    {variable: value}, values may be numbers or
                          formula text, e.g. {"x": 2, "y": "1/3"}.

    Returns:
        dict: {"input": str, "values": {...}, "result": "10", ...to_result() fields}
    """
    sp = sympy()
    expr = parse_expression(expression)
    if not isinstance(values, dict) or not values:
        raise ToolboxError("'values' must be a dict such as {'x': 2}.")
    mapping = {}
    for name, value in values.items():
        symbol = sp.Symbol(text(name, "variable name"))
        if isinstance(value, str):
            mapping[symbol] = parse_expression(value)
        else:
            mapping[symbol] = sp.nsimplify(number(value, str(name)), rational=True)
    result = sp.simplify(expr.subs(mapping))
    return {"input": expression, "values": values, "result": _show(result), **to_result(result)}


@operation("middle", "Linear equations and inequalities", "solve_linear('3x + 5 = 20')")
def solve_linear(equation, variable=None):
    """
    Solve a linear equation in one variable, showing the steps.

    Inputs:
        equation (str):        e.g. "3x + 5 = 20" or "2(x - 1) = x + 7".
        variable (str | None): Variable to solve for. Default: the only one (or x).

    Returns:
        dict: {"variable": "x", "solution": "5", "decimal": 5.0,
               "steps": [...], "solution_type": "one solution" |
               "no solution" | "infinitely many solutions"}

    Raises:
        ToolboxError: If the equation is not linear in the variable.
    """
    sp = sympy()
    lhs, rhs = parse_equation(equation)
    expression = sp.expand(lhs - rhs)
    # Look for the variable in both sides as written: in "x + 1 = x + 2"
    # the x cancels out of lhs - rhs, but it is still the variable.
    var = pick_variable(sp.Tuple(lhs, rhs), variable)
    poly = sp.Poly(expression, var)
    if poly.degree() > 1:
        raise ToolboxError(f"This equation is not linear in {var} (it has {var}^{poly.degree()}).")
    a = poly.coeff_monomial(var)
    b = poly.coeff_monomial(1)
    steps = [f"Start: {_show(lhs)} = {_show(rhs)}",
             f"Move every term to the left side: {_show(expression)} = 0"]
    if a == 0:
        kind = "infinitely many solutions" if b == 0 else "no solution"
        steps.append(f"The {var} terms cancel, leaving {_show(b)} = 0, so there is {kind}.")
        return {"variable": str(var), "solution": None, "decimal": None, "steps": steps, "solution_type": kind}
    solution = sp.simplify(-b / a)
    steps += [f"Collect terms: ({_show(a)})·{var} + ({_show(b)}) = 0",
              f"Subtract {_show(b)} from both sides: ({_show(a)})·{var} = {_show(-b)}",
              f"Divide both sides by {_show(a)}: {var} = {_show(solution)}"]
    result = to_result(solution)
    return {"variable": str(var), "solution": _show(solution), "decimal": result["decimal"],
            "steps": steps, "solution_type": "one solution"}


@operation("middle", "Linear equations and inequalities", "solve_inequality('2x - 3 > 7')")
@time_limited()
def solve_inequality(inequality, variable=None):
    """
    Solve an inequality in one variable (linear, quadratic, rational, ...).

    Inputs:
        inequality (str):      e.g. "2x - 3 > 7", "x^2 <= 9", "(x-1)/(x+2) >= 0".
        variable (str | None): Variable to solve for. Default: the only one (or x).

    Returns:
        dict: {"variable": "x", "interval": "(5, ∞)", "condition": "x > 5"}
    """
    sp = sympy()
    relation = parse_relation(inequality)
    var = pick_variable(relation.lhs - relation.rhs, variable)
    real_var = sp.Symbol(var.name, real=True)
    relation = relation.subs(var, real_var)
    solution_set = sp.solve_univariate_inequality(relation, real_var, relational=False)
    condition = sp.solve_univariate_inequality(relation, real_var)
    return {"variable": str(var), "interval": set_to_text(solution_set),
            "condition": _show(condition).replace("&", "and").replace("|", "or")}


# ===========================================================================
# HIGH SCHOOL: equations, polynomials, factorisation, quadratics, systems
# ===========================================================================

def _solution_list(solution_set):
    """
    Describe a SymPy solution set as a list of {exact, decimal} values when
    it is finite, or as text otherwise (e.g. infinitely many trig solutions).

    Inputs:
        solution_set (sympy.Set): Result of sympy.solveset().

    Returns:
        tuple[list[dict] | None, str]: (list of solutions or None, readable text)
    """
    sp = sympy()
    if isinstance(solution_set, sp.FiniteSet):
        def order(v):
            """
            Sort key putting real solutions first, then by real and imaginary part.

            Inputs:
                v (sympy.Expr): A solution.

            Returns:
                tuple: The sort key.
            """
            value = complex(sp.N(v)) if v.is_number else 0
            return (abs(value.imag) > 1e-12, value.real, value.imag)
        items = sorted(solution_set, key=order)
        return [brief(v) for v in items], set_to_text(solution_set)
    return None, set_to_text(solution_set)


@operation("high", "Equations (any kind)", "solve_equation('2^(x+1) = 32')")
@time_limited()
def solve_equation(equation, variable=None, domain="real"):
    """
    Solve an equation of almost any kind: polynomial, rational, radical,
    exponential, logarithmic or trigonometric.

    Inputs:
        equation (str):        e.g. "x^3 - 6x^2 + 11x - 6 = 0", "2^(x+1) = 32",
                               "log(x, 2) = 5", "sqrt(x + 3) = x - 3".
        variable (str | None): Variable to solve for. Default: the only one (or x).
        domain (str):          "real" (default) or "complex".

    Returns:
        dict: {"variable": "x", "solutions": [{"exact": "1", "decimal": 1.0}, ...] | None,
               "solution_set": "{1, 2, 3}", "count": 3 | "infinite" | 0}
    """
    sp = sympy()
    lhs, rhs = parse_equation(equation)
    if domain not in ("real", "complex"):
        raise ToolboxError("'domain' must be 'real' or 'complex'.")
    var = pick_variable(sp.Tuple(lhs, rhs), variable)
    if domain == "real":
        real_var = sp.Symbol(var.name, real=True)
        lhs, rhs, var = lhs.subs(var, real_var), rhs.subs(var, real_var), real_var
    result = sp.solveset(sp.Eq(lhs, rhs), var, domain=sp.S.Reals if domain == "real" else sp.S.Complexes)
    solutions, set_text = _solution_list(result)
    count = len(solutions) if solutions is not None else ("infinite" if result != sp.S.EmptySet else 0)
    return {"variable": var.name, "solutions": solutions, "solution_set": set_text, "count": count}


@operation("high", "Polynomials and factorisation", "factorise('x^3 - 2x^2 - 5x + 6')")
@time_limited()
def factorise(expression):
    """
    Factorise an expression over the rational numbers.

    Inputs:
        expression (str): e.g. "x^2 - 5x + 6", "a^2 - b^2", "x^3 - 8".

    Returns:
        dict: {"input": str, "factorised": "(x - 3)(x - 1)(x + 2)",
               "factors": [{"factor": "x - 3", "power": 1}, ...], "constant": "1"}
    """
    sp = sympy()
    expr = parse_expression(expression)
    factored = sp.factor(expr)
    constant, parts = sp.factor_list(expr)
    return {"input": expression, "factorised": pretty(factored).replace(")*(", ")("),
            "factors": [{"factor": pretty(f), "power": int(k)} for f, k in parts], "constant": str(constant)}


def _polynomial(expression, variable):
    """
    Parse text as a polynomial in one variable.

    Inputs:
        expression (str):      The polynomial.
        variable (str | None): The variable (default: the only one, or x).

    Returns:
        tuple[sympy.Poly, sympy.Symbol, sympy.Expr]: (polynomial, variable, expression)

    Raises:
        ToolboxError: If it is not a polynomial in that variable.
    """
    sp = sympy()
    expr = sp.expand(parse_expression(expression))
    var = pick_variable(expr, variable) if (expr.free_symbols or variable) else sp.Symbol("x")
    try:
        poly = sp.Poly(expr, var)
    except sp.PolynomialError:
        raise ToolboxError(f"'{expression}' is not a polynomial in {var}.")
    if poly.degree() > 50:
        raise ToolboxError("Polynomials are limited to degree 50.")
    return poly, var, expr


@operation("high", "Polynomials and factorisation", "polynomial_info('2x^3 - 3x^2 - 11x + 6')")
@time_limited()
def polynomial_info(expression, variable=None):
    """
    Everything about a polynomial: degree, coefficients, roots with
    multiplicities, factorised form, sum and product of roots.

    Inputs:
        expression (str):      e.g. "2x^3 - 3x^2 - 11x + 6".
        variable (str | None): The variable. Default: the only one (or x).

    Returns:
        dict: {"degree", "coefficients" (highest power first), "leading_coefficient",
               "constant_term", "factorised", "roots": [{"exact", "decimal",
               "multiplicity"}], "sum_of_roots", "product_of_roots"}
    """
    sp = sympy()
    poly, var, expr = _polynomial(expression, variable)
    degree = poly.degree()
    coefficients = poly.all_coeffs()
    roots = sp.roots(poly)
    if sum(roots.values()) != degree:  # some roots have no closed form: give numeric ones
        root_list = [{"exact": None, "decimal": brief(r)["decimal"], "multiplicity": 1} for r in poly.nroots()]
    else:
        root_list = [{**brief(r), "multiplicity": int(m)} for r, m in roots.items()]
    result = {"variable": var.name, "degree": degree, "coefficients": [str(c) for c in coefficients],
              "leading_coefficient": str(poly.LC()), "constant_term": str(poly.coeff_monomial(1)),
              "factorised": pretty(sp.factor(expr)), "roots": root_list}
    if degree >= 1:
        result["sum_of_roots"] = str(-coefficients[1] / coefficients[0])
        result["product_of_roots"] = str((-1) ** degree * coefficients[-1] / coefficients[0])
    return result


@operation("high", "Polynomials and factorisation", "polynomial_divide('x^3 - 2x^2 + 4', 'x - 3')")
def polynomial_divide(dividend, divisor, variable=None):
    """
    Polynomial long division: dividend = divisor × quotient + remainder.

    Inputs:
        dividend (str):        e.g. "x^3 - 2x^2 + 4".
        divisor (str):         e.g. "x - 3" (not zero).
        variable (str | None): The variable. Default: the only one (or x).

    Returns:
        dict: {"quotient": "x^2 + x + 3", "remainder": "13",
               "check": "(x - 3)(x^2 + x + 3) + 13"}
    """
    sp = sympy()
    top, var, _ = _polynomial(dividend, variable)
    bottom, _, _ = _polynomial(divisor, var.name)
    if bottom.is_zero:
        raise ToolboxError("Cannot divide by the zero polynomial.")
    quotient, remainder = sp.div(top, bottom)
    return {"quotient": pretty(quotient.as_expr()), "remainder": pretty(remainder.as_expr()),
            "check": f"({pretty(bottom.as_expr())})({pretty(quotient.as_expr())}) + {pretty(remainder.as_expr())}"}


@operation("high", "Polynomials and factorisation", "synthetic_division([1, -2, 0, 4], 3)")
def synthetic_division(coefficients, root):
    """
    Synthetic division of a polynomial by (x - root), with the working rows.

    Inputs:
        coefficients (list[number | str]): Coefficients from the highest power
                                           down, including zeros, e.g.
                                           x³ - 2x² + 4 -> [1, -2, 0, 4].
        root (number | str):               The value r in (x - r).

    Returns:
        dict: {"quotient_coefficients": ["1", "1", "3"], "remainder": "13",
               "rows": {"multiplied": [...], "results": [...]}}
    """
    if not isinstance(coefficients, (list, tuple)) or len(coefficients) < 2:
        raise ToolboxError("'coefficients' must be a list of at least two coefficients.")
    values = [sympy_number(c, f"coefficients[{i}]") for i, c in enumerate(coefficients)]
    r = sympy_number(root, "root")
    results, products = [values[0]], [0]
    for coefficient in values[1:]:
        product = results[-1] * r
        products.append(product)
        results.append(coefficient + product)
    return {"quotient_coefficients": [str(v) for v in results[:-1]], "remainder": str(results[-1]),
            "rows": {"multiplied": [str(p) for p in products], "results": [str(v) for v in results]}}


@operation("high", "Polynomials and factorisation", "remainder_theorem('x^3 - 2x^2 + 4', 3)")
def remainder_theorem(polynomial, value, variable=None):
    """
    Remainder theorem: the remainder when p(x) is divided by (x - a) is p(a).
    Also reports whether (x - a) is a factor (factor theorem).

    Inputs:
        polynomial (str):      e.g. "x^3 - 2x^2 + 4".
        value (number | str):  a.
        variable (str | None): The variable. Default: the only one (or x).

    Returns:
        dict: {"remainder": "13", "is_factor": False, "working": "p(3) = 13"}
    """
    poly, var, expr = _polynomial(polynomial, variable)
    a = sympy_number(value, "value")
    remainder = sympy().simplify(expr.subs(var, a))
    note = f" → ({var} - {a}) is a factor" if remainder == 0 else ""
    return {"remainder": str(remainder), "is_factor": remainder == 0, "working": f"p({a}) = {remainder}{note}"}


@operation("high", "Quadratic equations", "quadratic_analysis(1, -2, -2)")
def quadratic_analysis(a, b, c):
    """
    Complete exact analysis of a·x² + b·x + c: roots in surd form, nature of
    roots, sum and product, vertex, axis of symmetry, completed-square and
    factorised forms.

    Inputs:
        a (number | str): Coefficient of x² (not zero). Text such as "1/2" is allowed.
        b (number | str): Coefficient of x.
        c (number | str): Constant term.

    Returns:
        dict: {"discriminant", "nature", "roots": [{"exact", "decimal"}],
               "sum_of_roots", "product_of_roots", "vertex": [h, k],
               "axis_of_symmetry": "x = 1", "opens": "up" | "down",
               "completed_square": "(x - 1)^2 - 3", "factorised": str}
    """
    sp = sympy()
    A, B, C = sympy_number(a, "a"), sympy_number(b, "b"), sympy_number(c, "c")
    if A == 0:
        raise ToolboxError("'a' cannot be zero; the equation would not be quadratic.")
    x = sp.Symbol("x")
    disc = sp.simplify(B ** 2 - 4 * A * C)
    if disc.is_positive:
        nature = "two distinct real roots" + (" (rational)" if sp.sqrt(disc).is_rational else " (irrational)")
    elif disc == 0:
        nature = "two equal real roots"
    else:
        nature = "two complex conjugate roots (no real roots)"
    roots = [sp.simplify((-B + sp.sqrt(disc)) / (2 * A)), sp.simplify((-B - sp.sqrt(disc)) / (2 * A))]
    h, k = sp.simplify(-B / (2 * A)), sp.simplify(C - B ** 2 / (4 * A))
    return {
        "equation": pretty(A * x ** 2 + B * x + C) + " = 0",
        "discriminant": str(disc), "nature": nature,
        "roots": [brief(r) for r in (roots if disc != 0 else roots[:1])],
        "sum_of_roots": str(sp.simplify(-B / A)), "product_of_roots": str(sp.simplify(C / A)),
        "vertex": [str(h), str(k)], "axis_of_symmetry": f"x = {h}", "opens": "up" if A > 0 else "down",
        "completed_square": complete_the_square(str(A * x ** 2 + B * x + C), "x")["completed_square"],
        "factorised": pretty(sp.factor(A * x ** 2 + B * x + C)),
    }


@operation("high", "Quadratic equations", "complete_the_square('2x^2 + 8x + 3')")
def complete_the_square(expression, variable=None):
    """
    Rewrite a quadratic as a(x - h)² + k.

    Inputs:
        expression (str):      A quadratic, e.g. "2x^2 + 8x + 3".
        variable (str | None): The variable. Default: the only one (or x).

    Returns:
        dict: {"completed_square": "2(x + 2)^2 - 5", "a": "2", "h": "-2", "k": "-5",
               "vertex": ["-2", "-5"]}
    """
    sp = sympy()
    poly, var, _ = _polynomial(expression, variable)
    if poly.degree() != 2:
        raise ToolboxError("Completing the square needs a quadratic (degree 2).")
    A, B, C = poly.all_coeffs()
    h, k = sp.simplify(-B / (2 * A)), sp.simplify(C - B ** 2 / (4 * A))
    inner = pretty(var - h)
    lead = "" if A == 1 else ("-" if A == -1 else str(A))
    k_text = f" + {k}" if k.is_positive else (f" - {-k}" if k.is_negative else "")
    return {"completed_square": f"{lead}({inner})^2{k_text}", "a": str(A), "h": str(h), "k": str(k),
            "vertex": [str(h), str(k)]}


@operation("high", "Simultaneous equations", "solve_simultaneous(['2x + 3y = 12', 'x - y = 1'])")
@time_limited()
def solve_simultaneous(equations, variables=None):
    """
    Solve a system of equations (linear or non-linear) together.

    Inputs:
        equations (list[str]):        e.g. ["2x + 3y = 12", "x - y = 1"] or
                                      ["x^2 + y^2 = 25", "y = x + 1"].
        variables (list[str] | None): Variables to solve for. Default: all of them.

    Returns:
        dict: {"variables": ["x", "y"], "solutions": [{"x": {"exact": "3", "decimal": 3.0},
               "y": {...}}, ...], "count": 1, "type": "unique solution" |
               "no solution" | "infinitely many solutions" | "finite solutions"}
    """
    sp = sympy()
    if not isinstance(equations, (list, tuple)) or not equations:
        raise ToolboxError("'equations' must be a non-empty list of equations.")
    if len(equations) > 10:
        raise ToolboxError("At most 10 equations can be solved together.")
    system = [sp.Eq(*parse_equation(e)) for e in equations]
    if variables:
        unknowns = [symbol(v) for v in variables]
    else:
        unknowns = sorted(set().union(*(eq.free_symbols for eq in system)), key=lambda s: s.name)
    if not unknowns:
        raise ToolboxError("The equations contain no variables.")
    solutions = sp.solve(system, unknowns, dict=True)
    if not solutions:
        return {"variables": [u.name for u in unknowns], "solutions": [], "count": 0, "type": "no solution"}
    free = any(len(s) < len(unknowns) for s in solutions)
    rows = [{u.name: (brief(s[u]) if u in s else {"exact": "any value (free)", "decimal": None}) for u in unknowns}
            for s in solutions]
    kind = "infinitely many solutions" if free else ("unique solution" if len(rows) == 1 else "finite solutions")
    return {"variables": [u.name for u in unknowns], "solutions": rows, "count": len(rows), "type": kind}


@operation("high", "Polynomials and factorisation", "partial_fractions('(3x + 5)/((x + 1)(x + 2))')")
@time_limited()
def partial_fractions(expression, variable=None):
    """
    Split a rational expression into partial fractions.

    Inputs:
        expression (str):      e.g. "(3x + 5)/((x + 1)(x + 2))".
        variable (str | None): The variable. Default: the only one (or x).

    Returns:
        dict: {"partial_fractions": "2/(x + 1) + 1/(x + 2)", "terms": ["2/(x + 1)", "1/(x + 2)"]}
    """
    sp = sympy()
    expr = parse_expression(expression)
    var = pick_variable(expr, variable)
    result = sp.apart(sp.together(expr), var)
    return {"partial_fractions": pretty(result), "terms": [pretty(t) for t in sp.Add.make_args(result)]}


@operation("high", "Number systems: surds and logarithms", "simplify_surd('sqrt(50) + sqrt(18)')")
def simplify_surd(expression):
    """
    Simplify an expression with surds (roots), e.g. √50 + √18 = 8√2.

    Inputs:
        expression (str): e.g. "sqrt(50) + sqrt(18)" or "sqrt(12) * sqrt(6)".

    Returns:
        dict: {"simplified": "8*sqrt(2)", "decimal": 11.3137...}
    """
    sp = sympy()
    result = sp.radsimp(sp.nsimplify(sp.simplify(parse_expression(expression))))
    return {"simplified": str(result), **brief(result)}


@operation("high", "Number systems: surds and logarithms", "rationalise_denominator('1/(2 + sqrt(3))')")
def rationalise_denominator(expression):
    """
    Remove surds from the denominator of a fraction.

    Inputs:
        expression (str): e.g. "1/(2 + sqrt(3))" or "5/sqrt(2)".

    Returns:
        dict: {"rationalised": "2 - sqrt(3)", "decimal": 0.2679...}
    """
    sp = sympy()
    result = sp.radsimp(parse_expression(expression))
    return {"rationalised": str(result), **brief(result)}


@operation("high", "Number systems: surds and logarithms", "classify_real('sqrt(2)')")
def classify_real(value):
    """
    Say which number sets a number belongs to: natural, whole, integer,
    rational, irrational, real or complex.

    Inputs:
        value (number | str): e.g. 7, -3, "3/4", "sqrt(2)", "pi", "sqrt(16)", "2 + 3I".

    Returns:
        dict: {"value": "sqrt(2)", "decimal": 1.414..., "natural": False, "whole": False,
               "integer": False, "rational": False, "irrational": True, "real": True}
    """
    v = sympy().simplify(sympy_number(value, "value"))
    real = bool(v.is_real)
    integer_ = bool(v.is_integer)
    return {"value": str(v), "decimal": brief(v)["decimal"],
            "natural": integer_ and bool(v.is_positive), "whole": integer_ and bool(v.is_nonnegative),
            "integer": integer_, "rational": bool(v.is_rational),
            "irrational": real and v.is_rational is False, "real": real, "complex": True}


@operation("high", "Number systems: surds and logarithms", "expand_logarithm('log(x^2 * y / z)')")
def expand_logarithm(expression):
    """
    Expand a logarithm using the log laws: log(ab) = log a + log b,
    log(a/b) = log a - log b, log(aⁿ) = n·log a. Variables are assumed positive.

    Inputs:
        expression (str): e.g. "log(x^2 * y / z)" (log = natural log; use
                          log(x, 10) or log10(x) for base 10).

    Returns:
        dict: {"expanded": "2*log(x) + log(y) - log(z)"}
    """
    sp = sympy()
    return {"expanded": str(sp.expand_log(parse_expression(expression), force=True))}


@operation("high", "Number systems: surds and logarithms", "combine_logarithms('2log(x) + log(y) - log(z)')")
def combine_logarithms(expression):
    """
    Combine logarithms into a single logarithm (the log laws in reverse).
    Variables are assumed positive.

    Inputs:
        expression (str): e.g. "2log(x) + log(y) - log(z)".

    Returns:
        dict: {"combined": "log(x**2*y/z)"}
    """
    sp = sympy()
    return {"combined": str(sp.logcombine(parse_expression(expression), force=True))}


@operation("high", "Number systems: surds and logarithms", "change_of_base(81, 3)")
def change_of_base(value, base, via_base=10):
    """
    Logarithm in any base using the change-of-base rule:
    log_b(x) = log_k(x) / log_k(b).

    Inputs:
        value (number | str): x (positive).
        base (number | str):  b (positive, not 1).
        via_base (number):    k used to show the working. Default 10.

    Returns:
        dict: {"exact": "4", "decimal": 4.0, "working": "log_3(81) = log_10(81) / log_10(3)"}
    """
    sp = sympy()
    x, b = sympy_number(value, "value"), sympy_number(base, "base")
    if not (x.is_positive and b.is_positive) or b == 1:
        raise ToolboxError("The value must be positive and the base positive and not 1.")
    result = sp.simplify(sp.log(x, b))
    return {**brief(result), "working": f"log_{b}({x}) = log_{via_base}({x}) / log_{via_base}({b})"}


@operation("high", "Number systems: surds and logarithms", "antilog(2.5)")
def antilog(value, base=10):
    """
    Antilogarithm: the number whose logarithm is the given value (base^value).

    Inputs:
        value (number): The logarithm.
        base (number):  The base (positive, not 1). Default 10.

    Returns:
        float: base ** value, e.g. antilog(2.5) = 316.227766...
    """
    number(value, "value")
    if number(base, "base") <= 0 or base == 1:
        raise ToolboxError("The base must be positive and not 1.")
    return round(base ** value, 10)
