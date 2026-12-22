"""
toolbox/physics/_base.py

The physics calculators' building blocks. The shared ones (significant-figure rounding, "solve for the missing
one", vector and choice checks) live in toolbox/science.py, used by every science subject; this file adds the
physics decorator and re-exports the rest so the physics modules can import everything from one place.

    physics_operation(level, topic, example)  the shared decorator with subject="physics"
"""

from ..maths._core import integer, number, number_list, positive, sympy, text      # noqa: F401 (re-exported)
from ..science import SIGNIFICANT, angle_rad, pick, solve_missing, subject_operation, tidy, vector  # noqa: F401


def physics_operation(level, topic, example=None):
    """
    Decorator that registers a physics calculator in the shared registry.

    Inputs:
        level (str):        One of the registry's LEVELS ("primary", "middle", "high", "university", ...).
        topic (str):        The topic, a group name from the study roadmap, e.g. "Mechanics".
        example (str|None): A short usage example.

    Returns:
        callable: The decorator.
    """
    return subject_operation("physics", level, topic, example)
