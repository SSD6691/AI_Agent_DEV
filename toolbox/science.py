"""
toolbox/science.py

Shared building blocks for the science calculators (toolbox/physics, toolbox/chemistry and, later,
toolbox/compsci). They register in the same registry as the maths library (toolbox/maths/_core.py) with their
own subject, so listing, searching, help and compute work the same way for every subject.

    subject_operation(subject, level, topic, example)  the @operation decorator for a subject
    tidy(value)                               rounds floats to 10 significant figures (science numbers range from
                                              1e-31 to 1e30, so the maths library's fixed decimal places would
                                              wipe out small values), recursively through dicts and lists;
                                              NumPy numbers become plain Python numbers
    solve_missing(values, build, units)       solves a relation for the one quantity left as None, e.g.
                                              Ohm's law with voltage and current given -> resistance
    vector(value, name)                       checks a 2-D or 3-D vector
    angle_rad(degrees)                        degrees -> radians
    pick(options, value, name)                checks a choice from a fixed list

Every function raises ToolboxError on bad input and never prints.
"""

import inspect
import math
import re

from .errors import ToolboxError
from .maths._core import integer, number, number_list, operation, positive, sympy, text   # noqa: F401 (re-exported)

SIGNIFICANT = 10          # significant figures kept in results


def subject_operation(subject, level, topic, example=None):
    """
    Decorator that registers a science calculator in the shared registry (wrapped with safe(), like maths).

    Inputs:
        subject (str):      "physics", "chemistry" or "cs".
        level (str):        One of the registry's LEVELS ("primary", "middle", "high", "university", ...).
        topic (str):        The topic, ideally a group name from the study roadmap, e.g. "Mechanics".
        example (str|None): A short usage example.

    Returns:
        callable: The decorator. The registry's one-line summary is the docstring's first sentence (science
        docstrings wrap, so the first line alone could stop mid-sentence).
    """
    register = operation(level, topic, example, subject=subject)

    def decorator(func):
        """
        Register the function, then set its summary to the first sentence of the docstring's first paragraph.

        Inputs:
            func (callable): The calculator.

        Returns:
            callable: The registered (safe) function.
        """
        wrapped = register(func)
        from .maths._core import REGISTRY
        doc = inspect.getdoc(func) or ""
        paragraph = " ".join(line.strip() for line in doc.split("\n\n")[0].splitlines())
        match = re.search(r"^(.+?[.!?])(\s+[A-Z(\"]|$)", paragraph)
        summary = match.group(1) if match else paragraph
        if func.__name__ in REGISTRY:
            REGISTRY[func.__name__]["summary"] = summary if len(summary) <= 300 else summary[:297].rstrip() + "..."
        return wrapped

    return decorator


def tidy(value, digits=SIGNIFICANT):
    """
    Round results to a number of significant figures, through dicts, lists and tuples.

    Inputs:
        value (object): A number, dict, list, tuple or anything else (returned unchanged).
        digits (int):   Significant figures to keep (default 10).

    Returns:
        object: The same structure with tidy numbers: floats rounded, NumPy scalars made plain Python numbers,
        infinities shown as "∞" / "-∞" (JSON has no infinity), -0.0 shown as 0.0.
    """
    if isinstance(value, bool) or value is None or isinstance(value, str):
        return value
    if isinstance(value, dict):
        return {key: tidy(item, digits) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [tidy(item, digits) for item in value]
    if hasattr(value, "item") and not isinstance(value, (int, float)):     # NumPy scalar
        try:
            value = value.item()
        except (TypeError, ValueError):
            return value
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        if math.isnan(value):
            return "undefined"
        if math.isinf(value):
            return "∞" if value > 0 else "-∞"
        if value == 0:
            return 0.0
        return float(f"{value:.{digits}g}")
    return value


def vector(value, name="vector", sizes=(2, 3)):
    """
    Check a vector given as a list of numbers.

    Inputs:
        value (list[float]): The components.
        name (str):          Name used in error messages.
        sizes (tuple[int]):  Allowed lengths (default 2 or 3).

    Returns:
        list[float]: The components as floats.

    Raises:
        ToolboxError: If it is not a list of numbers of an allowed length.
    """
    items = number_list(value, name, minimum=min(sizes), maximum=max(sizes))
    if len(items) not in sizes:
        raise ToolboxError(f"'{name}' must have {' or '.join(map(str, sizes))} components, got {len(items)}.")
    return [float(v) for v in items]


def angle_rad(degrees, name="angle"):
    """
    Convert an angle in degrees to radians.

    Inputs:
        degrees (float): The angle in degrees.
        name (str):      Name used in error messages.

    Returns:
        float: The angle in radians.
    """
    return math.radians(number(degrees, name))


def pick(options, value, name="kind"):
    """
    Check that a text choice is one of the allowed options (case and spaces ignored).

    Inputs:
        options (iterable[str]): Allowed values.
        value (str):             The choice.
        name (str):              Name used in error messages.

    Returns:
        str: The matching option.

    Raises:
        ToolboxError: If the choice is not allowed.
    """
    choice = text(value, name).lower().replace(" ", "_").replace("-", "_")
    for option in options:
        if choice == option.lower():
            return option
    raise ToolboxError(f"'{name}' must be one of: {', '.join(options)} (got {value!r}).")


def solve_missing(values, build, units, positive_names=None, labels=None):
    """
    Solve a physics relation for the one quantity that is not given.

    Inputs:
        values (dict[str, float | None]): Every quantity of the relation; exactly one is None (the unknown).
        build (callable):                 Gets a dict of SymPy symbols (same keys) and returns the relation as
                                          an expression equal to zero, e.g. lambda s: s["V"] - s["I"] * s["R"].
        units (dict[str, str]):           The unit of each quantity, used in the result keys.
        positive_names (set | None):      Quantities that must be positive (None = all of them); solutions that
                                          make one of these zero or negative are dropped.
        labels (dict[str, str] | None):   Readable names for the keys (default: the keys themselves).

    Returns:
        dict: {"solved_for": name, "<name> (<unit>)": value, ...}. When two physical answers exist (for example
        two times in a quadratic) the unknown holds a list.

    Raises:
        ToolboxError: If not exactly one quantity is missing, a given value is not a number, or no physical
        answer exists.
    """
    sp = sympy()
    labels = labels or {key: key for key in values}
    missing = [key for key, value in values.items() if value is None]
    if len(missing) != 1:
        names = ", ".join(labels[key] for key in values)
        raise ToolboxError(f"Give every quantity but one ({names}); {len(missing)} are missing.")
    positive_names = set(values) if positive_names is None else set(positive_names)
    for key, value in values.items():
        if value is not None:
            number(value, labels[key])
            if key in positive_names and value <= 0:
                raise ToolboxError(f"'{labels[key]}' must be greater than zero, got {value}.")
    symbols = {key: sp.Symbol(key, real=True) for key in values}
    unknown = missing[0]
    known = {symbols[key]: (sp.Integer(value) if isinstance(value, int) else sp.Float(value, 30))
             for key, value in values.items() if value is not None}
    relation = build(symbols).subs(known)
    try:
        solutions = sp.solve(relation, symbols[unknown])
    except (NotImplementedError, ValueError, TypeError) as error:
        raise ToolboxError(f"Could not solve for {labels[unknown]}: {error}")
    found = []
    for solution in solutions:
        try:
            result = complex(sp.N(solution, 20))
        except (TypeError, ValueError):
            continue
        if abs(result.imag) > 1e-9 * max(1.0, abs(result.real)):
            continue
        if unknown in positive_names and result.real <= 0:
            continue
        found.append(result.real)
    if not found:
        raise ToolboxError(f"No physical value of {labels[unknown]} fits these numbers.")
    found = sorted(set(found))
    output = {"solved_for": labels[unknown]}
    for key, value in values.items():
        unit = units.get(key, "")
        label = f"{labels[key]} ({unit})" if unit else labels[key]
        output[label] = (found[0] if len(found) == 1 else found) if key == unknown else value
    return tidy(output)
