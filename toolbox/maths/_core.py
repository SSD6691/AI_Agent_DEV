"""
toolbox/maths/_core.py

Shared building blocks used by every maths module:

1. Error handling
     safe(func)           - decorator turning any Python/NumPy/SymPy/SciPy error
                            into ToolboxError with a readable message.
2. Input checks
     number, integer, positive, number_list, clean, complex_to_dict
3. The operation registry
     operation(level, topic, example) - decorator that makes a function
                            "public": wraps it with safe() and records it in
                            REGISTRY so calculator.list_operations(),
                            calculator.compute() and the AI assistant can find it.
     register(...)        - the same for functions defined elsewhere.
4. The SAFE symbolic parser
     parse_expression("3x^2 + sin(x)")   -> SymPy expression
     parse_equation("3x + 5 = 20")       -> (left side, right side)
     parse_relation("2x - 3 > 7")        -> SymPy inequality
   SymPy's own text readers (sympify / parse_expr) run Python's eval()
   internally, which would let text like "__import__('os')..." execute code.
   This parser never does that: it reads the text into a Python syntax tree,
   checks every node against a whitelist (numbers, operators, variable names,
   known maths functions and constants) and only then builds the SymPy
   expression itself.
5. Result helpers
     to_result(expr)      - {"exact": "sqrt(2)/2", "decimal": 0.7071..., "latex": ...}
     set_to_text(set)     - "(5, ∞)" style text for SymPy intervals
6. Time limits
     time_limited(seconds) - decorator that stops waiting for slow symbolic
                             work and raises a clear ToolboxError.

Nothing here prints or asks for input.
"""

import ast
import functools
import inspect
import math
import re
import threading

from ..errors import ToolboxError


# ---------------------------------------------------------------------------
# Limits
# ---------------------------------------------------------------------------

MAX_EXPRESSION_LENGTH = 500    # longest formula accepted by the parser
MAX_EXPRESSION_NODES = 400     # most pieces (numbers, operators, ...) in one formula
MAX_RESULT_DIGITS = 5000       # refuse powers whose result would have more digits
MAX_NAME_LENGTH = 16           # longest variable name
DEFAULT_TIME_LIMIT = 10        # seconds allowed for heavy symbolic work
PRECISION = 12                 # decimal places used to tidy float results

# Levels in teaching order (used to sort and group operations)
LEVELS = ["general", "primary", "middle", "high", "university", "advanced", "ml", "masters", "phd"]
# "advanced" (the maths library's graduate level) is shown as the "masters" stage of the study roadmap
# (toolbox/subjects); "masters" and "phd" are used by the newer subjects.
SUBJECTS = ("math", "physics", "chemistry", "cs")


# ---------------------------------------------------------------------------
# 1. Error handling
# ---------------------------------------------------------------------------

def safe(func):
    """
    Decorator that converts unexpected errors into ToolboxError, so callers
    only ever need to catch ToolboxError.

    Inputs:
        func (callable): The function to protect.

    Returns:
        callable: A wrapped function with the same name, docstring and
                  signature. ToolboxError passes through unchanged; division
                  by zero, overflow, ValueError, ArithmeticError, TypeError
                  and other library errors become ToolboxError.
    """
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        """
        Call the protected function, turning unexpected errors into ToolboxError.

        Inputs:
            *args, **kwargs: Passed straight to the function.

        Returns:
            Whatever the function returns.
        """
        try:
            return func(*args, **kwargs)
        except ToolboxError:
            raise
        except ZeroDivisionError:
            raise ToolboxError("Cannot divide by zero.")
        except OverflowError:
            raise ToolboxError(f"{func.__name__}: the result is too large to calculate.")
        except RecursionError:
            raise ToolboxError(f"{func.__name__}: the input is too deeply nested.")
        except (ValueError, ArithmeticError, TypeError, KeyError, IndexError) as error:
            raise ToolboxError(f"{func.__name__}: {error}")
        except Exception as error:  # SymPy/SciPy raise many custom error types
            raise ToolboxError(f"{func.__name__}: {type(error).__name__}: {error}")
    return wrapper


# ---------------------------------------------------------------------------
# 2. Input checks
# ---------------------------------------------------------------------------

def number(value, name="value"):
    """
    Check that a value is a real number (int or float, not bool, not NaN).

    Inputs:
        value (int | float): The value to check.
        name (str):          Name of the value, used in the error message.

    Returns:
        int | float: The value, unchanged.

    Raises:
        ToolboxError: If the value is not a real number.
    """
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ToolboxError(f"'{name}' must be a number, got {value!r}.")
    if isinstance(value, float) and math.isnan(value):
        raise ToolboxError(f"'{name}' must be a number, got NaN.")
    return value


def integer(value, name="value", minimum=None, maximum=None):
    """
    Check that a value is a whole number, optionally within a range.

    Inputs:
        value (int):            The value to check.
        name (str):             Name of the value, used in the error message.
        minimum (int | None):   Smallest allowed value (None = no limit).
        maximum (int | None):   Largest allowed value (None = no limit).

    Returns:
        int: The value, unchanged.

    Raises:
        ToolboxError: If the value is not a whole number or is out of range.
    """
    if isinstance(value, bool) or not isinstance(value, int):
        raise ToolboxError(f"'{name}' must be a whole number, got {value!r}.")
    if minimum is not None and value < minimum:
        raise ToolboxError(f"'{name}' must be at least {minimum}, got {value}.")
    if maximum is not None and value > maximum:
        raise ToolboxError(f"'{name}' must be at most {maximum:,}, got {value:,}.")
    return value


def positive(value, name="value", allow_zero=False):
    """
    Check that a value is a positive number.

    Inputs:
        value (int | float): The value to check.
        name (str):          Name of the value, used in the error message.
        allow_zero (bool):   True to also accept 0. Default False.

    Returns:
        int | float: The value, unchanged.

    Raises:
        ToolboxError: If the value is not a number or not positive.
    """
    number(value, name)
    if value < 0 or (value == 0 and not allow_zero):
        rule = "zero or more" if allow_zero else "greater than zero"
        raise ToolboxError(f"'{name}' must be {rule}, got {value}.")
    return value


def number_list(values, name="values", minimum=1, maximum=100_000):
    """
    Check that a value is a list (or tuple) of real numbers.

    Inputs:
        values (list[int | float]): The list to check.
        name (str):                 Name of the list, used in error messages.
        minimum (int):              Fewest items allowed.
        maximum (int):              Most items allowed.

    Returns:
        list[int | float]: The values as a list.

    Raises:
        ToolboxError: If it is not a list, has the wrong length, or contains
                      non-numbers.
    """
    if not isinstance(values, (list, tuple)):
        raise ToolboxError(f"'{name}' must be a list of numbers, got {type(values).__name__}.")
    if not minimum <= len(values) <= maximum:
        raise ToolboxError(f"'{name}' must contain between {minimum} and {maximum:,} numbers.")
    for index, value in enumerate(values):
        number(value, f"{name}[{index}]")
    return list(values)


def text(value, name="value"):
    """
    Check that a value is non-empty text.

    Inputs:
        value (str): The value to check.
        name (str):  Name of the value, used in the error message.

    Returns:
        str: The text with surrounding spaces removed.

    Raises:
        ToolboxError: If it is not text or is empty.
    """
    if not isinstance(value, str) or not value.strip():
        raise ToolboxError(f"'{name}' must be non-empty text, got {value!r}.")
    return value.strip()


def clean(value, digits=PRECISION):
    """
    Tidy a floating-point result, e.g. 0.49999999999999994 -> 0.5,
    -0.0 -> 0.0, and 3.0000000000001 -> 3.0.

    Inputs:
        value (int | float): The result to tidy.
        digits (int):        Decimal places to keep. Default 12.

    Returns:
        int | float: Integers unchanged; finite floats rounded.
    """
    if isinstance(value, float) and math.isfinite(value):
        value = round(value, digits)
        if value == 0:
            value = 0.0
    return value


def money(value):
    """
    Round a money amount to 2 decimal places.

    Inputs:
        value (int | float): The amount.

    Returns:
        float: The amount rounded to cents/paise.
    """
    return round(float(value) + 0.0, 2)


def complex_to_dict(value):
    """
    Convert a complex number into a JSON-friendly dict.

    Inputs:
        value (complex): The complex number.

    Returns:
        dict: {"real": float, "imag": float}
    """
    return {"real": clean(float(value.real)), "imag": clean(float(value.imag))}


# ---------------------------------------------------------------------------
# 3. Operation registry
# ---------------------------------------------------------------------------

# name -> {"function", "level", "topic", "summary", "example", "module"}
REGISTRY = {}


def register(func, level, topic, example=None, subject="math"):
    """
    Record a function in the operation registry so it can be listed,
    searched and called by name.

    Inputs:
        func (callable):     The (already safe) function to register.
        level (str):         One of LEVELS, e.g. "primary".
        topic (str):         Syllabus topic, e.g. "Fractions".
        example (str|None):  A short usage example, e.g. "to_roman(1994)".
        subject (str):       One of SUBJECTS ("math" by default; physics, chemistry and cs use the same registry).

    Returns:
        callable: The same function, unchanged.

    Raises:
        RuntimeError: If the level is unknown or the name is already used
                      (a programming mistake, so it fails loudly at import).
    """
    if level not in LEVELS:
        raise RuntimeError(f"Unknown level '{level}' for {func.__name__}.")
    if subject not in SUBJECTS:
        raise RuntimeError(f"Unknown subject '{subject}' for {func.__name__}.")
    if func.__name__ in REGISTRY:
        raise RuntimeError(f"Operation name '{func.__name__}' is registered twice.")
    doc = inspect.getdoc(func) or ""
    REGISTRY[func.__name__] = {
        "function": func,
        "level": level,
        "topic": topic,
        "summary": doc.strip().splitlines()[0] if doc.strip() else "",
        "example": example,
        "module": func.__module__.rsplit(".", 1)[-1],
        "subject": subject,
    }
    return func


def operation(level, topic, example=None, subject="math"):
    """
    Decorator that makes a function a public calculator operation: it is
    wrapped with safe() and recorded in REGISTRY.

    Inputs:
        level (str):        One of LEVELS, e.g. "middle".
        topic (str):        Syllabus topic, e.g. "Simple and compound interest".
        example (str|None): A short usage example.
        subject (str):      "math" (default), "physics", "chemistry" or "cs".

    Returns:
        callable: A decorator. The decorated function is the safe version.
    """
    def decorator(func):
        """
        Wrap a function with safe() and register it.

        Inputs:
            func (callable): The operation.

        Returns:
            callable: The safe, registered function.
        """
        return register(safe(func), level, topic, example, subject)
    return decorator


# ---------------------------------------------------------------------------
# 4. Safe symbolic parser
# ---------------------------------------------------------------------------

_sympy_module = None
_function_table = None


def sympy():
    """
    Import SymPy only when first needed (it takes about a second to load).

    Inputs:
        None.

    Returns:
        module: The sympy module.

    Raises:
        ToolboxError: If SymPy is not installed.
    """
    global _sympy_module
    if _sympy_module is None:
        try:
            import sympy as sympy_module
        except ImportError:
            raise ToolboxError("This operation needs SymPy. Install it with: pip install sympy")
        _sympy_module = sympy_module
    return _sympy_module


def _functions():
    """
    Build (once) the table of maths functions allowed in formulas.

    Inputs:
        None.

    Returns:
        dict[str, callable]: Function name -> SymPy function/builder.
    """
    global _function_table
    if _function_table is None:
        sp = sympy()
        _function_table = {
            "sin": sp.sin, "cos": sp.cos, "tan": sp.tan, "cot": sp.cot, "sec": sp.sec, "csc": sp.csc,
            "cosec": sp.csc,
            "asin": sp.asin, "acos": sp.acos, "atan": sp.atan, "acot": sp.acot, "asec": sp.asec, "acsc": sp.acsc,
            "arcsin": sp.asin, "arccos": sp.acos, "arctan": sp.atan, "atan2": sp.atan2,
            "sinh": sp.sinh, "cosh": sp.cosh, "tanh": sp.tanh,
            "asinh": sp.asinh, "acosh": sp.acosh, "atanh": sp.atanh,
            "sqrt": sp.sqrt, "cbrt": lambda x: sp.real_root(x, 3), "root": sp.root,
            "exp": sp.exp, "ln": sp.log, "log": sp.log,
            "log10": lambda x: sp.log(x, 10), "log2": lambda x: sp.log(x, 2),
            "abs": sp.Abs, "sign": sp.sign, "floor": sp.floor, "ceil": sp.ceiling, "ceiling": sp.ceiling,
            "factorial": sp.factorial, "gamma": sp.gamma, "binomial": sp.binomial,
            "min": sp.Min, "max": sp.Max, "re": sp.re, "im": sp.im, "conjugate": sp.conjugate, "arg": sp.arg,
            "radians": lambda x: x * sp.pi / 180, "degrees": lambda x: x * 180 / sp.pi,
            # step / impulse / error functions (used by transforms and probability)
            "Heaviside": sp.Heaviside, "heaviside": sp.Heaviside, "step": sp.Heaviside,
            "DiracDelta": sp.DiracDelta, "dirac": sp.DiracDelta, "erf": sp.erf,
        }
    return _function_table


def _constants():
    """
    Table of named constants allowed in formulas.

    Inputs:
        None.

    Returns:
        dict[str, sympy.Expr]: pi, e/E (Euler's number), I (imaginary unit),
                               oo/inf/infinity.
    """
    sp = sympy()
    return {"pi": sp.pi, "e": sp.E, "E": sp.E, "I": sp.I,
            "oo": sp.oo, "inf": sp.oo, "infinity": sp.oo, "tau": 2 * sp.pi}


_NAME_PATTERN = re.compile(r"^[A-Za-z][A-Za-z0-9_]*$")
# A number (not part of a name) directly followed by a letter or "(" -> insert "*"
_IMPLICIT_NUMBER = re.compile(r"(?<![A-Za-z_0-9.])(\d+(?:\.\d+)?)\s*(?![eE][+-]?\d)(?=[A-Za-z_(])")
# ")" directly followed by a letter, digit or "(" -> insert "*"
_IMPLICIT_BRACKET = re.compile(r"\)\s*(?=[A-Za-z_0-9(])")
# a space between a number/name/")" and a following name -> "*" ("a t", "e^x sin(x)")
_IMPLICIT_SPACE = re.compile(r"(?<=[A-Za-z0-9_)])\s+(?=[A-Za-z_])")


def prepare_text(expression):
    """
    Normalise maths text before parsing: "^" -> "**", "×" -> "*",
    "÷" -> "/", "−" -> "-", factorials "n!" -> "factorial(n)" and
    "(n+1)!" -> "factorial((n+1))", and implicit multiplication "3x" -> "3*x",
    "2(x+1)" -> "2*(x+1)", "(x+1)(x-1)" -> "(x+1)*(x-1)", "a t" -> "a*t",
    "e^x sin(x)" -> "e**x*sin(x)".

    Inputs:
        expression (str): The formula as typed by a person.

    Returns:
        str: The formula in Python syntax.
    """
    result = (expression.replace("^", "**").replace("×", "*").replace("÷", "/")
              .replace("−", "-").replace("π", "pi").replace("√", "sqrt"))
    result = _factorials(result)
    result = _IMPLICIT_SPACE.sub("*", result)
    result = _IMPLICIT_NUMBER.sub(r"\1*", result)
    result = _IMPLICIT_BRACKET.sub(")*", result)
    return result


def _factorials(text):
    """
    Rewrite postfix factorials as function calls: "n!" -> "factorial(n)",
    "(n + 1)!" -> "factorial((n + 1))". "!=" (not equal) is left alone, and
    anything unusual (e.g. "!" with nothing before it) is left for the
    parser to report.

    Inputs:
        text (str): The formula.

    Returns:
        str: The formula with "!" factorials rewritten.
    """
    out = text
    position = out.find("!")
    while position != -1:
        if position + 1 < len(out) and out[position + 1] == "=":
            position = out.find("!", position + 2)
            continue
        if position + 1 < len(out) and out[position + 1] == "!":
            return out                                  # "n!!" (double factorial) is not supported
        end = position
        if end > 0 and out[end - 1] == ")":            # bracketed operand: find its "("
            depth, start = 0, end - 1
            while start >= 0:
                depth += {")": 1, "(": -1}.get(out[start], 0)
                if depth == 0:
                    break
                start -= 1
            if start < 0:
                return out                              # unbalanced brackets
            while start > 0 and (out[start - 1].isalnum() or out[start - 1] == "_"):
                start -= 1                              # include a function name: f(x)! -> factorial(f(x))
        else:                                           # a number or a name
            start = end
            while start > 0 and (out[start - 1].isalnum() or out[start - 1] in "._"):
                start -= 1
            if start == end:
                return out                              # "!" with nothing before it
        out = out[:start] + "factorial(" + out[start:end] + ")" + out[end + 1:]
        position = out.find("!")
    return out


def _check_power(base, exponent):
    """
    Refuse powers whose result would be astronomically large (which would
    freeze the program), e.g. 9**9**9.

    Inputs:
        base (sympy.Expr):     The base.
        exponent (sympy.Expr): The exponent.

    Returns:
        None.

    Raises:
        ToolboxError: If the result would have more than MAX_RESULT_DIGITS digits.
    """
    if not (base.is_number and exponent.is_number and exponent.is_real):
        return
    try:
        size = abs(float(exponent)) * math.log10(max(float(sympy().Abs(base)), 1.0))  # |base| works for complex too
    except (OverflowError, TypeError, ValueError):
        size = float("inf")
    if size > MAX_RESULT_DIGITS:
        raise ToolboxError("That power is too large to calculate.")


def _build(node, symbols, allow_symbols, counter):
    """
    Recursively turn one checked syntax-tree node into a SymPy expression.

    Inputs:
        node (ast.AST):        A node from ast.parse(..., mode="eval").
        symbols (dict):        Cache of SymPy symbols created so far.
        allow_symbols (bool):  False to reject variable names (numbers only).
        counter (list[int]):   One-item list counting nodes (size limit).

    Returns:
        sympy.Expr: The expression for this node.

    Raises:
        ToolboxError: If the node is not allowed or the formula is too big.
    """
    sp = sympy()
    counter[0] += 1
    if counter[0] > MAX_EXPRESSION_NODES:
        raise ToolboxError("The formula is too complicated (too many parts).")

    if isinstance(node, ast.Expression):
        return _build(node.body, symbols, allow_symbols, counter)

    if isinstance(node, ast.Constant):
        if isinstance(node.value, bool) or not isinstance(node.value, (int, float)):
            raise ToolboxError(f"Only numbers are allowed in formulas, found {node.value!r}.")
        if isinstance(node.value, int):
            return sp.Integer(node.value)
        return sp.Rational(repr(node.value))  # exact: 0.1 -> 1/10

    if isinstance(node, ast.Name):
        constants = _constants()
        if node.id in constants:
            return constants[node.id]
        if node.id in _functions():
            raise ToolboxError(f"'{node.id}' is a function; use it with brackets, e.g. {node.id}(x).")
        if not allow_symbols:
            raise ToolboxError(f"Unknown name '{node.id}'. Only numbers are allowed here.")
        if node.id.startswith("_") or len(node.id) > MAX_NAME_LENGTH or not _NAME_PATTERN.match(node.id):
            raise ToolboxError(f"'{node.id}' is not a valid variable name.")
        if node.id not in symbols:
            symbols[node.id] = sp.Symbol(node.id)
        return symbols[node.id]

    if isinstance(node, ast.BinOp):
        left = _build(node.left, symbols, allow_symbols, counter)
        right = _build(node.right, symbols, allow_symbols, counter)
        op = type(node.op)
        if op is ast.Add:
            return left + right
        if op is ast.Sub:
            return left - right
        if op is ast.Mult:
            return left * right
        if op is ast.Div:
            if right == 0:
                raise ToolboxError("Cannot divide by zero.")
            return left / right
        if op is ast.Pow:
            _check_power(left, right)
            return left ** right
        if op is ast.Mod:
            return sp.Mod(left, right)
        if op is ast.FloorDiv:
            return sp.floor(left / right)
        raise ToolboxError(f"The operator '{type(node.op).__name__}' is not allowed.")

    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.USub, ast.UAdd)):
        value = _build(node.operand, symbols, allow_symbols, counter)
        return -value if isinstance(node.op, ast.USub) else value

    if isinstance(node, ast.Call):
        # Maths notation: a one-letter variable (or constant) before brackets
        # means multiplication, e.g. n(n+1) = n*(n+1), pi(r^2) = pi*r^2.
        if (isinstance(node.func, ast.Name) and node.func.id not in _functions()
                and (len(node.func.id) == 1 or node.func.id in _constants())
                and len(node.args) == 1 and not node.keywords and allow_symbols):
            factor = _build(node.func, symbols, allow_symbols, counter)
            return factor * _build(node.args[0], symbols, allow_symbols, counter)
        if not isinstance(node.func, ast.Name) or node.func.id not in _functions():
            name = getattr(node.func, "id", "that")
            raise ToolboxError(f"Function '{name}' is not allowed. Allowed: {', '.join(sorted(_functions()))}.")
        if node.keywords:
            raise ToolboxError("Keyword arguments are not allowed in formulas.")
        args = [_build(arg, symbols, allow_symbols, counter) for arg in node.args]
        try:
            return _functions()[node.func.id](*args)
        except TypeError:
            raise ToolboxError(f"Wrong number of values given to {node.func.id}().")

    raise ToolboxError(f"'{type(node).__name__}' is not allowed in formulas.")


def parse_expression(expression, allow_symbols=True):
    """
    Safely turn maths text into a SymPy expression (never uses eval()).

    Accepts numbers, + - * / ** ^ % //, brackets, implicit multiplication
    ("3x", "2(x+1)"), variable names, the constants pi, e, I, oo, and the
    functions listed in _functions() (sin, cos, sqrt, log, ...).

    Inputs:
        expression (str):     The formula, e.g. "3x^2 + 2x - 5".
        allow_symbols (bool): False to allow numbers only. Default True.

    Returns:
        sympy.Expr: The expression, e.g. 3*x**2 + 2*x - 5.

    Raises:
        ToolboxError: If the text is empty, too long, invalid, or uses
                      anything that is not allowed.
    """
    if not isinstance(expression, str) or not expression.strip():
        raise ToolboxError("The formula must be non-empty text, e.g. '3x + 5'.")
    if len(expression) > MAX_EXPRESSION_LENGTH:
        raise ToolboxError(f"The formula is too long (max {MAX_EXPRESSION_LENGTH} characters).")
    prepared = prepare_text(expression.strip())
    try:
        tree = ast.parse(prepared, mode="eval")
    except SyntaxError:
        raise ToolboxError(f"'{expression}' is not a valid formula. Check brackets and operators.")
    return _build(tree, {}, allow_symbols, [0])


def parse_equation(equation):
    """
    Safely parse an equation such as "3x + 5 = 20".

    Inputs:
        equation (str): Text with exactly one "=" (or "=="). Without "=",
                        the text is treated as "<text> = 0".

    Returns:
        tuple[sympy.Expr, sympy.Expr]: (left side, right side).

    Raises:
        ToolboxError: If the text has more than one "=" or either side is invalid.
    """
    if not isinstance(equation, str) or not equation.strip():
        raise ToolboxError("The equation must be non-empty text, e.g. '3x + 5 = 20'.")
    body = equation.replace("==", "=")
    if any(sign in body for sign in ("<", ">", "!=")):
        raise ToolboxError("That looks like an inequality; use the inequality solver instead.")
    parts = body.split("=")
    if len(parts) == 1:
        return parse_expression(parts[0]), sympy().Integer(0)
    if len(parts) != 2:
        raise ToolboxError("An equation must have exactly one '=' sign.")
    return parse_expression(parts[0]), parse_expression(parts[1])


_RELATION_PATTERN = re.compile(r"(<=|>=|!=|<|>|≤|≥)")


def parse_relation(inequality):
    """
    Safely parse an inequality such as "2x - 3 > 7" or "x^2 <= 4".

    Inputs:
        inequality (str): Text with exactly one of < > <= >= ≤ ≥.

    Returns:
        sympy.Rel: The inequality as a SymPy relation.

    Raises:
        ToolboxError: If there is not exactly one comparison sign or a side is invalid.
    """
    if not isinstance(inequality, str) or not inequality.strip():
        raise ToolboxError("The inequality must be non-empty text, e.g. '2x - 3 > 7'.")
    pieces = _RELATION_PATTERN.split(inequality)
    if len(pieces) != 3:
        raise ToolboxError("An inequality must have exactly one of < > <= >=.")
    left, sign, right = pieces
    sign = {"≤": "<=", "≥": ">="}.get(sign, sign)
    if sign == "!=":
        raise ToolboxError("'!=' is not supported; use < > <= or >=.")
    lhs, rhs = parse_expression(left), parse_expression(right)
    sp = sympy()
    return {"<": sp.Lt, ">": sp.Gt, "<=": sp.Le, ">=": sp.Ge}[sign](lhs, rhs)


def pick_variable(expr, variable=None):
    """
    Choose which variable to solve for.

    Inputs:
        expr (sympy.Expr):     The expression or equation.
        variable (str | None): Name given by the caller, or None to pick
                               automatically (the only variable, or x).

    Returns:
        sympy.Symbol: The chosen variable.

    Raises:
        ToolboxError: If there is no variable, or several and none was chosen.
    """
    sp = sympy()
    free = sorted(expr.free_symbols, key=lambda s: s.name)
    if variable is not None:
        name = text(variable, "variable")
        for symbol in free:
            if symbol.name == name:
                return symbol
        return sp.Symbol(name)
    if not free:
        raise ToolboxError("There is no variable to solve for.")
    if len(free) == 1:
        return free[0]
    for symbol in free:
        if symbol.name == "x":
            return symbol
    raise ToolboxError(f"Several variables found ({', '.join(s.name for s in free)}); say which one with 'variable'.")


# ---------------------------------------------------------------------------
# 5. Result helpers
# ---------------------------------------------------------------------------

def to_result(expr):
    """
    Describe a SymPy result in three forms.

    Inputs:
        expr (sympy.Expr): The result.

    Returns:
        dict: {
            "exact": str            - exact form, e.g. "6*sqrt(2)",
            "decimal": float | dict | str | None
                                    - numeric value (dict for complex,
                                      "infinity" for oo, None if it still
                                      contains variables),
            "latex": str            - LaTeX form for nice display
        }
    """
    sp = sympy()
    result = {"exact": str(expr), "decimal": None, "latex": sp.latex(expr)}
    try:
        if expr in (sp.oo, -sp.oo, sp.zoo):
            result["decimal"] = {sp.oo: "infinity", -sp.oo: "-infinity"}.get(expr, "complex infinity")
        elif getattr(expr, "is_number", False):
            value = complex(sp.N(expr, 20))
            result["decimal"] = clean(value.real) if abs(value.imag) < 1e-12 else complex_to_dict(value)
    except (TypeError, ValueError):
        pass
    return result


def brief(expr):
    """
    Short two-form description of a SymPy value: exact text and decimal.

    Inputs:
        expr (sympy.Expr): The value.

    Returns:
        dict: {"exact": "sqrt(3)/2", "decimal": 0.866025403784}
    """
    return {"exact": str(expr), "decimal": to_result(expr)["decimal"]}


def pretty(expr):
    """
    Write an expression the way people write maths: x**2 -> x^2, 3*x -> 3x.

    Inputs:
        expr (sympy.Expr | str): The expression.

    Returns:
        str: Readable text.
    """
    written = str(expr).replace("**", "^")
    return re.sub(r"(?<![A-Za-z_\d.])(\d+)\*(?=[A-Za-z(])", r"\1", written)


def sympy_number(value, name="value"):
    """
    Turn a number or numeric text ("3/4", "sqrt(2)", "pi/6") into an exact
    SymPy number. Floats become exact fractions (0.1 -> 1/10).

    Inputs:
        value (int | float | str): The number.
        name (str):                Name for error messages.

    Returns:
        sympy.Expr: The exact number.

    Raises:
        ToolboxError: If it is not a number (variables are not allowed).
    """
    sp = sympy()
    if isinstance(value, bool):
        raise ToolboxError(f"'{name}' must be a number, got {value!r}.")
    if isinstance(value, int):
        return sp.Integer(value)
    if isinstance(value, float):
        number(value, name)
        return sp.Rational(repr(value))
    if isinstance(value, str):
        try:
            return parse_expression(value, allow_symbols=False)
        except ToolboxError as error:
            raise ToolboxError(f"'{name}': {error}")
    raise ToolboxError(f"'{name}' must be a number or numeric text like '3/4', got {value!r}.")


def symbol(name, real=False):
    """
    Create a SymPy symbol from a checked variable name.

    Inputs:
        name (str):  Variable name, e.g. "x".
        real (bool): True to tell SymPy the variable is a real number.

    Returns:
        sympy.Symbol: The symbol.

    Raises:
        ToolboxError: If the name is not a valid variable name.
    """
    checked = text(name, "variable")
    if checked.startswith("_") or len(checked) > MAX_NAME_LENGTH or not _NAME_PATTERN.match(checked):
        raise ToolboxError(f"'{name}' is not a valid variable name.")
    return sympy().Symbol(checked, real=True) if real else sympy().Symbol(checked)


def as_real(expr):
    """
    Replace every variable in an expression with a real-valued variable of
    the same name (needed for solving over the real numbers).

    Inputs:
        expr (sympy.Expr): The expression.

    Returns:
        sympy.Expr: The same expression with real symbols.
    """
    sp = sympy()
    return expr.subs({s: sp.Symbol(s.name, real=True) for s in expr.free_symbols if not s.is_real})


def number_value(expr):
    """
    Convert a numeric SymPy expression to a tidy Python number.

    Inputs:
        expr (sympy.Expr): A numeric expression.

    Returns:
        int | float | dict: int if it is a whole number, a float otherwise,
                            or {"real", "imag"} if complex.
    """
    sp = sympy()
    if getattr(expr, "is_Integer", False):
        return int(expr)
    value = complex(sp.N(expr, 20))
    if abs(value.imag) > 1e-12:
        return complex_to_dict(value)
    return clean(value.real)


def set_to_text(solution_set):
    """
    Turn a SymPy solution set into readable text, e.g. "(5, ∞)",
    "(-∞, -2] ∪ [2, ∞)", "all real numbers" or "no solution".

    Inputs:
        solution_set (sympy.Set): The set to describe.

    Returns:
        str: The readable form.
    """
    sp = sympy()

    def bound(value):
        """
        Write one interval end point, using ∞ / -∞ for infinities.

        Inputs:
            value (sympy.Expr): The end point.

        Returns:
            str: Its text.
        """
        if value == sp.oo:
            return "∞"
        if value == -sp.oo:
            return "-∞"
        return str(value)

    if solution_set == sp.S.Reals:
        return "all real numbers"
    if solution_set == sp.S.EmptySet:
        return "no solution"
    if isinstance(solution_set, sp.Interval):
        left = "(" if solution_set.left_open or solution_set.start == -sp.oo else "["
        right = ")" if solution_set.right_open or solution_set.end == sp.oo else "]"
        return f"{left}{bound(solution_set.start)}, {bound(solution_set.end)}{right}"
    if isinstance(solution_set, sp.Union):
        return " ∪ ".join(set_to_text(part) for part in solution_set.args)
    if isinstance(solution_set, sp.FiniteSet):
        def order(item):
            """
            Sort key that puts numbers in numeric order and symbolic items last.

            Inputs:
                item (sympy.Expr): A set element.

            Returns:
                tuple: The sort key.
            """
            try:
                value = complex(sp.N(item))
                return (0, value.real, value.imag, str(item))
            except (TypeError, ValueError):
                return (1, 0, 0, str(item))  # symbolic items after numbers
        return "{" + ", ".join(str(item) for item in sorted(solution_set, key=order)) + "}"
    return str(solution_set)


# ---------------------------------------------------------------------------
# 6. Time limits
# ---------------------------------------------------------------------------

def time_limited(seconds=DEFAULT_TIME_LIMIT):
    """
    Decorator that stops waiting for slow work after a time limit.

    The work runs in a background (daemon) thread. If it does not finish in
    time, the caller gets a clear ToolboxError straight away. Note: Python
    cannot forcibly stop a thread, so the abandoned calculation may keep
    using CPU in the background until it finishes; it never blocks the
    program and is discarded on exit. (A separate process could be killed,
    but starting one and re-loading SymPy costs 2-3 seconds on Windows for
    every call, which would make every symbolic operation slow.)

    Inputs:
        seconds (float): Time limit in seconds. Default 10.

    Returns:
        callable: A decorator for the slow function.
    """
    def decorator(func):
        """
        Add the time limit to a function.

        Inputs:
            func (callable): The slow function.

        Returns:
            callable: The time-limited version.
        """
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            """
            Run the function in a background thread and wait at most the time limit.

            Inputs:
                *args, **kwargs: Passed straight to the function.

            Returns:
                Whatever the function returns (errors are re-raised here).
            """
            outcome = {}

            def target():
                """
                Thread body: run the function and store its result or error.

                Inputs:
                    None.

                Returns:
                    None (the outcome goes into the shared 'outcome' dict).
                """
                try:
                    outcome["value"] = func(*args, **kwargs)
                except BaseException as error:  # pass any error back to the caller
                    outcome["error"] = error

            worker = threading.Thread(target=target, daemon=True)
            worker.start()
            worker.join(seconds)
            if worker.is_alive():
                raise ToolboxError(f"This problem is too complex to solve within {seconds} seconds.")
            if "error" in outcome:
                raise outcome["error"]
            return outcome["value"]
        return wrapper
    return decorator
