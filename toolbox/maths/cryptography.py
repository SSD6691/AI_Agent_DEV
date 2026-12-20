"""
toolbox/maths/cryptography.py

Advanced number theory and the mathematics of public-key cryptography.

    Number theory   legendre_symbol, jacobi_symbol, quadratic_residues, modular_sqrt,
                    prime_counting (π(x) vs x/ln x and li(x)), arithmetic_functions
                    (τ, σ, μ, λ, φ, perfect/abundant), continued_fraction (with convergents)
    Cryptography    rsa_keys, rsa_encrypt, rsa_decrypt, diffie_hellman, discrete_logarithm

IMPORTANT: the cryptography functions are for LEARNING how the maths works.
They use "textbook" RSA (no padding) and accept tiny numbers so the working
can be followed by hand; never use them to protect real data.

Every public function is registered with @operation. All functions return
JSON-friendly values and raise ToolboxError on bad input.
"""

import math

from ..errors import ToolboxError
from ._core import integer, operation, sympy, sympy_number, text, time_limited


LEARNING_NOTE = "For learning only: textbook RSA/DH without padding or safe parameters is NOT secure."
MAX_DIGITS = 400


def _big(value, name, minimum=None):
    """
    Check a (possibly very large) whole number.

    Inputs:
        value (int):        The number.
        name (str):         Name for error messages.
        minimum (int|None): Smallest allowed value.

    Returns:
        int: The number.
    """
    integer(value, name, minimum)
    if len(str(abs(value))) > MAX_DIGITS:
        raise ToolboxError(f"'{name}' is limited to {MAX_DIGITS} digits.")
    return value


def _odd_prime(p, name="p"):
    """
    Check that a number is an odd prime.

    Inputs:
        p (int):    The number.
        name (str): Name for error messages.

    Returns:
        int: p.
    """
    _big(p, name, 3)
    if p % 2 == 0 or not sympy().isprime(p):
        raise ToolboxError(f"'{name}' must be an odd prime, got {p}.")
    return p


# ---------------------------------------------------------------------------
# Quadratic residues
# ---------------------------------------------------------------------------

@operation("advanced", "Number theory: quadratic residues", "legendre_symbol(5, 11)")
def legendre_symbol(a, p):
    """
    Legendre symbol (a/p) for an odd prime p: 1 if a is a non-zero square
    mod p, -1 if it is not, 0 if p divides a. Worked by Euler's criterion
    (a/p) ≡ a^((p-1)/2) (mod p).

    Inputs:
        a (int): Any whole number.
        p (int): An odd prime.

    Returns:
        dict: {"value": 1 | -1 | 0, "euler_criterion": "5^5 mod 11 = 1",
               "meaning": "5 is a quadratic residue mod 11", "square_roots": [4, 7]}
    """
    sp = sympy()
    _big(a, "a")
    _odd_prime(p)
    power = pow(a % p, (p - 1) // 2, p)
    value = 0 if a % p == 0 else (1 if power == 1 else -1)
    meaning = {1: f"{a} is a quadratic residue mod {p} (x² ≡ {a} has solutions)",
               -1: f"{a} is a non-residue mod {p} (x² ≡ {a} has no solution)",
               0: f"{p} divides {a}"}[value]
    result = {"value": value, "euler_criterion": f"{a % p}^{(p - 1) // 2} mod {p} = {power}", "meaning": meaning}
    if value == 1 and p < 10 ** 40:
        result["square_roots"] = sorted(sp.sqrt_mod(a, p, all_roots=True))
    return result


@operation("advanced", "Number theory: quadratic residues", "jacobi_symbol(1001, 9907)")
def jacobi_symbol(a, n):
    """
    Jacobi symbol (a/n) for an odd positive n, computed by quadratic
    reciprocity (no factorising needed). It generalises the Legendre symbol;
    note (a/n) = 1 does NOT guarantee that a is a square mod n.

    Inputs:
        a (int): Any whole number.
        n (int): An odd number ≥ 1.

    Returns:
        dict: {"value": 1 | -1 | 0, "steps": ["(1001/9907)", ...]}
    """
    _big(a, "a")
    _big(n, "n", 1)
    if n % 2 == 0:
        raise ToolboxError("'n' must be odd.")
    steps = [f"({a}/{n})"]
    a, sign = a % n, 1
    while a:
        while a % 2 == 0:
            a //= 2
            if n % 8 in (3, 5):
                sign = -sign
            steps.append(f"remove factor 2: {'-' if sign < 0 else ''}({a}/{n})")
        a, n = n, a
        if a % 4 == 3 and n % 4 == 3:
            sign = -sign
        a %= n
        steps.append(f"reciprocity and reduce: {'-' if sign < 0 else ''}({a}/{n})")
    value = sign if n == 1 else 0
    return {"value": value, "steps": steps[:60]}


@operation("advanced", "Number theory: quadratic residues", "quadratic_residues(11)")
def quadratic_residues(n):
    """
    All quadratic residues modulo n (every value of x² mod n), and which of
    the units (numbers coprime to n) are squares and which are not.

    Inputs:
        n (int): Modulus, 2 to 100 000.

    Returns:
        dict: {"residues": [0, 1, 3, 4, 5, 9], "nonzero_residue_count": 5,
               "unit_non_residues": [2, 6, 7, 8, 10]}
    """
    integer(n, "n", 2, 100_000)
    residues = sorted({x * x % n for x in range(n)})
    units = [x for x in range(1, n) if math.gcd(x, n) == 1]
    unit_residues = sorted(set(residues) & set(units))
    return {"modulus": n, "residues": residues, "nonzero_residue_count": len([r for r in residues if r]),
            "unit_residues": unit_residues,
            "unit_non_residues": [u for u in units if u not in set(unit_residues)]}


@operation("advanced", "Number theory: quadratic residues", "modular_sqrt(10, 13)")
@time_limited(10)
def modular_sqrt(a, n):
    """
    Solve x² ≡ a (mod n) (Tonelli-Shanks / Hensel lifting / CRT).

    Inputs:
        a (int): The number to take the square root of.
        n (int): Modulus ≥ 2.

    Returns:
        dict: {"solutions": [6, 7], "check": "6² mod 13 = 10"}
    """
    sp = sympy()
    _big(a, "a")
    _big(n, "n", 2)
    roots = sorted(sp.sqrt_mod(a, n, all_roots=True) or [])
    if len(roots) > 1000:
        roots = roots[:1000]
    result = {"equation": f"x² ≡ {a} (mod {n})", "solutions": roots}
    if roots:
        result["check"] = f"{roots[0]}² mod {n} = {roots[0] ** 2 % n}"
    else:
        result["note"] = f"{a} is not a square modulo {n}: no solutions."
    return result


# ---------------------------------------------------------------------------
# Analytic number theory and arithmetic functions
# ---------------------------------------------------------------------------

@operation("advanced", "Analytic number theory", "prime_counting(1000000)")
@time_limited(15)
def prime_counting(x):
    """
    π(x), the number of primes ≤ x, compared with the Prime Number Theorem
    estimates x/ln(x) and the logarithmic integral li(x).

    Inputs:
        x (int): Upper limit, 2 to 10^10.

    Returns:
        dict: {"pi(x)": 78498, "x/ln(x)": 72382.4, "li(x)": 78627.5,
               "ratio_pi_to_x_over_ln_x": 1.0845}
    """
    sp = sympy()
    integer(x, "x", 2, 10 ** 10)
    count = int(sp.primepi(x))
    estimate = x / math.log(x)
    li = float(sp.li(x).evalf())
    return {"x": x, "pi(x)": count, "x/ln(x)": round(estimate, 2), "li(x)": round(li, 2),
            "ratio_pi_to_x_over_ln_x": round(count / estimate, 6),
            "note": "Prime Number Theorem: π(x) ~ x/ln(x); li(x) is a much closer estimate."}


@operation("advanced", "Analytic number theory", "arithmetic_functions(28)")
@time_limited(10)
def arithmetic_functions(n):
    """
    The classic arithmetic functions of n: number of divisors τ(n), sum of
    divisors σ(n), Euler's φ(n), Möbius μ(n), Liouville λ(n), and whether n
    is perfect, abundant or deficient.

    Inputs:
        n (int): Whole number, 1 to 10^30.

    Returns:
        dict: {"factorisation": "2^2 × 7", "tau": 6, "sigma": 56, "phi": 12, "mobius": 0,
               "liouville": -1, "classification": "perfect"}
    """
    sp = sympy()
    integer(n, "n", 1, 10 ** 30)
    factors = sp.factorint(n)
    omega_big = sum(factors.values())
    sigma = int(sp.divisor_sigma(n))
    proper = sigma - n
    kind = "perfect" if proper == n else ("abundant" if proper > n else "deficient")
    return {"n": n,
            "factorisation": " × ".join(f"{p}^{e}" if e > 1 else str(p) for p, e in sorted(factors.items())) or "1",
            "tau (number of divisors)": int(sp.divisor_count(n)), "sigma (sum of divisors)": sigma,
            "phi (totient)": int(sp.totient(n)), "mobius": int(sp.mobius(n)), "liouville": (-1) ** omega_big,
            "distinct_prime_factors": len(factors), "prime_factors_with_multiplicity": omega_big,
            "sum_of_proper_divisors": proper, "classification": kind}


@operation("advanced", "Number theory: continued fractions", "continued_fraction('sqrt(2)', terms=8)")
@time_limited(10)
def continued_fraction(value, terms=10):
    """
    Continued fraction [a0; a1, a2, ...] of a number and its convergents
    (the best rational approximations).

    Inputs:
        value (int | float | str): e.g. "415/93", "sqrt(2)", "pi", 3.245.
        terms (int):               Most terms to compute (1 to 50).

    Returns:
        dict: {"continued_fraction": [1, 2, 2, 2, ...], "convergents": ["1", "3/2", "7/5", ...],
               "periodic_part": [2] (quadratic irrationals only), "finite": bool}
    """
    sp = sympy()
    integer(terms, "terms", 1, 50)
    x = sympy_number(value, "value")
    if not x.is_real:
        raise ToolboxError("The value must be a real number.")
    result = {"value": str(x)}
    if x.is_Rational:
        cf = sp.continued_fraction(x)
        finite = True
    else:
        cf, finite = [], False
        iterator = sp.continued_fraction_iterator(x)
        for _ in range(terms):
            cf.append(next(iterator))
        try:
            periodic = sp.continued_fraction_periodic(*_quadratic_parts(x))
            if periodic and isinstance(periodic[-1], list):
                result["periodic_part"] = [int(v) for v in periodic[-1]]
        except (ValueError, TypeError, ToolboxError):
            pass
    cf = [int(v) for v in cf][:terms]
    convergents = [sp.Rational(c) for c in sp.continued_fraction_convergents(cf)]
    result.update({"continued_fraction": cf, "finite": finite,
                   "convergents": [str(c) for c in convergents],
                   "last_convergent_error": float(abs(sp.N(x - convergents[-1], 20)))})
    return result


def _quadratic_parts(x):
    """
    Write a quadratic irrational as (p + sqrt(d))/q for continued_fraction_periodic.

    Inputs:
        x (sympy.Expr): The number.

    Returns:
        tuple[int, int, int]: (p, q, d).
    """
    sp = sympy()
    x = sp.radsimp(x)
    rational, rest = x.as_coeff_Add()
    coefficient, root = rest.as_coeff_Mul()
    if not (isinstance(root, sp.Pow) and root.exp == sp.Rational(1, 2) and root.base.is_Integer):
        raise ToolboxError("not a quadratic irrational")
    q = sp.lcm(sp.denom(rational), sp.denom(coefficient))
    p, c = rational * q, coefficient * q
    if c <= 0:
        raise ToolboxError("only (p + sqrt(d))/q with a positive root term is handled")
    return int(p), int(q), int(c ** 2 * root.base)


# ---------------------------------------------------------------------------
# Cryptography (for learning)
# ---------------------------------------------------------------------------

@operation("advanced", "Cryptography", "rsa_keys(61, 53, 17)")
def rsa_keys(p, q, e=65537):
    """
    Build an RSA key pair from two primes, showing every step:
    n = pq, φ(n) = (p-1)(q-1), check gcd(e, φ) = 1, d = e⁻¹ mod φ(n).

    Inputs:
        p (int): A prime.
        q (int): A different prime.
        e (int): Public exponent, 1 < e < φ(n), coprime to φ(n). Default 65537.

    Returns:
        dict: {"public_key": {"e": 17, "n": 3233}, "private_key": {"d": 2753, "n": 3233},
               "phi": 3120, "steps": [...], "warning": ...}
    """
    sp = sympy()
    _big(p, "p", 2)
    _big(q, "q", 2)
    _big(e, "e", 2)
    if not sp.isprime(p) or not sp.isprime(q):
        raise ToolboxError("'p' and 'q' must both be prime.")
    if p == q:
        raise ToolboxError("'p' and 'q' must be different primes.")
    n, phi = p * q, (p - 1) * (q - 1)
    if e >= phi:
        raise ToolboxError(f"'e' must be smaller than φ(n) = {phi}; try e = 17 or 3 for small primes.")
    if math.gcd(e, phi) != 1:
        raise ToolboxError(f"gcd(e, φ(n)) = gcd({e}, {phi}) = {math.gcd(e, phi)}; choose an e coprime to {phi}.")
    d = pow(e, -1, phi)
    return {"public_key": {"e": e, "n": n}, "private_key": {"d": d, "n": n}, "phi": phi,
            "steps": [f"n = p × q = {p} × {q} = {n}",
                      f"φ(n) = (p - 1)(q - 1) = {p - 1} × {q - 1} = {phi}",
                      f"gcd(e, φ(n)) = gcd({e}, {phi}) = 1 ✓",
                      f"d = e⁻¹ mod φ(n) = {d}   (check: {e} × {d} mod {phi} = {e * d % phi})"],
            "max_message": n - 1, "warning": LEARNING_NOTE}


def _message_number(message, n):
    """
    Turn a message (number or short text) into a number smaller than n.

    Inputs:
        message (int | str): The message.
        n (int):             The RSA modulus.

    Returns:
        tuple[int, bool]: (number, was_text)
    """
    if isinstance(message, str):
        m = int.from_bytes(text(message, "message").encode("utf-8"), "big")
        was_text = True
    else:
        m = _big(message, "message", 0)
        was_text = False
    if m >= n:
        raise ToolboxError(f"The message (as a number, {m}) must be smaller than n = {n}. "
                           "Use bigger primes or a shorter message.")
    return m, was_text


@operation("advanced", "Cryptography", "rsa_encrypt(65, 17, 3233)")
def rsa_encrypt(message, e, n):
    """
    Textbook RSA encryption c = m^e mod n.

    Inputs:
        message (int | str): A number smaller than n, or short text (turned into a number).
        e (int):             Public exponent.
        n (int):             Modulus.

    Returns:
        dict: {"message_number": 65, "ciphertext": 2790, "formula": "65^17 mod 3233"}
    """
    _big(e, "e", 1)
    _big(n, "n", 2)
    m, _ = _message_number(message, n)
    c = pow(m, e, n)
    return {"message_number": m, "ciphertext": c, "formula": f"{m}^{e} mod {n} = {c}", "warning": LEARNING_NOTE}


@operation("advanced", "Cryptography", "rsa_decrypt(2790, 2753, 3233)")
def rsa_decrypt(ciphertext, d, n):
    """
    Textbook RSA decryption m = c^d mod n (and the text, if the number
    decodes as UTF-8 text).

    Inputs:
        ciphertext (int): The encrypted number.
        d (int):          Private exponent.
        n (int):          Modulus.

    Returns:
        dict: {"message_number": 65, "message_text": "A" | None, "formula": "2790^2753 mod 3233"}
    """
    _big(ciphertext, "ciphertext", 0)
    _big(d, "d", 1)
    _big(n, "n", 2)
    if ciphertext >= n:
        raise ToolboxError("The ciphertext must be smaller than n.")
    m = pow(ciphertext, d, n)
    as_text = None
    try:
        raw = m.to_bytes((m.bit_length() + 7) // 8 or 1, "big").decode("utf-8")
        as_text = raw if raw.isprintable() else None
    except UnicodeDecodeError:
        pass
    return {"message_number": m, "message_text": as_text, "formula": f"{ciphertext}^{d} mod {n} = {m}",
            "warning": LEARNING_NOTE}


@operation("advanced", "Cryptography", "diffie_hellman(23, 5, 6, 15)")
def diffie_hellman(p, g, a, b):
    """
    Diffie-Hellman key exchange: Alice and Bob agree a shared secret over a
    public channel.  A = g^a mod p,  B = g^b mod p,  secret = B^a = A^b mod p.

    Inputs:
        p (int): A prime modulus.
        g (int): Base (ideally a primitive root mod p).
        a (int): Alice's secret number.
        b (int): Bob's secret number.

    Returns:
        dict: {"alice_sends": 8, "bob_sends": 19, "shared_secret": 2,
               "g_is_primitive_root": True, "steps": [...]}
    """
    sp = sympy()
    _big(p, "p", 3)
    if not sp.isprime(p):
        raise ToolboxError("'p' must be prime.")
    _big(g, "g", 2)
    _big(a, "a", 1)
    _big(b, "b", 1)
    if g >= p:
        raise ToolboxError("'g' must be smaller than p.")
    A, B = pow(g, a, p), pow(g, b, p)
    s1, s2 = pow(B, a, p), pow(A, b, p)
    primitive = bool(sp.is_primitive_root(g, p)) if p < 10 ** 60 else None
    return {"public": {"p": p, "g": g}, "alice_sends": A, "bob_sends": B, "shared_secret": s1,
            "both_agree": s1 == s2, "g_is_primitive_root": primitive,
            "steps": [f"Alice: A = g^a mod p = {g}^{a} mod {p} = {A}",
                      f"Bob:   B = g^b mod p = {g}^{b} mod {p} = {B}",
                      f"Alice: s = B^a mod p = {B}^{a} mod {p} = {s1}",
                      f"Bob:   s = A^b mod p = {A}^{b} mod {p} = {s2}"],
            "warning": LEARNING_NOTE}


@operation("advanced", "Cryptography", "discrete_logarithm(3, 13, 17)")
@time_limited(15)
def discrete_logarithm(base, value, modulus):
    """
    Discrete logarithm: the smallest x ≥ 0 with base^x ≡ value (mod modulus).
    This is the "hard problem" that protects Diffie-Hellman.

    Inputs:
        base (int):     The base g.
        value (int):    The target h.
        modulus (int):  The modulus n ≥ 2 (up to about 30 digits).

    Returns:
        dict: {"x": 4, "check": "3^4 mod 17 = 13"} or a note if no solution exists.
    """
    sp = sympy()
    _big(base, "base", 1)
    _big(value, "value", 0)
    _big(modulus, "modulus", 2)
    if len(str(modulus)) > 30:
        raise ToolboxError("'modulus' is limited to 30 digits (the problem is designed to be hard!).")
    try:
        x = int(sp.discrete_log(modulus, value % modulus, base % modulus))
    except ValueError:
        return {"x": None, "note": f"No power of {base} is ≡ {value} (mod {modulus})."}
    return {"x": x, "check": f"{base}^{x} mod {modulus} = {pow(base, x, modulus)}"}

