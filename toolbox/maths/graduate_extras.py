"""
toolbox/maths/graduate_extras.py

Master's-level topics from the study roadmap that the maths library did not cover yet (registered at the
library's "advanced" level, shown as the master's stage):

    Number theory     p_adic (valuation, absolute value, expansion of a rational number),
                      elliptic_curve_points / elliptic_curve_add / elliptic_curve_multiply (curves over F_p)
    Topology          simplicial_homology (Betti numbers and Euler characteristic of a simplicial complex)
    Algebra           lie_bracket, structure_constants (Lie algebras of matrices)
    Analysis          lebesgue_simple_integral (integral of a simple function), interval_measure
                      (Lebesgue measure of a union of intervals)
    Statistics        kaplan_meier (survival curve), autocorrelation, ar_fit (Yule-Walker),
                      treatment_effect (difference in means, with a confidence interval)
    Applied math      finite_element_1d (-(k u')' = f on [0, L] with linear elements)

Every public function is registered with @operation; all return JSON-friendly values and raise ToolboxError on
bad input.
"""

import math
from fractions import Fraction

from ..errors import ToolboxError
from ._core import clean, integer, number, number_list, operation, parse_expression, sympy, text


# ---------------------------------------------------------------------------
# p-adic numbers
# ---------------------------------------------------------------------------
def _is_prime(n):
    """
    Primality by trial division.

    Inputs:
        n (int): The number.

    Returns:
        bool: True for primes.
    """
    return n > 1 and all(n % d for d in range(2, math.isqrt(n) + 1))


def _valuation(n, p):
    """
    The p-adic valuation of a non-zero integer.

    Inputs:
        n (int): The integer (not 0).
        p (int): The prime.

    Returns:
        int: How many times p divides n.
    """
    count = 0
    while n % p == 0:
        n //= p
        count += 1
    return count


@operation("advanced", "Number theory: p-adic numbers", "p_adic('1/3', 5, digits=8)")
def p_adic(value, p, digits=10):
    """
    A rational number in the p-adic world: its valuation v_p, its p-adic absolute value |x|_p = p^(-v_p) and the
    first digits of its p-adic expansion (written from the lowest power upwards).

    Inputs:
        value (str | int): A rational number such as "1/3", "-1", "75/4".
        p (int):           A prime.
        digits (int):      How many expansion digits (1-60).

    Returns:
        dict: {"valuation", "absolute_value", "digits", "expansion"}.
    """
    q = integer(p, "p", minimum=2, maximum=10 ** 6)
    if not _is_prime(q):
        raise ToolboxError("p must be a prime.")
    try:
        x = Fraction(str(value).strip())
    except (ValueError, ZeroDivisionError):
        raise ToolboxError("value must be a rational number such as '1/3'.") from None
    n = integer(digits, "digits", minimum=1, maximum=60)
    if x == 0:
        return {"valuation": None, "absolute_value": 0, "digits": [0] * n, "expansion": "0"}
    v = _valuation(abs(x.numerator), q) - _valuation(x.denominator, q)
    unit = x / Fraction(q) ** v
    num, den = unit.numerator, unit.denominator                      # den is not divisible by p
    out = []
    for _ in range(n):
        digit = (num * pow(den, -1, q)) % q
        out.append(digit)
        num = (num - digit * den) // q
    terms = " + ".join(f"{d}·{q}^{v + i}" for i, d in enumerate(out) if d) or "0"
    return {"valuation": v, "absolute_value": str(Fraction(q) ** (-v)), "digits": out, "expansion": f"{terms} + …"}


# ---------------------------------------------------------------------------
# Elliptic curves over F_p:  y² = x³ + a x + b  (mod p)
# ---------------------------------------------------------------------------
def _curve(a, b, p):
    """
    Read and check an elliptic curve over F_p.

    Inputs:
        a, b (int): Coefficients.
        p (int):    A prime greater than 3.

    Returns:
        tuple[int, int, int]: (a mod p, b mod p, p).

    Raises:
        ToolboxError: For a bad prime or a singular curve.
    """
    q = integer(p, "p", minimum=5, maximum=10 ** 6)
    if not _is_prime(q):
        raise ToolboxError("p must be a prime greater than 3.")
    A, B = integer(a, "a") % q, integer(b, "b") % q
    if (4 * A ** 3 + 27 * B ** 2) % q == 0:
        raise ToolboxError("This curve is singular (4a³ + 27b² ≡ 0 mod p) - it is not an elliptic curve.")
    return A, B, q


def _add(P, Q, a, p):
    """
    Add two points on the curve (None is the point at infinity).

    Inputs:
        P, Q (tuple | None): Points.
        a (int):             Coefficient a.
        p (int):             The prime.

    Returns:
        tuple | None: P + Q.
    """
    if P is None:
        return Q
    if Q is None:
        return P
    (x1, y1), (x2, y2) = P, Q
    if x1 == x2 and (y1 + y2) % p == 0:
        return None
    if P == Q:
        slope = (3 * x1 * x1 + a) * pow(2 * y1, -1, p) % p
    else:
        slope = (y2 - y1) * pow(x2 - x1, -1, p) % p
    x3 = (slope * slope - x1 - x2) % p
    return x3, (slope * (x1 - x3) - y1) % p


def _on_curve(P, a, b, p):
    """
    Whether a point lies on the curve.

    Inputs:
        P (tuple | None): The point.
        a, b, p (int):    The curve.

    Returns:
        bool: True when on the curve (the point at infinity always is).
    """
    return P is None or (P[1] ** 2 - P[0] ** 3 - a * P[0] - b) % p == 0


def _read_point(P, a, b, p, name):
    """
    Read a point and check that it is on the curve.

    Inputs:
        P (list | None | str): [x, y], or None / "O" / "infinity".
        a, b, p (int):         The curve.
        name (str):            The input's name.

    Returns:
        tuple | None: The point.
    """
    if P is None or (isinstance(P, str) and P.strip().lower() in ("o", "infinity", "inf")):
        return None
    if not isinstance(P, (list, tuple)) or len(P) != 2:
        raise ToolboxError(f"'{name}' must be [x, y] or 'O' (the point at infinity).")
    point = (integer(P[0], name) % p, integer(P[1], name) % p)
    if not _on_curve(point, a, b, p):
        raise ToolboxError(f"{list(point)} is not on y² = x³ + {a}x + {b} (mod {p}).")
    return point


@operation("advanced", "Number theory: elliptic curves", "elliptic_curve_points(2, 3, 97)")
def elliptic_curve_points(a, b, p, list_points=False):
    """
    The points of the elliptic curve y² = x³ + a x + b over F_p: how many there are (with the point at infinity)
    and the check against Hasse's bound |N - (p + 1)| ≤ 2√p.

    Inputs:
        a, b (int):         Coefficients.
        p (int):            A prime > 3 (up to 10^6).
        list_points (bool): Also return the points (only for p ≤ 2000).

    Returns:
        dict: {"curve", "count", "trace", "hasse_bound", "within_hasse", "points"?}.
    """
    A, B, q = _curve(a, b, p)
    squares = {}
    for y in range(q):
        squares.setdefault(y * y % q, []).append(y)
    points = [(x, y) for x in range(q) for y in squares.get((x ** 3 + A * x + B) % q, [])]
    count = len(points) + 1
    trace = q + 1 - count
    result = {"curve": f"y² = x³ + {A}x + {B} over F_{q}", "count": count, "trace": trace,
              "hasse_bound": clean(2 * math.sqrt(q)), "within_hasse": abs(trace) <= 2 * math.sqrt(q)}
    if list_points:
        if q > 2000:
            raise ToolboxError("Points are listed only for p ≤ 2000.")
        result["points"] = [list(pt) for pt in points]
    return result


@operation("advanced", "Number theory: elliptic curves", "elliptic_curve_add(2, 3, 97, [3, 6], [3, 6])")
def elliptic_curve_add(a, b, p, P, Q):
    """
    Add two points on y² = x³ + a x + b over F_p (chord and tangent rule).

    Inputs:
        a, b, p (int):   The curve.
        P, Q (list):     Points [x, y] or "O".

    Returns:
        dict: {"sum": [x, y] or "O"}.
    """
    A, B, q = _curve(a, b, p)
    result = _add(_read_point(P, A, B, q, "P"), _read_point(Q, A, B, q, "Q"), A, q)
    return {"sum": list(result) if result else "O"}


@operation("advanced", "Number theory: elliptic curves", "elliptic_curve_multiply(2, 3, 97, [3, 6], 5)")
def elliptic_curve_multiply(a, b, p, P, k):
    """
    k·P on an elliptic curve over F_p (double-and-add), and the order of P.

    Inputs:
        a, b, p (int): The curve.
        P (list):      A point [x, y].
        k (int):       The multiplier (0 to 10^12).

    Returns:
        dict: {"result": [x, y] or "O", "order_of_P"}.
    """
    A, B, q = _curve(a, b, p)
    point = _read_point(P, A, B, q, "P")
    n = integer(k, "k", minimum=0, maximum=10 ** 12)
    result, addend = None, point
    while n:
        if n & 1:
            result = _add(result, addend, A, q)
        addend = _add(addend, addend, A, q)
        n >>= 1
    order, walk = None, point
    if point is not None and q <= 10 ** 5:
        order = 1
        while walk is not None:
            walk = _add(walk, point, A, q)
            order += 1
    return {"result": list(result) if result else "O", "order_of_P": order}


# ---------------------------------------------------------------------------
# Simplicial homology
# ---------------------------------------------------------------------------
@operation("advanced", "Algebraic topology: homology", "simplicial_homology([[0, 1], [1, 2], [2, 0]])")
def simplicial_homology(simplices):
    """
    The Betti numbers (ranks of the homology groups over the rationals) and the Euler characteristic of a simplicial
    complex given by its top simplices; every face is added automatically.

    Inputs:
        simplices (list[list]): Simplices as lists of vertex names (e.g. the 3 edges of a hollow triangle).

    Returns:
        dict: {"betti": [b0, b1, ...], "euler_characteristic", "faces": {dimension: count}, "meaning"}.
    """
    from itertools import combinations
    import numpy as np
    if not isinstance(simplices, (list, tuple)) or not simplices:
        raise ToolboxError("Give the simplices, e.g. [[0, 1], [1, 2], [2, 0]].")
    faces = set()
    for simplex in simplices:
        vertices = tuple(sorted({str(v) for v in simplex}))
        if not 1 <= len(vertices) <= 8:
            raise ToolboxError("Each simplex needs 1 to 8 vertices.")
        for size in range(1, len(vertices) + 1):
            faces.update(combinations(vertices, size))
    if len(faces) > 3000:
        raise ToolboxError("The complex is too big (at most 3000 faces).")
    by_dim = {}
    for face in faces:
        by_dim.setdefault(len(face) - 1, []).append(face)
    top = max(by_dim)
    index = {d: {f: i for i, f in enumerate(sorted(by_dim[d]))} for d in by_dim}
    ranks = {}
    for d in range(1, top + 1):
        matrix = np.zeros((len(index[d - 1]), len(index[d])))
        for face, column in index[d].items():
            for i in range(len(face)):
                matrix[index[d - 1][face[:i] + face[i + 1:]], column] = (-1) ** i
        ranks[d] = int(np.linalg.matrix_rank(matrix)) if matrix.size else 0
    betti = [len(index[d]) - ranks.get(d, 0) - ranks.get(d + 1, 0) for d in range(top + 1)]
    euler = sum((-1) ** d * len(by_dim[d]) for d in by_dim)
    meaning = [f"b{d} = {b}: " + ("connected pieces" if d == 0 else "independent loops (holes)" if d == 1 else
                                   "enclosed cavities" if d == 2 else f"{d}-dimensional holes") for d, b in enumerate(betti)]
    return {"betti": betti, "euler_characteristic": euler, "faces": {d: len(by_dim[d]) for d in sorted(by_dim)},
            "meaning": meaning}


# ---------------------------------------------------------------------------
# Lie algebras of matrices
# ---------------------------------------------------------------------------
def _matrix(sp, rows, name):
    """
    Read a square matrix (exact entries).

    Inputs:
        sp (module):  sympy.
        rows (list):  Rows of numbers or expressions.
        name (str):   The input's name.

    Returns:
        sympy.Matrix: The matrix.
    """
    if not isinstance(rows, (list, tuple)) or not rows or any(not isinstance(r, (list, tuple)) or len(r) != len(rows)
                                                             for r in rows) or len(rows) > 6:
        raise ToolboxError(f"'{name}' must be a square matrix, at most 6 x 6.")
    return sp.Matrix([[sp.nsimplify(parse_expression(str(v))) for v in r] for r in rows])


@operation("advanced", "Lie algebras", "lie_bracket([[0, 1], [0, 0]], [[0, 0], [1, 0]])")
def lie_bracket(a, b):
    """
    The Lie bracket (commutator) [A, B] = AB - BA of two square matrices.

    Inputs:
        a, b (list[list]): Square matrices of the same size.

    Returns:
        dict: {"bracket", "commute"}.
    """
    sp = sympy()
    A, B = _matrix(sp, a, "a"), _matrix(sp, b, "b")
    if A.shape != B.shape:
        raise ToolboxError("The matrices must have the same size.")
    C = A * B - B * A
    return {"bracket": [[sp.sstr(v) for v in row] for row in C.tolist()], "commute": C.is_zero_matrix}


@operation("advanced", "Lie algebras", "structure_constants([[[0,0,0],[0,0,-1],[0,1,0]], [[0,0,1],[0,0,0],[-1,0,0]], [[0,-1,0],[1,0,0],[0,0,0]]])")
def structure_constants(basis):
    """
    The structure constants c_ij^k of the Lie algebra spanned by some matrices: [E_i, E_j] = Σ_k c_ij^k E_k.
    Fails when a bracket leaves the span (then the matrices do not span a Lie algebra).

    Inputs:
        basis (list[list[list]]): 2 to 8 linearly independent square matrices of the same size.

    Returns:
        dict: {"constants": {"[E1,E2]": "E3", ...}, "abelian"}.
    """
    sp = sympy()
    if not isinstance(basis, (list, tuple)) or not 2 <= len(basis) <= 8:
        raise ToolboxError("Give 2 to 8 basis matrices.")
    mats = [_matrix(sp, m, f"basis[{i}]") for i, m in enumerate(basis)]
    if len({m.shape for m in mats}) != 1:
        raise ToolboxError("All basis matrices must have the same size.")
    columns = sp.Matrix.hstack(*[m.reshape(m.rows * m.cols, 1) for m in mats])
    if columns.rank() < len(mats):
        raise ToolboxError("The basis matrices are not linearly independent.")
    constants, abelian = {}, True
    for i in range(len(mats)):
        for j in range(i + 1, len(mats)):
            bracket = (mats[i] * mats[j] - mats[j] * mats[i]).reshape(mats[0].rows * mats[0].cols, 1)
            try:
                coefficients, params = columns.gauss_jordan_solve(bracket)
            except ValueError:
                raise ToolboxError(f"[E{i + 1}, E{j + 1}] is not in the span: these matrices are not closed under the "
                                   "bracket.") from None
            terms = [(f"E{k + 1}" if c == 1 else f"-E{k + 1}" if c == -1 else f"{sp.sstr(c)}*E{k + 1}")
                     for k, c in enumerate(coefficients) if c != 0]
            constants[f"[E{i + 1},E{j + 1}]"] = " + ".join(terms).replace("+ -", "- ") or "0"
            abelian = abelian and not terms
    return {"constants": constants, "abelian": abelian}


# ---------------------------------------------------------------------------
# Measure and integration
# ---------------------------------------------------------------------------
def _intervals(intervals):
    """
    Read intervals [a, b] (a < b).

    Inputs:
        intervals (list[[a, b]]): The intervals.

    Returns:
        list[tuple[float, float]]: Sorted intervals.
    """
    if not isinstance(intervals, (list, tuple)) or not intervals:
        raise ToolboxError("Give intervals as [[a, b], ...].")
    out = []
    for item in intervals:
        if not isinstance(item, (list, tuple)) or len(item) != 2:
            raise ToolboxError("Each interval is [a, b].")
        a, b = number(item[0], "intervals"), number(item[1], "intervals")
        if b < a:
            a, b = b, a
        out.append((a, b))
    return sorted(out)


@operation("advanced", "Measure theory", "interval_measure([[0, 2], [1, 3], [5, 6]])")
def interval_measure(intervals):
    """
    The Lebesgue measure (total length) of a finite union of intervals, after merging overlaps.

    Inputs:
        intervals (list[[a, b]]): The intervals.

    Returns:
        dict: {"merged", "measure"}.
    """
    merged = []
    for a, b in _intervals(intervals):
        if merged and a <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], b)
        else:
            merged.append([a, b])
    return {"merged": [[clean(a), clean(b)] for a, b in merged], "measure": clean(sum(b - a for a, b in merged))}


@operation("advanced", "Measure theory", "lebesgue_simple_integral([2, 5], [[[0, 1]], [[1, 1.5], [3, 4]]])")
def lebesgue_simple_integral(values, sets):
    """
    The Lebesgue integral of a simple function f = Σ c_i · 1_{A_i}: Σ c_i · μ(A_i), where each A_i is a union of
    intervals (the sets should not overlap).

    Inputs:
        values (list[float]):      The values c_i.
        sets (list[list[[a, b]]]): For each value, the intervals that make up A_i.

    Returns:
        dict: {"measures", "integral", "overlap_warning"}.
    """
    cs = number_list(values, "values", minimum=1)
    if not isinstance(sets, (list, tuple)) or len(sets) != len(cs):
        raise ToolboxError("Give one list of intervals for each value.")
    measures = [interval_measure(s)["measure"] for s in sets]
    union = interval_measure([iv for s in sets for iv in s])["measure"]
    return {"measures": measures, "integral": clean(sum(c * m for c, m in zip(cs, measures))),
            "overlap_warning": abs(union - sum(measures)) > 1e-12}


# ---------------------------------------------------------------------------
# Statistics
# ---------------------------------------------------------------------------
@operation("advanced", "Survival analysis", "kaplan_meier([5, 8, 12, 12, 15, 20], [1, 0, 1, 1, 0, 1])")
def kaplan_meier(times, events):
    """
    The Kaplan-Meier estimate of a survival curve S(t), with Greenwood standard errors.

    Inputs:
        times (list[float]): Follow-up time of each subject.
        events (list[int]):  1 if the event happened at that time, 0 if the subject was censored (left the study).

    Returns:
        dict: {"table": [{"time", "at_risk", "events", "survival", "std_error"}], "median_survival"}.
    """
    t = number_list(times, "times", minimum=1)
    e = number_list(events, "events", minimum=1)
    if len(t) != len(e) or any(v not in (0, 1) for v in e):
        raise ToolboxError("events must be 0 or 1, one per time.")
    rows, survival, greenwood, median = [], 1.0, 0.0, None
    for time in sorted({ti for ti, ei in zip(t, e) if ei == 1}):
        at_risk = sum(1 for ti in t if ti >= time)
        died = sum(1 for ti, ei in zip(t, e) if ti == time and ei == 1)
        survival *= 1 - died / at_risk
        if at_risk > died:
            greenwood += died / (at_risk * (at_risk - died))
        rows.append({"time": clean(time), "at_risk": at_risk, "events": died, "survival": clean(survival, 6),
                     "std_error": clean(survival * math.sqrt(greenwood), 6)})
        if median is None and survival <= 0.5:
            median = clean(time)
    return {"table": rows, "median_survival": median}


@operation("advanced", "Time series", "autocorrelation([2, 4, 6, 5, 3, 2, 4, 6, 7, 5], max_lag=4)")
def autocorrelation(series, max_lag=10):
    """
    The sample autocorrelation function (ACF) of a time series, with the approximate 95% band ±1.96/√n.

    Inputs:
        series (list[float]): The observations in time order (3 or more).
        max_lag (int):        Largest lag (1 to n-1).

    Returns:
        dict: {"acf": [r1, r2, ...], "band", "significant_lags"}.
    """
    x = number_list(series, "series", minimum=3)
    n = len(x)
    k = integer(max_lag, "max_lag", minimum=1, maximum=n - 1)
    mean = sum(x) / n
    denominator = sum((v - mean) ** 2 for v in x)
    if denominator == 0:
        raise ToolboxError("The series is constant - its autocorrelation is undefined.")
    acf = [sum((x[i] - mean) * (x[i + lag] - mean) for i in range(n - lag)) / denominator for lag in range(1, k + 1)]
    band = 1.96 / math.sqrt(n)
    return {"acf": [clean(r, 6) for r in acf], "band": clean(band, 6),
            "significant_lags": [lag for lag, r in enumerate(acf, 1) if abs(r) > band]}


@operation("advanced", "Time series", "ar_fit([1.0, 1.4, 1.1, 1.6, 1.3, 1.8, 1.5, 1.9, 1.6, 2.0], order=1)")
def ar_fit(series, order=1, forecast=3):
    """
    Fit an autoregressive model AR(p) by the Yule-Walker equations and forecast the next values.

    Inputs:
        series (list[float]): The observations (at least order + 3).
        order (int):          p (1-10).
        forecast (int):       How many future values to forecast (0-50).

    Returns:
        dict: {"coefficients", "mean", "noise_variance", "forecast"}.
    """
    import numpy as np
    from scipy.linalg import solve_toeplitz
    x = np.array(number_list(series, "series", minimum=4), dtype=float)
    p = integer(order, "order", minimum=1, maximum=10)
    if len(x) < p + 3:
        raise ToolboxError(f"An AR({p}) fit needs at least {p + 3} observations.")
    h = integer(forecast, "forecast", minimum=0, maximum=50)
    mean = x.mean()
    y = x - mean
    n = len(y)
    r = np.array([np.dot(y[: n - k], y[k:]) / n for k in range(p + 1)])
    if r[0] == 0:
        raise ToolboxError("The series is constant.")
    phi = solve_toeplitz(r[:p], r[1: p + 1])
    sigma2 = r[0] - np.dot(phi, r[1: p + 1])
    history = list(y)
    future = []
    for _ in range(h):
        value = float(np.dot(phi, history[-1: -p - 1: -1]))
        history.append(value)
        future.append(clean(float(value + mean), 6))
    return {"coefficients": [clean(float(c), 6) for c in phi], "mean": clean(float(mean), 6),
            "noise_variance": clean(float(sigma2), 6), "forecast": future}


@operation("advanced", "Causal inference", "treatment_effect([7, 9, 8, 10, 9], [5, 6, 7, 5, 6])")
def treatment_effect(treated, control):
    """
    The average treatment effect of a randomised experiment: the difference in mean outcomes, with a 95%
    confidence interval (Welch). Valid as a causal effect only when the groups were assigned at random.

    Inputs:
        treated (list[float]): Outcomes of the treated group.
        control (list[float]): Outcomes of the control group.

    Returns:
        dict: {"effect", "std_error", "ci_95", "p_value", "note"}.
    """
    from scipy import stats
    a, b = number_list(treated, "treated", minimum=2), number_list(control, "control", minimum=2)
    ma, mb = sum(a) / len(a), sum(b) / len(b)
    va = sum((v - ma) ** 2 for v in a) / (len(a) - 1)
    vb = sum((v - mb) ** 2 for v in b) / (len(b) - 1)
    se = math.sqrt(va / len(a) + vb / len(b))
    if se == 0:
        raise ToolboxError("Both groups have no spread - the standard error is zero.")
    df = (va / len(a) + vb / len(b)) ** 2 / ((va / len(a)) ** 2 / (len(a) - 1) + (vb / len(b)) ** 2 / (len(b) - 1))
    t_crit = float(stats.t.ppf(0.975, df))
    effect = ma - mb
    p = 2 * stats.t.sf(abs(effect / se), df)
    return {"effect": clean(effect), "std_error": clean(se, 6),
            "ci_95": [clean(effect - t_crit * se, 6), clean(effect + t_crit * se, 6)], "p_value": clean(float(p), 6),
            "note": "a causal effect only if the treatment was assigned at random"}


# ---------------------------------------------------------------------------
# Finite elements
# ---------------------------------------------------------------------------
@operation("advanced", "Finite element method", "finite_element_1d('1', length=1, elements=8)")
def finite_element_1d(source, conductivity="1", length=1, elements=10, left=0, right=0):
    """
    Solve -(k u')' = f on [0, L] with u(0) and u(L) given, using linear finite elements (the stiffness matrix is
    assembled element by element; the load uses the trapezoid rule).

    Inputs:
        source (str):        f(x).
        conductivity (str):  k(x) > 0 (taken at each element's midpoint).
        length (float):      L.
        elements (int):      Number of elements (2-2000).
        left, right (float): u(0) and u(L).

    Returns:
        dict: {"nodes", "u", "max_u"} - nodal values of the approximate solution.
    """
    import numpy as np
    sp = sympy()
    xs = sp.Symbol("x")
    f = sp.lambdify(xs, parse_expression(text(source, "source")), "numpy")
    k = sp.lambdify(xs, parse_expression(text(conductivity, "conductivity")), "numpy")
    L = number(length, "length")
    if L <= 0:
        raise ToolboxError("length must be positive.")
    n = integer(elements, "elements", minimum=2, maximum=2000)
    nodes = np.linspace(0, L, n + 1)
    h = L / n
    K = np.zeros((n + 1, n + 1))
    F = np.zeros(n + 1)
    for e in range(n):
        mid = (nodes[e] + nodes[e + 1]) / 2
        ke = float(k(mid))
        if ke <= 0:
            raise ToolboxError("conductivity must be positive.")
        K[e:e + 2, e:e + 2] += ke / h * np.array([[1, -1], [-1, 1]])
        F[e] += h / 2 * float(f(nodes[e]))
        F[e + 1] += h / 2 * float(f(nodes[e + 1]))
    u = np.zeros(n + 1)
    u[0], u[-1] = number(left, "left"), number(right, "right")
    inner = slice(1, n)
    rhs = F[inner] - K[inner, 0] * u[0] - K[inner, -1] * u[-1]
    u[inner] = np.linalg.solve(K[inner, inner], rhs)
    return {"nodes": [clean(float(v), 6) for v in nodes], "u": [clean(float(v), 6) for v in u],
            "max_u": clean(float(u.max()), 6)}
