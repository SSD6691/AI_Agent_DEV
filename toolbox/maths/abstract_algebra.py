"""
toolbox/maths/abstract_algebra.py

Abstract algebra (university): the computable parts, on concrete finite
structures. General theory (arbitrary groups, modules, most of Galois
theory) is proof-based and reference-only.

    Groups        cyclic_group (ℤₙ under +), unit_group (ℤₙ* under ×, primitive roots),
                  check_group (axioms from a Cayley table), cosets_zn,
                  homomorphism_zn
    Permutations  permutation_info (cycles, order, sign, inverse), compose_permutations
    Rings/fields  ring_zn (units, zero divisors, nilpotents, is it a field?),
                  finite_field_arithmetic (GF(p)), polynomial_mod_p
                  (factorise / irreducibility over GF(p))
    Galois        galois_group (of a polynomial over ℚ, degree ≤ 6)

Every public function is registered with @operation. All functions return
JSON-friendly values and raise ToolboxError on bad input.
"""

import math
from itertools import product

from ..errors import ToolboxError
from ._core import integer, operation, parse_expression, pick_variable, pretty, sympy, time_limited


MAX_N = 10_000


def _divisors(n):
    """
    Positive divisors of n.

    Inputs:
        n (int): A positive integer.

    Returns:
        list[int]: Divisors in increasing order.
    """
    return [d for d in range(1, n + 1) if n % d == 0]


@operation("university", "Abstract algebra: groups", "cyclic_group(12)")
def cyclic_group(n):
    """
    The cyclic group ℤₙ = {0, 1, ..., n−1} under addition mod n: order of
    each element, the generators, and every subgroup (one for each divisor of n).

    Inputs:
        n (int): Group order (1 to 10000).

    Returns:
        dict: {"order": 12, "generators": [1, 5, 7, 11], "element_orders": {...} (n ≤ 100),
               "subgroups": [{"order": 1, "generator": 0, "elements": [0]}, ...]}
    """
    integer(n, "n", 1, MAX_N)
    generators = [a for a in range(n) if math.gcd(a, n) == 1] if n > 1 else [0]
    subgroups = [{"order": d, "generator": n // d % n, "elements": list(range(0, n, n // d)) if d <= 50 else "..."}
                 for d in _divisors(n)]
    result = {"order": n, "generators": generators[:100], "number_of_generators": len(generators),
              "subgroups": subgroups}
    if n <= 100:
        result["element_orders"] = {a: n // math.gcd(a, n) for a in range(n)}
    return result


@operation("university", "Abstract algebra: groups", "unit_group(10)")
def unit_group(n):
    """
    The group of units ℤₙ* = {a : gcd(a, n) = 1} under multiplication mod n:
    its order φ(n), element orders, whether it is cyclic, and its generators
    (primitive roots modulo n).

    Inputs:
        n (int): Modulus (2 to 10000).

    Returns:
        dict: {"elements": [1, 3, 7, 9], "order": 4, "cyclic": True,
               "primitive_roots": [3, 7], "element_orders": {...} (n ≤ 200)}
    """
    integer(n, "n", 2, MAX_N)
    units = [a for a in range(1, n) if math.gcd(a, n) == 1]
    phi = len(units)

    def order(a):
        """
        Multiplicative order of a modulo n: the smallest k with a^k ≡ 1.

        Inputs:
            a (int): A unit modulo n.

        Returns:
            int: The order k.
        """
        k, value = 1, a % n
        while value != 1:
            value = value * a % n
            k += 1
        return k

    orders = {a: order(a) for a in units}
    roots = [a for a in units if orders[a] == phi]
    result = {"elements": units[:200], "order": phi, "cyclic": bool(roots), "primitive_roots": roots[:100]}
    if n <= 200:
        result["element_orders"] = orders
    return result


@operation("university", "Abstract algebra: groups", "check_group(['e', 'a'], [['e', 'a'], ['a', 'e']])")
def check_group(elements, table):
    """
    Check the group axioms from a Cayley (operation) table: closure,
    associativity, identity and inverses; also whether it is abelian.

    Inputs:
        elements (list):    The elements, e.g. ["e", "a", "b"] (up to 30).
        table (list[list]): table[i][j] = elements[i] * elements[j].

    Returns:
        dict: {"is_group": True, "closure": True, "associative": True,
               "identity": "e", "inverses": {"a": "a"}, "abelian": True, "order": 2,
               "element_orders": {...}, "problem": None}
    """
    if not isinstance(elements, (list, tuple)) or not 1 <= len(elements) <= 30:
        raise ToolboxError("'elements' must list 1 to 30 elements.")
    names = [str(e) for e in elements]
    if len(set(names)) != len(names):
        raise ToolboxError("Elements must be distinct.")
    n = len(names)
    if not isinstance(table, (list, tuple)) or len(table) != n or any(
            not isinstance(r, (list, tuple)) or len(r) != n for r in table):
        raise ToolboxError(f"'table' must be a {n}×{n} list of rows.")
    index = {name: i for i, name in enumerate(names)}
    result = {"is_group": False, "closure": True, "associative": None, "identity": None, "inverses": None,
              "abelian": None, "order": n, "problem": None}
    for row in table:
        for entry in row:
            if str(entry) not in index:
                result.update(closure=False, problem=f"'{entry}' is not one of the elements (not closed).")
                return result
    op = [[index[str(v)] for v in row] for row in table]
    for a, b, c in product(range(n), repeat=3):
        if op[op[a][b]][c] != op[a][op[b][c]]:
            result.update(associative=False,
                          problem=f"({names[a]}·{names[b]})·{names[c]} ≠ {names[a]}·({names[b]}·{names[c]})")
            return result
    result["associative"] = True
    identity = next((e for e in range(n) if all(op[e][a] == a and op[a][e] == a for a in range(n))), None)
    if identity is None:
        result["problem"] = "There is no identity element."
        return result
    result["identity"] = names[identity]
    inverses = {}
    for a in range(n):
        inv = next((b for b in range(n) if op[a][b] == identity and op[b][a] == identity), None)
        if inv is None:
            result["problem"] = f"'{names[a]}' has no inverse."
            return result
        inverses[names[a]] = names[inv]

    def element_order(a):
        """
        Order of an element in the group table: the smallest k with a^k = identity.

        Inputs:
            a: A group element.

        Returns:
            int: The order k.
        """
        k, x = 1, a
        while x != identity:
            x = op[x][a]
            k += 1
        return k

    result.update(is_group=True, inverses=inverses,
                  abelian=all(op[a][b] == op[b][a] for a in range(n) for b in range(n)),
                  element_orders={names[a]: element_order(a) for a in range(n)})
    return result


@operation("university", "Abstract algebra: groups", "cosets_zn(12, 4)")
def cosets_zn(n, generator):
    """
    Cosets of the subgroup ⟨g⟩ in ℤₙ (Lagrange's theorem: the cosets split
    the group into equal pieces, and |H| divides |G|).

    Inputs:
        n (int):         Group order (1 to 1000).
        generator (int): g, generating the subgroup H = ⟨g⟩.

    Returns:
        dict: {"subgroup": [0, 4, 8], "index": 4, "cosets": [[0, 4, 8], [1, 5, 9], ...]}
    """
    integer(n, "n", 1, 1000)
    integer(generator, "generator")
    step = math.gcd(generator % n, n) or n
    subgroup = list(range(0, n, step))
    cosets = [[(r + h) % n for h in subgroup] for r in range(step)]
    return {"subgroup": subgroup, "subgroup_order": len(subgroup), "index": len(cosets), "cosets": cosets}


@operation("university", "Abstract algebra: groups", "homomorphism_zn(12, 4, 3)")
def homomorphism_zn(m, n, k):
    """
    Check whether f(x) = k·x mod n is a well-defined group homomorphism
    ℤₘ → ℤₙ, and give its kernel and image (first isomorphism theorem:
    m / |kernel| = |image|).

    Inputs:
        m (int): Order of the domain ℤₘ (1 to 1000).
        n (int): Order of the codomain ℤₙ (1 to 1000).
        k (int): Multiplier, f(1) = k.

    Returns:
        dict: {"well_defined": True, "kernel": [0, 4, 8], "image": [0, 1, 2, 3]}
    """
    integer(m, "m", 1, 1000)
    integer(n, "n", 1, 1000)
    integer(k, "k")
    well_defined = (k * m) % n == 0
    if not well_defined:
        return {"well_defined": False, "kernel": None, "image": None,
                "reason": f"f(1)·{m} = {k * m} must be 0 mod {n}."}
    kernel = [x for x in range(m) if (k * x) % n == 0]
    image = sorted({(k * x) % n for x in range(m)})
    return {"well_defined": True, "kernel": kernel, "image": image,
            "injective": len(kernel) == 1, "surjective": len(image) == n}


def _permutation(value, name="permutation"):
    """
    Read a permutation from one-line notation [2, 3, 1] or cycle notation
    "(1 2 3)(4 5)", on the points 1..n.

    Inputs:
        value (list | str): The permutation.
        name (str):         Name for error messages.

    Returns:
        sympy.combinatorics.Permutation: The permutation (0-based internally).
    """
    from sympy.combinatorics import Permutation
    if isinstance(value, (list, tuple)):
        if not value or sorted(value) != list(range(1, len(value) + 1)):
            raise ToolboxError(f"'{name}' in one-line notation must use each of 1..n once, e.g. [2, 3, 1].")
        return Permutation([v - 1 for v in value])
    if isinstance(value, str):
        cycles = []
        for group in value.replace(" ", ",").split(")"):
            group = group.strip().lstrip("(").strip(",")
            if group:
                try:
                    cycle = [int(p) - 1 for p in group.split(",") if p]
                except ValueError:
                    raise ToolboxError(f"Could not read the cycles in '{value}'. Use e.g. '(1 2 3)(4 5)'.")
                if any(p < 0 for p in cycle) or len(set(cycle)) != len(cycle):
                    raise ToolboxError(f"Invalid cycle '({group})'.")
                cycles.append(cycle)
        if not cycles:
            raise ToolboxError(f"'{name}' is empty.")
        size = max(max(c) for c in cycles) + 1
        if size > 1000:
            raise ToolboxError("Permutations are limited to 1000 points.")
        return Permutation(cycles, size=size)
    raise ToolboxError(f"'{name}' must be a list like [2, 3, 1] or cycles like '(1 2 3)'.")


def _cycles_text(p):
    """
    Cycle notation (1-based) of a permutation.

    Inputs:
        p (Permutation): The permutation.

    Returns:
        str: e.g. "(1 2 3)(4 5)" or "identity".
    """
    cycles = [c for c in p.cyclic_form]
    if not cycles:
        return "identity"
    return "".join("(" + " ".join(str(v + 1) for v in c) + ")" for c in cycles)


@operation("university", "Abstract algebra: permutations", "permutation_info('(1 2 3)(4 5)')")
def permutation_info(permutation):
    """
    Cycle notation, one-line notation, order, sign (even/odd), inverse and
    cycle type of a permutation.

    Inputs:
        permutation (list | str): [2, 3, 1, 5, 4] or "(1 2 3)(4 5)".

    Returns:
        dict: {"cycles": "(1 2 3)(4 5)", "one_line": [2, 3, 1, 5, 4], "order": 6,
               "sign": -1, "parity": "odd", "inverse": "(1 3 2)(4 5)", "cycle_type": [3, 2]}
    """
    p = _permutation(permutation)
    return {"cycles": _cycles_text(p), "one_line": [v + 1 for v in p.array_form], "order": int(p.order()),
            "sign": int(p.signature()), "parity": "even" if p.is_even else "odd",
            "inverse": _cycles_text(~p), "cycle_type": sorted((len(c) for c in p.cyclic_form), reverse=True),
            "fixed_points": [i + 1 for i, v in enumerate(p.array_form) if i == v]}


@operation("university", "Abstract algebra: permutations", "compose_permutations('(1 2 3)', '(2 3)')")
def compose_permutations(first, second):
    """
    Composition of two permutations: apply FIRST, then SECOND
    (written second ∘ first). Also gives the other order, to show that
    permutations generally do not commute.

    Inputs:
        first (list | str):  Permutation applied first.
        second (list | str): Permutation applied second.

    Returns:
        dict: {"first_then_second": "(1 3)", "second_then_first": "(1 2)", "commute": False}
    """
    a, b = _permutation(first, "first"), _permutation(second, "second")
    size = max(a.size, b.size)
    from sympy.combinatorics import Permutation
    a, b = Permutation(a.array_form, size=size), Permutation(b.array_form, size=size)
    ab, ba = a * b, b * a  # SymPy: a*b applies a first, then b
    return {"first_then_second": _cycles_text(ab), "second_then_first": _cycles_text(ba), "commute": ab == ba}


@operation("university", "Abstract algebra: rings and fields", "ring_zn(12)")
def ring_zn(n):
    """
    The ring ℤₙ: its units, zero divisors and nilpotent elements, and
    whether it is a field (exactly when n is prime) or an integral domain.

    Inputs:
        n (int): Modulus (2 to 10000).

    Returns:
        dict: {"units": [...], "zero_divisors": [...], "nilpotent": [...],
               "is_field": False, "is_integral_domain": False}
    """
    integer(n, "n", 2, MAX_N)
    units = [a for a in range(1, n) if math.gcd(a, n) == 1]
    zero_divisors = [a for a in range(1, n) if math.gcd(a, n) != 1]
    radical = math.prod(set(sympy().primefactors(n)))
    nilpotent = [a for a in range(n) if a % radical == 0]
    field = not zero_divisors
    return {"units": units[:200], "number_of_units": len(units), "zero_divisors": zero_divisors[:200],
            "nilpotent": nilpotent[:200], "is_field": field, "is_integral_domain": field}


@operation("university", "Abstract algebra: rings and fields", "finite_field_arithmetic(7, 3, 5, 'divide')")
def finite_field_arithmetic(p, a, b, op):
    """
    Arithmetic in the finite field GF(p) = ℤ_p (p prime).

    Inputs:
        p (int):  A prime (2 to 10**9).
        a (int):  First element.
        b (int):  Second element (or the exponent for "power").
        op (str): "add", "subtract", "multiply", "divide", "power" or "inverse"
                  (inverse of a; b is ignored).

    Returns:
        dict: {"result": 3, "working": "3 ÷ 5 = 3 × 5⁻¹ = 3 × 3 = 2 (mod 7)"}
    """
    sp = sympy()
    integer(p, "p", 2, 10 ** 9)
    if not sp.isprime(p):
        raise ToolboxError(f"{p} is not prime, so ℤ_{p} is not a field.")
    integer(a, "a")
    integer(b, "b")
    a %= p
    if op == "add":
        return {"result": (a + b) % p, "working": f"{a} + {b % p} = {(a + b) % p} (mod {p})"}
    if op == "subtract":
        return {"result": (a - b) % p, "working": f"{a} - {b % p} = {(a - b) % p} (mod {p})"}
    if op == "multiply":
        return {"result": a * b % p, "working": f"{a} × {b % p} = {a * b % p} (mod {p})"}
    if op == "power":
        return {"result": pow(a, b, p) if b >= 0 or a else None, "working": f"{a}^{b} mod {p}"}
    if op in ("inverse", "divide"):
        target = a if op == "inverse" else b % p
        if target == 0:
            raise ToolboxError("0 has no multiplicative inverse.")
        inv = pow(target, -1, p)
        if op == "inverse":
            return {"result": inv, "working": f"{a}⁻¹ = {inv} because {a} × {inv} = 1 (mod {p})"}
        return {"result": a * inv % p, "working": f"{a} ÷ {target} = {a} × {inv} = {a * inv % p} (mod {p})"}
    raise ToolboxError("'op' must be add, subtract, multiply, divide, power or inverse.")


@operation("university", "Abstract algebra: rings and fields", "polynomial_mod_p('x^4 + x + 1', 2)")
@time_limited()
def polynomial_mod_p(polynomial, p, variable=None):
    """
    Factorise a polynomial over GF(p) and say whether it is irreducible
    (irreducible polynomials of degree k build the field GF(pᵏ)).

    Inputs:
        polynomial (str):      e.g. "x^4 + x + 1".
        p (int):               A prime (2 to 10**6).
        variable (str | None): The variable. Default: the only one (or x).

    Returns:
        dict: {"factorised": "x^4 + x + 1", "irreducible": True, "factors": [...], "degree": 4}
    """
    sp = sympy()
    integer(p, "p", 2, 10 ** 6)
    if not sp.isprime(p):
        raise ToolboxError(f"{p} is not prime.")
    expr = parse_expression(polynomial)
    var = pick_variable(expr, variable)
    poly = sp.Poly(expr, var, modulus=p)
    if poly.degree() > 60:
        raise ToolboxError("Polynomials are limited to degree 60.")
    _, factors = poly.factor_list()
    parts = [(pretty(f.as_expr()), int(k)) for f, k in factors]
    text_form = " · ".join(f"({f})" + (f"^{k}" if k > 1 else "") for f, k in parts) or pretty(poly.as_expr())
    return {"polynomial_mod_p": pretty(poly.as_expr()), "degree": poly.degree(), "factorised": text_form,
            "factors": [{"factor": f, "power": k} for f, k in parts], "irreducible": poly.is_irreducible}


@operation("university", "Abstract algebra: Galois theory", "galois_group('x^3 - 2')")
@time_limited(30)
def galois_group(polynomial, variable=None):
    """
    Galois group of an irreducible polynomial over the rationals (degree up
    to 6), and whether its roots can be written with radicals (solvable group).

    Inputs:
        polynomial (str):      e.g. "x^3 - 2" (group S3), "x^4 + 1" (Klein four-group),
                               "x^5 - x - 1" (S5, not solvable by radicals).
        variable (str | None): The variable. Default: the only one (or x).

    Returns:
        dict: {"group": "S3", "order": 6, "solvable_by_radicals": True, "transitive": True}
    """
    sp = sympy()
    expr = parse_expression(polynomial)
    var = pick_variable(expr, variable)
    poly = sp.Poly(expr, var, domain="QQ")
    if not 1 <= poly.degree() <= 6:
        raise ToolboxError("Galois groups are computed for degrees 1 to 6.")
    if not poly.is_irreducible:
        raise ToolboxError("The polynomial must be irreducible over the rationals.")
    from sympy.polys.numberfields.galoisgroups import galois_group as compute
    group, _ = compute(poly, by_name=True)
    concrete = group.get_perm_group()
    return {"group": str(group.name if hasattr(group, "name") else group), "order": int(concrete.order()),
            "solvable_by_radicals": bool(concrete.is_solvable), "abelian": bool(concrete.is_abelian)}
