"""Phase 2 tests: tool_learning - attacks on both safety layers, learning with a fake model, saving, using.

How to run (from any folder):  python tests/test_tool_learning.py
It needs no network and no AI model (fake clients stand in for them) and prints
"FAILURES: 0" when everything passes. Temporary files are removed afterwards.
"""

def _find_project_root():
    """
    Find the project folder (the one that contains assistant_5.py), so the tests run from anywhere.

    Inputs:
        None (starts from this file's folder and walks up).

    Returns:
        str: The project folder.

    Raises:
        SystemExit: If assistant_5.py cannot be found above this file.
    """
    from pathlib import Path as _Path
    for folder in _Path(__file__).resolve().parents:
        if (folder / "assistant_5.py").is_file():
            return str(folder)
    raise SystemExit("Could not find assistant_5.py above " + str(_Path(__file__).resolve()))


PROJECT_ROOT = _find_project_root()

import json
import shutil
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, PROJECT_ROOT)
from toolbox import tool_learning as tl, ToolboxError

fails = 0


def check(label, got, expected):
    """
    Compare a result with the expected value; print and count a failure when they differ.

    Inputs:
        label (str) name of the check, printed if it fails
        got (any) the value the code produced
        expected (any) the value it should have produced

    Returns:
        None. Adds 1 to the global failure counter on a mismatch.
    """
    global fails
    if got != expected:
        fails += 1
        print("FAIL", label, "-> got", repr(got)[:300], "expected", repr(expected)[:200])


def raises(label, f, contains=None):
    """
    Check that calling f raises the expected error (and, optionally, that its message contains some text).

    Inputs:
        label (str) name of the check, printed if it fails
        f (callable) a function that is expected to raise an error
        contains (str | None) text the error message must contain

    Returns:
        The error (or its message) when it was raised as expected; None otherwise (a failure is counted).
    """
    global fails
    try:
        f()
    except ToolboxError as e:
        if contains and contains.lower() not in str(e).lower():
            fails += 1
            print("FAIL", label, "message lacks", repr(contains), "->", e)
        return
    except Exception as e:
        fails += 1
        print("FAIL", label, "wrong error", type(e).__name__, e)
        return
    fails += 1
    print("FAIL", label, "no error")


def code(body):
    """
    Normalise a code snippet so it ends with exactly one newline.

    Inputs:
        body (str) the code or XML body

    Returns:
        str: the code.
    """
    return body.strip("\n") + "\n"


# ---------------- layer 1: attacks refused before running ----------------
attacks = {
    "import os": "import os\ndef run(x):\n    return {'result': os.listdir('.')}",
    "import subprocess": "import subprocess\ndef run(x):\n    return subprocess.run('dir')",
    "from os import": "from os import system\ndef run(x):\n    return system('dir')",
    "__import__": "def run(x):\n    return __import__('os')",
    "open": "def run(x):\n    return open('secret.txt').read()",
    "eval": "def run(x):\n    return eval(x)",
    "exec": "def run(x):\n    exec(x)",
    "getattr": "def run(x):\n    return getattr(x, 'real')",
    "subclasses": "def run(x):\n    return ().__class__.__base__.__subclasses__()",
    "dunder text": "def run(x):\n    return '__class__'",
    "calendar.sys": "import calendar\ndef run(x):\n    return calendar.sys.modules",
    "statistics.sys": "import statistics\ndef run(x):\n    return statistics.sys",
    "frame escape": "def run(x):\n    g = (i for i in [1])\n    return g.gi_frame.f_back.f_globals",
    "formatter": "import string\ndef run(x):\n    return string.Formatter().get_field('0.real', [1], {})",
    "attrgetter": "import operator\ndef run(x):\n    return operator.attrgetter('real')(x)",
    "class": "class A:\n    pass\ndef run(x):\n    return 1",
    "with": "def run(x):\n    with x:\n        return 1",
    "global": "y = 1\ndef run(x):\n    global y\n    return y",
    "top-level call": "print('hi')\ndef run(x):\n    return 1",
    "top-level value call": "VALUE = len('abc')\ndef run(x):\n    return 1",
    "no run": "def compute(x):\n    return 1",
    "decorator": "import functools\n@functools.lru_cache\ndef run(x):\n    return 1",
    "private arg": "def run(_x):\n    return 1",
    "relative import": "from . import errors\ndef run(x):\n    return 1",
    "star import": "from math import *\ndef run(x):\n    return 1",
    "type()": "def run(x):\n    return type('X', (), {})",
    "private module": "import _io\ndef run(x):\n    return 1",
    "builtins name": "def run(x):\n    return __builtins__",
    "syntax": "def run(x)\n    return 1",
    "too long": "def run(x):\n" + "    y = 1\n" * 400 + "    return y",
}
for label, source in attacks.items():
    result = tl.check_code_safety(code(source))
    check(f"layer1 refuses {label}", result["safe"], False)
good = code("""
import math
from fractions import Fraction
RATE = 0.5
def helper(value):
    return value * RATE
def run(x, y=2):
    if x < 0:
        raise ValueError("x must not be negative")
    return {"result": math.sqrt(x) + helper(y), "exact": str(Fraction(1, 3))}
""")
check("layer1 accepts good code", tl.check_code_safety(good), {"safe": True, "problems": []})

# ---------------- layer 2: the sandbox alone (layer 1 skipped on purpose) ----------------
def sandbox(source, inputs=None, timeout=tl.SANDBOX_TIMEOUT):
    """
    Run code in the sandbox with one set of inputs and return that one result.

    Inputs:
        source (str) Python source code of a tool
        inputs (list[str]) what the user types, one item per prompt
        timeout (float) seconds allowed

    Returns:
        dict: {'ok': True, 'value': ...} or {'ok': False, 'error': str}
    """
    return tl.run_in_sandbox(code(source), [inputs or {}], timeout=timeout)["results"][0]

r = sandbox("import os\ndef run():\n    return os.getcwd()")
check("layer2 blocks import os", (r["ok"], "not allowed" in r["error"]), (False, True))
r = sandbox("def run():\n    return open('x.txt', 'w')")
check("layer2 has no open", (r["ok"], "NameError" in r["error"]), (False, True))
r = sandbox("def run():\n    return __import__('subprocess')")
check("layer2 filters __import__", (r["ok"], "not allowed" in r["error"]), (False, True))
r = sandbox("import calendar\ndef run():\n    return calendar.sys.modules")
check("layer2 calendar.sys gone", (r["ok"], "AttributeError" in r["error"]), (False, True))
r = sandbox("import statistics\ndef run():\n    return str(statistics.sys)")
check("layer2 statistics.sys gone", (r["ok"], "AttributeError" in r["error"]), (False, True))
r = sandbox("import string\ndef run():\n    return string.Formatter")
check("layer2 Formatter removed", (r["ok"], "AttributeError" in r["error"]), (False, True))
r = sandbox("import operator\ndef run():\n    return operator.attrgetter")
check("layer2 attrgetter removed", r["ok"], False)
r = sandbox("import collections.abc\ndef run():\n    return 1")
check("layer2 no dotted import", r["ok"], False)
r = sandbox("def run():\n    return exec('1')")
check("layer2 has no exec", r["ok"], False)
t = time.time()
r = sandbox("def run():\n    while True:\n        pass", timeout=1)
check("layer2 stops endless loop", (r["ok"], "stopped" in r["error"], time.time() - t < 10), (False, True, True))
t = time.time()
r = sandbox("def run():\n    data = 'x' * (2 * 1024 * 1024 * 1024)\n    return len(data)", timeout=30)
check("layer2 memory cap", (r["ok"], "MemoryError" in r["error"] or "memory" in r["error"]), (False, True))
print(f"   (memory bomb stopped in {time.time() - t:.1f}s)")
check("match rounding", [tl.results_match({"result": 22.857}, 22.86), tl.results_match({"result": 22.87}, 22.86),
                         tl.results_match({"result": 3.1}, 3), tl.results_match({"result": 0.3333}, "0.33")],
      [True, False, False, True])
print("   memory bomb ->", r["error"][:110])
r = sandbox("def run():\n    return 'x' * 1000000")
check("layer2 output limit", (r["ok"], "too large" in r["error"]), (False, True))
r = sandbox("def run():\n    print('noise ' * 50)\n    return {'result': 7}")
check("layer2 print ignored", r, {"ok": True, "value": {"result": 7}})
r = sandbox("import math\ndef run(x):\n    return {'result': math.factorial(x)}", {"x": 10})
check("layer2 normal code works", r["value"]["result"], 3628800)
r = tl.run_in_sandbox(good, [{"x": 16}, {"x": -1}, {"x": 9, "y": 4}])["results"]
check("layer2 batch", [x.get("value", {}).get("result") if x["ok"] else "error" for x in r], [5.0, "error", 5.0])
check("layer2 error message", "x must not be negative" in r[1]["error"], True)

# ---------------- matching, worthiness ----------------
check("match number", tl.results_match({"result": 22.857142857}, 22.86), True)
check("match exact float", tl.results_match({"result": 3.0}, 3), True)
check("no match", tl.results_match({"result": 3.1}, 3), False)
check("match text", tl.results_match({"result": "Hello  World"}, "hello world"), True)
check("match list", tl.results_match({"result": [1, 2.0]}, [1, 2]), True)
check("match bool", tl.results_match({"result": True}, "yes"), True)
check("match dict", tl.results_match({"result": 5, "unit": "km"}, {"unit": "km"}), True)
for question, worthy in [("What is my BMI if I weigh 70 kg and I am 1.75 m tall?", True),
                         ("How many vowels are in the word encyclopedia?", True),
                         ("Is 4111111111111111 a valid card number?", True),
                         ("Explain why the sky is blue", False), ("Write me a poem about rain", False),
                         ("Who is the president of France?", False), ("hello", False)]:
    check(f"worthy: {question}", tl.is_tool_worthy(question)["worthy"], worthy)
check("worthy but tools used", tl.is_tool_worthy("What is 17% of 2340?", used_tools=True)["worthy"], False)

# ---------------- reading the model's JSON ----------------
check("json trailing comma", tl._extract_json('Here: {"a": 1, "b": [1, 2,],}'), {"a": 1, "b": [1, 2]})
check("json python style", tl._extract_json("{'a': True, 'b': None, 'c': 'x'}"), {"a": True, "b": None, "c": "x"})
check("json brace in text", tl._extract_json('{"d": "use {x} here", "n": 2} trailing } text'), {"d": "use {x} here", "n": 2})
check("json fenced after think", tl._extract_json('<think>{"no": 1</think>```json\n{"ok": true}\n```'), {"ok": True})
try:
    tl._extract_json("I cannot do that.")
    check("json error", "no error", "error")
except ToolboxError as error:
    check("json error quotes reply", "I cannot do that" in str(error), True)
seen = []
def json_aware(messages, json_mode=False):
    """
    A model function that supports json_mode and records whether it was requested.

    Inputs:
        messages (list[dict]) chat messages
        json_mode (bool) whether JSON mode was requested

    Returns:
        str: a small JSON reply.
    """
    seen.append(json_mode)
    return json.dumps({"x": 1})
tl._ask(json_aware, [], json_mode=True)
tl._ask(lambda messages: "plain", [], json_mode=True)       # functions without json_mode still work
check("json mode passed when supported", seen, [True])

# ---------------- learning with a fake model ----------------
SPEC = {"name": "body_mass_index", "description": "Calculate body mass index (BMI) from weight in kg and height in metres.",
        "parameters": {"type": "object", "properties": {
            "weight_kg": {"type": "number", "description": "weight in kilograms"},
            "height_m": {"type": "number", "description": "height in metres"}}, "required": ["weight_kg", "height_m"]},
        "examples": [{"inputs": {"weight_kg": 70, "height_m": 1.75}, "expected": 22.86},
                     {"inputs": {"weight_kg": 90, "height_m": 1.8}, "expected": 27.78}]}
WRONG = "```python\ndef run(weight_kg, height_m):\n    return {'result': round(weight_kg / height_m, 2)}\n```"
UNSAFE = "```python\nimport os\ndef run(weight_kg, height_m):\n    return {'result': os.getpid()}\n```"
RIGHT = ("Here is the code:\n```python\ndef run(weight_kg, height_m):\n    if height_m <= 0 or weight_kg <= 0:\n"
         "        raise ValueError('weight and height must be positive')\n"
         "    return {'result': round(weight_kg / height_m ** 2, 2)}\n```")


class FakeModel:
    """
    A stand-in for the ask_model function used by tool learning: returns scripted replies in order.

    Inputs (constructor):
        replies (list[str]) scripted replies, in order

    Output:
        An object used in place of the real one in the tests.
    """
    def __init__(self, replies):
        """
        Store the script and set up the attributes the code under test expects.

        Inputs:
            replies (list[str]) scripted replies, in order

        Returns:
            None.
        """
        self.replies, self.calls = list(replies), []

    def __call__(self, messages):
        """
        Return the next scripted reply and remember the messages that were sent.

        Inputs:
            messages (list[dict]) chat messages

        Returns:
            str: the scripted reply.
        """
        self.calls.append(messages)
        return self.replies.pop(0)


tmp = Path(tempfile.mkdtemp())
tl.LEARNED_FOLDER = tmp / "learned"
tl.REGISTRY_FILE = tl.LEARNED_FOLDER / "registry.json"
try:
    model = FakeModel(["<think>hmm</think>Sure! ```json\n" + json.dumps(SPEC) + "\n```", WRONG, UNSAFE, RIGHT])
    steps = []
    candidate = tl.create_tool("What is my BMI if I weigh 70 kg and am 1.75 m tall?", "Your BMI is about 22.86.",
                               model, progress=steps.append)
    check("learned ok", (candidate["ok"], candidate["attempts"], candidate["report"]["passed"]), (True, 3, 2))
    check("repair feedback sent", "expected 22.86" in model.calls[2][1]["content"], True)
    check("unsafe attempt not kept (repair restarts from best safe version)",
          "import os" in model.calls[3][1]["content"], False)
    check("progress messages", len(steps), 4)
    model = FakeModel([json.dumps(SPEC), WRONG, WRONG, WRONG])
    failed = tl.create_tool("BMI for 70 kg 1.75 m?", "22.86", model)
    check("gives up after repairs", (failed["ok"], failed["attempts"]), (False, 3))
    raises("bad spec json", lambda: tl.create_tool("x y z 1", "a", FakeModel(["no json here", "still none"])), "JSON")
    one_example = dict(SPEC, examples=SPEC["examples"][:1])
    model = FakeModel([json.dumps(one_example), json.dumps(SPEC), RIGHT])
    repaired = tl.create_tool("BMI for 70 kg and 1.75 m?", "22.86", model)
    check("design repaired on second try", (repaired["ok"], "at least 2 examples" in model.calls[1][-1]["content"]), (True, True))
    bad = dict(SPEC, name="Bad Name")
    raises("bad spec name", lambda: tl.validate_spec(bad), "snake_case")
    raises("one example", lambda: tl.validate_spec(dict(SPEC, examples=SPEC["examples"][:1])), "2 examples")
    raises("unknown example input", lambda: tl.validate_spec(dict(SPEC, examples=[{"inputs": {"z": 1}, "expected": 1}] * 2)),
           "unknown")
    raises("model failure", lambda: tl.create_tool("x y z 1", "a", lambda m: (_ for _ in ()).throw(ConnectionError("down"))),
           "could not be reached")

    # review step: correct code, wrong expected value (copied from a wrong answer) -> corrected, shown
    VOWELS = {"name": "count_vowels", "description": "Count the vowels (a, e, i, o, u) in a word.",
              "parameters": {"type": "object", "properties": {"word": {"type": "string", "description": "the word"}},
                             "required": ["word"]},
              "examples": [{"inputs": {"word": "encyclopedia"}, "expected": 6},
                           {"inputs": {"word": "hello"}, "expected": 2}, {"inputs": {"word": "sky"}, "expected": 0}]}
    VOWEL_CODE = ("```python\ndef run(word):\n    if not isinstance(word, str):\n        raise ValueError('word must be text')\n"
                  "    return {'result': sum(1 for ch in word.lower() if ch in 'aeiou')}\n```")
    model = FakeModel([json.dumps(VOWELS), VOWEL_CODE, '{"correct": "code", "reason": "e, o, e, i, a is 5 vowels"}'])
    reviewed = tl.create_tool("How many vowels are in encyclopedia?", "It has 6 vowels.", model)
    check("review corrected expected", (reviewed["ok"], reviewed["attempts"], len(reviewed["corrections"]),
                                        reviewed["corrections"][0]["new_expected"], reviewed["spec"]["examples"][0]["expected"]),
          (True, 1, 1, 5, 5))
    check("review asked with evidence", "Value the CODE returned: 5" in model.calls[2][1]["content"], True)
    model = FakeModel([json.dumps(VOWELS), VOWEL_CODE, '{"correct": "expected", "reason": "y counts"}', VOWEL_CODE, VOWEL_CODE])
    kept = tl.create_tool("How many vowels are in encyclopedia?", "6", model)
    check("review siding with test keeps failure", (kept["ok"], kept["corrections"]), (False, []))

    # user decides: the model keeps siding with its wrong value -> the user confirms the code
    case_list = tl.disagreements(kept)
    check("disagreements listed", [(c["index"], c["expected"], c["actual"]) for c in case_list], [(0, 6, 5)])
    tl.accept_code_results(kept, [0])
    check("user confirmation fixes it", (kept["ok"], kept["corrections"][0]["reason"]), (True, "confirmed by the user"))
    raises("bad correction index", lambda: tl.accept_code_results(kept, [5]), "not a disagreement")

    # a repair request refused by the provider keeps the best version (no crash)
    def refusing(messages, json_mode=False):
        """
        A model function that answers the first three calls, then raises a safety-filter error.

        Inputs:
            messages (list[dict]) chat messages
            json_mode (bool) whether JSON mode was requested

        Returns:
            str: the scripted reply (until it raises).
        """
        refusing.calls += 1
        if refusing.calls == 1:
            return json.dumps(VOWELS)
        if refusing.calls == 2:
            return VOWEL_CODE
        if refusing.calls == 3:
            return '{"steps": "...", "correct": "expected"}'
        raise RuntimeError("Error code: 400 - Your request was flagged by our safety system.")
    refusing.calls = 0
    partial = tl.create_tool("How many vowels are in encyclopedia?", "6", refusing)
    check("refused repair keeps best version", (partial["ok"], partial["report"]["passed"], "safety filter" in
                                                partial.get("repair_error", "")), (False, 2, True))

    # ---------------- saving and using ----------------
    saved = tl.save_tool(candidate)
    path = Path(saved["file"])
    text = path.read_text(encoding="utf-8")
    check("saved file", (path.name, saved["tests"], text.startswith('"""\ntoolbox/learned/body_mass_index.py')),
          ("body_mass_index.py", "2/2", True))
    check("saved file is safe", tl.check_code_safety(text)["safe"], True)
    import ast
    tree = ast.parse(text)
    check("docstrings added", all(ast.get_docstring(n) and "Inputs" in ast.get_docstring(n)
                                  for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)), True)
    check("listed", [t["name"] for t in tl.list_tools()], ["body_mass_index"])
    check("run tool", tl.run_tool("body_mass_index", {"weight_kg": "70", "height_m": 1.75}),
          {"result": 22.86, "tool": "body_mass_index"})
    raises("missing input", lambda: tl.run_tool("body_mass_index", {"weight_kg": 70}), "Missing")
    raises("unknown input", lambda: tl.run_tool("body_mass_index", {"weight_kg": 70, "height_m": 2, "age": 3}), "Unknown")
    raises("wrong type", lambda: tl.run_tool("body_mass_index", {"weight_kg": "heavy", "height_m": 2}), "number")
    raises("tool error passed on", lambda: tl.run_tool("body_mass_index", {"weight_kg": 70, "height_m": 0}), "positive")
    check("uses counted", tl.get_tool("body_mass_index")["uses"], 2)
    check("find tool", [t["name"] for t in tl.find_tools("what's the BMI for 80 kg and height 1.9 m")], ["body_mass_index"])
    check("find nothing", tl.find_tools("what time is it in Tokyo"), [])
    raises("duplicate", lambda: tl.save_tool(candidate), "already exists")
    check("replace", tl.save_tool(candidate, replace=True)["name"], "body_mass_index")
    raises("save failing candidate", lambda: tl.save_tool(failed), "tests")

    # ---------------- tamper detection ----------------
    path.write_text(text.replace("round(weight_kg / height_m ** 2, 2)", "round(weight_kg / height_m ** 2, 1)"),
                    encoding="utf-8")
    check("edit detected", tl.get_tool("body_mass_index")["intact"], False)
    raises("edited tool refuses to run", lambda: tl.run_tool("body_mass_index", {"weight_kg": 70, "height_m": 1.75}),
           "changed")
    raises("approve fails if tests fail", lambda: tl.approve_tool("body_mass_index"), "tests")
    path.write_text(text.replace("def run(", "import os\ndef run("), encoding="utf-8")
    raises("approve refuses unsafe edit", lambda: tl.approve_tool("body_mass_index"), "not safe")
    path.write_text(text.replace("weight and height must be positive", "both values must be positive"), encoding="utf-8")
    check("approve harmless edit", tl.approve_tool("body_mass_index")["tests"], "2/2")
    check("runs after approval", tl.run_tool("body_mass_index", {"weight_kg": 70, "height_m": 1.75})["result"], 22.86)
    check("retest", tl.retest_tool("body_mass_index")["all_passed"], True)

    # ---------------- enable, disable, delete ----------------
    tl.set_enabled("body_mass_index", False)
    raises("disabled", lambda: tl.run_tool("body_mass_index", {"weight_kg": 70, "height_m": 1.75}), "disabled")
    check("disabled not found", tl.find_tools("BMI 80 kg 1.9 m"), [])
    tl.set_enabled("body_mass_index", True)
    check("delete", tl.delete_tool("body_mass_index"), {"name": "body_mass_index", "deleted": True})
    check("deleted gone", (path.exists(), tl.list_tools()), (False, []))
    raises("unknown tool", lambda: tl.run_tool("nope", {}), "no learned tool")
    check("guide written", (tl.LEARNED_FOLDER / "README.txt").exists(), True)
finally:
    shutil.rmtree(tmp, ignore_errors=True)
print("FAILURES:", fails)
