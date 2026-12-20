"""
toolbox/maths/transforms.py

Integral transforms and series (advanced): the tools engineers and
physicists use to turn calculus problems into algebra.

    laplace_transform            F(s) = ∫₀^∞ f(t) e^(-st) dt, with where it converges
    inverse_laplace_transform    f(t) from F(s), via partial fractions
    solve_ode_laplace            solve a linear constant-coefficient ODE with initial
                                 values by the Laplace method, showing each step
    z_transform                  X(z) = Σ x[n] z^(-n) of a sequence formula or list
    inverse_z_transform          x[n] from X(z): closed form + first terms
    fourier_series               a0, an, bn of a periodic function (formula or
                                 piecewise), and the partial sum
    continuous_fourier_transform Fourier transform / inverse of a function
    convolution                  discrete (lists) or continuous (formulas) convolution

The discrete Fourier transform of data is in basic.fourier_transform.

Every public function is registered with @operation. All functions return
JSON-friendly values and raise ToolboxError on bad input.
"""

import re

from ..errors import ToolboxError
from ._core import (brief, integer, number_list, operation, parse_equation, parse_expression, pretty, symbol,
                    sympy, sympy_number, text, time_limited)
from .differential_eq import _rewrite_derivatives


MAX_ODE_ORDER = 4
MAX_TERMS = 50


def _positive_parameters(expr, keep):
    """
    Treat every letter other than the transform variables as a positive
    constant (a, b, w, ...), which lets SymPy decide convergence.

    Inputs:
        expr (sympy.Expr): The expression.
        keep (set):        Symbols that are NOT parameters.

    Returns:
        sympy.Expr: The expression with positive parameter symbols.
    """
    sp = sympy()
    return expr.subs({p: sp.Symbol(p.name, positive=True) for p in expr.free_symbols - keep})


def _plain(expr):
    """
    Replace positive-assumption symbols by ordinary ones so results print and
    compare normally.

    Inputs:
        expr (sympy.Expr): The expression.

    Returns:
        sympy.Expr: Same expression with plain symbols.
    """
    sp = sympy()
    return expr.subs({s: sp.Symbol(s.name) for s in expr.free_symbols})


# ---------------------------------------------------------------------------
# Laplace transform
# ---------------------------------------------------------------------------

@operation("advanced", "Transforms: Laplace", "laplace_transform('t^2 * exp(-3t)')")
@time_limited(20)
def laplace_transform(expression, t="t", s="s"):
    """
    Laplace transform F(s) = ∫₀^∞ f(t) e^(-st) dt.

    Other letters (a, b, w, ...) are treated as positive constants.

    Inputs:
        expression (str): f(t), e.g. "sin(3t)", "t^2 exp(-3t)", "Heaviside(t - 2)".
        t (str):          The time variable. Default "t".
        s (str):          The transform variable. Default "s".

    Returns:
        dict: {"f(t)": "t^2*exp(-3t)", "F(s)": "2/(s + 3)^3",
               "converges_for": "Re(s) > -3", "latex": "..."}

    Raises:
        ToolboxError: If SymPy cannot find the transform.
    """
    sp = sympy()
    tv, sv = symbol(t), symbol(s)
    if tv == sv:
        raise ToolboxError("'t' and 's' must be different variables.")
    f = parse_expression(expression)
    tp = sp.Symbol(tv.name, positive=True)
    f = _positive_parameters(f.subs(tv, tp), {tp, sv})
    F, abscissa, _ = sp.laplace_transform(f, tp, sv)
    if F.has(sp.LaplaceTransform):
        raise ToolboxError(f"No closed-form Laplace transform was found for {expression}.")
    F = _plain(sp.simplify(F))
    return {"f(t)": pretty(expression), "F(s)": pretty(F),
            "converges_for": f"Re({sv.name}) > {pretty(_plain(sp.sympify(abscissa)))}",
            "latex": sp.latex(F)}


@operation("advanced", "Transforms: Laplace", "inverse_laplace_transform('(s + 1)/(s^2 + 4)')")
@time_limited(20)
def inverse_laplace_transform(expression, s="s", t="t"):
    """
    Inverse Laplace transform f(t) of F(s), for t > 0, using partial fractions.

    Inputs:
        expression (str): F(s), e.g. "1/(s^2 + 3s + 2)", "exp(-2s)/s".
        s (str):          The transform variable. Default "s".
        t (str):          The time variable. Default "t".

    Returns:
        dict: {"F(s)": ..., "partial_fractions": "1/(s + 1) - 1/(s + 2)",
               "f(t)": "exp(-t) - exp(-2t)", "latex": ...}
    """
    sp = sympy()
    sv, tv = symbol(s), symbol(t)
    F = parse_expression(expression)
    tp = sp.Symbol(tv.name, positive=True)
    F = _positive_parameters(F, {sv})
    try:
        partial = sp.apart(F, sv)
    except (sp.PolynomialError, NotImplementedError):
        partial = F
    f = sp.inverse_laplace_transform(F, sv, tp)
    if f.has(sp.InverseLaplaceTransform):
        raise ToolboxError(f"No closed-form inverse Laplace transform was found for {expression}.")
    f = sp.simplify(f)
    expanded = sp.expand(f)
    if sp.count_ops(expanded) <= sp.count_ops(f) + 2:   # e.g. exp(-t) - exp(-2t) rather than (exp(t) - 1)exp(-2t)
        f = expanded
    f = _plain(f)
    return {"F(s)": pretty(expression), "partial_fractions": pretty(_plain(partial)), "f(t)": pretty(f),
            "valid_for": f"{tv.name} > 0", "latex": sp.latex(f)}


@operation("advanced", "Transforms: Laplace",
           "solve_ode_laplace(\"y'' + 3y' + 2y = exp(-t)\", {'y(0)': 0, \"y'(0)\": 1})")
@time_limited(30)
def solve_ode_laplace(equation, initial_conditions=None, function="y", t="t"):
    """
    Solve a linear ODE with constant coefficients by the Laplace transform
    method, showing each step:
        1. transform both sides, using L{y'} = sY - y(0), L{y''} = s²Y - s y(0) - y'(0), ...
        2. solve the algebraic equation for Y(s),
        3. split Y(s) into partial fractions,
        4. invert to get y(t), and check it satisfies the ODE and initial values.

    Inputs:
        equation (str):           e.g. "y'' + 3y' + 2y = exp(-t)" (y', y'', dy/dt allowed).
        initial_conditions (dict): {"y(0)": 0, "y'(0)": 1}; missing values are 0.
        function (str):           Name of the unknown function. Default "y".
        t (str):                  The variable. Default "t".

    Returns:
        dict: {"transformed_equation", "Y(s)", "partial_fractions", "solution",
               "verified": bool}

    Raises:
        ToolboxError: If the equation is not linear with constant coefficients.
    """
    sp = sympy()
    fname, tname = symbol(function).name, symbol(t).name
    tv = sp.Symbol(tname, positive=True)
    s, Y = sp.Symbol("s"), sp.Symbol("Y")
    rewritten = _rewrite_derivatives(text(equation, "equation"), fname, tname)
    rewritten = rewritten.replace(f"{fname}({tname})", fname)
    lhs, rhs = parse_equation(rewritten)
    expr = sp.expand((lhs - rhs).subs(sp.Symbol(tname), tv))
    D = [sp.Symbol(fname)] + [sp.Symbol(f"{fname}diff{k}") for k in range(1, MAX_ODE_ORDER + 1)]
    order = max((k for k, d in enumerate(D) if d in expr.free_symbols), default=-1)
    if order < 1:
        raise ToolboxError(f"No derivative of {fname} found. Write derivatives as {fname}' or d{fname}/d{tname}.")
    extra = expr.free_symbols - set(D) - {tv}
    if extra:
        raise ToolboxError(f"Unknown names in the equation: {', '.join(sorted(x.name for x in extra))}.")

    # initial values y(0), y'(0), ...
    initial = [sp.Integer(0)] * order
    if initial_conditions is not None and not isinstance(initial_conditions, dict):
        raise ToolboxError("'initial_conditions' must be a dict such as {'y(0)': 1, \"y'(0)\": 0}.")
    pattern = re.compile(rf"^{re.escape(fname)}('*)\(0\)$")
    for key, value in (initial_conditions or {}).items():
        key = str(key).replace(" ", "").replace("′", "'")
        match = pattern.match(key)
        if not match:
            raise ToolboxError(f"Initial condition '{key}' must look like {fname}(0) or {fname}'(0) (at t = 0).")
        k = len(match.group(1))
        if k >= order:
            raise ToolboxError(f"'{key}' is not needed for an order-{order} equation.")
        initial[k] = sympy_number(value, key)

    # Laplace transform of each derivative
    def transform_of(k):
        """
        Laplace transform of the k-th derivative of y.

        Inputs:
            k (int): Order of the derivative.

        Returns:
            sympy.Expr: s^k·Y - s^(k-1)·y(0) - ... - y^(k-1)(0).
        """
        return s ** k * Y - sum(s ** (k - 1 - j) * initial[j] for j in range(k))

    coefficients = {}
    forcing = expr
    for k in range(order + 1):
        c = expr.coeff(D[k])
        if c.free_symbols:
            raise ToolboxError("The coefficients must be constants (linear ODE with constant coefficients).")
        coefficients[k] = c
        forcing = forcing - c * D[k]
    forcing = sp.expand(forcing)
    if forcing.free_symbols & set(D):
        raise ToolboxError("The equation must be linear in the unknown function and its derivatives.")
    transformed_forcing = sp.Integer(0)
    if forcing != 0:
        transformed_forcing = sp.laplace_transform(-forcing, tv, s, noconds=True)
        if transformed_forcing.has(sp.LaplaceTransform):
            raise ToolboxError("The right-hand side has no closed-form Laplace transform.")
    left = sum(coefficients[k] * transform_of(k) for k in range(order + 1))
    Ys = sp.simplify(sp.solve(sp.Eq(left, transformed_forcing), Y)[0])
    partial = sp.apart(Ys, s)
    y = sp.simplify(sp.inverse_laplace_transform(Ys, s, tv))
    if y.has(sp.InverseLaplaceTransform):
        raise ToolboxError("Y(s) could not be inverted in closed form.")

    # verification
    residual = sp.simplify(sum(coefficients[k] * y.diff(tv, k) for k in range(order + 1)) + forcing)
    initial_ok = all(sp.simplify(sp.limit(y.diff(tv, k), tv, 0, "+") - initial[k]) == 0 for k in range(order))
    y_plain = _plain(y)
    return {
        "equation": equation,
        "initial_values": {f"{fname}{chr(39) * k}(0)": str(v) for k, v in enumerate(initial)},
        "transformed_equation": f"{pretty(_plain(sp.collect(sp.expand(left), Y)))} = {pretty(_plain(transformed_forcing))}",
        "Y(s)": pretty(Ys),
        "partial_fractions": pretty(partial),
        "solution": f"{fname}({tname}) = {pretty(y_plain)}",
        "latex": sp.latex(y_plain),
        "verified": residual == 0 and initial_ok,
    }


# ---------------------------------------------------------------------------
# Z transform
# ---------------------------------------------------------------------------

def _z_of_power_term(term, n, z):
    """
    Z-transform of a term c·n^k·b^n using Z{n^k b^n} = (-z d/dz)^k [z/(z - b)].

    Inputs:
        term (sympy.Expr): One additive term of the sequence.
        n (sympy.Symbol):  The index.
        z (sympy.Symbol):  The transform variable.

    Returns:
        sympy.Expr | None: The transform, or None if the term is not of that form.
    """
    sp = sympy()
    c, rest = term.as_independent(n, as_Add=False)
    k, base, trig = 0, sp.Integer(1), None
    for factor in sp.Mul.make_args(rest):
        if factor == n:
            k += 1
        elif factor.is_Pow and factor.base == n and factor.exp.is_Integer and factor.exp > 0:
            k += int(factor.exp)
        elif factor.is_Pow and not factor.base.has(n) and sp.simplify(factor.exp / n).is_number:
            base *= factor.base ** sp.simplify(factor.exp / n)
        elif isinstance(factor, sp.exp) and sp.simplify(factor.args[0] / n).is_number:
            base *= sp.exp(sp.simplify(factor.args[0] / n))
        elif isinstance(factor, (sp.sin, sp.cos)) and trig is None and sp.simplify(factor.args[0] / n).is_number:
            trig = (type(factor), sp.simplify(factor.args[0] / n))
        elif factor != 1:
            return None
    if k > 6:
        return None
    if trig is None:
        result = z / (z - base)
    else:
        # Z{b^n cos(an)} = z(z - b cos a)/(z^2 - 2bz cos a + b^2);  Z{b^n sin(an)} = bz sin a/(same)
        kind, a = trig
        denominator = z ** 2 - 2 * base * z * sp.cos(a) + base ** 2
        result = (z * (z - base * sp.cos(a)) if kind is sp.cos else base * z * sp.sin(a)) / denominator
    for _ in range(k):
        result = sp.simplify(-z * sp.diff(result, z))
    return c * result


@operation("advanced", "Transforms: Z", "z_transform('(1/2)^n')")
@time_limited(20)
def z_transform(sequence, n="n", z="z"):
    """
    Z-transform X(z) = Σ_{n=0}^∞ x[n] z^(-n) of a causal sequence.

    Inputs:
        sequence (str | list): A formula in n such as "(1/2)^n", "n", "cos(pi n/2)",
                               or a finite list of values [x0, x1, x2, ...].
        n (str):               The index variable. Default "n".
        z (str):               The transform variable. Default "z".

    Returns:
        dict: {"x[n]": ..., "X(z)": "z/(z - 1/2)", "region_of_convergence": "|z| > 1/2"}
    """
    sp = sympy()
    nv, zv = symbol(n), symbol(z)
    if isinstance(sequence, (list, tuple)):
        if not 1 <= len(sequence) <= 200:
            raise ToolboxError("A finite sequence must have 1 to 200 values.")
        X = sum(sympy_number(v, f"sequence[{i}]") * zv ** (-i) for i, v in enumerate(sequence))
        return {"x[n]": [str(sympy_number(v)) for v in sequence], "X(z)": pretty(sp.simplify(X)),
                "region_of_convergence": "all z ≠ 0" if len(sequence) > 1 else "all z"}
    x = parse_expression(sequence)
    nn = sp.Symbol(nv.name, integer=True, nonnegative=True)
    x = x.subs(nv, nn)
    total = sp.Integer(0)
    for term in sp.Add.make_args(sp.expand(x)):
        part = _z_of_power_term(term, nn, zv)
        if part is None:
            # last resort: write trig/hyperbolic parts as exponentials (each piece geometric) or sum directly
            pieces = sp.expand(term.rewrite(sp.exp))
            pieces = pieces.replace(
                lambda e: isinstance(e, sp.exp) and e.args[0].has(nn) and not sp.simplify(e.args[0] / nn).has(nn),
                lambda e: sp.exp(sp.simplify(e.args[0] / nn)) ** nn)
            part = sp.Integer(0)
            for piece in sp.Add.make_args(sp.expand(sp.powsimp(pieces))):
                found = _z_of_power_term(piece, nn, zv)
                part += found if found is not None else sp.summation(piece * zv ** (-nn), (nn, 0, sp.oo))
        # keep the convergent branch of every Piecewise (the ROC is worked out from the poles below)
        part = part.replace(lambda e: isinstance(e, sp.Piecewise), lambda e: e.args[0][0])
        if part.has(sp.Sum) or part.has(sp.oo, sp.zoo):
            raise ToolboxError(f"No closed-form Z-transform was found for {sequence}.")
        total += part
    X = sp.factor(sp.simplify(total))
    poles = []
    try:
        poles = list(sp.roots(sp.denom(sp.together(X)), zv))
    except (sp.PolynomialError, NotImplementedError):
        pass
    roc = "|z| large enough for the series to converge"
    if poles:
        radius = sp.simplify(sp.Max(*[sp.Abs(p) for p in poles]))
        roc = f"|z| > {pretty(radius)}" if radius != 0 else "all z ≠ 0"
    poles = [str(p) for p in poles]
    return {"x[n]": pretty(sequence), "X(z)": pretty(X), "poles": poles, "region_of_convergence": roc,
            "latex": sp.latex(X)}


@operation("advanced", "Transforms: Z", "inverse_z_transform('z/(z - 1/2)')")
@time_limited(20)
def inverse_z_transform(expression, z="z", n="n", terms=8):
    """
    Inverse Z-transform of a rational X(z) for a causal sequence.

    Method: partial fractions of X(z)/z; each term A·z/(z - p)^k becomes
    A·C(n, k-1)·p^(n-k+1). The first values are also found independently by
    long division (a power series in 1/z), and compared.

    Inputs:
        expression (str): X(z), e.g. "z/(z - 1/2)", "z/((z - 1)(z - 2))".
        z (str):          The transform variable. Default "z".
        n (str):          The index variable. Default "n".
        terms (int):      How many first values x[0], x[1], ... to list (1 to 50).

    Returns:
        dict: {"x[n]": "2^n - 1" | None, "first_values": ["0", "1", "3", ...],
               "agrees_with_long_division": bool | None}
    """
    sp = sympy()
    zv, nv = symbol(z), symbol(n)
    integer(terms, "terms", 1, MAX_TERMS)
    X = sp.together(parse_expression(expression))
    if X.free_symbols - {zv}:
        raise ToolboxError(f"X(z) may only contain the variable {zv.name}.")
    if not X.is_rational_function(zv):
        raise ToolboxError("X(z) must be a ratio of polynomials in z.")
    num, den = sp.fraction(X)
    if sp.degree(num, zv) > sp.degree(den, zv):
        raise ToolboxError("The numerator's degree is larger than the denominator's: not a causal sequence.")

    # first values by long division: X(1/w) as a power series in w
    w = sp.Symbol("w")
    series = sp.series(X.subs(zv, 1 / w), w, 0, terms).removeO()
    first = [sp.nsimplify(sp.simplify(series.coeff(w, k))) if k else sp.simplify(series.subs(w, 0))
             for k in range(terms)]

    closed = sp.Integer(0)
    try:
        for term in sp.Add.make_args(sp.apart(X / zv, zv, full=True).doit()):
            denominator = sp.denom(sp.together(term))
            roots = sp.roots(sp.Poly(denominator, zv))
            if len(roots) != 1:
                raise NotImplementedError
            p, k = next(iter(roots.items()))
            A = sp.simplify(term * (zv - p) ** k)
            if A.has(zv):
                raise NotImplementedError
            if p == 0:   # A/z^k in X/z -> A z^(1-k) in X -> A δ[n-(k-1)]
                closed += A * sp.KroneckerDelta(nv, k - 1)
            else:
                closed += A * sp.binomial(nv, k - 1) * p ** (nv - k + 1)
        closed = sp.simplify(sp.expand_func(closed))
        check = all(sp.simplify(closed.subs(nv, i) - first[i]) == 0 for i in range(terms))
    except (NotImplementedError, sp.PolynomialError, IndexError):
        closed, check = None, None
    shown = None
    if closed is not None:
        shown = re.sub(r"KroneckerDelta\((\d+), (\w+)\)", r"δ[\2 - \1]", pretty(closed)).replace(" - 0]", "]")
    return {"X(z)": pretty(expression), "x[n]": shown,
            "first_values": [str(v) for v in first], "agrees_with_long_division": check,
            "note": "x[n] is for n ≥ 0 (causal sequence)."}


# ---------------------------------------------------------------------------
# Fourier
# ---------------------------------------------------------------------------

@operation("advanced", "Fourier series", "fourier_series('x', period='2pi', terms=4)")
@time_limited(30)
def fourier_series(expression, period="2pi", terms=5, variable="x", start=None):
    """
    Fourier series of a periodic function:
        f(x) ≈ a0/2 + Σ [an cos(2πnx/T) + bn sin(2πnx/T)].

    Inputs:
        expression (str | list): One formula, e.g. "x", "x^2", or a piecewise
                                 function as [[formula, from, to], ...], e.g. a square
                                 wave [["-1", "-pi", 0], ["1", 0, "pi"]]. For pieces,
                                 the period is the whole span.
        period (number | str):   Period T (ignored for pieces). Default "2pi".
        terms (int):             Number of harmonics in the partial sum (1 to 20).
        variable (str):          The variable. Default "x".
        start (number | str | None): Start of the period interval; default -T/2.

    Returns:
        dict: {"a0", "an", "bn" (general formulas in n), "partial_sum",
               "function_type": "even" | "odd" | "neither"}
    """
    sp = sympy()
    x = symbol(variable)
    integer(terms, "terms", 1, 20)
    nn = sp.Symbol("n", integer=True, positive=True)
    if isinstance(expression, (list, tuple)):
        if not 1 <= len(expression) <= 10:
            raise ToolboxError("Give 1 to 10 pieces like [formula, from, to].")
        pieces = []
        for i, p in enumerate(expression):
            if not isinstance(p, (list, tuple)) or len(p) != 3:
                raise ToolboxError(f"Piece {i + 1} must be [formula, from, to].")
            pieces.append((parse_expression(str(p[0])), sympy_number(p[1], "from"), sympy_number(p[2], "to")))
        pieces.sort(key=lambda p: float(p[1]))
        for a, b in zip(pieces, pieces[1:]):
            if sp.simplify(a[2] - b[1]) != 0:
                raise ToolboxError("The pieces must join up with no gaps or overlaps.")
        lo, hi = pieces[0][1], pieces[-1][2]
        T = sp.simplify(hi - lo)
    else:
        T = sympy_number(period, "period")
        lo = sympy_number(start, "start") if start is not None else -T / 2
        hi = lo + T
        pieces = [(parse_expression(expression), lo, hi)]
    if not T.is_positive:
        raise ToolboxError("The period must be positive.")
    for f, _, _ in pieces:
        if f.free_symbols - {x}:
            raise ToolboxError(f"The function may only use the variable {x.name}.")
    w = 2 * sp.pi / T

    def coefficient(weight):
        """
        One Fourier coefficient (2/T)·∫ f(x)·weight dx over the period.

        Inputs:
            weight (sympy.Expr): 1, cos(nωx) or sin(nωx).

        Returns:
            sympy.Expr: The simplified coefficient (may contain n).
        """
        total = sum(sp.integrate(f * weight, (x, a, b)) for f, a, b in pieces)
        return sp.simplify(2 / T * total)

    a0 = coefficient(1)
    an = coefficient(sp.cos(nn * w * x))
    bn = coefficient(sp.sin(nn * w * x))
    partial = a0 / 2 + sum(an.subs(nn, k) * sp.cos(k * w * x) + bn.subs(nn, k) * sp.sin(k * w * x)
                           for k in range(1, terms + 1))
    kind = "neither"
    if sp.simplify(an) == 0 and a0 == 0:
        kind = "odd (sine series only)"
    elif sp.simplify(bn) == 0:
        kind = "even (cosine series only)"
    return {"period": str(T), "a0": brief(a0), "an": pretty(an), "bn": pretty(bn),
            "series": f"a0/2 + Σ [an cos({pretty(w * nn * x)}) + bn sin({pretty(w * nn * x)})], n = 1, 2, ...",
            "partial_sum": pretty(sp.simplify(partial)), "function_type": kind, "latex": sp.latex(partial)}


@operation("advanced", "Transforms: Fourier", "continuous_fourier_transform('exp(-x^2)')")
@time_limited(20)
def continuous_fourier_transform(expression, variable="x", frequency="k", inverse=False):
    """
    Fourier transform of a function, with the convention
        F(k) = ∫ f(x) e^(-2πikx) dx   and   f(x) = ∫ F(k) e^(2πikx) dk.

    Other letters (a, b, ...) are treated as positive constants.

    Inputs:
        expression (str): f(x) (or F(k) when inverse=True), e.g. "exp(-x^2)", "exp(-a abs(x))".
        variable (str):   The space/time variable. Default "x".
        frequency (str):  The frequency variable. Default "k".
        inverse (bool):   True for the inverse transform. Default False.

    Returns:
        dict: {"input", "result", "convention", "latex"}
    """
    sp = sympy()
    x, k = symbol(variable, real=True), symbol(frequency, real=True)
    f = parse_expression(expression).subs({sp.Symbol(x.name): x, sp.Symbol(k.name): k})
    f = _positive_parameters(f, {x, k})
    if inverse:
        result = sp.inverse_fourier_transform(f, k, x)
        bad = result.has(sp.InverseFourierTransform)
    else:
        result = sp.fourier_transform(f, x, k)
        bad = result.has(sp.FourierTransform)
    if bad:
        raise ToolboxError(f"No closed-form Fourier transform was found for {expression}.")
    result = _plain(sp.simplify(result))
    return {"input": pretty(expression), "result": pretty(result),
            "direction": "inverse" if inverse else "forward",
            "convention": "F(k) = ∫ f(x) e^(-2πikx) dx (ordinary frequency k)", "latex": sp.latex(result)}


@operation("advanced", "Transforms: convolution", "convolution([1, 2, 3], [0, 1, 0.5])")
@time_limited(20)
def convolution(f, g, variable="t"):
    """
    Convolution of two signals.

    * Two lists (discrete):  (f*g)[n] = Σ f[k] g[n-k]
    * Two formulas (continuous, causal signals starting at 0):
          (f*g)(t) = ∫₀^t f(τ) g(t-τ) dτ,
      checked with the convolution theorem L{f*g} = F(s)·G(s).

    Inputs:
        f (list | str): First signal: list of numbers, or formula in t.
        g (list | str): Second signal, same kind.
        variable (str): Variable of the formulas. Default "t".

    Returns:
        dict: discrete {"result": [...], "length"}; continuous {"result": "...", "verified": bool}
    """
    sp = sympy()
    if isinstance(f, (list, tuple)) and isinstance(g, (list, tuple)):
        a = number_list(list(f), "f", maximum=10_000)
        b = number_list(list(g), "g", maximum=10_000)
        if len(a) * len(b) > 10_000_000:
            raise ToolboxError("The signals are too long to convolve.")
        out = [0] * (len(a) + len(b) - 1)
        for i, u in enumerate(a):
            for j, v in enumerate(b):
                out[i + j] += u * v
        return {"type": "discrete", "result": [round(v, 12) if isinstance(v, float) else v for v in out],
                "length": len(out)}
    if isinstance(f, str) and isinstance(g, str):
        tv = symbol(variable)
        tp, tau, s = sp.Symbol(tv.name, positive=True), sp.Symbol("tau", positive=True), sp.Symbol("s")
        F = parse_expression(f).subs(tv, tp)
        G = parse_expression(g).subs(tv, tp)
        if (F.free_symbols | G.free_symbols) - {tp}:
            raise ToolboxError(f"The formulas may only use the variable {tv.name}.")
        result = sp.simplify(sp.integrate(F.subs(tp, tau) * G.subs(tp, tp - tau), (tau, 0, tp)))
        verified = None
        try:
            lf = sp.laplace_transform(F, tp, s, noconds=True)
            lg = sp.laplace_transform(G, tp, s, noconds=True)
            lr = sp.laplace_transform(result, tp, s, noconds=True)
            verified = sp.simplify(lr - lf * lg) == 0
        except Exception:  # the check is optional
            pass
        return {"type": "continuous", "result": pretty(_plain(result)), "formula": "(f*g)(t) = ∫₀^t f(τ)g(t-τ) dτ",
                "verified_by_laplace": verified}
    raise ToolboxError("Give two lists of numbers (discrete) or two formulas (continuous).")
