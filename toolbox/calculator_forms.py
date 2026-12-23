"""
toolbox/calculator_forms.py

Everything the 🧮 Calculator page needs to show any of the toolbox's calculators (mathematics, physics,
chemistry, computer science) as a ready-to-use form, without one line of page code per calculator.

What happens in this file:
  - load_subjects() imports the four subject packages so every calculator is in the shared registry
    (toolbox/maths/_core.py REGISTRY). A package that fails to import is reported, never fatal.
  - catalogue(subject) groups a subject's calculators by roadmap stage (primary school -> PhD) and topic.
  - form_fields(name) reads the calculator's inputs (its Python signature) and its example call, e.g.
    "compound_interest(1000, 5, 3)", and returns one field per input, already filled with the example value
    (or the default). Examples are read with a safe parser: plain values and simple arithmetic only, never code.
  - parse_value(text, kind) turns what the visitor typed back into a value: numbers, lists, matrices,
    dictionaries, True/False and simple arithmetic ("2**61 - 1"); anything else stays text (formulas such as
    "3x + 5 = 20" are text on purpose - the calculators parse them safely themselves).
  - run(name, texts) checks the fields, calls the calculator through catalog.compute() in a worker thread
    with a time limit (so one slow calculation cannot freeze the page), and returns the result and the time.
  - result_view(value) splits a result into the headline values, the steps and the rest, for display.

Nothing here uses an AI model: every answer comes from the toolbox's own code.
"""

import ast
import concurrent.futures
import functools
import importlib
import inspect
import math
import operator
import time

from toolbox.errors import ToolboxError
from toolbox.maths import _core
from toolbox.maths import catalog

SUBJECT_PACKAGES = {"math": "toolbox.calculator", "physics": "toolbox.physics", "chemistry": "toolbox.chemistry",
                    "cs": "toolbox.compsci"}
TIME_LIMIT = 30                      # seconds one calculation may take on the page
MAX_INPUT_CHARS = 20_000             # longest text accepted in one field
MAX_POWER_EXPONENT = 10_000          # 2**61 is fine, 10**10**10 is not
MISSING = object()                   # marks an empty field
_EXECUTOR = concurrent.futures.ThreadPoolExecutor(max_workers=4, thread_name_prefix="calculator")
_BINARY = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv,
           ast.FloorDiv: operator.floordiv, ast.Mod: operator.mod, ast.Pow: operator.pow}
_UNARY = {ast.UAdd: operator.pos, ast.USub: operator.neg}
_NAMES = {"pi": math.pi, "e": math.e, "inf": math.inf}


# ---------------------------------------------------------------------------
# Loading the subjects
# ---------------------------------------------------------------------------
@functools.lru_cache(maxsize=1)
def load_subjects():
    """
    Import the four subject packages so that all their calculators are registered.

    Inputs:
        None.

    Returns:
        dict: {subject key: None when loaded, or the error text when the package could not be imported}.
    """
    problems = {}
    for subject, module in SUBJECT_PACKAGES.items():
        try:
            importlib.import_module(module)
            problems[subject] = None
        except Exception as error:                     # one broken subject must not hide the others
            problems[subject] = f"{type(error).__name__}: {error}"
    return problems


def stage_of(level):
    """
    The roadmap stage a registry level belongs to ("advanced" and "ml" are master's work).

    Inputs:
        level (str): A registry level, e.g. "high" or "advanced".

    Returns:
        str: A stage key from toolbox.subjects.STAGES.
    """
    from toolbox.subjects import LEVEL_TO_STAGE
    return LEVEL_TO_STAGE.get(level, "high")


@functools.lru_cache(maxsize=8)
def catalogue(subject):
    """
    A subject's calculators grouped by stage and topic, in roadmap order.

    Inputs:
        subject (str): "math", "physics", "chemistry" or "cs".

    Returns:
        dict: {stage key: {topic: [operation names, alphabetical]}}; stages without calculators are left out.

    Raises:
        ToolboxError: For an unknown subject.
    """
    from toolbox.subjects import STAGES
    if subject not in SUBJECT_PACKAGES:
        raise ToolboxError(f"Unknown subject '{subject}'. Choose from: {', '.join(SUBJECT_PACKAGES)}.")
    load_subjects()
    grouped = {stage: {} for stage in STAGES}
    for name, info in _core.REGISTRY.items():
        if info.get("subject", "math") != subject:
            continue
        grouped[stage_of(info["level"])].setdefault(info["topic"], []).append(name)
    return {stage: {topic: sorted(names) for topic, names in sorted(topics.items())}
            for stage, topics in grouped.items() if topics}


def counts():
    """
    How many calculators each subject has.

    Inputs:
        None.

    Returns:
        dict: {subject key: number of calculators}.
    """
    load_subjects()
    totals = {subject: 0 for subject in SUBJECT_PACKAGES}
    for info in _core.REGISTRY.values():
        subject = info.get("subject", "math")
        if subject in totals:
            totals[subject] += 1
    return totals


def search(query, subject, limit=20):
    """
    Calculators of one subject that match plain words, best first.

    Inputs:
        query (str):   Words such as "compound interest" or "half life".
        subject (str): A subject key.
        limit (int):   Most results (1-50).

    Returns:
        list[str]: Operation names (empty when nothing matches or the query has no meaningful word).
    """
    load_subjects()
    try:
        return [row["name"] for row in catalog.find_operations(query, limit=limit, subject=subject)]
    except ToolboxError:
        return []


def describe(name):
    """
    What the page shows about one calculator.

    Inputs:
        name (str): The operation name.

    Returns:
        dict: {"name", "title", "level", "stage", "topic", "summary", "inputs", "example", "documentation",
               "subject"}.

    Raises:
        ToolboxError: If there is no such calculator.
    """
    load_subjects()
    entry = catalog.describe_operation(name)
    info = _core.REGISTRY[name]
    entry.update({"title": name.replace("_", " ").capitalize(), "stage": stage_of(info["level"]),
                  "subject": info.get("subject", "math")})
    return entry


# ---------------------------------------------------------------------------
# Safe reading of values
# ---------------------------------------------------------------------------
def _evaluate(node):
    """
    Work out a parsed value: constants, lists, tuples, dictionaries, sets, signs and arithmetic on numbers.

    Inputs:
        node (ast.AST): A parsed expression.

    Returns:
        any: The value.

    Raises:
        ValueError: For anything else (names, calls, attributes ...), so no code can ever run.
    """
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, (ast.List, ast.Tuple, ast.Set)):
        values = [_evaluate(item) for item in node.elts]
        return tuple(values) if isinstance(node, ast.Tuple) else (set(values) if isinstance(node, ast.Set) else values)
    if isinstance(node, ast.Dict):
        return {_evaluate(k): _evaluate(v) for k, v in zip(node.keys, node.values)}
    if isinstance(node, ast.Name) and node.id in _NAMES:
        return _NAMES[node.id]
    if isinstance(node, ast.UnaryOp) and type(node.op) in _UNARY:
        value = _evaluate(node.operand)
        if not isinstance(value, (int, float, complex)) or isinstance(value, bool):
            raise ValueError("signs only go in front of numbers")
        return _UNARY[type(node.op)](value)
    if isinstance(node, ast.BinOp) and type(node.op) in _BINARY:
        left, right = _evaluate(node.left), _evaluate(node.right)
        numbers = (int, float, complex)
        if not (isinstance(left, numbers) and isinstance(right, numbers)) or isinstance(left, bool) \
                or isinstance(right, bool):
            raise ValueError("arithmetic only works on numbers")
        if isinstance(node.op, ast.Pow) and abs(right) > MAX_POWER_EXPONENT:
            raise ValueError("the power is too large")
        return _BINARY[type(node.op)](left, right)
    raise ValueError(f"'{type(node).__name__}' is not a plain value")


def literal(text):
    """
    Read a plain value written as Python/JSON text: 5, -2.5, 2**61 - 1, [1, 2], [[1, 0], [0, 1]], {"a": 1}, True.

    Inputs:
        text (str): The text.

    Returns:
        any: The value.

    Raises:
        ValueError: When the text is not a plain value (it may still be fine as text).
    """
    if len(text) > MAX_INPUT_CHARS:
        raise ValueError("the text is too long")
    try:
        tree = ast.parse(text.strip(), mode="eval")
    except SyntaxError as error:
        raise ValueError(str(error)) from None
    try:
        return _evaluate(tree.body)
    except (ArithmeticError, TypeError, OverflowError) as error:
        raise ValueError(str(error)) from None


def parse_value(text, kind="value"):
    """
    Turn what was typed into a field back into the value the calculator expects.

    Inputs:
        text (str):  The field's text.
        kind (str):  "text" (always text: the example used text here, e.g. a formula or a chemical formula),
                     "value" (a plain value when it reads as one, otherwise text), "many" (several values for
                     an input such as hcf(*numbers): "12, 18" or "[12, 18]") or "keywords" (named extra inputs:
                     "a=6, b=10, height=4").

    Returns:
        any: The value; MISSING for an empty field; for "many" a list; for "keywords" a dict.

    Raises:
        ToolboxError: When "keywords" text cannot be read.
    """
    text = "" if text is None else str(text)
    if not text.strip():
        return MISSING
    if kind == "text":
        stripped = text.strip()
        if len(stripped) >= 2 and stripped[0] == stripped[-1] and stripped[0] in "'\"":
            return stripped[1:-1]
        return stripped
    if kind == "keywords":
        try:
            call = ast.parse(f"f({text})", mode="eval").body
            if call.args:
                raise ValueError("write every extra input as name=value")
            return {item.arg: _evaluate(item.value) for item in call.keywords if item.arg}
        except (SyntaxError, ValueError, ArithmeticError) as error:
            raise ToolboxError(f"Write the extra inputs as name=value, separated by commas (e.g. a=6, b=10). "
                               f"({error})") from None
    try:
        value = literal(text)
    except ValueError:
        value = text.strip()
    if kind == "many":
        if isinstance(value, (list, tuple, set)):
            return list(value)
        return [value]
    return value


def show_value(value, kind="value"):
    """
    Write a value as field text (the reverse of parse_value): text stays as it is, other values as literals.

    Inputs:
        value (any): The value.
        kind (str):  The field kind (see parse_value).

    Returns:
        str: The text for the field ("" for an empty value).
    """
    if value is MISSING or value is inspect.Parameter.empty:
        return ""
    if kind == "keywords" and isinstance(value, dict):
        return ", ".join(f"{k}={show_value(v)}" for k, v in value.items())
    if kind == "many" and isinstance(value, (list, tuple)):
        return ", ".join(show_value(v) for v in value)
    if isinstance(value, str):
        if kind == "text":
            return value
        try:                                           # "5" as text must stay text, so keep its quotes
            literal(value)
            return repr(value)
        except ValueError:
            return value
    return repr(value)


# ---------------------------------------------------------------------------
# Forms
# ---------------------------------------------------------------------------
def example_inputs(name):
    """
    The inputs used in a calculator's example call, by input name.

    Inputs:
        name (str): The operation name.

    Returns:
        dict: {input name: value}; for an input such as *numbers a list; for **extras a dict. Empty when the
              example is missing or cannot be read safely.
    """
    info = _core.REGISTRY.get(name)
    if not info or not info.get("example"):
        return {}
    try:
        call = ast.parse(str(info["example"]).strip(), mode="eval").body
        if not isinstance(call, ast.Call):
            return {}
        args = [_evaluate(a) for a in call.args]
        kwargs = {k.arg: _evaluate(k.value) for k in call.keywords if k.arg}
        bound = inspect.signature(info["function"]).bind_partial(*args, **kwargs)
        return dict(bound.arguments)
    except Exception:                                  # an unreadable example just means empty fields
        return {}


def form_fields(name):
    """
    One form field per calculator input, filled with the example's value (or the input's default).

    Inputs:
        name (str): The operation name.

    Returns:
        list[dict]: [{"name", "label", "kind" ("text" | "value" | "many" | "keywords"), "required" (bool),
                      "text" (the starting text), "help"}] in the calculator's order.

    Raises:
        ToolboxError: If there is no such calculator.
    """
    load_subjects()
    if name not in _core.REGISTRY:
        catalog.describe_operation(name)               # raises with "did you mean"
    func = _core.REGISTRY[name]["function"]
    example = example_inputs(name)
    fields = []
    for parameter in inspect.signature(func).parameters.values():
        value = example.get(parameter.name, parameter.default)
        if parameter.kind is inspect.Parameter.VAR_POSITIONAL:
            kind, required, hint = "many", True, "Several values, separated by commas."
        elif parameter.kind is inspect.Parameter.VAR_KEYWORD:
            kind, required, hint = "keywords", False, "Extra named inputs, e.g. a=6, b=10."
        else:
            kind = "text" if isinstance(value, str) else "value"
            required = parameter.default is inspect.Parameter.empty
            hint = ("Text (a formula, a name or a word)." if kind == "text" else
                    "A number, a list such as [1, 2, 3], a matrix such as [[1, 0], [0, 1]], True/False, or text.")
            if not required:
                hint += f" Leave empty for the default ({show_value(parameter.default)})."
        fields.append({"name": parameter.name, "label": parameter.name.replace("_", " "), "kind": kind,
                       "required": required, "text": show_value(value, kind), "help": hint})
    return fields


def build_inputs(name, texts):
    """
    Read every field of a calculator's form into its inputs.

    Inputs:
        name (str):   The operation name.
        texts (dict): {input name: the text typed into its field}.

    Returns:
        dict: Inputs for catalog.compute() (empty optional fields are left out so the defaults apply).

    Raises:
        ToolboxError: When a required field is empty or the extra inputs cannot be read.
    """
    inputs = {}
    for field in form_fields(name):
        value = parse_value(texts.get(field["name"], ""), field["kind"])
        if value is MISSING:
            if field["required"]:
                raise ToolboxError(f"Fill in '{field['label']}'.")
            continue
        if field["kind"] == "keywords":
            clash = sorted(set(value) & set(inputs))
            if clash:
                raise ToolboxError(f"'{', '.join(clash)}' is already a field of its own.")
            inputs.update(value)
        else:
            inputs[field["name"]] = value
    return inputs


def run(name, texts, time_limit=TIME_LIMIT):
    """
    Work out a calculator from the form's texts, in a worker thread with a time limit.

    Inputs:
        name (str):        The operation name.
        texts (dict):      {input name: field text}.
        time_limit (float): Seconds allowed.

    Returns:
        dict: {"result": the calculator's answer, "seconds": float, "inputs": the values used}.

    Raises:
        ToolboxError: For empty or wrong inputs, a calculator error, or when it takes too long.
    """
    inputs = build_inputs(name, texts)
    started = time.perf_counter()
    job = _EXECUTOR.submit(catalog.compute, name, **dict(inputs))
    try:
        result = job.result(timeout=time_limit)
    except concurrent.futures.TimeoutError:
        raise ToolboxError(f"'{name}' took longer than {time_limit:g} s. Try smaller inputs.") from None
    except ToolboxError:
        raise
    except Exception as error:                         # safe() should catch everything, but never crash the page
        raise ToolboxError(f"'{name}' failed: {type(error).__name__}: {error}") from None
    return {"result": result, "seconds": round(time.perf_counter() - started, 3), "inputs": inputs}


def result_view(value):
    """
    Split a calculator's answer for display: short headline values, the steps, and everything else.

    Inputs:
        value (any): The calculator's answer.

    Returns:
        dict: {"headline": [(name, text)] for short plain values, "steps": [str], "details": the remaining
               value (dict, list or None)}.
    """
    if not isinstance(value, dict):
        if isinstance(value, (list, tuple)) and len(str(value)) > 120:
            return {"headline": [], "steps": [], "details": list(value)}
        return {"headline": [("answer", str(value))], "steps": [], "details": None}
    headline, details, steps = [], {}, []
    for key, item in value.items():
        if key in ("steps", "working", "explanation") and isinstance(item, (list, tuple)):
            steps = [str(step) for step in item]
        elif isinstance(item, (int, float, str, bool)) and len(str(item)) <= 80 and len(headline) < 8:
            headline.append((str(key).replace("_", " "), str(item)))
        else:
            details[key] = item
    return {"headline": headline, "steps": steps, "details": details or None}
