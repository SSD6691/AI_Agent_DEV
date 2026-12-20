"""
toolbox/maths/basic.py

The ORIGINAL calculator functions (moved here unchanged from calculator.py
when the maths package was created), so existing code keeps working:

    Arithmetic        add, subtract, multiply, divide, floor_divide, modulus,
                      power, square_root, nth_root, absolute, percentage, round_number
    Number theory     factorial, gcd, lcm, is_prime, prime_factors, solve_quadratic
    Logarithms        exp, ln, log10, log
    Trigonometry      sin, cos, tan, asin, acos, atan, atan2, sinh, cosh, tanh,
                      degrees_to_radians, radians_to_degrees
    Statistics        mean, median, mode, variance, standard_deviation, min_max_range
    Calculus          derivative, integral (numeric)
    Fourier           fourier_transform, inverse_fourier_transform, dominant_frequency
    Evaluator         evaluate("2 * sin(pi/6) + sqrt(16)") - fast, numeric, safe

These work with plain floats (fast). The newer modules in this package use
SymPy where exact/symbolic answers are needed.

Every function is registered at the bottom of this file so it appears in
calculator.list_operations() and can be called with calculator.compute().
All functions return JSON-friendly values and raise ToolboxError on bad input.
"""

import ast
import cmath
import math
import operator
import statistics

from ..errors import ToolboxError
from ._core import (safe as _safe, number as _number, integer as _integer,
                    number_list as _number_list, clean as _clean,
                    complex_to_dict as _complex_to_dict, prepare_text, register)


MAX_FACTORIAL = 1000          # largest n accepted by factorial()
MAX_PRIME_CHECK = 10 ** 12    # largest n accepted by is_prime() / prime_factors()
MAX_EXPONENT = 10_000         # largest exponent allowed inside evaluate()
MAX_EXPRESSION_LENGTH = 500   # longest formula accepted by evaluate()
_PRECISION = 12               # decimal places used to tidy floating-point results


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _angle_in(x, degrees):
    """
    Convert an input angle to radians if it was given in degrees.

    Inputs:
        x (int | float): The angle.
        degrees (bool):  True if x is in degrees.

    Returns:
        float: The angle in radians.
    """
    return math.radians(x) if degrees else x


def _angle_out(x, degrees):
    """
    Convert a result angle from radians to degrees if requested.

    Inputs:
        x (float):      The angle in radians.
        degrees (bool): True to return degrees.

    Returns:
        float: The angle in degrees or radians, tidied with _clean().
    """
    return _clean(math.degrees(x) if degrees else x)


# ---------------------------------------------------------------------------
# a) Basic arithmetic
# ---------------------------------------------------------------------------

@_safe
def add(a, b):
    """
    Add two numbers.

    Inputs:
        a (int | float): First number.
        b (int | float): Second number.

    Returns:
        int | float: a + b
    """
    return _clean(_number(a, "a") + _number(b, "b"))


@_safe
def subtract(a, b):
    """
    Subtract one number from another.

    Inputs:
        a (int | float): Number to subtract from.
        b (int | float): Number to subtract.

    Returns:
        int | float: a - b
    """
    return _clean(_number(a, "a") - _number(b, "b"))


@_safe
def multiply(a, b):
    """
    Multiply two numbers.

    Inputs:
        a (int | float): First number.
        b (int | float): Second number.

    Returns:
        int | float: a * b
    """
    return _clean(_number(a, "a") * _number(b, "b"))


@_safe
def divide(a, b):
    """
    Divide one number by another.

    Inputs:
        a (int | float): Dividend (number being divided).
        b (int | float): Divisor (must not be zero).

    Returns:
        float: a / b

    Raises:
        ToolboxError: If b is zero.
    """
    if _number(b, "b") == 0:
        raise ToolboxError("Cannot divide by zero.")
    return _clean(_number(a, "a") / b)


@_safe
def floor_divide(a, b):
    """
    Divide and round down to the nearest whole number.

    Inputs:
        a (int | float): Dividend.
        b (int | float): Divisor (must not be zero).

    Returns:
        int | float: a // b, e.g. floor_divide(7, 2) == 3

    Raises:
        ToolboxError: If b is zero.
    """
    if _number(b, "b") == 0:
        raise ToolboxError("Cannot divide by zero.")
    return _number(a, "a") // b


@_safe
def modulus(a, b):
    """
    Remainder after dividing a by b.

    Inputs:
        a (int | float): Dividend.
        b (int | float): Divisor (must not be zero).

    Returns:
        int | float: a % b, e.g. modulus(7, 3) == 1

    Raises:
        ToolboxError: If b is zero.
    """
    if _number(b, "b") == 0:
        raise ToolboxError("Cannot take the remainder of division by zero.")
    return _clean(_number(a, "a") % b)


@_safe
def power(base, exponent):
    """
    Raise a number to a power.

    Inputs:
        base (int | float):     The base.
        exponent (int | float): The power to raise it to.

    Returns:
        int | float: base ** exponent

    Raises:
        ToolboxError: If the result is too large, zero is raised to a negative
                      power, or a negative base is raised to a fractional power.
    """
    _number(base, "base")
    _number(exponent, "exponent")
    if base == 0 and exponent < 0:
        raise ToolboxError("Zero cannot be raised to a negative power.")
    if base < 0 and not float(exponent).is_integer():
        raise ToolboxError("A negative number cannot be raised to a fractional power (result is complex).")
    if abs(exponent) > MAX_EXPONENT and abs(base) > 1:
        raise ToolboxError("The result is too large to calculate.")
    return _clean(base ** exponent)


@_safe
def square_root(x, allow_complex=False):
    """
    Square root of a number.

    Inputs:
        x (int | float):      The number.
        allow_complex (bool): If True, negative numbers return a complex result
                              instead of an error. Default False.

    Returns:
        float | dict: The square root, or {"real": ..., "imag": ...} for a
                      negative x when allow_complex is True.

    Raises:
        ToolboxError: If x is negative and allow_complex is False.
    """
    if _number(x, "x") < 0:
        if allow_complex:
            return _complex_to_dict(cmath.sqrt(x))
        raise ToolboxError("Cannot take the square root of a negative number (use allow_complex=True).")
    return _clean(math.sqrt(x))


@_safe
def nth_root(x, n):
    """
    The n-th root of a number, e.g. nth_root(27, 3) == 3.

    Inputs:
        x (int | float): The number.
        n (int):         Which root to take (must not be zero).

    Returns:
        float: The real n-th root of x. Negative x is allowed for odd n.

    Raises:
        ToolboxError: If n is zero, or x is negative and n is even.
    """
    _number(x, "x")
    _integer(n, "n")
    if n == 0:
        raise ToolboxError("The 0th root is undefined.")
    if x < 0:
        if n % 2 == 0:
            raise ToolboxError("An even root of a negative number is not a real number.")
        return _clean(-(abs(x) ** (1 / n)))
    if x == 0 and n < 0:
        raise ToolboxError("Cannot take a negative root of zero.")
    return _clean(x ** (1 / n))


@_safe
def absolute(x):
    """
    Absolute value (distance from zero).

    Inputs:
        x (int | float): The number.

    Returns:
        int | float: |x|, e.g. absolute(-5) == 5
    """
    return abs(_number(x, "x"))


@_safe
def percentage(part, whole):
    """
    What percentage `part` is of `whole`.

    Inputs:
        part (int | float):  The part.
        whole (int | float): The whole (must not be zero).

    Returns:
        float: (part / whole) * 100, e.g. percentage(25, 200) == 12.5

    Raises:
        ToolboxError: If whole is zero.
    """
    if _number(whole, "whole") == 0:
        raise ToolboxError("'whole' cannot be zero when calculating a percentage.")
    return _clean(_number(part, "part") / whole * 100)


@_safe
def round_number(x, digits=2):
    """
    Round a number to a given number of decimal places.

    Inputs:
        x (int | float): The number.
        digits (int):    Decimal places to keep (0 to 15). Default 2.

    Returns:
        int | float: The rounded number.

    Raises:
        ToolboxError: If digits is not a whole number from 0 to 15.
    """
    _number(x, "x")
    _integer(digits, "digits")
    if not 0 <= digits <= 15:
        raise ToolboxError("'digits' must be between 0 and 15.")
    return round(x, digits)


# ---------------------------------------------------------------------------
# b) Number theory and algebra
# ---------------------------------------------------------------------------

@_safe
def factorial(n):
    """
    Factorial of a whole number: n! = 1 x 2 x ... x n.

    Inputs:
        n (int): A whole number from 0 to 1000.

    Returns:
        int: n!, e.g. factorial(5) == 120

    Raises:
        ToolboxError: If n is negative, not whole, or larger than 1000.
    """
    _integer(n, "n")
    if n < 0:
        raise ToolboxError("Factorial is only defined for non-negative whole numbers.")
    if n > MAX_FACTORIAL:
        raise ToolboxError(f"Factorial is limited to n <= {MAX_FACTORIAL}.")
    return math.factorial(n)


@_safe
def gcd(*numbers):
    """
    Greatest common divisor of two or more whole numbers.

    Inputs:
        *numbers (int): Two or more whole numbers, e.g. gcd(12, 18, 24).

    Returns:
        int: The largest number that divides all of them, e.g. 6.

    Raises:
        ToolboxError: If fewer than two numbers are given or any is not whole.
    """
    if len(numbers) < 2:
        raise ToolboxError("gcd needs at least two whole numbers.")
    for index, n in enumerate(numbers):
        _integer(n, f"numbers[{index}]")
    return math.gcd(*numbers)


@_safe
def lcm(*numbers):
    """
    Least common multiple of two or more whole numbers.

    Inputs:
        *numbers (int): Two or more whole numbers, e.g. lcm(4, 6).

    Returns:
        int: The smallest positive number all of them divide into, e.g. 12.

    Raises:
        ToolboxError: If fewer than two numbers are given or any is not whole.
    """
    if len(numbers) < 2:
        raise ToolboxError("lcm needs at least two whole numbers.")
    for index, n in enumerate(numbers):
        _integer(n, f"numbers[{index}]")
    return math.lcm(*numbers)


@_safe
def is_prime(n):
    """
    Check whether a whole number is prime.

    Inputs:
        n (int): The number to check (up to 10**12).

    Returns:
        bool: True if n is prime, otherwise False.

    Raises:
        ToolboxError: If n is not a whole number or is larger than 10**12.
    """
    _integer(n, "n")
    if n > MAX_PRIME_CHECK:
        raise ToolboxError(f"is_prime is limited to n <= {MAX_PRIME_CHECK:,}.")
    if n < 2:
        return False
    if n < 4:
        return True
    if n % 2 == 0 or n % 3 == 0:
        return False
    # Every prime above 3 has the form 6k - 1 or 6k + 1
    i = 5
    while i * i <= n:
        if n % i == 0 or n % (i + 2) == 0:
            return False
        i += 6
    return True


@_safe
def prime_factors(n):
    """
    Break a whole number into its prime factors.

    Inputs:
        n (int): A whole number from 2 to 10**12.

    Returns:
        list[int]: The prime factors in ascending order, with repeats,
                   e.g. prime_factors(360) == [2, 2, 2, 3, 3, 5].

    Raises:
        ToolboxError: If n is not a whole number from 2 to 10**12.
    """
    _integer(n, "n")
    if not 2 <= n <= MAX_PRIME_CHECK:
        raise ToolboxError(f"prime_factors needs a whole number from 2 to {MAX_PRIME_CHECK:,}.")
    factors = []
    divisor = 2
    while divisor * divisor <= n:
        while n % divisor == 0:
            factors.append(divisor)
            n //= divisor
        divisor += 1 if divisor == 2 else 2
    if n > 1:
        factors.append(n)
    return factors


@_safe
def solve_quadratic(a, b, c):
    """
    Solve the quadratic equation a*x**2 + b*x + c = 0.

    Inputs:
        a (int | float): Coefficient of x**2 (must not be zero).
        b (int | float): Coefficient of x.
        c (int | float): Constant term.

    Returns:
        dict: {
            "discriminant": float  - b**2 - 4ac,
            "root_type": str       - "two real roots", "one repeated real root"
                                     or "two complex roots",
            "roots": list          - floats for real roots, or
                                     {"real": ..., "imag": ...} dicts for complex roots
        }

    Raises:
        ToolboxError: If a is zero (the equation is not quadratic).
    """
    _number(a, "a")
    _number(b, "b")
    _number(c, "c")
    if a == 0:
        raise ToolboxError("'a' cannot be zero; the equation would not be quadratic.")

    discriminant = b * b - 4 * a * c
    if discriminant > 0:
        root = math.sqrt(discriminant)
        roots = [_clean((-b + root) / (2 * a)), _clean((-b - root) / (2 * a))]
        root_type = "two real roots"
    elif discriminant == 0:
        roots = [_clean(-b / (2 * a))]
        root_type = "one repeated real root"
    else:
        root = cmath.sqrt(discriminant)
        roots = [_complex_to_dict((-b + root) / (2 * a)), _complex_to_dict((-b - root) / (2 * a))]
        root_type = "two complex roots"

    return {"discriminant": _clean(discriminant), "root_type": root_type, "roots": roots}


# ---------------------------------------------------------------------------
# c) Exponents and logarithms
# ---------------------------------------------------------------------------

@_safe
def exp(x):
    """
    e raised to the power x.

    Inputs:
        x (int | float): The exponent.

    Returns:
        float: e ** x, e.g. exp(1) == 2.718281828459

    Raises:
        ToolboxError: If the result is too large.
    """
    return _clean(math.exp(_number(x, "x")))


@_safe
def ln(x):
    """
    Natural logarithm (base e).

    Inputs:
        x (int | float): A positive number.

    Returns:
        float: ln(x)

    Raises:
        ToolboxError: If x is zero or negative.
    """
    if _number(x, "x") <= 0:
        raise ToolboxError("Logarithms are only defined for positive numbers.")
    return _clean(math.log(x))


@_safe
def log10(x):
    """
    Base-10 logarithm.

    Inputs:
        x (int | float): A positive number.

    Returns:
        float: log10(x), e.g. log10(1000) == 3.0

    Raises:
        ToolboxError: If x is zero or negative.
    """
    if _number(x, "x") <= 0:
        raise ToolboxError("Logarithms are only defined for positive numbers.")
    return _clean(math.log10(x))


@_safe
def log(x, base):
    """
    Logarithm of x in any base.

    Inputs:
        x (int | float):    A positive number.
        base (int | float): A positive base other than 1, e.g. 2.

    Returns:
        float: log_base(x), e.g. log(8, 2) == 3.0

    Raises:
        ToolboxError: If x is not positive, or base is not positive or equals 1.
    """
    if _number(x, "x") <= 0:
        raise ToolboxError("Logarithms are only defined for positive numbers.")
    if _number(base, "base") <= 0 or base == 1:
        raise ToolboxError("The base of a logarithm must be positive and not equal to 1.")
    return _clean(math.log(x, base))


# ---------------------------------------------------------------------------
# d) Trigonometry
# ---------------------------------------------------------------------------

@_safe
def sin(x, degrees=False):
    """
    Sine of an angle.

    Inputs:
        x (int | float): The angle.
        degrees (bool):  True if x is in degrees, False (default) for radians.

    Returns:
        float: sin(x), e.g. sin(30, degrees=True) == 0.5
    """
    return _clean(math.sin(_angle_in(_number(x, "x"), degrees)))


@_safe
def cos(x, degrees=False):
    """
    Cosine of an angle.

    Inputs:
        x (int | float): The angle.
        degrees (bool):  True if x is in degrees, False (default) for radians.

    Returns:
        float: cos(x), e.g. cos(60, degrees=True) == 0.5
    """
    return _clean(math.cos(_angle_in(_number(x, "x"), degrees)))


@_safe
def tan(x, degrees=False):
    """
    Tangent of an angle.

    Inputs:
        x (int | float): The angle.
        degrees (bool):  True if x is in degrees, False (default) for radians.

    Returns:
        float: tan(x), e.g. tan(45, degrees=True) == 1.0

    Raises:
        ToolboxError: If tan is undefined at x (e.g. 90 or 270 degrees).
    """
    angle = _angle_in(_number(x, "x"), degrees)
    if abs(math.cos(angle)) < 1e-12:
        raise ToolboxError("tan is undefined at this angle (90 degrees + any multiple of 180).")
    return _clean(math.tan(angle))


@_safe
def asin(x, degrees=False):
    """
    Inverse sine (arcsine).

    Inputs:
        x (int | float): A value from -1 to 1.
        degrees (bool):  True to return the angle in degrees. Default radians.

    Returns:
        float: The angle whose sine is x, e.g. asin(0.5, degrees=True) == 30.0

    Raises:
        ToolboxError: If x is outside -1 to 1.
    """
    if not -1 <= _number(x, "x") <= 1:
        raise ToolboxError("asin is only defined for values from -1 to 1.")
    return _angle_out(math.asin(x), degrees)


@_safe
def acos(x, degrees=False):
    """
    Inverse cosine (arccosine).

    Inputs:
        x (int | float): A value from -1 to 1.
        degrees (bool):  True to return the angle in degrees. Default radians.

    Returns:
        float: The angle whose cosine is x, e.g. acos(0.5, degrees=True) == 60.0

    Raises:
        ToolboxError: If x is outside -1 to 1.
    """
    if not -1 <= _number(x, "x") <= 1:
        raise ToolboxError("acos is only defined for values from -1 to 1.")
    return _angle_out(math.acos(x), degrees)


@_safe
def atan(x, degrees=False):
    """
    Inverse tangent (arctangent).

    Inputs:
        x (int | float): Any number.
        degrees (bool):  True to return the angle in degrees. Default radians.

    Returns:
        float: The angle whose tangent is x, e.g. atan(1, degrees=True) == 45.0
    """
    return _angle_out(math.atan(_number(x, "x")), degrees)


@_safe
def atan2(y, x, degrees=False):
    """
    Angle of the point (x, y) from the positive x-axis, using the signs of
    both inputs to pick the correct quadrant.

    Inputs:
        y (int | float): y-coordinate.
        x (int | float): x-coordinate.
        degrees (bool):  True to return degrees. Default radians.

    Returns:
        float: The angle from -pi to pi (or -180 to 180 degrees),
               e.g. atan2(1, -1, degrees=True) == 135.0
    """
    return _angle_out(math.atan2(_number(y, "y"), _number(x, "x")), degrees)


@_safe
def sinh(x):
    """
    Hyperbolic sine.

    Inputs:
        x (int | float): Any number.

    Returns:
        float: sinh(x)
    """
    return _clean(math.sinh(_number(x, "x")))


@_safe
def cosh(x):
    """
    Hyperbolic cosine.

    Inputs:
        x (int | float): Any number.

    Returns:
        float: cosh(x)
    """
    return _clean(math.cosh(_number(x, "x")))


@_safe
def tanh(x):
    """
    Hyperbolic tangent.

    Inputs:
        x (int | float): Any number.

    Returns:
        float: tanh(x), always between -1 and 1.
    """
    return _clean(math.tanh(_number(x, "x")))


@_safe
def degrees_to_radians(x):
    """
    Convert an angle from degrees to radians.

    Inputs:
        x (int | float): Angle in degrees.

    Returns:
        float: Angle in radians, e.g. degrees_to_radians(180) == 3.14159265359
    """
    return _clean(math.radians(_number(x, "x")))


@_safe
def radians_to_degrees(x):
    """
    Convert an angle from radians to degrees.

    Inputs:
        x (int | float): Angle in radians.

    Returns:
        float: Angle in degrees, e.g. radians_to_degrees(math.pi) == 180.0
    """
    return _clean(math.degrees(_number(x, "x")))


# ---------------------------------------------------------------------------
# e) Statistics
# ---------------------------------------------------------------------------

@_safe
def mean(values):
    """
    Arithmetic mean (average).

    Inputs:
        values (list[int | float]): At least one number.

    Returns:
        float: The sum divided by the count.
    """
    return _clean(float(statistics.fmean(_number_list(values))))


@_safe
def median(values):
    """
    Median (middle value when sorted).

    Inputs:
        values (list[int | float]): At least one number.

    Returns:
        int | float: The middle value, or the average of the two middle
                     values if there is an even count.
    """
    return _clean(statistics.median(_number_list(values)))


@_safe
def mode(values):
    """
    Mode (most common value or values).

    Inputs:
        values (list[int | float]): At least one number.

    Returns:
        list[int | float]: All values that appear most often, in order of
                           first appearance, e.g. mode([1, 2, 2, 3, 3]) == [2, 3].
    """
    return statistics.multimode(_number_list(values))


@_safe
def variance(values, sample=True):
    """
    Variance (how spread out the values are).

    Inputs:
        values (list[int | float]): The numbers (at least 2 for sample variance).
        sample (bool): True (default) for sample variance (divides by n - 1),
                       False for population variance (divides by n).

    Returns:
        float: The variance.

    Raises:
        ToolboxError: If there are too few values.
    """
    if sample:
        return _clean(float(statistics.variance(_number_list(values, minimum=2))))
    return _clean(float(statistics.pvariance(_number_list(values))))


@_safe
def standard_deviation(values, sample=True):
    """
    Standard deviation (square root of the variance).

    Inputs:
        values (list[int | float]): The numbers (at least 2 for sample).
        sample (bool): True (default) for sample, False for population.

    Returns:
        float: The standard deviation.

    Raises:
        ToolboxError: If there are too few values.
    """
    if sample:
        return _clean(float(statistics.stdev(_number_list(values, minimum=2))))
    return _clean(float(statistics.pstdev(_number_list(values))))


@_safe
def min_max_range(values):
    """
    Smallest value, largest value and the range between them.

    Inputs:
        values (list[int | float]): At least one number.

    Returns:
        dict: {"min": number, "max": number, "range": number}
    """
    numbers = _number_list(values)
    low, high = min(numbers), max(numbers)
    return {"min": low, "max": high, "range": _clean(high - low)}


# ---------------------------------------------------------------------------
# h) Safe formula evaluator (used by the calculus functions below)
# ---------------------------------------------------------------------------

def _safe_power(base, exponent):
    """
    Power operation for evaluate(), refusing exponents that would freeze
    the program or produce an enormous number.

    Inputs:
        base (int | float):     The base.
        exponent (int | float): The exponent.

    Returns:
        int | float: base ** exponent

    Raises:
        ToolboxError: If the exponent is too large or the result is complex.
    """
    if abs(exponent) > MAX_EXPONENT and abs(base) > 1:
        raise ToolboxError("The result is too large to calculate.")
    result = base ** exponent
    if isinstance(result, complex):
        raise ToolboxError("A negative number cannot be raised to a fractional power (result is complex).")
    return result


def _checked_log(x, base=None):
    """
    Logarithm for evaluate(): log(x) is natural log, log(x, base) any base.

    Inputs:
        x (int | float):           A positive number.
        base (int | float | None): Optional base.

    Returns:
        float: The logarithm.
    """
    return ln(x) if base is None else log(x, base)


# Operators allowed in evaluate()
_BINARY_OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: _safe_power,
}
_UNARY_OPERATORS = {ast.UAdd: operator.pos, ast.USub: operator.neg}

# Functions allowed in evaluate() (angles in radians)
_FUNCTIONS = {
    "sin": math.sin, "cos": math.cos, "tan": tan,
    "asin": asin, "acos": acos, "atan": math.atan, "atan2": math.atan2,
    "sinh": math.sinh, "cosh": math.cosh, "tanh": math.tanh,
    "sqrt": square_root, "cbrt": lambda x: nth_root(x, 3), "root": nth_root,
    "exp": math.exp, "ln": ln, "log": _checked_log, "log10": log10, "log2": lambda x: log(x, 2),
    "abs": abs, "factorial": factorial, "floor": math.floor, "ceil": math.ceil,
    "round": round, "radians": math.radians, "degrees": math.degrees,
    "min": min, "max": max,
}

# Constants allowed in evaluate()
_CONSTANTS = {"pi": math.pi, "e": math.e, "tau": math.tau}


def _evaluate_node(node, variables):
    """
    Recursively calculate one node of a parsed formula, allowing only safe
    operations.

    Inputs:
        node (ast.AST):        A node from ast.parse(..., mode="eval").
        variables (dict):      Extra names allowed in the formula, e.g. {"x": 2.0}.

    Returns:
        int | float: The value of this part of the formula.

    Raises:
        ToolboxError: If the node uses anything that is not allowed.
    """
    if isinstance(node, ast.Expression):
        return _evaluate_node(node.body, variables)

    if isinstance(node, ast.Constant):
        if isinstance(node.value, bool) or not isinstance(node.value, (int, float)):
            raise ToolboxError(f"Only numbers are allowed in formulas, found {node.value!r}.")
        return node.value

    if isinstance(node, ast.Name):
        if node.id in variables:
            return variables[node.id]
        if node.id in _CONSTANTS:
            return _CONSTANTS[node.id]
        raise ToolboxError(f"Unknown name '{node.id}' in formula.")

    if isinstance(node, ast.BinOp) and type(node.op) in _BINARY_OPERATORS:
        left = _evaluate_node(node.left, variables)
        right = _evaluate_node(node.right, variables)
        return _BINARY_OPERATORS[type(node.op)](left, right)

    if isinstance(node, ast.UnaryOp) and type(node.op) in _UNARY_OPERATORS:
        return _UNARY_OPERATORS[type(node.op)](_evaluate_node(node.operand, variables))

    if isinstance(node, ast.Call):
        if not isinstance(node.func, ast.Name) or node.func.id not in _FUNCTIONS:
            name = getattr(node.func, "id", "this function")
            raise ToolboxError(f"Function '{name}' is not allowed. Allowed: {', '.join(sorted(_FUNCTIONS))}.")
        if node.keywords:
            raise ToolboxError("Keyword arguments are not allowed in formulas.")
        arguments = [_evaluate_node(arg, variables) for arg in node.args]
        return _FUNCTIONS[node.func.id](*arguments)

    raise ToolboxError(f"'{type(node).__name__}' is not allowed in formulas.")


@_safe
def evaluate(expression, variables=None):
    """
    Safely calculate a maths formula written as text.

    Supports numbers, + - * / // % ** (power), brackets, the constants
    pi, e, tau, and these functions (angles in radians):
    sin cos tan asin acos atan atan2 sinh cosh tanh sqrt cbrt root exp ln
    log log10 log2 abs factorial floor ceil round radians degrees min max.
    "^" is accepted as a power sign too (2^3 == 8).

    Inputs:
        expression (str):  The formula, e.g. "2 * sin(pi / 6) + sqrt(16)".
        variables (dict | None): Optional values for names used in the
                           formula, e.g. {"x": 3} for "x**2 + 1".

    Returns:
        int | float: The result, e.g. 5.0 for the example above.

    Raises:
        ToolboxError: If the formula is empty, too long, has a syntax error,
                      or uses anything that is not allowed.
    """
    if not isinstance(expression, str) or not expression.strip():
        raise ToolboxError("The formula must be non-empty text, e.g. '2 + 3 * 4'.")
    if len(expression) > MAX_EXPRESSION_LENGTH:
        raise ToolboxError(f"The formula is too long (max {MAX_EXPRESSION_LENGTH} characters).")

    variables = variables or {}
    if not isinstance(variables, dict):
        raise ToolboxError("'variables' must be a dict such as {'x': 2}.")
    for name, value in variables.items():
        if not isinstance(name, str) or not name.isidentifier():
            raise ToolboxError(f"Invalid variable name {name!r}.")
        _number(value, name)

    try:
        tree = ast.parse(prepare_text(expression), mode="eval")   # same notation as the symbolic parser
    except SyntaxError:
        raise ToolboxError(f"The formula '{expression}' is not valid. Check brackets and operators.")

    result = _evaluate_node(tree, variables)
    if isinstance(result, complex):
        return _complex_to_dict(result)
    return _clean(result)


# ---------------------------------------------------------------------------
# f) Calculus (numeric)
# ---------------------------------------------------------------------------

@_safe
def derivative(expression, x, variable="x", step=1e-5):
    """
    Numerically estimate the derivative (slope) of a function at a point,
    using the central difference formula (f(x+h) - f(x-h)) / 2h.

    Inputs:
        expression (str):  The function as text, e.g. "x**2 + sin(x)".
        x (int | float):   The point at which to find the slope.
        variable (str):    Name of the variable in the expression. Default "x".
        step (float):      Small step size h. Default 1e-5.

    Returns:
        float: The approximate derivative, e.g. derivative("x**2", 3) == 6.0

    Raises:
        ToolboxError: If the expression is invalid or cannot be evaluated near x.
    """
    _number(x, "x")
    if _number(step, "step") <= 0:
        raise ToolboxError("'step' must be a small positive number.")
    ahead = evaluate(expression, {variable: x + step})
    behind = evaluate(expression, {variable: x - step})
    if isinstance(ahead, dict) or isinstance(behind, dict):
        raise ToolboxError("The function is not real-valued near this point.")
    return round((ahead - behind) / (2 * step), 6)


@_safe
def integral(expression, a, b, variable="x", intervals=1000):
    """
    Numerically estimate the definite integral (area under the curve) of a
    function from a to b, using Simpson's rule.

    Inputs:
        expression (str):  The function as text, e.g. "x**2".
        a (int | float):   Lower limit.
        b (int | float):   Upper limit.
        variable (str):    Name of the variable in the expression. Default "x".
        intervals (int):   Number of slices (even, 2 to 100000). More slices
                           means more accuracy. Default 1000.

    Returns:
        float: The approximate integral, e.g. integral("x**2", 0, 3) == 9.0

    Raises:
        ToolboxError: If the inputs are invalid or the function cannot be
                      evaluated somewhere between a and b.
    """
    _number(a, "a")
    _number(b, "b")
    _integer(intervals, "intervals")
    if not 2 <= intervals <= 100_000:
        raise ToolboxError("'intervals' must be between 2 and 100000.")
    if intervals % 2:
        intervals += 1  # Simpson's rule needs an even number of slices

    width = (b - a) / intervals
    total = 0.0
    for i in range(intervals + 1):
        value = evaluate(expression, {variable: a + i * width})
        if isinstance(value, dict):
            raise ToolboxError("The function is not real-valued over this range.")
        weight = 1 if i in (0, intervals) else (4 if i % 2 else 2)
        total += weight * value
    return round(total * width / 3, 6)


# ---------------------------------------------------------------------------
# g) Fourier transform (NumPy)
# ---------------------------------------------------------------------------

def _numpy():
    """
    Import NumPy only when a Fourier function is used, so the rest of the
    calculator works even if NumPy is not installed.

    Inputs:
        None.

    Returns:
        module: The numpy module.

    Raises:
        ToolboxError: If NumPy is not installed.
    """
    try:
        import numpy
        return numpy
    except ImportError:
        raise ToolboxError("Fourier functions need NumPy. Install it with: pip install numpy")


@_safe
def fourier_transform(signal, sample_rate=None):
    """
    Discrete Fourier transform of a signal: breaks it into the frequencies
    it is made of.

    Inputs:
        signal (list[int | float]):  Evenly spaced samples (at least 2).
        sample_rate (float | None):  Samples per second. If given, each result
                                     includes its real frequency in Hz.

    Returns:
        list[dict]: One dict per frequency bin, in NumPy's standard order:
            {
                "index": int        - bin number,
                "frequency": float  - frequency in Hz (only if sample_rate given),
                "real": float       - real part of the complex value,
                "imag": float       - imaginary part,
                "magnitude": float  - strength of this frequency,
                "phase": float      - phase angle in radians
            }

    Raises:
        ToolboxError: If the signal is too short, contains non-numbers, or
                      sample_rate is not positive.
    """
    np = _numpy()
    samples = _number_list(signal, "signal", minimum=2)
    if sample_rate is not None and _number(sample_rate, "sample_rate") <= 0:
        raise ToolboxError("'sample_rate' must be a positive number.")

    spectrum = np.fft.fft(samples)
    frequencies = np.fft.fftfreq(len(samples), d=1 / sample_rate) if sample_rate else None

    results = []
    for index, value in enumerate(spectrum):
        entry = {"index": index}
        if frequencies is not None:
            entry["frequency"] = _clean(float(frequencies[index]))
        entry.update(_complex_to_dict(complex(value)))
        entry["magnitude"] = _clean(float(abs(value)))
        entry["phase"] = _clean(float(np.angle(value)))
        results.append(entry)
    return results


@_safe
def inverse_fourier_transform(spectrum):
    """
    Inverse discrete Fourier transform: rebuilds the original signal from
    its frequencies.

    Inputs:
        spectrum (list): The output of fourier_transform() (dicts with
                         "real" and "imag"), or a list of plain numbers.

    Returns:
        list[float] | list[dict]: The rebuilt signal. Plain floats if the
                                  result is real (the usual case), otherwise
                                  {"real": ..., "imag": ...} dicts.

    Raises:
        ToolboxError: If the spectrum is empty or has the wrong format.
    """
    np = _numpy()
    if not isinstance(spectrum, (list, tuple)) or len(spectrum) < 1:
        raise ToolboxError("'spectrum' must be a non-empty list.")

    values = []
    for index, item in enumerate(spectrum):
        if isinstance(item, dict):
            if "real" not in item or "imag" not in item:
                raise ToolboxError(f"spectrum[{index}] must have 'real' and 'imag' keys.")
            values.append(complex(_number(item["real"], "real"), _number(item["imag"], "imag")))
        else:
            values.append(complex(_number(item, f"spectrum[{index}]")))

    signal = np.fft.ifft(values)
    if np.allclose(signal.imag, 0, atol=1e-9):
        return [_clean(float(v)) for v in signal.real]
    return [_complex_to_dict(complex(v)) for v in signal]


@_safe
def dominant_frequency(signal, sample_rate):
    """
    Find the strongest frequency in a real signal (ignoring the constant
    0 Hz offset).

    Inputs:
        signal (list[int | float]): Evenly spaced samples (at least 4).
        sample_rate (float):        Samples per second.

    Returns:
        dict: {
            "frequency": float  - the strongest frequency in Hz,
            "magnitude": float  - its strength,
            "amplitude": float  - estimated peak height of that wave
        }

    Raises:
        ToolboxError: If the signal is too short or sample_rate is not positive.
    """
    np = _numpy()
    samples = _number_list(signal, "signal", minimum=4)
    if _number(sample_rate, "sample_rate") <= 0:
        raise ToolboxError("'sample_rate' must be a positive number.")

    spectrum = np.abs(np.fft.rfft(samples))
    frequencies = np.fft.rfftfreq(len(samples), d=1 / sample_rate)
    peak = int(np.argmax(spectrum[1:]) + 1)  # skip the 0 Hz bin
    return {
        "frequency": _clean(float(frequencies[peak])),
        "magnitude": _clean(float(spectrum[peak])),
        "amplitude": round(float(2 * spectrum[peak] / len(samples)), 6),
    }


# ---------------------------------------------------------------------------
# Registration: make every function above a listed, callable operation
# ---------------------------------------------------------------------------

def _register_all():
    """
    Register this module's functions in the operation registry with their
    syllabus level and topic.

    Inputs:
        None.

    Returns:
        None.
    """
    groups = [
        ("general", "Formula evaluator", [evaluate]),
        ("primary", "Operations", [add, subtract, multiply, divide, floor_divide, modulus,
                                   absolute, round_number]),
        ("primary", "Fractions, decimals and percentages", [percentage]),
        ("primary", "Factors, multiples and primes", [gcd, lcm, is_prime, prime_factors]),
        ("middle", "Exponents and roots", [power, square_root, nth_root]),
        ("middle", "Statistics", [mean, median, mode, min_max_range]),
        ("high", "Permutations and combinations", [factorial]),
        ("high", "Quadratic equations", [solve_quadratic]),
        ("high", "Logarithms", [exp, ln, log10, log]),
        ("high", "Trigonometry", [sin, cos, tan, asin, acos, atan, atan2, sinh, cosh, tanh,
                                  degrees_to_radians, radians_to_degrees]),
        ("high", "Statistics: variance and standard deviation", [variance, standard_deviation]),
        ("high", "Calculus (numeric)", [derivative, integral]),
        ("advanced", "Fourier analysis", [fourier_transform, inverse_fourier_transform,
                                          dominant_frequency]),
    ]
    examples = {
        "evaluate": "evaluate('2 * sin(radians(30)) + sqrt(16)')",
        "add": "add(2.5, 4)", "subtract": "subtract(10, 3.5)", "multiply": "multiply(6, 7)",
        "divide": "divide(22, 7)", "floor_divide": "floor_divide(17, 5)", "modulus": "modulus(17, 5)",
        "absolute": "absolute(-12.5)", "round_number": "round_number(3.14159, 2)",
        "percentage": "percentage(45, 60)", "gcd": "gcd(12, 18, 24)", "lcm": "lcm(4, 6, 10)",
        "is_prime": "is_prime(97)", "prime_factors": "prime_factors(360)",
        "power": "power(2, 10)", "square_root": "square_root(144)", "nth_root": "nth_root(27, 3)",
        "mean": "mean([12, 45, 7, 30])", "median": "median([3, 1, 4, 1, 5])", "mode": "mode([1, 2, 2, 3])",
        "min_max_range": "min_max_range([4, 9, 1, 7])", "factorial": "factorial(5)",
        "solve_quadratic": "solve_quadratic(1, -5, 6)", "exp": "exp(1)", "ln": "ln(10)", "log10": "log10(1000)",
        "log": "log(8, 2)", "sin": "sin(30, degrees=True)", "cos": "cos(60, degrees=True)",
        "tan": "tan(45, degrees=True)", "asin": "asin(0.5, degrees=True)", "acos": "acos(0.5, degrees=True)",
        "atan": "atan(1, degrees=True)", "atan2": "atan2(1, 1, degrees=True)", "sinh": "sinh(1)",
        "cosh": "cosh(1)", "tanh": "tanh(0.5)", "degrees_to_radians": "degrees_to_radians(180)",
        "radians_to_degrees": "radians_to_degrees(3.141592653589793)",
        "variance": "variance([2, 4, 4, 4, 5, 5, 7, 9], sample=False)",
        "standard_deviation": "standard_deviation([2, 4, 4, 4, 5, 5, 7, 9], sample=False)",
        "derivative": "derivative('x^3', 2)", "integral": "integral('x^2', 0, 3)",
        "fourier_transform": "fourier_transform([0, 1, 0, -1])",
        "inverse_fourier_transform": "inverse_fourier_transform([0, {'real': 0, 'imag': -2}, 0, {'real': 0, 'imag': 2}])",
        "dominant_frequency": "dominant_frequency([0, 1, 0, -1, 0, 1, 0, -1], 8)",
    }
    for level, topic, functions in groups:
        for func in functions:
            register(func, level, topic, examples.get(func.__name__))


_register_all()
