"""
toolbox/maths/fractions_ratios.py

Fractions, decimals, percentages, ratio and proportion (primary and middle school).

    Fractions     simplify_fraction, fraction_calculate, add_fractions,
                  subtract_fractions, multiply_fractions, divide_fractions,
                  mixed_to_improper, improper_to_mixed, compare_fractions,
                  order_fractions
    Conversions   fraction_to_decimal (shows recurring decimals as 0.(3)),
                  decimal_to_fraction (accepts "0.75" or "0.1(6)"),
                  fraction_to_percent, percent_to_fraction
    Percentages   percentage_of, percentage_change, reverse_percentage
    Ratio         simplify_ratio, divide_in_ratio, solve_proportion,
                  direct_proportion, inverse_proportion

Fractions can be given as numbers (0.75, 3) or text: "3/4", "-3/4",
"2 1/3" (mixed number), "0.75", "0.(3)" (recurring). All arithmetic is exact
(Python's Fraction type), so 1/3 + 1/6 is exactly 1/2.

Every public function is registered with @operation. All functions return
JSON-friendly values and raise ToolboxError on bad input.
"""

import ast
import operator
import re
from fractions import Fraction

from ..errors import ToolboxError
from ._core import clean, integer, number, operation, text


_MIXED = re.compile(r"^\s*([+-]?)\s*(\d+)\s+(\d+)\s*/\s*(\d+)\s*$")
_RECURRING = re.compile(r"^\s*([+-]?)(\d*)\.(\d*)\((\d+)\)\s*$")


def to_fraction(value, name="value"):
    """
    Read a number or fraction text into an exact Fraction.

    Inputs:
        value (int | float | str): e.g. 3, 0.75, "3/4", "-2 1/3", "0.(3)", "1.2(45)".
        name (str):                Name of the input, used in error messages.

    Returns:
        Fraction: The exact value.

    Raises:
        ToolboxError: If the value cannot be read as a fraction, or has a
                      zero denominator.
    """
    if isinstance(value, Fraction):
        return value
    if isinstance(value, bool):
        raise ToolboxError(f"'{name}' must be a number or fraction, got {value!r}.")
    if isinstance(value, int):
        return Fraction(value)
    if isinstance(value, float):
        number(value, name)
        return Fraction(repr(value))
    if not isinstance(value, str) or not value.strip():
        raise ToolboxError(f"'{name}' must be a number or fraction like '3/4', got {value!r}.")

    raw = value.strip()
    mixed = _MIXED.match(raw)
    if mixed:
        sign, whole, top, bottom = mixed.groups()
        if int(bottom) == 0:
            raise ToolboxError(f"'{name}' has a zero denominator.")
        result = int(whole) + Fraction(int(top), int(bottom))
        return -result if sign == "-" else result
    recurring = _RECURRING.match(raw)
    if recurring:
        sign, whole, fixed, repeat = recurring.groups()
        result = Fraction(int(whole or 0))
        result += Fraction(int(fixed or 0), 10 ** len(fixed)) if fixed else 0
        result += Fraction(int(repeat), (10 ** len(repeat) - 1) * 10 ** len(fixed))
        return -result if sign == "-" else result
    try:
        return Fraction(raw.replace(" ", ""))
    except ZeroDivisionError:
        raise ToolboxError(f"'{name}' has a zero denominator.")
    except ValueError:
        raise ToolboxError(f"Could not read '{value}' as a number or fraction (try '3/4' or '2 1/3').")


def mixed_text(value):
    """
    Write a Fraction as a mixed number, e.g. 7/3 -> "2 1/3", -7/3 -> "-2 1/3".

    Inputs:
        value (Fraction): The fraction.

    Returns:
        str: The mixed-number form (just "2" or "1/3" when there is no
             whole part or no fractional part).
    """
    sign = "-" if value < 0 else ""
    whole, remainder = divmod(abs(value.numerator), value.denominator)
    if remainder == 0:
        return f"{sign}{whole}"
    if whole == 0:
        return f"{sign}{remainder}/{value.denominator}"
    return f"{sign}{whole} {remainder}/{value.denominator}"


def fraction_result(value):
    """
    Describe an exact Fraction in every common form.

    Inputs:
        value (Fraction): The value.

    Returns:
        dict: {"fraction": "7/3", "mixed": "2 1/3", "decimal": 2.333333333333,
               "numerator": 7, "denominator": 3}
    """
    return {
        "fraction": str(value),
        "mixed": mixed_text(value),
        "decimal": clean(float(value)),
        "numerator": value.numerator,
        "denominator": value.denominator,
    }


# ---------------------------------------------------------------------------
# Fractions
# ---------------------------------------------------------------------------

@operation("primary", "Fractions, decimals and percentages", "simplify_fraction(18, 24)")
def simplify_fraction(numerator, denominator):
    """
    Reduce a fraction to its lowest terms.

    Inputs:
        numerator (int):   Top number.
        denominator (int): Bottom number (not zero).

    Returns:
        dict: fraction_result() of the simplified fraction, plus
              "divided_by": the common factor removed, e.g. 18/24 -> 3/4 (divided by 6).
    """
    integer(numerator, "numerator")
    integer(denominator, "denominator")
    if denominator == 0:
        raise ToolboxError("The denominator cannot be zero.")
    value = Fraction(numerator, denominator)
    result = fraction_result(value)
    result["divided_by"] = abs(numerator // value.numerator) if value.numerator else abs(denominator)
    return result


_FRACTION_OPERATORS = {ast.Add: operator.add, ast.Sub: operator.sub,
                       ast.Mult: operator.mul, ast.Div: operator.truediv}


def _fraction_eval(node):
    """
    Exactly evaluate a parsed arithmetic tree using Fractions.

    Inputs:
        node (ast.AST): Node from ast.parse(..., mode="eval").

    Returns:
        Fraction: The exact value.

    Raises:
        ToolboxError: If the tree contains anything except numbers, brackets,
                      + - * / and whole-number powers.
    """
    if isinstance(node, ast.Expression):
        return _fraction_eval(node.body)
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
        return to_fraction(node.value)
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.USub, ast.UAdd)):
        value = _fraction_eval(node.operand)
        return -value if isinstance(node.op, ast.USub) else value
    if isinstance(node, ast.BinOp):
        left, right = _fraction_eval(node.left), _fraction_eval(node.right)
        if type(node.op) in _FRACTION_OPERATORS:
            if isinstance(node.op, ast.Div) and right == 0:
                raise ToolboxError("Cannot divide by zero.")
            return _FRACTION_OPERATORS[type(node.op)](left, right)
        if isinstance(node.op, ast.Pow):
            if right.denominator != 1 or abs(right) > 100:
                raise ToolboxError("Only whole-number powers up to 100 are allowed with fractions.")
            if left == 0 and right < 0:
                raise ToolboxError("Zero cannot be raised to a negative power.")
            return left ** int(right)
    raise ToolboxError("Only numbers, brackets and + - * / ^ are allowed in fraction calculations.")


@operation("primary", "Fractions, decimals and percentages", "fraction_calculate('1/2 + 3/4 × 2/3')")
def fraction_calculate(expression):
    """
    Exactly calculate an expression with fractions, e.g. "1/2 + 3/4 * 2/3".

    Inputs:
        expression (str): Numbers, fractions (written with /), brackets,
                          + - * / × ÷ and whole-number powers ^.

    Returns:
        dict: fraction_result() of the answer, e.g. {"fraction": "1", ...}.
    """
    raw = text(expression, "expression")
    if len(raw) > 300:
        raise ToolboxError("The expression is too long (max 300 characters).")
    prepared = raw.replace("×", "*").replace("÷", "/").replace("^", "**").replace("−", "-")
    try:
        tree = ast.parse(prepared, mode="eval")
    except SyntaxError:
        raise ToolboxError(f"'{expression}' is not a valid fraction calculation.")
    return fraction_result(_fraction_eval(tree))


@operation("primary", "Fractions, decimals and percentages", "add_fractions('1/3', '1 1/6')")
def add_fractions(a, b):
    """
    Add two fractions exactly.

    Inputs:
        a (int | float | str): First fraction, e.g. "1/3" or "1 1/6".
        b (int | float | str): Second fraction.

    Returns:
        dict: fraction_result() of a + b.
    """
    return fraction_result(to_fraction(a, "a") + to_fraction(b, "b"))


@operation("primary", "Fractions, decimals and percentages", "subtract_fractions('3/4', '1/6')")
def subtract_fractions(a, b):
    """
    Subtract one fraction from another exactly.

    Inputs:
        a (int | float | str): Fraction to subtract from.
        b (int | float | str): Fraction to subtract.

    Returns:
        dict: fraction_result() of a - b.
    """
    return fraction_result(to_fraction(a, "a") - to_fraction(b, "b"))


@operation("primary", "Fractions, decimals and percentages", "multiply_fractions('2/3', '9/4')")
def multiply_fractions(a, b):
    """
    Multiply two fractions exactly.

    Inputs:
        a (int | float | str): First fraction.
        b (int | float | str): Second fraction.

    Returns:
        dict: fraction_result() of a × b.
    """
    return fraction_result(to_fraction(a, "a") * to_fraction(b, "b"))


@operation("primary", "Fractions, decimals and percentages", "divide_fractions('3/4', '1/8')")
def divide_fractions(a, b):
    """
    Divide one fraction by another exactly (multiply by the reciprocal).

    Inputs:
        a (int | float | str): Fraction being divided.
        b (int | float | str): Fraction to divide by (not zero).

    Returns:
        dict: fraction_result() of a ÷ b.
    """
    divisor = to_fraction(b, "b")
    if divisor == 0:
        raise ToolboxError("Cannot divide by zero.")
    return fraction_result(to_fraction(a, "a") / divisor)


@operation("primary", "Fractions, decimals and percentages", "mixed_to_improper('2 1/3')")
def mixed_to_improper(mixed):
    """
    Convert a mixed number to an improper fraction, e.g. "2 1/3" -> "7/3".

    Inputs:
        mixed (str): A mixed number such as "2 1/3" or "-1 3/4".

    Returns:
        dict: fraction_result() of the value (see "fraction" for 7/3).
    """
    return fraction_result(to_fraction(text(mixed, "mixed"), "mixed"))


@operation("primary", "Fractions, decimals and percentages", "improper_to_mixed(7, 3)")
def improper_to_mixed(numerator, denominator):
    """
    Convert an improper fraction to a mixed number, e.g. 7/3 -> "2 1/3".

    Inputs:
        numerator (int):   Top number.
        denominator (int): Bottom number (not zero).

    Returns:
        dict: fraction_result() (see "mixed" for "2 1/3").
    """
    integer(numerator, "numerator")
    integer(denominator, "denominator")
    if denominator == 0:
        raise ToolboxError("The denominator cannot be zero.")
    return fraction_result(Fraction(numerator, denominator))


@operation("primary", "Fractions, decimals and percentages", "compare_fractions('3/5', '5/8')")
def compare_fractions(a, b):
    """
    Compare two fractions.

    Inputs:
        a (int | float | str): First fraction.
        b (int | float | str): Second fraction.

    Returns:
        dict: {"symbol": "<" | ">" | "=", "statement": "3/5 < 5/8",
               "common_denominator": int, "as_common": ["24/40", "25/40"]}
    """
    x, y = to_fraction(a, "a"), to_fraction(b, "b")
    common = x.denominator * y.denominator // _gcd(x.denominator, y.denominator)
    symbol = "<" if x < y else (">" if x > y else "=")
    return {
        "symbol": symbol,
        "statement": f"{x} {symbol} {y}",
        "common_denominator": common,
        "as_common": [f"{x.numerator * common // x.denominator}/{common}",
                      f"{y.numerator * common // y.denominator}/{common}"],
    }


def _gcd(a, b):
    """
    Greatest common divisor of two whole numbers (helper).

    Inputs:
        a (int): First number.
        b (int): Second number.

    Returns:
        int: gcd(a, b).
    """
    while b:
        a, b = b, a % b
    return abs(a)


@operation("primary", "Fractions, decimals and percentages", "order_fractions(['1/2', '2/5', '3/4'])")
def order_fractions(values, descending=False):
    """
    Put fractions in order.

    Inputs:
        values (list[int | float | str]): The fractions, e.g. ["1/2", "2/5", 0.7].
        descending (bool): True for largest first. Default False.

    Returns:
        dict: {"sorted": list[str], "text": "2/5 < 1/2 < 3/4"}
    """
    if not isinstance(values, (list, tuple)) or not values:
        raise ToolboxError("'values' must be a non-empty list of fractions.")
    if len(values) > 1000:
        raise ToolboxError("At most 1000 fractions can be ordered.")
    fractions = sorted((to_fraction(v, f"values[{i}]") for i, v in enumerate(values)), reverse=bool(descending))
    sign = " > " if descending else " < "
    return {"sorted": [str(f) for f in fractions], "text": sign.join(str(f) for f in fractions)}


# ---------------------------------------------------------------------------
# Conversions
# ---------------------------------------------------------------------------

@operation("primary", "Fractions, decimals and percentages", "fraction_to_decimal(1, 7)")
def fraction_to_decimal(numerator, denominator):
    """
    Convert a fraction to a decimal, showing recurring digits in brackets,
    e.g. 1/3 -> "0.(3)", 1/6 -> "0.1(6)", 1/4 -> "0.25".

    Inputs:
        numerator (int):   Top number.
        denominator (int): Bottom number (not zero).

    Returns:
        dict: {"decimal_text": "0.(142857)", "decimal": 0.142857142857,
               "is_recurring": bool, "recurring_digits": "142857" | ""}
    """
    integer(numerator, "numerator")
    integer(denominator, "denominator")
    if denominator == 0:
        raise ToolboxError("The denominator cannot be zero.")
    sign = "-" if (numerator < 0) != (denominator < 0) and numerator != 0 else ""
    top, bottom = abs(numerator), abs(denominator)
    whole, remainder = divmod(top, bottom)
    digits, seen = [], {}
    while remainder and remainder not in seen and len(digits) < 2000:
        seen[remainder] = len(digits)
        remainder *= 10
        digits.append(str(remainder // bottom))
        remainder %= bottom
    if remainder and remainder in seen:
        start = seen[remainder]
        fixed, repeat = "".join(digits[:start]), "".join(digits[start:])
        decimal_text = f"{sign}{whole}.{fixed}({repeat})"
    else:
        repeat = ""
        decimal_text = f"{sign}{whole}" + (f".{''.join(digits)}" if digits else "")
    return {"decimal_text": decimal_text, "decimal": clean(numerator / denominator),
            "is_recurring": bool(repeat), "recurring_digits": repeat}


@operation("primary", "Fractions, decimals and percentages", "decimal_to_fraction('0.1(6)')")
def decimal_to_fraction(value):
    """
    Convert a decimal to an exact fraction. Recurring decimals can be written
    with the repeating part in brackets: "0.(3)" = 1/3, "0.1(6)" = 1/6.

    Inputs:
        value (int | float | str): e.g. 0.75, "0.375", "0.(3)", "2.1(45)".

    Returns:
        dict: fraction_result() of the value, e.g. "0.75" -> "3/4".
    """
    return fraction_result(to_fraction(value, "value"))


@operation("primary", "Fractions, decimals and percentages", "fraction_to_percent('3/8')")
def fraction_to_percent(value):
    """
    Convert a fraction or decimal to a percentage.

    Inputs:
        value (int | float | str): e.g. "3/8", 0.375, "1/3".

    Returns:
        dict: {"percent": 37.5, "text": "37.5%", "exact": "75/2 %"}
    """
    percent = to_fraction(value, "value") * 100
    return {"percent": clean(float(percent)), "text": f"{clean(float(percent))}%", "exact": f"{percent} %"}


@operation("primary", "Fractions, decimals and percentages", "percent_to_fraction(37.5)")
def percent_to_fraction(percent):
    """
    Convert a percentage to a fraction and a decimal.

    Inputs:
        percent (int | float | str): e.g. 37.5 or "12 1/2" (meaning 12½ %).

    Returns:
        dict: fraction_result() of percent/100, e.g. 37.5 -> "3/8", 0.375.
    """
    return fraction_result(to_fraction(percent, "percent") / 100)


# ---------------------------------------------------------------------------
# Percentages
# ---------------------------------------------------------------------------

@operation("primary", "Fractions, decimals and percentages", "percentage_of(15, 240)")
def percentage_of(percent, amount):
    """
    Find a percentage of an amount, e.g. 15% of 240 = 36.

    Inputs:
        percent (int | float): The percentage.
        amount (int | float):  The amount.

    Returns:
        float: percent/100 × amount.
    """
    return clean(number(percent, "percent") / 100 * number(amount, "amount"))


@operation("middle", "Ratio, proportion and percentages", "percentage_change(80, 92)")
def percentage_change(old, new):
    """
    Percentage increase or decrease from an old value to a new value.

    Inputs:
        old (int | float): Original value (not zero).
        new (int | float): New value.

    Returns:
        dict: {"change": new - old, "percent": 15.0, "direction": "increase" | "decrease" | "no change"}
    """
    if number(old, "old") == 0:
        raise ToolboxError("'old' cannot be zero (percentage change from zero is undefined).")
    number(new, "new")
    change = new - old
    percent = clean(change / abs(old) * 100)
    direction = "increase" if change > 0 else ("decrease" if change < 0 else "no change")
    return {"change": clean(change), "percent": percent, "direction": direction}


@operation("middle", "Ratio, proportion and percentages", "reverse_percentage(115, 15)")
def reverse_percentage(final_amount, percent_change):
    """
    Find the original amount before a percentage change, e.g. a price of 115
    after a 15% increase was originally 100.

    Inputs:
        final_amount (int | float):   Amount after the change.
        percent_change (int | float): The change in percent (negative for a decrease).

    Returns:
        float: The original amount.
    """
    number(final_amount, "final_amount")
    if number(percent_change, "percent_change") <= -100:
        raise ToolboxError("'percent_change' must be greater than -100.")
    return clean(final_amount / (1 + percent_change / 100))


# ---------------------------------------------------------------------------
# Ratio and proportion
# ---------------------------------------------------------------------------

@operation("primary", "Ratio and proportion", "simplify_ratio(12, 18, 30)")
def simplify_ratio(*parts):
    """
    Simplify a ratio to its smallest whole numbers, e.g. 12:18:30 -> 2:3:5,
    or 0.5 : 1/3 -> 3:2.

    Inputs:
        *parts (int | float | str): Two or more parts (numbers or fractions).

    Returns:
        dict: {"ratio": [2, 3, 5], "text": "2 : 3 : 5"}
    """
    if len(parts) == 1 and isinstance(parts[0], (list, tuple)):
        parts = tuple(parts[0])
    if len(parts) < 2:
        raise ToolboxError("A ratio needs at least two parts.")
    values = [to_fraction(p, f"part {i + 1}") for i, p in enumerate(parts)]
    if any(v < 0 for v in values) or all(v == 0 for v in values):
        raise ToolboxError("Ratio parts must be zero or positive, and not all zero.")
    common_denominator = 1
    for v in values:
        common_denominator = common_denominator * v.denominator // _gcd(common_denominator, v.denominator)
    whole = [int(v * common_denominator) for v in values]
    divisor = 0
    for w in whole:
        divisor = _gcd(divisor, w)
    simplified = [w // divisor for w in whole]
    return {"ratio": simplified, "text": " : ".join(str(s) for s in simplified)}


@operation("primary", "Ratio and proportion", "divide_in_ratio(600, [2, 3, 5])")
def divide_in_ratio(amount, ratio):
    """
    Share an amount in a given ratio, e.g. 600 in the ratio 2:3:5 -> 120, 180, 300.

    Inputs:
        amount (int | float):           The total to share.
        ratio (list[int | float | str]): The ratio parts, e.g. [2, 3, 5].

    Returns:
        dict: {"shares": [120, 180, 300], "parts_total": 10, "one_part": 60}
    """
    number(amount, "amount")
    if not isinstance(ratio, (list, tuple)) or len(ratio) < 2:
        raise ToolboxError("'ratio' must be a list of at least two parts, e.g. [2, 3].")
    parts = [to_fraction(p, f"ratio[{i}]") for i, p in enumerate(ratio)]
    if any(p < 0 for p in parts) or sum(parts) == 0:
        raise ToolboxError("Ratio parts must be zero or positive, and not all zero.")
    total = sum(parts)
    exact_amount = to_fraction(amount, "amount")
    shares = [exact_amount * p / total for p in parts]
    return {"shares": [clean(float(s)) for s in shares], "parts_total": clean(float(total)),
            "one_part": clean(float(exact_amount / total))}


@operation("middle", "Ratio, proportion and percentages", "solve_proportion(3, 4, None, 20)")
def solve_proportion(a=None, b=None, c=None, d=None):
    """
    Solve a proportion a : b = c : d for the one missing value.

    Inputs:
        a, b, c, d (int | float | str | None): Exactly one must be None (the unknown).

    Returns:
        dict: {"missing": "c", "value": 15.0, "proportion": "3 : 4 = 15 : 20"}

    Raises:
        ToolboxError: If not exactly one value is missing, or a zero makes it impossible.
    """
    values = {"a": a, "b": b, "c": c, "d": d}
    missing = [k for k, v in values.items() if v is None]
    if len(missing) != 1:
        raise ToolboxError("Leave exactly one of a, b, c, d as None (the unknown).")
    known = {k: to_fraction(v, k) for k, v in values.items() if v is not None}
    unknown = missing[0]
    # a*d = b*c
    if unknown == "a":
        result = known["b"] * known["c"] / known["d"]
    elif unknown == "b":
        result = known["a"] * known["d"] / known["c"]
    elif unknown == "c":
        result = known["a"] * known["d"] / known["b"]
    else:
        result = known["b"] * known["c"] / known["a"]
    known[unknown] = result
    shown = {k: clean(float(v)) for k, v in known.items()}
    return {"missing": unknown, "value": shown[unknown],
            "proportion": f"{shown['a']} : {shown['b']} = {shown['c']} : {shown['d']}"}


@operation("middle", "Ratio, proportion and percentages", "direct_proportion(5, 120, 8)")
def direct_proportion(x1, y1, x2):
    """
    Direct proportion (unitary method): if x1 items cost y1, find the cost of x2 items.
    y grows at the same rate as x: y2 = y1 × x2 / x1.

    Inputs:
        x1 (int | float): First quantity (not zero).
        y1 (int | float): Value for the first quantity.
        x2 (int | float): New quantity.

    Returns:
        dict: {"y2": 192.0, "per_unit": 24.0}
    """
    if number(x1, "x1") == 0:
        raise ToolboxError("'x1' cannot be zero.")
    number(y1, "y1")
    number(x2, "x2")
    return {"y2": clean(y1 * x2 / x1), "per_unit": clean(y1 / x1)}


@operation("middle", "Ratio, proportion and percentages", "inverse_proportion(6, 10, 4)")
def inverse_proportion(x1, y1, x2):
    """
    Inverse proportion: if 6 workers take 10 days, how long do 4 workers take?
    x × y stays constant: y2 = x1 × y1 / x2.

    Inputs:
        x1 (int | float): First quantity.
        y1 (int | float): Value for the first quantity.
        x2 (int | float): New quantity (not zero).

    Returns:
        dict: {"y2": 15.0, "constant": 60}
    """
    number(x1, "x1")
    number(y1, "y1")
    if number(x2, "x2") == 0:
        raise ToolboxError("'x2' cannot be zero.")
    return {"y2": clean(x1 * y1 / x2), "constant": clean(x1 * y1)}
