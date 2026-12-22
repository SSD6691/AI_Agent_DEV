"""
toolbox/chemistry/_base.py

The chemistry calculators' building blocks. The shared ones (significant-figure rounding, "solve for the missing
one", vector and choice checks) live in toolbox/science.py, used by every science subject; this file adds the
chemistry decorator and re-exports the rest so the chemistry modules can import everything from one place.

    chemistry_operation(level, topic, example)  the shared decorator with subject="chemistry"
"""

from ..maths._core import integer, number, number_list, positive, sympy, text      # noqa: F401 (re-exported)
from ..science import SIGNIFICANT, angle_rad, pick, solve_missing, subject_operation, tidy, vector  # noqa: F401


def chemistry_operation(level, topic, example=None):
    """
    Decorator that registers a chemistry calculator in the shared registry.

    Inputs:
        level (str):        One of the registry's LEVELS ("primary", "middle", "high", "university", ...).
        topic (str):        The topic, a group name from the study roadmap, e.g. "Quantities".
        example (str|None): A short usage example.

    Returns:
        callable: The decorator.
    """
    return subject_operation("chemistry", level, topic, example)
