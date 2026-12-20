"""
toolbox/maths/arithmetic.py

Primary and middle school number work:

    Numbers      place_value, expanded_form, number_to_words, compare_numbers,
                 sort_numbers, is_even, is_odd, to_roman, from_roman
    Operations   times_table, long_division, order_of_operations (BODMAS with steps)
    Rounding     round_to_nearest, round_to_significant
    Exponents    square_root_exact, cube_root_exact, is_perfect_square,
                 is_perfect_cube, to_scientific_notation, from_scientific_notation

Every public function is registered with @operation, so it appears in
calculator.list_operations() and can be called with calculator.compute().
All functions return JSON-friendly values and raise ToolboxError on bad input.
"""

import ast
import math
import operator
from decimal import Decimal

from ..errors import ToolboxError
from ._core import (clean, integer, number, number_list, operation, parse_expression,
                    sympy, text, to_result)


MAX_WORDS_NUMBER = 10 ** 18 - 1   # largest number number_to_words() accepts

PLACE_NAMES = [
    "ones", "tens", "hundreds", "thousands", "ten thousands", "hundred thousands",
    "millions", "ten millions", "hundred millions", "billions", "ten billions",
    "hundred billions", "trillions", "ten trillions", "hundred trillions",
]

_ONES = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine",
         "ten", "eleven", "twelve", "thirteen", "fourteen", "fifteen", "sixteen",
         "seventeen", "eighteen", "nineteen"]
_TENS = ["", "", "twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety"]

_ROMAN = [(1000, "M"), (900, "CM"), (500, "D"), (400, "CD"), (100, "C"), (90, "XC"),
          (50, "L"), (40, "XL"), (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I")]


# ---------------------------------------------------------------------------
# Numbers
# ---------------------------------------------------------------------------

@operation("primary", "Numbers", "place_value(45213)")
def place_value(value):
    """
    Show the place and value of every digit in a whole number.

    Inputs:
        value (int): A whole number (up to 15 digits; the sign is ignored).

    Returns:
        dict: {
            "number": int,
            "digits": list[dict]  - one per digit, from the left:
                                    {"digit": int, "place": str, "value": int}
        }
    """
    integer(value, "value")
    digits = str(abs(value))
    if len(digits) > len(PLACE_NAMES):
        raise ToolboxError(f"place_value supports up to {len(PLACE_NAMES)} digits.")
    result = []
    for position, char in enumerate(digits):
        power = len(digits) - position - 1
        result.append({"digit": int(char), "place": PLACE_NAMES[power], "value": int(char) * 10 ** power})
    return {"number": value, "digits": result}


@operation("primary", "Numbers", "expanded_form(45213)")
def expanded_form(value):
    """
    Write a whole number in expanded form.

    Inputs:
        value (int): A whole number.

    Returns:
        dict: {"number": int, "parts": list[int], "text": "45213 = 40000 + 5000 + 200 + 10 + 3"}
    """
    integer(value, "value")
    sign = -1 if value < 0 else 1
    digits = str(abs(value))
    parts = [sign * int(d) * 10 ** (len(digits) - i - 1) for i, d in enumerate(digits) if d != "0"] or [0]
    return {"number": value, "parts": parts,
            "text": f"{value} = " + " + ".join(str(p) for p in parts).replace("+ -", "- ")}


def _words_below_1000(n):
    """
    Words for a number from 0 to 999 (helper for number_to_words).

    Inputs:
        n (int): 0 to 999.

    Returns:
        str: e.g. "three hundred and forty-two" (empty string for 0).
    """
    parts = []
    if n >= 100:
        parts.append(f"{_ONES[n // 100]} hundred")
        n %= 100
        if n:
            parts.append("and")
    if n >= 20:
        parts.append(_TENS[n // 10] + (f"-{_ONES[n % 10]}" if n % 10 else ""))
    elif n > 0:
        parts.append(_ONES[n])
    return " ".join(parts)


@operation("primary", "Numbers", "number_to_words(1234567, system='indian')")
def number_to_words(value, system="international"):
    """
    Write a whole number in words.

    Inputs:
        value (int):  A whole number up to 999,999,999,999,999,999 (negative allowed).
        system (str): "international" (thousand, million, billion) or
                      "indian" (thousand, lakh, crore). Default "international".

    Returns:
        dict: {"number": int, "system": str, "words": str}
              e.g. 1234567 -> "one million two hundred and thirty-four thousand
              five hundred and sixty-seven" (international) or
              "twelve lakh thirty-four thousand five hundred and sixty-seven" (indian).
    """
    integer(value, "value")
    if abs(value) > MAX_WORDS_NUMBER:
        raise ToolboxError("number_to_words supports numbers up to 18 digits.")
    system = str(system).lower()
    if system not in ("international", "indian"):
        raise ToolboxError("'system' must be 'international' or 'indian'.")

    n = abs(value)
    if n == 0:
        words = "zero"
    elif system == "international":
        names = ["", "thousand", "million", "billion", "trillion", "quadrillion"]
        groups = []
        index = 0
        while n:
            n, chunk = divmod(n, 1000)
            if chunk:
                groups.append(f"{_words_below_1000(chunk)} {names[index]}".strip())
            index += 1
        words = " ".join(reversed(groups))
    else:
        groups = []
        last_three = n % 1000
        n //= 1000
        for name in ("thousand", "lakh", "crore"):
            if name == "crore":
                chunk, n = n, 0
            else:
                n, chunk = divmod(n, 100)
            if chunk:
                chunk_words = number_to_words(chunk, "indian")["words"] if chunk >= 1000 else _words_below_1000(chunk)
                groups.append(f"{chunk_words} {name}")
        words = " ".join(reversed(groups))
        if last_three:
            words = f"{words} {_words_below_1000(last_three)}".strip()
    if value < 0:
        words = "minus " + words
    return {"number": value, "system": system, "words": words}


@operation("primary", "Numbers", "compare_numbers(3.5, 3.45)")
def compare_numbers(a, b):
    """
    Compare two numbers.

    Inputs:
        a (int | float): First number.
        b (int | float): Second number.

    Returns:
        dict: {"symbol": "<" | ">" | "=", "statement": "3.5 > 3.45", "difference": a - b}
    """
    number(a, "a")
    number(b, "b")
    symbol = "<" if a < b else (">" if a > b else "=")
    return {"symbol": symbol, "statement": f"{a} {symbol} {b}", "difference": clean(a - b)}


@operation("primary", "Numbers", "sort_numbers([5, -2, 3.5, 0], descending=True)")
def sort_numbers(values, descending=False):
    """
    Put numbers in ascending or descending order.

    Inputs:
        values (list[int | float]): The numbers.
        descending (bool):          True for largest first. Default False.

    Returns:
        dict: {"order": "ascending" | "descending", "sorted": list, "text": "-2 < 0 < 3.5 < 5"}
    """
    numbers = number_list(values)
    ordered = sorted(numbers, reverse=bool(descending))
    sign = " > " if descending else " < "
    return {"order": "descending" if descending else "ascending", "sorted": ordered,
            "text": sign.join(str(v) for v in ordered)}


@operation("primary", "Numbers", "is_even(14)")
def is_even(value):
    """
    Check whether a whole number is even (divisible by 2).

    Inputs:
        value (int): A whole number.

    Returns:
        bool: True if even.
    """
    return integer(value, "value") % 2 == 0


@operation("primary", "Numbers", "is_odd(7)")
def is_odd(value):
    """
    Check whether a whole number is odd (not divisible by 2).

    Inputs:
        value (int): A whole number.

    Returns:
        bool: True if odd.
    """
    return integer(value, "value") % 2 == 1


@operation("primary", "Numbers", "to_roman(1994)")
def to_roman(value):
    """
    Convert a whole number to Roman numerals.

    Inputs:
        value (int): 1 to 3999.

    Returns:
        str: e.g. "MCMXCIV" for 1994.
    """
    integer(value, "value", 1, 3999)
    result = []
    for amount, letters in _ROMAN:
        count, value = divmod(value, amount)
        result.append(letters * count)
    return "".join(result)


@operation("primary", "Numbers", "from_roman('MCMXCIV')")
def from_roman(numeral):
    """
    Convert Roman numerals to a whole number. Only correctly written
    numerals are accepted (e.g. "IV", not "IIII").

    Inputs:
        numeral (str): Roman numerals, upper or lower case, e.g. "mcmxciv".

    Returns:
        int: The value, e.g. 1994.

    Raises:
        ToolboxError: If the text is not a valid Roman numeral.
    """
    letters = text(numeral, "numeral").upper()
    values = {"I": 1, "V": 5, "X": 10, "L": 50, "C": 100, "D": 500, "M": 1000}
    if any(ch not in values for ch in letters):
        raise ToolboxError(f"'{numeral}' contains characters that are not Roman numerals.")
    total = 0
    for i, ch in enumerate(letters):
        value = values[ch]
        if i + 1 < len(letters) and values[letters[i + 1]] > value:
            total -= value
        else:
            total += value
    if not 1 <= total <= 3999 or to_roman(total) != letters:
        raise ToolboxError(f"'{numeral}' is not a correctly written Roman numeral.")
    return total


# ---------------------------------------------------------------------------
# Operations
# ---------------------------------------------------------------------------

@operation("primary", "Operations", "times_table(7, up_to=12)")
def times_table(value, up_to=12):
    """
    Multiplication table for a number.

    Inputs:
        value (int | float): The number.
        up_to (int):         Last multiplier (1 to 100). Default 12.

    Returns:
        list[str]: e.g. ["7 × 1 = 7", "7 × 2 = 14", ...]
    """
    number(value, "value")
    integer(up_to, "up_to", 1, 100)
    return [f"{value} × {i} = {clean(value * i)}" for i in range(1, up_to + 1)]


@operation("primary", "Operations", "long_division(1234, 7)")
def long_division(dividend, divisor):
    """
    Divide whole numbers using the school long-division method, with steps.

    Inputs:
        dividend (int): The number being divided (zero or more).
        divisor (int):  The number to divide by (greater than zero).

    Returns:
        dict: {
            "quotient": int, "remainder": int,
            "check": "7 × 176 + 2 = 1234",
            "decimal": float          - the exact division as a decimal,
            "steps": list[str]        - one line per digit brought down
        }
    """
    integer(dividend, "dividend", 0)
    integer(divisor, "divisor", 1)
    steps = []
    current = 0
    quotient_digits = []
    for digit in str(dividend):
        current = current * 10 + int(digit)
        q = current // divisor
        quotient_digits.append(str(q))
        steps.append(f"Bring down {digit} → {current}. {current} ÷ {divisor} = {q}, "
                     f"{q} × {divisor} = {q * divisor}, remainder {current - q * divisor}")
        current -= q * divisor
    quotient, remainder = divmod(dividend, divisor)
    return {"quotient": quotient, "remainder": remainder,
            "check": f"{divisor} × {quotient} + {remainder} = {dividend}",
            "decimal": clean(dividend / divisor), "steps": steps}


_STEP_OPERATORS = {ast.Add: (operator.add, "+"), ast.Sub: (operator.sub, "-"),
                   ast.Mult: (operator.mul, "×"), ast.Div: (operator.truediv, "÷"),
                   ast.Pow: (operator.pow, "^"), ast.Mod: (operator.mod, "mod"),
                   ast.FloorDiv: (operator.floordiv, "div")}


class _OneStep(ast.NodeTransformer):
    """
    Syntax-tree walker that performs exactly ONE arithmetic operation: the
    first operation (left to right, innermost first) whose inputs are both
    plain numbers. Used by order_of_operations() to show each step.

    Inputs:
        None (create with _OneStep(), then call .visit(tree)).

    Output:
        After visiting, .done is True and .description holds text such as
        "4 × 2 = 8" if a step was performed.
    """

    def __init__(self):
        """
        Start a walker that has not done its one step yet.

        Inputs:
            None.

        Returns:
            None.
        """
        self.done = False
        self.description = ""

    def visit_BinOp(self, node):
        """
        Visit a binary operation; calculate it if both sides are numbers.

        Inputs:
            node (ast.BinOp): The operation node.

        Returns:
            ast.AST: The node, or a Constant holding its result.
        """
        if self.done:
            return node
        self.generic_visit(node)
        if self.done or not (isinstance(node.left, ast.Constant) and isinstance(node.right, ast.Constant)):
            return node
        func, symbol = _STEP_OPERATORS[type(node.op)]
        left, right = node.left.value, node.right.value
        if isinstance(node.op, (ast.Div, ast.Mod, ast.FloorDiv)) and right == 0:
            raise ToolboxError("Cannot divide by zero.")
        if isinstance(node.op, ast.Pow) and abs(right) > 1000:
            raise ToolboxError("That power is too large to show step by step.")
        value = func(left, right)
        if isinstance(value, complex):
            raise ToolboxError("This gives a complex number (negative base with a fractional power).")
        value = clean(value) if isinstance(value, float) else value
        if isinstance(value, float) and value.is_integer() and abs(value) < 1e15:
            value = int(value)
        self.done = True
        self.description = f"{left} {symbol} {right} = {value}"
        return ast.copy_location(ast.Constant(value), node)


def _check_arithmetic_tree(node):
    """
    Make sure a syntax tree contains only numbers, brackets and + - * / ** % //.

    Inputs:
        node (ast.AST): Parsed expression.

    Returns:
        None.

    Raises:
        ToolboxError: If anything else (names, functions, ...) is present.
    """
    for child in ast.walk(node):
        if isinstance(child, (ast.Expression, ast.BinOp, ast.UnaryOp, ast.USub, ast.UAdd)):
            continue
        if isinstance(child, ast.operator) and type(child) in _STEP_OPERATORS:
            continue
        if isinstance(child, ast.Constant) and isinstance(child.value, (int, float)) and not isinstance(child.value, bool):
            continue
        raise ToolboxError("Only numbers, brackets and + - × ÷ ^ are allowed here.")


def _fold_negatives(node):
    """
    Turn "-3" (a minus sign in front of a number) into the number -3, so it
    is not shown as a separate step.

    Inputs:
        node (ast.AST): Parsed expression.

    Returns:
        ast.AST: The tree with negative numbers folded.
    """
    class Folder(ast.NodeTransformer):
        """
        Syntax-tree walker that folds signs such as -(3) into the plain number -3.

        Inputs:
            None.

        Returns:
            None (use .visit(tree), which returns the folded tree).
        """
        def visit_UnaryOp(self, inner):
            """
            Replace a sign applied to a plain number by the signed number.

            Inputs:
                inner (ast.UnaryOp): The node.

            Returns:
                ast.AST: A constant, or the node unchanged.
            """
            self.generic_visit(inner)
            if isinstance(inner.operand, ast.Constant):
                value = inner.operand.value
                return ast.copy_location(ast.Constant(-value if isinstance(inner.op, ast.USub) else value), inner)
            return inner
    return Folder().visit(node)


@operation("primary", "Operations", "order_of_operations('3 + 4 × (2 - 1)^2')")
def order_of_operations(expression):
    """
    Calculate an arithmetic expression step by step, following the order of
    operations (BODMAS / PEMDAS: brackets, orders/powers, division and
    multiplication, addition and subtraction).

    Inputs:
        expression (str): Numbers, brackets and + - * / × ÷ ^ only,
                          e.g. "3 + 4 × (2 - 1)^2".

    Returns:
        dict: {
            "expression": str,
            "steps": list[str]  - e.g. ["2 - 1 = 1 → 3 + 4 × 1 ^ 2", ...],
            "result": int | float
        }
    """
    raw = text(expression, "expression")
    if len(raw) > 300:
        raise ToolboxError("The expression is too long (max 300 characters).")
    prepared = raw.replace("×", "*").replace("÷", "/").replace("^", "**").replace("−", "-")
    try:
        tree = ast.parse(prepared, mode="eval")
    except SyntaxError:
        raise ToolboxError(f"'{expression}' is not a valid arithmetic expression.")
    _check_arithmetic_tree(tree)
    tree = _fold_negatives(tree)

    def show(node):
        """
        Write a syntax tree in school notation (× ÷ ^).

        Inputs:
            node (ast.AST): The expression tree.

        Returns:
            str: e.g. "3 + 4 × 2".
        """
        return ast.unparse(node).replace("**", "^").replace("*", "×").replace("/", "÷")

    steps = []
    while not isinstance(tree.body, ast.Constant):
        stepper = _OneStep()
        tree = stepper.visit(tree)
        if not stepper.done:
            raise ToolboxError("Could not simplify this expression further.")
        steps.append(f"{stepper.description} → {show(tree)}")
        if len(steps) > 200:
            raise ToolboxError("The expression has too many steps.")
    return {"expression": raw, "steps": steps, "result": tree.body.value}


# ---------------------------------------------------------------------------
# Rounding
# ---------------------------------------------------------------------------

@operation("primary", "Numbers", "round_to_nearest(1234, 100)")
def round_to_nearest(value, nearest=10):
    """
    Round a number to the nearest 10, 100, 0.5, etc. (halves round up).

    Inputs:
        value (int | float):   The number.
        nearest (int | float): What to round to, e.g. 10, 100, 1000, 0.5. Default 10.

    Returns:
        int | float: The rounded number, e.g. round_to_nearest(1250, 100) == 1300.
    """
    number(value, "value")
    if number(nearest, "nearest") <= 0:
        raise ToolboxError("'nearest' must be greater than zero.")
    step = Decimal(str(nearest))
    rounded = (Decimal(str(value)) / step + Decimal("0.5")).to_integral_value(rounding="ROUND_FLOOR") * step
    result = float(rounded)
    return int(result) if result.is_integer() else clean(result)


@operation("middle", "Exponents and roots", "round_to_significant(0.0034567, 3)")
def round_to_significant(value, figures=3):
    """
    Round a number to a given number of significant figures.

    Inputs:
        value (int | float): The number.
        figures (int):       Significant figures to keep (1 to 15). Default 3.

    Returns:
        int | float: e.g. round_to_significant(0.0034567, 3) == 0.00346.
    """
    number(value, "value")
    integer(figures, "figures", 1, 15)
    if value == 0:
        return 0
    digits = figures - int(math.floor(math.log10(abs(value)))) - 1
    result = round(value, digits)
    return int(result) if digits <= 0 else result


# ---------------------------------------------------------------------------
# Exponents, roots and scientific notation
# ---------------------------------------------------------------------------

@operation("middle", "Exponents and roots", "square_root_exact(72)")
def square_root_exact(value):
    """
    Exact square root in simplest surd form, e.g. √72 = 6√2.

    Inputs:
        value (int | str): A whole number, or a fraction such as "8/9".
                           Negative values give an imaginary result (e.g. 3*I).

    Returns:
        dict: {"exact": "6*sqrt(2)", "decimal": 8.485..., "latex": ..., "is_perfect": bool}
    """
    sp = sympy()
    radicand = parse_expression(str(value), allow_symbols=False)
    result = sp.sqrt(radicand)
    output = to_result(result)
    output["is_perfect"] = bool(result.is_rational)
    return output


@operation("middle", "Exponents and roots", "cube_root_exact(-54)")
def cube_root_exact(value):
    """
    Exact real cube root in simplest form, e.g. ∛54 = 3∛2, ∛-27 = -3.

    Inputs:
        value (int | str): A whole number or a fraction such as "8/27".

    Returns:
        dict: {"exact": "3*2**(1/3)", "decimal": 3.779..., "latex": ..., "is_perfect": bool}
    """
    sp = sympy()
    radicand = parse_expression(str(value), allow_symbols=False)
    result = sp.real_root(radicand, 3)
    output = to_result(sp.nsimplify(result))
    output["is_perfect"] = bool(sp.nsimplify(result).is_rational)
    return output


@operation("middle", "Exponents and roots", "is_perfect_square(144)")
def is_perfect_square(value):
    """
    Check whether a whole number is a perfect square (n = k²).

    Inputs:
        value (int): A whole number.

    Returns:
        dict: {"is_perfect_square": bool, "root": int | None}
    """
    integer(value, "value")
    if value < 0:
        return {"is_perfect_square": False, "root": None}
    root = math.isqrt(value)
    return {"is_perfect_square": root * root == value, "root": root if root * root == value else None}


@operation("middle", "Exponents and roots", "is_perfect_cube(-343)")
def is_perfect_cube(value):
    """
    Check whether a whole number is a perfect cube (n = k³).

    Inputs:
        value (int): A whole number (negative allowed).

    Returns:
        dict: {"is_perfect_cube": bool, "root": int | None}
    """
    integer(value, "value")
    sign = -1 if value < 0 else 1
    root = round(abs(value) ** (1 / 3))
    for candidate in (root - 1, root, root + 1):
        if candidate >= 0 and candidate ** 3 == abs(value):
            return {"is_perfect_cube": True, "root": sign * candidate}
    return {"is_perfect_cube": False, "root": None}


@operation("middle", "Exponents and roots", "to_scientific_notation(0.000345)")
def to_scientific_notation(value, figures=None):
    """
    Write a number in scientific (standard) form: a × 10^n with 1 ≤ |a| < 10.

    Inputs:
        value (int | float):  The number (not zero).
        figures (int | None): Significant figures for a (1 to 15), or None
                              to keep all meaningful digits.

    Returns:
        dict: {"mantissa": float, "exponent": int,
               "text": "3.45 × 10^-4", "e_notation": "3.45e-4"}
    """
    number(value, "value")
    if value == 0:
        return {"mantissa": 0, "exponent": 0, "text": "0", "e_notation": "0"}
    if figures is not None:
        integer(figures, "figures", 1, 15)
        formatted = f"{value:.{figures - 1}e}"
    else:
        formatted = f"{Decimal(repr(float(value))).normalize():e}"
    mantissa_text, exponent_text = formatted.lower().split("e")
    if "." in mantissa_text and figures is None:
        mantissa_text = mantissa_text.rstrip("0").rstrip(".")
    exponent = int(exponent_text)
    return {"mantissa": float(mantissa_text), "exponent": exponent,
            "text": f"{mantissa_text} × 10^{exponent}", "e_notation": f"{mantissa_text}e{exponent}"}


@operation("middle", "Exponents and roots", "from_scientific_notation(3.45, -4)")
def from_scientific_notation(mantissa, exponent):
    """
    Turn scientific notation a × 10^n back into an ordinary number.

    Inputs:
        mantissa (int | float): a, e.g. 3.45.
        exponent (int):         n, from -300 to 300.

    Returns:
        dict: {"value": int | float, "text": "0.000345"}
    """
    number(mantissa, "mantissa")
    integer(exponent, "exponent", -300, 300)
    exact = Decimal(str(mantissa)).scaleb(exponent)
    plain = format(exact.normalize(), "f")
    value = int(exact) if exact == exact.to_integral_value() else float(exact)
    return {"value": value, "text": plain}
