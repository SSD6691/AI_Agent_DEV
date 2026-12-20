"""
toolbox/maths/complex_numbers.py

Complex numbers (high school), exact where possible.

    complex_calculate      - arithmetic such as "(3 + 4i)(1 - 2i)/(2 + i)"
    complex_info           - real/imaginary parts, conjugate, modulus, argument,
                             polar and exponential forms, quadrant
    polar_to_rectangular, rectangular_to_polar
    de_moivre              - zⁿ using De Moivre's theorem
    complex_roots          - all n-th roots of a complex number
    roots_of_unity         - the n-th roots of 1

The imaginary unit can be written i, j or I: "3 + 4i", "2 - j", "5I".

Every public function is registered with @operation. All functions return
JSON-friendly values and raise ToolboxError on bad input.
"""

import re

from ..errors import ToolboxError
from ._core import brief, integer, operation, parse_expression, prepare_text, sympy, sympy_number, text


def parse_complex(value, name="value"):
    """
    Read a complex number (or complex arithmetic) written with i or j.

    Inputs:
        value (number | str): e.g. 5, "3 + 4i", "2 - j", "(1 + i)^2".
        name (str):           Name for error messages.

    Returns:
        sympy.Expr: The exact complex number.

    Raises:
        ToolboxError: If it is not a complex number (no variables allowed).
    """
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return sympy_number(value, name)
    raw = text(value, name)
    prepared = prepare_text(raw)
    prepared = re.sub(r"(?<![A-Za-z_])[ij](?![A-Za-z_0-9])", "I", prepared)
    try:
        expr = parse_expression(prepared, allow_symbols=False)
    except ToolboxError as error:
        raise ToolboxError(f"'{name}': {error}")
    return sympy().nsimplify(sympy().expand(expr))


def _show(z):
    """
    Write a complex number as "a + bi".

    Inputs:
        z (sympy.Expr): The number.

    Returns:
        str: e.g. "3 - 4i", "2i", "5".
    """
    sp = sympy()
    re_part, im_part = sp.simplify(sp.re(z)), sp.simplify(sp.im(z))
    if im_part == 0:
        return str(re_part)
    negative = im_part.could_extract_minus_sign()
    size = -im_part if negative else im_part
    size_text = str(size)
    if size == 1:
        imag = "i"
    elif any(ch in size_text for ch in "/+-*") and not size_text.startswith("sqrt("):
        imag = f"({size_text})i"  # e.g. (sqrt(2)/2)i, so it cannot be misread as sqrt(2)/(2i)
    elif "/" in size_text or " " in size_text:
        imag = f"({size_text})i"
    else:
        imag = f"{size_text}i"
    if re_part == 0:
        return f"-{imag}" if negative else imag
    return f"{re_part} {'-' if negative else '+'} {imag}"


def _form(z):
    """
    Standard description of a complex result.

    Inputs:
        z (sympy.Expr): The number.

    Returns:
        dict: {"value": "3 - 4i", "real": "3", "imaginary": "-4",
               "decimal": {"real": 3.0, "imag": -4.0} | 3.0}
    """
    sp = sympy()
    return {"value": _show(z), "real": str(sp.simplify(sp.re(z))), "imaginary": str(sp.simplify(sp.im(z))),
            "decimal": brief(z)["decimal"]}


@operation("high", "Complex numbers", "complex_calculate('(3 + 4i)(1 - 2i)/(2 + i)')")
def complex_calculate(expression):
    """
    Exact complex-number arithmetic.

    Inputs:
        expression (str): e.g. "(3 + 4i)(1 - 2i)/(2 + i)", "(1 + i)^8", "sqrt(-16)".

    Returns:
        dict: {"value": "...", "real", "imaginary", "decimal"}
    """
    sp = sympy()
    z = parse_complex(expression, "expression")
    return _form(sp.simplify(sp.expand_complex(z)))


@operation("high", "Complex numbers", "complex_info('1 + i')")
def complex_info(value):
    """
    Everything about a complex number z = a + bi.

    Inputs:
        value (number | str): e.g. "1 + i", "-3 + 4i", "2i".

    Returns:
        dict: {"value", "real", "imaginary", "conjugate", "modulus",
               "argument_radians" (principal, in (-π, π]), "argument_degrees",
               "polar_form": "√2(cos(π/4) + i·sin(π/4))",
               "exponential_form": "√2·e^(iπ/4)", "quadrant"}
    """
    sp = sympy()
    z = parse_complex(value)
    a, b = sp.simplify(sp.re(z)), sp.simplify(sp.im(z))
    r = sp.simplify(sp.sqrt(a ** 2 + b ** 2))
    if z == 0:
        theta = None
    else:
        theta = sp.simplify(sp.atan2(b, a))
    if a == 0 and b == 0:
        quadrant = "origin"
    elif b == 0:
        quadrant = "positive real axis" if a > 0 else "negative real axis"
    elif a == 0:
        quadrant = "positive imaginary axis" if b > 0 else "negative imaginary axis"
    else:
        quadrant = {(True, True): "I", (False, True): "II", (False, False): "III", (True, False): "IV"}[
            (bool(a > 0), bool(b > 0))]
    return {
        **_form(z), "conjugate": _show(sp.conjugate(z)), "modulus": brief(r),
        "argument_radians": brief(theta) if theta is not None else "undefined",
        "argument_degrees": brief(sp.simplify(theta * 180 / sp.pi)) if theta is not None else "undefined",
        "polar_form": f"{r}(cos({theta}) + i·sin({theta}))" if theta is not None else "0",
        "exponential_form": f"{r}·e^(i·{theta})" if theta is not None else "0",
        "quadrant": quadrant,
    }


@operation("high", "Complex numbers", "polar_to_rectangular(2, 60)")
def polar_to_rectangular(modulus, angle, unit="degrees"):
    """
    Convert r(cos θ + i sin θ) to a + bi.

    Inputs:
        modulus (number | str): r (zero or more).
        angle (number | str):   θ.
        unit (str):             "degrees" (default) or "radians".

    Returns:
        dict: {"value": "1 + sqrt(3)i", "real", "imaginary", "decimal"}
    """
    sp = sympy()
    r = sympy_number(modulus, "modulus")
    if r.is_negative:
        raise ToolboxError("'modulus' cannot be negative.")
    if unit not in ("degrees", "radians"):
        raise ToolboxError("'unit' must be 'degrees' or 'radians'.")
    theta = sympy_number(angle, "angle")
    if unit == "degrees":
        theta = theta * sp.pi / 180
    return _form(sp.simplify(r * sp.cos(theta)) + sp.I * sp.simplify(r * sp.sin(theta)))


@operation("high", "Complex numbers", "rectangular_to_polar('-1 + i')")
def rectangular_to_polar(value):
    """
    Convert a + bi to polar form r∠θ.

    Inputs:
        value (number | str): e.g. "-1 + i".

    Returns:
        dict: {"modulus": {...}, "argument_radians": {...}, "argument_degrees": {...},
               "polar_form": str}
    """
    info = complex_info(value)
    return {"modulus": info["modulus"], "argument_radians": info["argument_radians"],
            "argument_degrees": info["argument_degrees"], "polar_form": info["polar_form"]}


@operation("high", "Complex numbers", "de_moivre('1 + i', 8)")
def de_moivre(value, power):
    """
    Raise a complex number to a whole-number power with De Moivre's theorem:
    [r(cos θ + i sin θ)]ⁿ = rⁿ(cos nθ + i sin nθ).

    Inputs:
        value (number | str): z, e.g. "1 + i".
        power (int):          n (-1000 to 1000).

    Returns:
        dict: {"result": {"value": "16", ...}, "modulus_power": "16",
               "angle_times_n": "2*pi", "working": str}
    """
    sp = sympy()
    z = parse_complex(value)
    integer(power, "power", -1000, 1000)
    if z == 0 and power < 0:
        raise ToolboxError("Zero cannot be raised to a negative power.")
    r, theta = sp.Abs(z), sp.arg(z)
    result = sp.simplify(sp.expand_complex(z ** power))
    return {"result": _form(result), "modulus_power": str(sp.simplify(r ** power)),
            "angle_times_n": str(sp.simplify(power * theta)),
            "working": f"({_show(z)})^{power} = ({sp.simplify(r)})^{power}·(cos({power}·{theta}) + i·sin({power}·{theta}))"}


@operation("high", "Complex numbers", "complex_roots('-8', 3)")
def complex_roots(value, n):
    """
    All n-th roots of a complex number (there are always exactly n).

    Inputs:
        value (number | str): z, e.g. "-8" or "1 + i".
        n (int):              Which root (2 to 100).

    Returns:
        dict: {"roots": [{"value": "1 + sqrt(3)i", "decimal": {...}}, ...], "count": 3}
    """
    sp = sympy()
    z = parse_complex(value)
    integer(n, "n", 2, 100)
    w = sp.Symbol("w")
    roots = sp.roots(sp.Poly(w ** n - z, w))
    if sum(roots.values()) != n:
        r, theta = sp.Abs(z), sp.arg(z)
        roots = {sp.root(r, n) * sp.exp(sp.I * (theta + 2 * sp.pi * k) / n): 1 for k in range(n)}
    ordered = sorted(roots, key=lambda v: float(sp.arg(v)) % (2 * 3.141592653589793))
    return {"roots": [_form(sp.simplify(sp.expand_complex(r))) for r in ordered], "count": len(ordered)}


@operation("high", "Complex numbers", "roots_of_unity(6)")
def roots_of_unity(n):
    """
    The n-th roots of unity: the n complex numbers whose n-th power is 1,
    equally spaced around the unit circle (e^(2πik/n), k = 0..n−1).

    Inputs:
        n (int): 1 to 100.

    Returns:
        dict: {"roots": [{"value", "decimal", "angle_degrees"}, ...], "sum": "0"}
    """
    sp = sympy()
    integer(n, "n", 1, 100)
    roots = []
    for k in range(n):
        angle = 2 * sp.pi * k / n
        z = sp.simplify(sp.cos(angle) + sp.I * sp.sin(angle))
        roots.append({**_form(z), "angle_degrees": str(sp.Rational(360 * k, n))})
    return {"roots": roots, "sum": "0" if n > 1 else "1"}
