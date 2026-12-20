"""
toolbox/maths/number_theory.py

Factors, multiples and primes (primary and middle school). Later phases add
congruences, the Chinese Remainder Theorem, Diophantine equations and
cryptography to this module.

    factors, multiples, hcf, common_factors, divisibility_rules,
    prime_factorisation, primes_up_to, is_coprime, classify_number

(gcd, lcm, is_prime and prime_factors are in basic.py and are also
available through the calculator.)

Every public function is registered with @operation. All functions return
JSON-friendly values and raise ToolboxError on bad input.
"""

import math

from ..errors import ToolboxError
from ._core import integer, operation, sympy


MAX_FACTOR_INPUT = 10 ** 12
MAX_SIEVE = 1_000_000


@operation("primary", "Factors, multiples and primes", "factors(36)")
def factors(n):
    """
    All factors (divisors) of a whole number.

    Inputs:
        n (int): A whole number from 1 to 10**12.

    Returns:
        dict: {"factors": [1, 2, 3, 4, 6, 9, 12, 18, 36], "count": 9,
               "pairs": [[1, 36], [2, 18], ...]}
    """
    integer(n, "n", 1, MAX_FACTOR_INPUT)
    small, pairs = [], []
    for i in range(1, math.isqrt(n) + 1):
        if n % i == 0:
            small.append(i)
            pairs.append([i, n // i])
    large = [n // i for i in reversed(small) if i * i != n]
    result = small + large
    return {"factors": result, "count": len(result), "pairs": pairs}


@operation("primary", "Factors, multiples and primes", "multiples(7, count=10)")
def multiples(n, count=10):
    """
    The first few multiples of a number.

    Inputs:
        n (int):     The number.
        count (int): How many multiples (1 to 1000). Default 10.

    Returns:
        list[int]: e.g. [7, 14, 21, ...]
    """
    integer(n, "n")
    integer(count, "count", 1, 1000)
    return [n * i for i in range(1, count + 1)]


@operation("primary", "Factors, multiples and primes", "hcf(24, 36, 60)")
def hcf(*numbers):
    """
    Highest common factor (HCF, also called GCD) of two or more whole numbers.

    Inputs:
        *numbers (int): Two or more whole numbers.

    Returns:
        dict: {"hcf": 12, "method": "prime factorisation", "working": [...]}
    """
    if len(numbers) == 1 and isinstance(numbers[0], (list, tuple)):
        numbers = tuple(numbers[0])
    if len(numbers) < 2:
        raise ToolboxError("hcf needs at least two whole numbers.")
    values = [integer(n, f"numbers[{i}]", 1, MAX_FACTOR_INPUT) for i, n in enumerate(numbers)]
    result = math.gcd(*values)
    working = [f"{v} = {prime_factorisation(v)['text']}" for v in values]
    return {"hcf": result, "method": "prime factorisation (common primes, lowest powers)", "working": working}


@operation("primary", "Factors, multiples and primes", "common_factors(24, 36)")
def common_factors(a, b):
    """
    Factors that two numbers share.

    Inputs:
        a (int): First whole number (1 to 10**12).
        b (int): Second whole number.

    Returns:
        list[int]: e.g. common_factors(24, 36) == [1, 2, 3, 4, 6, 12].
    """
    integer(a, "a", 1, MAX_FACTOR_INPUT)
    integer(b, "b", 1, MAX_FACTOR_INPUT)
    return factors(math.gcd(a, b))["factors"]


_RULES = {
    2: "last digit is even",
    3: "sum of digits is divisible by 3",
    4: "last two digits form a number divisible by 4",
    5: "last digit is 0 or 5",
    6: "divisible by both 2 and 3",
    7: "double the last digit, subtract from the rest; result divisible by 7",
    8: "last three digits form a number divisible by 8",
    9: "sum of digits is divisible by 9",
    10: "last digit is 0",
    11: "alternating sum of digits is divisible by 11",
    12: "divisible by both 3 and 4",
}


@operation("primary", "Factors, multiples and primes", "divisibility_rules(924)")
def divisibility_rules(n):
    """
    Which of 2 to 12 divide a number, using the school divisibility rules.

    Inputs:
        n (int): A whole number.

    Returns:
        dict: {"divisible_by": [2, 3, 4, 6, 7, 11, 12],
               "checks": [{"divisor": 2, "divisible": True, "rule": "last digit is even"}, ...]}
    """
    integer(n, "n")
    checks = [{"divisor": d, "divisible": n % d == 0, "rule": rule} for d, rule in _RULES.items()]
    return {"divisible_by": [c["divisor"] for c in checks if c["divisible"]], "checks": checks}


@operation("primary", "Factors, multiples and primes", "prime_factorisation(360)")
def prime_factorisation(n):
    """
    Write a number as a product of prime powers, e.g. 360 = 2³ × 3² × 5.

    Inputs:
        n (int): A whole number from 2 to 10**12.

    Returns:
        dict: {"powers": {"2": 3, "3": 2, "5": 1}, "text": "2^3 × 3^2 × 5",
               "factor_tree": [2, 2, 2, 3, 3, 5]}
    """
    integer(n, "n", 2, MAX_FACTOR_INPUT)
    remaining, divisor, tree = n, 2, []
    while divisor * divisor <= remaining:
        while remaining % divisor == 0:
            tree.append(divisor)
            remaining //= divisor
        divisor += 1 if divisor == 2 else 2
    if remaining > 1:
        tree.append(remaining)
    powers = {}
    for p in tree:
        powers[p] = powers.get(p, 0) + 1
    text_form = " × ".join(f"{p}^{k}" if k > 1 else str(p) for p, k in powers.items())
    return {"powers": {str(p): k for p, k in powers.items()}, "text": text_form, "factor_tree": tree}


@operation("primary", "Factors, multiples and primes", "primes_up_to(50)")
def primes_up_to(limit):
    """
    All prime numbers up to a limit (Sieve of Eratosthenes).

    Inputs:
        limit (int): Upper limit (2 to 1,000,000).

    Returns:
        dict: {"primes": [2, 3, 5, ...], "count": 15}
    """
    integer(limit, "limit", 2, MAX_SIEVE)
    sieve = bytearray([1]) * (limit + 1)
    sieve[0] = sieve[1] = 0
    for i in range(2, math.isqrt(limit) + 1):
        if sieve[i]:
            sieve[i * i::i] = bytearray(len(range(i * i, limit + 1, i)))
    primes = [i for i, flag in enumerate(sieve) if flag]
    return {"primes": primes, "count": len(primes)}


@operation("primary", "Factors, multiples and primes", "is_coprime(8, 15)")
def is_coprime(a, b):
    """
    Check whether two numbers are co-prime (their only common factor is 1).

    Inputs:
        a (int): First whole number.
        b (int): Second whole number.

    Returns:
        bool: True if gcd(a, b) == 1.
    """
    return math.gcd(integer(a, "a"), integer(b, "b")) == 1


@operation("primary", "Factors, multiples and primes", "classify_number(28)")
def classify_number(n):
    """
    Describe a whole number: prime or composite, perfect/abundant/deficient,
    square, cube, triangular, Fibonacci, even or odd.

    Inputs:
        n (int): A whole number from 1 to 10**12.

    Returns:
        dict: {"number": 28, "even": True, "prime": False, "composite": True,
               "divisor_sum_type": "perfect", "square": False, "cube": False,
               "triangular": True, "fibonacci": False}
    """
    integer(n, "n", 1, MAX_FACTOR_INPUT)
    divisors = factors(n)["factors"]
    proper_sum = sum(divisors) - n
    root = math.isqrt(n)
    cube_root = round(n ** (1 / 3))
    triangle_test = 8 * n + 1

    def is_square(value):
        """
        Check whether a number is a perfect square.

        Inputs:
            value (int): The number (≥ 0).

        Returns:
            bool: True for a perfect square.
        """
        return math.isqrt(value) ** 2 == value

    return {
        "number": n,
        "even": n % 2 == 0,
        "prime": len(divisors) == 2,
        "composite": len(divisors) > 2,
        "divisor_sum_type": "perfect" if proper_sum == n else ("abundant" if proper_sum > n else "deficient"),
        "square": root * root == n,
        "cube": any(c ** 3 == n for c in (cube_root - 1, cube_root, cube_root + 1)),
        "triangular": is_square(triangle_test),
        "fibonacci": is_square(5 * n * n + 4) or is_square(5 * n * n - 4),
    }


# ===========================================================================
# UNIVERSITY: modular arithmetic, congruences, CRT, totient, Diophantine
# equations, large primes
# ===========================================================================

@operation("university", "Number theory", "extended_gcd(240, 46)")
def extended_gcd(a, b):
    """
    Extended Euclidean algorithm: gcd(a, b) and integers x, y with
    a·x + b·y = gcd(a, b) (Bézout's identity), with the division steps.

    Inputs:
        a (int), b (int): Whole numbers (not both zero).

    Returns:
        dict: {"gcd": 2, "x": -9, "y": 47, "check": "240·(-9) + 46·47 = 2", "steps": [...]}
    """
    integer(a, "a")
    integer(b, "b")
    if a == 0 and b == 0:
        raise ToolboxError("gcd(0, 0) is undefined.")
    old_r, r, old_s, s, old_t, t = a, b, 1, 0, 0, 1
    steps = []
    while r != 0:
        q = old_r // r
        steps.append(f"{old_r} = {q}·{r} + {old_r - q * r}")
        old_r, r = r, old_r - q * r
        old_s, s = s, old_s - q * s
        old_t, t = t, old_t - q * t
    if old_r < 0:
        old_r, old_s, old_t = -old_r, -old_s, -old_t
    return {"gcd": old_r, "x": old_s, "y": old_t, "check": f"{a}·({old_s}) + {b}·({old_t}) = {old_r}",
            "steps": steps[:100]}


@operation("university", "Number theory", "modular_inverse(17, 3120)")
def modular_inverse(a, m):
    """
    Modular inverse: the x with a·x ≡ 1 (mod m). Exists only if gcd(a, m) = 1.

    Inputs:
        a (int): The number.
        m (int): The modulus (≥ 2).

    Returns:
        dict: {"inverse": 2753, "check": "17 × 2753 ≡ 1 (mod 3120)"}
    """
    integer(a, "a")
    integer(m, "m", 2)
    if math.gcd(a, m) != 1:
        raise ToolboxError(f"{a} has no inverse mod {m} because gcd({a}, {m}) = {math.gcd(a, m)}.")
    inverse = pow(a, -1, m)
    return {"inverse": inverse, "check": f"{a} × {inverse} ≡ 1 (mod {m})"}


@operation("university", "Number theory", "modular_power(4, 13, 497)")
def modular_power(base, exponent, modulus):
    """
    Fast modular exponentiation baseᵉ mod m (square-and-multiply), even for
    huge exponents. Negative exponents use the modular inverse.

    Inputs:
        base (int), exponent (int): The power.
        modulus (int):              m (≥ 1).

    Returns:
        dict: {"result": 445}
    """
    integer(base, "base")
    integer(exponent, "exponent")
    integer(modulus, "modulus", 1)
    if exponent < 0 and math.gcd(base, modulus) != 1:
        raise ToolboxError("A negative exponent needs base and modulus to be co-prime.")
    return {"result": pow(base, exponent, modulus)}


@operation("university", "Number theory", "solve_linear_congruence(14, 30, 100)")
def solve_linear_congruence(a, b, m):
    """
    Solve a·x ≡ b (mod m). Solutions exist iff gcd(a, m) divides b; then
    there are gcd(a, m) solutions modulo m.

    Inputs:
        a (int), b (int): Coefficients.
        m (int):          Modulus (≥ 2).

    Returns:
        dict: {"solvable": True, "solutions": [45, 95], "general": "x ≡ 45 (mod 50)"}
    """
    integer(a, "a")
    integer(b, "b")
    integer(m, "m", 2, 10 ** 15)
    g = math.gcd(a, m)
    if b % g != 0:
        return {"solvable": False, "solutions": [], "reason": f"gcd({a}, {m}) = {g} does not divide {b}."}
    a2, b2, m2 = a // g, b // g, m // g
    x0 = (b2 * pow(a2, -1, m2)) % m2 if m2 > 1 else 0
    return {"solvable": True, "solutions": [x0 + k * m2 for k in range(min(g, 1000))],
            "general": f"x ≡ {x0} (mod {m2})", "number_of_solutions_mod_m": g}


@operation("university", "Number theory", "chinese_remainder([2, 3, 2], [3, 5, 7])")
def chinese_remainder(remainders, moduli):
    """
    Chinese Remainder Theorem: find x with x ≡ rᵢ (mod mᵢ) for every i.
    Works for any moduli (not only co-prime) when the system is consistent.

    Inputs:
        remainders (list[int]): r₁, r₂, ...
        moduli (list[int]):     m₁, m₂, ... (each ≥ 1).

    Returns:
        dict: {"solution": 23, "modulus": 105, "general": "x ≡ 23 (mod 105)"}
    """
    from sympy.ntheory.modular import solve_congruence
    if not isinstance(remainders, (list, tuple)) or not isinstance(moduli, (list, tuple)) \
            or len(remainders) != len(moduli) or not 1 <= len(moduli) <= 50:
        raise ToolboxError("Give 1 to 50 remainders and the same number of moduli.")
    pairs = [(integer(r, "remainder"), integer(m, "modulus", 1)) for r, m in zip(remainders, moduli)]
    result = solve_congruence(*pairs)
    if result is None:
        return {"solution": None, "modulus": None, "general": "no solution (the congruences contradict each other)"}
    x, M = (int(v) for v in result)
    return {"solution": x, "modulus": M, "general": f"x ≡ {x} (mod {M})"}


@operation("university", "Number theory", "euler_totient(36)")
def euler_totient(n):
    """
    Euler's totient φ(n): how many numbers from 1 to n are co-prime to n.
    φ(n) = n·Π(1 − 1/p) over the prime factors p of n.

    Inputs:
        n (int): 1 to 10**18.

    Returns:
        dict: {"phi": 12, "formula": "36 × (1 - 1/2) × (1 - 1/3)"}
    """
    sp = sympy()
    integer(n, "n", 1, 10 ** 18)
    primes = sp.primefactors(n)
    return {"phi": int(sp.totient(n)),
            "formula": f"{n}" + "".join(f" × (1 - 1/{p})" for p in primes)}


@operation("university", "Number theory", "check_euler_theorem(7, 10)")
def check_euler_theorem(a, n):
    """
    Check Euler's theorem a^φ(n) ≡ 1 (mod n) for gcd(a, n) = 1 (Fermat's
    little theorem is the case n prime: a^(p−1) ≡ 1 mod p), and find the
    multiplicative order of a.

    Inputs:
        a (int): Base, co-prime to n.
        n (int): Modulus (≥ 2, up to 10**12).

    Returns:
        dict: {"phi": 4, "a_to_phi_mod_n": 1, "holds": True, "order_of_a": 4}
    """
    sp = sympy()
    integer(a, "a")
    integer(n, "n", 2, 10 ** 12)
    if math.gcd(a, n) != 1:
        raise ToolboxError("Euler's theorem needs gcd(a, n) = 1.")
    phi = int(sp.totient(n))
    value = pow(a, phi, n)
    return {"phi": phi, "a_to_phi_mod_n": value, "holds": value == 1, "order_of_a": int(sp.n_order(a, n))}


@operation("university", "Number theory", "prime_test(2**61 - 1)")
def prime_test(n):
    """
    Primality test for very large numbers (Miller–Rabin plus strong Lucas
    tests: no known counterexamples), with the factorisation when composite
    and n ≤ 10**24.

    Inputs:
        n (int): Any whole number up to 10**300.

    Returns:
        dict: {"prime": True, "next_prime": ..., "previous_prime": ..., "factors": None}
    """
    sp = sympy()
    integer(n, "n", maximum=10 ** 300)
    prime = bool(sp.isprime(n))
    result = {"prime": prime, "next_prime": int(sp.nextprime(n)) if n < 10 ** 100 else None,
              "previous_prime": int(sp.prevprime(n)) if 3 <= n < 10 ** 100 else None, "factors": None}
    if not prime and 2 <= n <= 10 ** 24:
        result["factors"] = {str(p): k for p, k in sp.factorint(n).items()}
    return result


@operation("university", "Number theory", "nth_prime(1000)")
def nth_prime(n):
    """
    The n-th prime number (prime(1) = 2), and π(x): how many primes are ≤ it.

    Inputs:
        n (int): 1 to 10**7.

    Returns:
        dict: {"prime": 7919}
    """
    integer(n, "n", 1, 10 ** 7)
    return {"prime": int(sympy().prime(n))}


@operation("university", "Number theory", "linear_diophantine(15, 21, 39)")
def linear_diophantine(a, b, c):
    """
    Integer solutions of a·x + b·y = c. Solutions exist iff gcd(a, b) divides c;
    then x = x₀ + (b/g)·t, y = y₀ − (a/g)·t for any integer t.

    Inputs:
        a (int), b (int), c (int): Coefficients (a and b not both zero).

    Returns:
        dict: {"solvable": True, "particular": {"x": ..., "y": ...},
               "general": "x = x0 + 7t, y = y0 - 5t", "examples": [...]}
    """
    integer(a, "a")
    integer(b, "b")
    integer(c, "c")
    if a == 0 and b == 0:
        return {"solvable": c == 0, "general": "every (x, y)" if c == 0 else "no solution"}
    info = extended_gcd(a, b)
    g = info["gcd"]
    if c % g:
        return {"solvable": False, "reason": f"gcd({a}, {b}) = {g} does not divide {c}."}
    x0, y0 = info["x"] * (c // g), info["y"] * (c // g)
    dx, dy = b // g, a // g
    examples = [{"t": t, "x": x0 + dx * t, "y": y0 - dy * t} for t in range(-2, 3)]
    return {"solvable": True, "particular": {"x": x0, "y": y0},
            "general": f"x = {x0} + {dx}t, y = {y0} - {dy}t (t any integer)", "examples": examples}


@operation("university", "Number theory", "pell_equation(2)")
def pell_equation(d, count=5):
    """
    Pell's equation x² − d·y² = 1 (d a positive non-square): the smallest
    solution (from the continued fraction of √d) and the next ones.

    Inputs:
        d (int):     Positive non-square (2 to 10**6).
        count (int): How many solutions (1 to 20). Default 5.

    Returns:
        dict: {"fundamental": {"x": 3, "y": 2}, "solutions": [[3, 2], [17, 12], ...]}
    """
    integer(d, "d", 2, 10 ** 6)
    integer(count, "count", 1, 20)
    if math.isqrt(d) ** 2 == d:
        raise ToolboxError("d must not be a perfect square.")
    # continued fraction convergents of sqrt(d)
    a0 = math.isqrt(d)
    m, q, a = 0, 1, a0
    p_prev, p = 1, a0
    q_prev, qq = 0, 1
    while p * p - d * qq * qq != 1:
        m = a * q - m
        q = (d - m * m) // q
        a = (a0 + m) // q
        p_prev, p = p, a * p + p_prev
        q_prev, qq = qq, a * qq + q_prev
    x1, y1 = p, qq
    solutions, x, y = [], x1, y1
    for _ in range(count):
        solutions.append([x, y])
        x, y = x1 * x + d * y1 * y, x1 * y + y1 * x
    return {"fundamental": {"x": x1, "y": y1}, "solutions": solutions}
