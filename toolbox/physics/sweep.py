"""
toolbox/physics/sweep.py

parameter_sweep: run any calculator (physics or maths) for a list of values of one input - "how does the range
change with the launch angle?", "how does the period change with the length?" - and tabulate one output.
The runs are independent, so they are spread over threads with toolbox.parallel.map_threads (results come
back in order; a failing value is reported in its row instead of stopping the sweep).
"""

from .. import parallel
from ..errors import ToolboxError
from ._base import physics_operation, text, tidy

MAX_VALUES = 500


@physics_operation("high", "Practical work", 'parameter_sweep("projectile", "angle", [15, 30, 45, 60, 75], '
                                             '{"speed": 20}, "range (m)")')
def parameter_sweep(operation, parameter, values, inputs=None, output=None):
    """
    Run one calculator for many values of one input (in parallel threads) and tabulate the result.

    Inputs:
        operation (str):        A registered operation, e.g. "projectile" or "pendulum_period".
        parameter (str):        The input to vary, e.g. "angle".
        values (list):          Up to 500 values for it.
        inputs (dict | None):   The other inputs, fixed, e.g. {"speed": 20}.
        output (str | None):    One key of the result to tabulate, e.g. "range (m)" (None = the whole result).

    Returns:
        dict: {"operation", "parameter", "output", "rows": [{"value", "result"} or {"value", "error"}],
        "best": {"value", "result"} (largest numeric output)}.

    Raises:
        ToolboxError: If the operation is unknown or the inputs are not a dict.
    """
    from ..maths.catalog import compute, _lookup
    name = text(operation, "operation")
    _lookup(name)                                          # unknown names raise with suggestions
    key = text(parameter, "parameter")
    if not isinstance(values, (list, tuple)) or not 1 <= len(values) <= MAX_VALUES:
        raise ToolboxError(f"'values' must be a list of 1-{MAX_VALUES} values.")
    fixed = dict(inputs or {})
    if not isinstance(fixed, dict):
        raise ToolboxError("'inputs' must be a dict of the other inputs.")
    if name == "parameter_sweep":
        raise ToolboxError("A sweep cannot sweep itself.")

    def run(item):
        """
        One run of the operation.

        Inputs:
            item (object): The value of the varied input.

        Returns:
            object: The result, or the chosen output.
        """
        result = compute(name, **{**fixed, key: item})
        if output is None:
            return result
        if not isinstance(result, dict) or output not in result:
            raise ToolboxError(f"The result has no '{output}'.")
        return result[output]

    rows = []
    for item, (status, result) in zip(values, parallel.map_threads(run, values)):
        rows.append({"value": item, "result": result} if status == "ok" else {"value": item, "error": str(result)})
    numeric = [r for r in rows if isinstance(r.get("result"), (int, float)) and not isinstance(r.get("result"), bool)]
    best = max(numeric, key=lambda r: r["result"]) if numeric else None
    return tidy({"operation": name, "parameter": key, "output": output, "rows": rows, "best": best})
