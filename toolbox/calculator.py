"""
toolbox/calculator.py

The single front door to all of the toolbox's mathematics: about 500
operations covering primary, middle and high school, university,
advanced/graduate maths (transforms, stochastic processes, optimisation,
game theory, logic, chaos, information theory, differential geometry) and
the maths of AI/ML (activations, losses, attention, optimisers, PCA, metrics).

The actual code lives in the toolbox/maths/ package (one file per area of
maths, see toolbox/maths/__init__.py). This file imports all of it and makes
every operation available directly on this module, so callers only ever need:

    from toolbox import calculator

    calculator.add(2, 3)                                   # 5
    calculator.to_roman(1994)                              # "MCMXCIV"
    calculator.compound_interest(1000, 5, 3)               # {"amount": 1157.63, ...}
    calculator.area_2d("trapezium", a=6, b=10, height=4)   # {"area": 32.0, ...}
    calculator.solve_linear("3x + 5 = 20")                 # {"solution": "5", "steps": [...]}

Finding your way around the hundreds of operations:

    calculator.list_operations(level="primary")     # browse by level/topic
    calculator.find_operations("compound interest") # search in plain English
    calculator.describe_operation("loan_emi")       # full documentation
    calculator.compute("loan_emi", principal=500000, annual_rate=9, months=60)
    calculator.coverage()                           # the whole syllabus and what is covered

Rules shared by every operation:
    - Functions RETURN values (JSON-friendly); they never print or ask for input.
    - Invalid input raises toolbox.ToolboxError with a clear message.
    - Formula text is read by a safe parser that never runs Python code.

Run `python -m toolbox.calculator` from the project folder to see a demo.
"""

from .errors import ToolboxError
from .maths import _core
from .maths.catalog import compute, coverage, describe_operation, find_operations, list_operations

# Expose every registered operation as calculator.<name>
globals().update({name: info["function"] for name, info in _core.REGISTRY.items()})

__all__ = ["ToolboxError", "compute", "coverage", "describe_operation", "find_operations",
           "list_operations"] + sorted(_core.REGISTRY)


if __name__ == "__main__":
    # Demo: runs only when this file is executed directly
    import json

    def show(label, value):
        """
        Print one demo line.

        Inputs:
            label (str): What is being shown.
            value (any): The result.

        Returns:
            None.
        """
        print(f"{label:<34}: {json.dumps(value, ensure_ascii=False)[:150]}")

    print(f"{len(_core.REGISTRY)} operations available\n")
    show("to_roman(1994)", to_roman(1994))                                      # noqa: F821
    show("number_to_words(1234567, indian)", number_to_words(1234567, "indian")["words"])  # noqa: F821
    show("order_of_operations", order_of_operations("3 + 4 × (2 - 1)^2")["steps"])  # noqa: F821
    show("fraction_calculate", fraction_calculate("1/2 + 3/4 × 2/3")["fraction"])  # noqa: F821
    show("fraction_to_decimal(1, 7)", fraction_to_decimal(1, 7)["decimal_text"])  # noqa: F821
    show("compound_interest(1000, 5, 3)", compound_interest(1000, 5, 3))       # noqa: F821
    show("convert_units(100, 'F', 'C')", convert_units(100, "F", "C")["result"])  # noqa: F821
    show("area_2d trapezium", area_2d("trapezium", a=6, b=10, height=4))       # noqa: F821
    show("solve_linear('3x + 5 = 20')", solve_linear("3x + 5 = 20")["solution"])  # noqa: F821
    show("next_in_pattern", next_in_pattern([2, 6, 12, 20, 30]))               # noqa: F821
    show("eigen_analysis [[2,1],[1,2]]", [e["value"]["exact"] for e in eigen_analysis([[2, 1], [1, 2]])["eigenvalues"]])  # noqa: F821
    show("laplace_transform('t^2 exp(-3t)')", laplace_transform("t^2 exp(-3t)")["F(s)"])  # noqa: F821
    show("nash_equilibria (prisoners)", nash_equilibria([[3, 0], [5, 1]], [[3, 5], [0, 1]])["equilibria"])  # noqa: F821
    show("softmax([2, 1, 0.1])", softmax([2, 1, 0.1])["probabilities"])        # noqa: F821
    show("coverage", f"{sum(t['available_now'] for t in coverage()['topics'])} syllabus lines available")
    show("find_operations('interest')", [r["name"] for r in find_operations("interest")])
    try:
        divide(1, 0)                                                            # noqa: F821
    except ToolboxError as error:
        show("divide(1, 0)", f"ToolboxError: {error}")
