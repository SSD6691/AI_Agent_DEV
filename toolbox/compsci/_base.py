"""
toolbox/compsci/_base.py

The computer-science calculators' building blocks. The shared science helpers (significant-figure rounding,
choice checks) live in toolbox/science.py; this file adds the computer-science decorator and a few input checks
that the CS modules need often, and re-exports the rest so every module imports from one place.

    cs_operation(level, topic, example)   the shared decorator with subject="cs"
    text_list(values, name, ...)          checks a list of strings
    int_list(values, name, ...)           checks a list of whole numbers
    limited_text(value, name, limit)      checks text and caps its length (parsers never get huge input)
    bits_of(value, width)                 an integer as a string of 0s and 1s, padded to a width

Nothing here runs user code: code, formulas, SQL and regular expressions given to the CS calculators are parsed
by small parsers or by Python's ast module, or run in a locked-down in-memory database, never executed.
"""

from ..errors import ToolboxError
from ..maths._core import integer, number, number_list, positive, sympy, text        # noqa: F401 (re-exported)
from ..science import SIGNIFICANT, pick, subject_operation, tidy                       # noqa: F401 (re-exported)


def cs_operation(level, topic, example=None):
    """
    Decorator that registers a computer-science calculator in the shared registry.

    Inputs:
        level (str):        One of the registry's LEVELS ("primary", "middle", "high", "university", ...).
        topic (str):        The topic, a group name from the study roadmap's cs stages, e.g. "Data representation".
        example (str|None): A short usage example.

    Returns:
        callable: The decorator.
    """
    return subject_operation("cs", level, topic, example)


def text_list(values, name="values", minimum=1, maximum=10_000):
    """
    Check that a value is a list of non-empty strings.

    Inputs:
        values (list[str]): The list to check.
        name (str):         Name used in error messages.
        minimum (int):      Fewest items allowed.
        maximum (int):      Most items allowed.

    Returns:
        list[str]: The strings, stripped.

    Raises:
        ToolboxError: If it is not a list of text of an allowed length.
    """
    if not isinstance(values, (list, tuple)):
        raise ToolboxError(f"'{name}' must be a list of text, got {type(values).__name__}.")
    if not minimum <= len(values) <= maximum:
        raise ToolboxError(f"'{name}' must contain between {minimum} and {maximum:,} items.")
    return [text(item, f"{name}[{index}]") for index, item in enumerate(values)]


def int_list(values, name="values", minimum=1, maximum=10_000, low=None, high=None):
    """
    Check that a value is a list of whole numbers, optionally each within a range.

    Inputs:
        values (list[int]): The list to check.
        name (str):         Name used in error messages.
        minimum (int):      Fewest items allowed.
        maximum (int):      Most items allowed.
        low (int | None):   Smallest allowed item.
        high (int | None):  Largest allowed item.

    Returns:
        list[int]: The numbers.

    Raises:
        ToolboxError: If it is not a list of whole numbers of an allowed length and range.
    """
    if not isinstance(values, (list, tuple)):
        raise ToolboxError(f"'{name}' must be a list of whole numbers, got {type(values).__name__}.")
    if not minimum <= len(values) <= maximum:
        raise ToolboxError(f"'{name}' must contain between {minimum} and {maximum:,} numbers.")
    return [integer(item, f"{name}[{index}]", low, high) for index, item in enumerate(values)]


def limited_text(value, name="value", limit=20_000, strip=True):
    """
    Check that a value is non-empty text no longer than a limit.

    Inputs:
        value (str):  The text.
        name (str):   Name used in error messages.
        limit (int):  The most characters allowed.
        strip (bool): Remove surrounding spaces (False keeps code indentation and line ends).

    Returns:
        str: The text.

    Raises:
        ToolboxError: If it is not text, is empty or is too long.
    """
    if not isinstance(value, str) or not value.strip():
        raise ToolboxError(f"'{name}' must be non-empty text, got {value!r}.")
    if len(value) > limit:
        raise ToolboxError(f"'{name}' is too long ({len(value):,} characters; the limit is {limit:,}).")
    return value.strip() if strip else value


def bits_of(value, width):
    """
    Write a non-negative integer in binary, padded with zeros to a width.

    Inputs:
        value (int): The number (0 or more).
        width (int): The number of bits.

    Returns:
        str: For example bits_of(5, 8) -> "00000101".
    """
    return format(value, "b").zfill(width)
