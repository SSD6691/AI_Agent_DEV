"""
toolbox/maths/university_extras.py

University-core topics from the study roadmap that the maths library did not cover yet:

    Linear algebra        jordan_form
    Differential eqs.     series_solution_ode (power series about a point), sturm_liouville_eigenvalues
                          (-(p y')' + q y = λ w y with fixed ends, by finite differences)
    Discrete maths        poset_analysis (Hasse diagram, minimal / maximal, least / greatest, longest chain, lattice?)
    Statistics            mann_whitney_u, wilcoxon_signed_rank, kruskal_wallis (non-parametric tests)
    Number theory         quadratic_reciprocity (checks the law for two odd primes)
    Geometry              homogeneous_coordinates, cross_ratio (projective geometry)
    Topology              finite_topology (checks the axioms; closure, interior, boundary of a set)
    Abstract algebra      sylow_counts (what Sylow's theorems allow for a group of order n)

Every public function is registered with @operation; all return JSON-friendly values and raise ToolboxError on
bad input.
"""

import math
from itertools import combinations

from ..errors import ToolboxError
from ._core import clean, integer, number, number_list, operation, parse_equation, parse_expression, sympy, text
from .differential_eq import _rewrite_derivatives


def _matrix(sp, rows, name="matrix"):
    """
    Read a square matrix.

    Inputs:
        sp (module):  sympy.
        rows (list):  A list of equal-length rows of numbers or expressions.
        name (str):   The input's name.

    Returns:
        sympy.Matrix: The matrix.

    Raises:
        ToolboxError: For anything that is not a square matrix up to 8 x 8.
    """
    if not isinstance(rows, (list, tuple)) or not rows or not all(isinstance(r, (list, tuple)) for r in rows):
        raise ToolboxError(f"'{name}' must be a list of rows, e.g. [[1, 2], [3, 4]].")
    size = len(rows)
    if size > 8 or any(len(r) != size for r in rows):
        raise ToolboxError(f"'{name}' must be square, at most 8 x 8.")
    return sp.Matrix([[sp.nsimplify(parse_expression(str(v))) for v in r] for r in rows])


@operation("university", "Linear algebra: Jordan form", "jordan_form([[5, 4, 2, 1], [0, 1, -1, -1], [-1, -1, 3, 0], [1, 1, -1, 2]])")
def jordan_form(matrix):
    """
    The Jordan normal form J of a square matrix A and a matrix P with A = P J P⁻¹.

    Inputs:
        matrix (list[list]): A square matrix (exact numbers or expressions).

    Returns:
        dict: {"J", "P", "blocks": [{"eigenvalue", "size"}], "diagonalisable"}.
    """
    sp = sympy()
    a = _matrix(sp, matrix)
    P, J = a.jordan_form()
    blocks, i = [], 0
    while i < J.rows:
        size = 1
        while i + size < J.rows and J[i + size - 1, i + size] == 1 and J[i + size, i + size] == J[i, i]:
            size += 1
        blocks.append({"eigenvalue": sp.sstr(J[i, i]), "size": size})
        i += size
    return {"J": [[sp.sstr(v) for v in row] for row in J.tolist()], "P": [[sp.sstr(v) for v in row] for row in P.tolist()],
            "blocks": blocks, "diagonalisable": all(b["size"] == 1 for b in blocks)}


@operation("university", "Differential equations: series solutions", "series_solution_ode(\"y'' + y = 0\", order=8)")
def series_solution_ode(equation, order=6, point=0, function="y", variable="x"):
    """
    A power-series solution of a linear ODE about an ordinary point (Taylor series up to a given order).

    Inputs:
        equation (str):  The ODE, e.g. "y'' - x*y = 0" (Airy's equation) or "y' = y".
        order (int):     Terms up to (x - point)^order (2-20).
        point (float):   The point the series is taken about.
        function (str):  The unknown function's name.
        variable (str):  The variable.

    Returns:
        dict: {"series", "order"} - the general series with constants C1, C2.

    Raises:
        ToolboxError: When there is no derivative or sympy cannot find a series.
    """
    sp = sympy()
    n = integer(order, "order", minimum=2, maximum=20)
    fname, vname = text(function, "function"), text(variable, "variable")
    x = sp.Symbol(vname)
    y = sp.Function(fname)(x)
    lhs, rhs = parse_equation(_rewrite_derivatives(text(equation, "equation"), fname, vname))
    replacements, highest = {sp.Symbol(fname): y}, 0
    for k in range(1, 5):
        helper = sp.Symbol(f"{fname}diff{k}")
        if helper in (lhs - rhs).free_symbols:
            replacements[helper] = y.diff(x, k)
            highest = k
    if not highest:
        raise ToolboxError(f"No derivative of {fname} found. Write derivatives as {fname}' or {fname}''.")
    ode = sp.Eq(lhs.subs(replacements), rhs.subs(replacements))
    hint = "2nd_power_series_ordinary" if highest == 2 else "1st_power_series"
    try:
        solution = sp.dsolve(ode, y, hint=hint, n=n + 1, x0=sp.nsimplify(number(point, "point")))
    except (ValueError, NotImplementedError) as error:
        raise ToolboxError(f"No power-series solution found ({str(error)[:120]}). Only first- and second-order linear "
                           "ODEs about an ordinary point are supported.") from None
    return {"series": sp.sstr(solution.rhs), "order": n}


@operation("university", "Differential equations: Sturm-Liouville", "sturm_liouville_eigenvalues(length='pi', count=4)")
def sturm_liouville_eigenvalues(p="1", q="0", w="1", start=0, length="pi", count=5, points=400):
    """
    The smallest eigenvalues λ of the Sturm-Liouville problem -(p y')' + q y = λ w y on [start, start + length] with
    y = 0 at both ends, found by finite differences (central differences, a symmetric generalised eigenproblem).

    Inputs:
        p, q, w (str):     The coefficient functions of x (p > 0 and w > 0 on the interval).
        start (float):     Left end.
        length (str | float): Interval length ("pi" allowed).
        count (int):       How many eigenvalues (1-20).
        points (int):      Inner grid points (50-2000); more = more accurate.

    Returns:
        dict: {"eigenvalues", "interval", "note"} - for p = w = 1, q = 0 the exact values are (kπ/L)².
    """
    import numpy as np
    from scipy.linalg import eigh
    sp = sympy()
    xs = sp.Symbol("x")
    fp, fq, fw = (sp.lambdify(xs, parse_expression(e), "numpy") for e in (str(p), str(q), str(w)))
    a = number(start, "start")
    L = float(parse_expression(str(length)))
    if L <= 0:
        raise ToolboxError("length must be positive.")
    m = integer(points, "points", minimum=50, maximum=2000)
    k = integer(count, "count", minimum=1, maximum=min(20, m))
    h = L / (m + 1)
    grid = a + h * np.arange(1, m + 1)
    half = a + h * (np.arange(0, m + 1) + 0.5)
    ph = np.broadcast_to(np.asarray(fp(half), dtype=float), half.shape)
    qv = np.broadcast_to(np.asarray(fq(grid), dtype=float), grid.shape)
    wv = np.broadcast_to(np.asarray(fw(grid), dtype=float), grid.shape)
    if np.any(ph <= 0) or np.any(wv <= 0):
        raise ToolboxError("p and w must be positive on the interval.")
    main = (ph[:-1] + ph[1:]) / h ** 2 + qv
    off = -ph[1:-1] / h ** 2
    A = np.diag(main) + np.diag(off, 1) + np.diag(off, -1)
    values = eigh(A, np.diag(wv), eigvals_only=True, subset_by_index=[0, k - 1])
    return {"eigenvalues": [clean(float(v), 6) for v in values], "interval": [clean(a), clean(a + L)],
            "note": f"finite differences with {m} inner points; error shrinks like 1/points²"}


@operation("university", "Discrete maths: posets", "poset_analysis([1, 2, 3, 4, 6, 12], relation='divides')")
def poset_analysis(elements, relation="divides", pairs=None):
    """
    A partially ordered set: checks the order axioms and finds its Hasse diagram, minimal and maximal elements,
    least and greatest elements, the longest chain, and whether it is a lattice.

    Inputs:
        elements (list):     The elements (up to 60).
        relation (str):      "divides", "subset" (elements are lists / sets) or "pairs" (use the pairs given).
        pairs (list | None): For relation "pairs": [a, b] meaning a ≤ b (reflexive pairs are added).

    Returns:
        dict: {"is_partial_order", "hasse_edges", "minimal", "maximal", "least", "greatest", "longest_chain",
               "is_lattice"}.
    """
    items = list(elements or [])
    if not 1 <= len(items) <= 60:
        raise ToolboxError("Give 1 to 60 elements.")
    if relation == "divides":
        values = [integer(v, "elements", minimum=1) for v in items]
        keys = values

        def le(a, b):
            """a divides b. Inputs: two elements. Returns: bool."""
            return b % a == 0
    elif relation == "subset":
        keys = [frozenset(v) for v in items]
        values = [sorted(v) for v in keys]

        def le(a, b):
            """a is a subset of b. Inputs: two sets. Returns: bool."""
            return a <= b
    elif relation == "pairs":
        keys = values = [str(v) for v in items]
        given = {(str(a), str(b)) for a, b in (pairs or [])} | {(v, v) for v in keys}

        def le(a, b):
            """(a, b) is in the given relation. Inputs: two elements. Returns: bool."""
            return (a, b) in given
    else:
        raise ToolboxError("relation must be divides, subset or pairs.")
    n = len(keys)
    leq = [[le(keys[i], keys[j]) for j in range(n)] for i in range(n)]
    reflexive = all(leq[i][i] for i in range(n))
    antisymmetric = all(not (leq[i][j] and leq[j][i]) or i == j for i in range(n) for j in range(n))
    transitive = all(not (leq[i][j] and leq[j][k]) or leq[i][k] for i in range(n) for j in range(n) for k in range(n))
    if not (reflexive and antisymmetric and transitive):
        return {"is_partial_order": False, "reflexive": reflexive, "antisymmetric": antisymmetric,
                "transitive": transitive}
    less = [[leq[i][j] and i != j for j in range(n)] for i in range(n)]
    hasse = [[values[i], values[j]] for i in range(n) for j in range(n)
             if less[i][j] and not any(less[i][k] and less[k][j] for k in range(n))]
    minimal = [values[i] for i in range(n) if not any(less[k][i] for k in range(n))]
    maximal = [values[i] for i in range(n) if not any(less[i][k] for k in range(n))]
    least = next((values[i] for i in range(n) if all(leq[i][k] for k in range(n))), None)
    greatest = next((values[i] for i in range(n) if all(leq[k][i] for k in range(n))), None)
    order = sorted(range(n), key=lambda i: sum(leq[k][i] for k in range(n)))
    best = {i: [i] for i in range(n)}
    for i in order:
        for k in range(n):
            if less[k][i] and len(best[k]) + 1 > len(best[i]):
                best[i] = best[k] + [i]
    chain = max(best.values(), key=len)

    def bound(i, j, upper):
        """The join (upper) or meet of two elements, or None. Inputs: indices, bool. Returns: index or None."""
        cands = [k for k in range(n) if (leq[i][k] and leq[j][k] if upper else leq[k][i] and leq[k][j])]
        best_k = [k for k in cands if all((leq[k][c] if upper else leq[c][k]) for c in cands)]
        return best_k[0] if best_k else None

    lattice = all(bound(i, j, True) is not None and bound(i, j, False) is not None for i, j in combinations(range(n), 2))
    return {"is_partial_order": True, "hasse_edges": hasse, "minimal": minimal, "maximal": maximal, "least": least,
            "greatest": greatest, "longest_chain": [values[i] for i in chain], "is_lattice": lattice}


def _two_samples(a, b):
    """
    Read two samples.

    Inputs:
        a, b (list[float]): The samples.

    Returns:
        tuple[list[float], list[float]]: The samples.
    """
    return number_list(a, "a", minimum=2), number_list(b, "b", minimum=2)


@operation("university", "Statistics: non-parametric tests", "mann_whitney_u([12, 15, 11, 18], [22, 25, 19, 30])")
def mann_whitney_u(a, b, alternative="two-sided"):
    """
    The Mann-Whitney U test (Wilcoxon rank-sum): do two independent samples come from the same distribution?

    Inputs:
        a, b (list[float]): The two samples.
        alternative (str):  "two-sided", "less" or "greater".

    Returns:
        dict: {"U", "p_value", "significant_at_5%"}.
    """
    from scipy import stats
    x, y = _two_samples(a, b)
    result = stats.mannwhitneyu(x, y, alternative=alternative)
    return {"U": clean(float(result.statistic)), "p_value": clean(float(result.pvalue), 6),
            "significant_at_5%": bool(result.pvalue < 0.05)}


@operation("university", "Statistics: non-parametric tests", "wilcoxon_signed_rank([8.1, 7.9, 9.0, 8.5, 7.2], [7.5, 7.7, 8.2, 8.4, 6.9])")
def wilcoxon_signed_rank(before, after=None, alternative="two-sided"):
    """
    The Wilcoxon signed-rank test for paired samples (or one sample of differences): is the median difference 0?

    Inputs:
        before (list[float]):        First measurements (or the differences when after is None).
        after (list[float] | None):  Second measurements, paired with before.
        alternative (str):           "two-sided", "less" or "greater".

    Returns:
        dict: {"W", "p_value", "significant_at_5%"}.
    """
    from scipy import stats
    x = number_list(before, "before", minimum=2)
    if after is not None:
        y = number_list(after, "after", minimum=2)
        if len(y) != len(x):
            raise ToolboxError("before and after must have the same length (they are pairs).")
        diffs = [p - q for p, q in zip(x, y)]
    else:
        diffs = x
    if all(d == 0 for d in diffs):
        raise ToolboxError("All differences are zero - there is nothing to test.")
    result = stats.wilcoxon(diffs, alternative=alternative)
    return {"W": clean(float(result.statistic)), "p_value": clean(float(result.pvalue), 6),
            "significant_at_5%": bool(result.pvalue < 0.05)}


@operation("university", "Statistics: non-parametric tests", "kruskal_wallis([[2.9, 3.0, 2.5], [3.8, 2.7, 4.0], [2.8, 3.4, 3.7]])")
def kruskal_wallis(groups):
    """
    The Kruskal-Wallis H test: do three or more independent samples come from the same distribution (a
    rank-based one-way ANOVA)?

    Inputs:
        groups (list[list[float]]): The samples (2 or more).

    Returns:
        dict: {"H", "p_value", "significant_at_5%"}.
    """
    from scipy import stats
    if not isinstance(groups, (list, tuple)) or len(groups) < 2:
        raise ToolboxError("Give at least two groups.")
    samples = [number_list(g, "groups", minimum=1) for g in groups]
    result = stats.kruskal(*samples)
    return {"H": clean(float(result.statistic)), "p_value": clean(float(result.pvalue), 6),
            "significant_at_5%": bool(result.pvalue < 0.05)}


def _is_prime(n):
    """
    Primality by trial division (inputs here are small).

    Inputs:
        n (int): The number.

    Returns:
        bool: True for primes.
    """
    return n > 1 and all(n % d for d in range(2, math.isqrt(n) + 1))


def _legendre(a, p):
    """
    The Legendre symbol (a/p) by Euler's criterion.

    Inputs:
        a (int): The number.
        p (int): An odd prime.

    Returns:
        int: 1, -1 or 0.
    """
    value = pow(a % p, (p - 1) // 2, p)
    return -1 if value == p - 1 else value


@operation("university", "Number theory: quadratic reciprocity", "quadratic_reciprocity(5, 13)")
def quadratic_reciprocity(p, q):
    """
    Check the law of quadratic reciprocity for two distinct odd primes: (p/q)(q/p) = (-1)^((p-1)/2 · (q-1)/2).

    Inputs:
        p, q (int): Distinct odd primes (below 10^7).

    Returns:
        dict: {"(p/q)", "(q/p)", "product", "sign", "holds", "p_residue_mod_q", "rule"}.
    """
    a, b = integer(p, "p", minimum=3, maximum=10 ** 7), integer(q, "q", minimum=3, maximum=10 ** 7)
    if a == b or not (_is_prime(a) and _is_prime(b)):
        raise ToolboxError("p and q must be two different odd primes.")
    pq, qp = _legendre(a, b), _legendre(b, a)
    sign = -1 if ((a - 1) // 2) * ((b - 1) // 2) % 2 else 1
    rule = ("at least one of p, q is 1 mod 4, so (p/q) = (q/p)" if sign == 1 else
            "both p and q are 3 mod 4, so (p/q) = -(q/p)")
    return {"(p/q)": pq, "(q/p)": qp, "product": pq * qp, "sign": sign, "holds": pq * qp == sign,
            "p_residue_mod_q": pq == 1, "rule": rule}


@operation("university", "Projective geometry", "homogeneous_coordinates([2, 3])")
def homogeneous_coordinates(point, to="homogeneous"):
    """
    Convert between Cartesian and homogeneous (projective) coordinates.

    Inputs:
        point (list[float]): [x, y] (or [x, y, z]) to make homogeneous, or [X, Y, W] (or 4 numbers) to convert back.
        to (str):            "homogeneous" or "cartesian".

    Returns:
        dict: {"point", "note"} - a point with W = 0 is a point at infinity (a direction).
    """
    values = number_list(point, "point", minimum=2)
    if to == "homogeneous":
        return {"point": [clean(v) for v in values] + [1], "note": "any non-zero multiple is the same point"}
    if to != "cartesian":
        raise ToolboxError("to must be homogeneous or cartesian.")
    if len(values) < 3:
        raise ToolboxError("Homogeneous coordinates have one more number than the Cartesian ones.")
    w = values[-1]
    if w == 0:
        return {"point": None, "note": f"a point at infinity in the direction {[clean(v) for v in values[:-1]]}"}
    return {"point": [clean(v / w) for v in values[:-1]], "note": ""}


@operation("university", "Projective geometry", "cross_ratio(0, 1, 3, 4)")
def cross_ratio(a, b, c, d):
    """
    The cross-ratio (A, B; C, D) = (AC · BD) / (BC · AD) of four collinear points given by their positions on the
    line - the basic invariant of projective geometry.

    Inputs:
        a, b, c, d (float): Positions on a line (all different).

    Returns:
        dict: {"cross_ratio", "harmonic"} (harmonic when it is -1).
    """
    A, B, C, D = (number(v, n) for v, n in ((a, "a"), (b, "b"), (c, "c"), (d, "d")))
    if len({A, B, C, D}) < 4:
        raise ToolboxError("The four points must be different.")
    value = ((C - A) * (D - B)) / ((C - B) * (D - A))
    return {"cross_ratio": clean(value), "harmonic": abs(value + 1) < 1e-12}


@operation("university", "Point-set topology", "finite_topology([1, 2, 3], [[], [1], [1, 2], [1, 2, 3]], subset=[2])")
def finite_topology(points, open_sets, subset=None):
    """
    Check that a collection of subsets of a finite set is a topology, and (optionally) find the closure, interior
    and boundary of a subset.

    Inputs:
        points (list):            The set X (up to 12 points).
        open_sets (list[list]):   The proposed open sets.
        subset (list | None):     A subset of X to study.

    Returns:
        dict: {"is_topology", "problems", "closed_sets", "closure", "interior", "boundary"}.
    """
    X = frozenset(str(p) for p in (points or []))
    if not 1 <= len(X) <= 12:
        raise ToolboxError("Give 1 to 12 points.")
    T = {frozenset(str(p) for p in s) for s in (open_sets or [])}
    problems = []
    if any(not s <= X for s in T):
        problems.append("an open set has points outside X")
    if frozenset() not in T:
        problems.append("the empty set is missing")
    if X not in T:
        problems.append("X itself is missing")
    for s, t in combinations(T, 2):
        if s | t not in T:
            problems.append(f"the union of {sorted(s)} and {sorted(t)} is missing")
            break
    for s, t in combinations(T, 2):
        if s & t not in T:
            problems.append(f"the intersection of {sorted(s)} and {sorted(t)} is missing")
            break
    result = {"is_topology": not problems, "problems": problems,
              "closed_sets": sorted(sorted(X - s) for s in T)}
    if subset is not None and not problems:
        A = frozenset(str(p) for p in subset)
        if not A <= X:
            raise ToolboxError("subset must be part of X.")
        interior = frozenset().union(*[s for s in T if s <= A])
        closure = X.intersection(*[X - s for s in T if A <= X - s])
        result.update(interior=sorted(interior), closure=sorted(closure), boundary=sorted(closure - interior))
    return result


@operation("university", "Abstract algebra: Sylow theorems", "sylow_counts(12)")
def sylow_counts(order):
    """
    What Sylow's theorems allow for a group of order n: for each prime p dividing n = p^k · m, the number n_p of
    Sylow p-subgroups divides m and is 1 mod p.

    Inputs:
        order (int): The group's order (2 to 10^9).

    Returns:
        dict: {"order", "sylow": [{"p", "subgroup_order", "possible_n_p", "unique_so_normal"}],
               "simple_not_ruled_out_by_counts", "note"}.
    """
    n = integer(order, "order", minimum=2, maximum=10 ** 9)
    rest, primes, d = n, [], 2
    while d * d <= rest:
        if rest % d == 0:
            k = 0
            while rest % d == 0:
                rest //= d
                k += 1
            primes.append((d, k))
        d += 1
    if rest > 1:
        primes.append((rest, 1))
    rows = []
    for p, k in primes:
        m = n // p ** k
        options = [t for t in range(1, m + 1) if m % t == 0 and t % p == 1]
        rows.append({"p": p, "subgroup_order": p ** k, "possible_n_p": options, "unique_so_normal": options == [1]})
    if len(primes) == 1:                                # a p-group: simple only when it has prime order
        not_ruled_out = primes[0][1] == 1
    else:
        not_ruled_out = not any(r["unique_so_normal"] for r in rows)
    return {"order": n, "sylow": rows, "simple_not_ruled_out_by_counts": not_ruled_out,
            "note": "a group with a unique Sylow p-subgroup is not simple (that subgroup is normal). When every n_p "
                    "has other options, the counts alone do not decide - counting elements often does (no group "
                    "of order 12 is simple), while order 60 has the simple group A5."}
