"""
toolbox/tool_learning.py

Lets an AI assistant LEARN NEW TOOLS: when a question cannot be answered by
any existing tool, the AI model writes a small Python tool for that kind of
question. The tool is checked, tested in a sandbox and - only after the user
approves - saved in toolbox/learned/, so similar questions are answered by
real code in future instead of the model's guesswork.

Designed to be called by other scripts (assistant_5.py): functions RETURN
results and never print or ask for input. The AI model is passed in as a
function, ask_model(messages) -> str, so this file works with any model and
can be tested without one.

How a tool is learned (create_tool):
    1. SPEC  - the model designs the tool from the question and its answer:
               name, description, inputs (JSON schema) and 2-4 examples with
               the expected result.
    2. CODE  - the model writes one function: def run(...) -> {"result": ...}.
    3. CHECK - check_code_safety() reads the code WITHOUT running it and refuses
               anything outside a strict whitelist (details below).
    4. TEST  - the examples run in the sandbox; results are compared with the
               expected values (numbers with a small tolerance).
    4b.REVIEW- if the code passes some examples but not others, the model is
               shown each disagreement and asked whether the code or the
               EXPECTED value is wrong (expected values are often copied from a
               wrong answer). Corrected examples are returned in "corrections"
               so the user sees them before approving.
    5. REPAIR- problems and failed tests go back to the model (at most
               MAX_REPAIRS times).
    6. The candidate (spec, code, check and test results) is RETURNED. Nothing
       is saved until the caller (after the user approves) calls save_tool().

Safety - two independent layers:
    Layer 1, before running (check_code_safety):
        - only these modules may be imported: ALLOWED_MODULES (maths, dates,
          text and data helpers from the standard library)
        - forbidden: open, exec, eval, compile, __import__, input, getattr,
          setattr, delattr, globals, locals, vars, type, super, dir, breakpoint ...
        - no names or attributes starting with "_" (blocks tricks such as
          ().__class__.__subclasses__()), no text containing "__", and no
          attributes that reach other modules, frames or text-based lookups
          (sys, os, modules, gi_frame, f_back, f_globals, get_field, attrgetter ...)
        - no classes, async code, global/nonlocal or "with" blocks
        - top level may only hold imports, constants and functions
        - at most MAX_CODE_LINES lines
    Layer 2, while running (run_in_sandbox):
        - a SEPARATE Python process started with -I -S (isolated: no user
          site-packages, no current folder on the import path), in an empty
          temporary folder, with a minimal environment
        - only a whitelist of safe built-in functions exists inside it, and
          imports are filtered again: an allowed module is replaced by a copy
          holding only its public functions/classes (no submodules, so no
          calendar.sys.modules["os"]) and without text-based attribute lookups
        - Windows: a job object caps memory (MEMORY_LIMIT) and forbids starting
          other processes; Linux/macOS: the same with resource limits
        - a time limit (the process is killed when it runs too long) and a
          limit on the size of the output
    Saved tools also carry a SHA-256 fingerprint in the registry. If a saved
    file is edited by hand, the tool refuses to run until it is re-approved
    (approve_tool), which repeats the safety check.

What this file provides:
    is_tool_worthy(question, used_tools)  - could a tool answer questions like this?
    check_code_safety(code)               - layer 1 check: {"safe", "problems"}
    run_in_sandbox(code, inputs_list)     - layer 2: run run(**inputs) safely
    test_code(code, examples)             - run examples and compare with expected values
    draft_spec(...) / draft_code(...)     - ask the model for a design / code
    create_tool(question, answer, ask_model, ...) - the whole learning process (not saved)
    review_failures(...)                  - ask the model: code or expected value wrong?
    disagreements(candidate)              - failed examples where code and example simply disagree
    accept_code_results(candidate, idx)   - the user says the code is right: fix those examples, retest
    save_tool(candidate)                  - save an approved tool
    list_tools() / get_tool(name)         - what has been learned
    find_tools(query)                     - learned tools that match a question
    run_tool(name, inputs)                - use a learned tool (always in the sandbox)
    retest_tool(name), set_enabled(name, on), approve_tool(name), delete_tool(name)

Files:
    toolbox/learned/<name>.py         one file per learned tool (never imported)
    toolbox/learned/registry.json     descriptions, inputs, examples, fingerprints, usage

All functions raise ToolboxError with a clear message on invalid input.
"""

import ast
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import threading
import time
from datetime import datetime
from pathlib import Path

from .errors import ToolboxError

LEARNED_FOLDER = Path(__file__).resolve().parent / "learned"
REGISTRY_FILE = LEARNED_FOLDER / "registry.json"

ALLOWED_MODULES = {"math", "cmath", "statistics", "decimal", "fractions", "datetime", "calendar", "re", "string",
                   "itertools", "functools", "collections", "json", "textwrap", "unicodedata", "operator", "bisect",
                   "heapq"}
FORBIDDEN_NAMES = {"open", "exec", "eval", "compile", "__import__", "input", "getattr", "setattr", "delattr",
                   "globals", "locals", "vars", "type", "super", "dir", "breakpoint", "help", "exit", "quit",
                   "memoryview", "object", "classmethod", "staticmethod", "property", "id", "hash"}
SAFE_BUILTINS = ["abs", "all", "any", "ascii", "bin", "bool", "bytes", "callable", "chr", "complex", "dict",
                 "divmod", "enumerate", "filter", "float", "format", "frozenset", "hex", "int", "isinstance",
                 "issubclass", "iter", "len", "list", "map", "max", "min", "next", "oct", "ord", "pow", "print",
                 "range", "repr", "reversed", "round", "set", "slice", "sorted", "str", "sum", "tuple", "zip",
                 "ValueError", "TypeError", "KeyError", "IndexError", "ZeroDivisionError", "ArithmeticError",
                 "OverflowError", "Exception", "StopIteration", "RuntimeError", "LookupError", "NotImplementedError",
                 "True", "False", "None"]
# Attribute names refused even though they do not start with "_": module links (calendar.sys ...),
# frame/traceback internals (generator.gi_frame.f_back ...) and attribute lookups by text
FORBIDDEN_ATTRIBUTES = {"sys", "os", "modules", "system", "builtins", "subprocess", "mro", "format_map",
                        "gi_frame", "gi_code", "gi_yieldfrom", "cr_frame", "cr_code", "cr_await", "ag_frame",
                        "ag_code", "f_back", "f_globals", "f_locals", "f_builtins", "f_code", "tb_frame", "tb_next",
                        "Formatter", "get_field", "attrgetter", "methodcaller", "load_module", "loader", "spec"}
# Removed from modules inside the sandbox as well
SANDBOX_REMOVED = {"string": ["Formatter", "Template"], "operator": ["attrgetter", "methodcaller"]}
MEMORY_LIMIT = 512 * 1024 * 1024       # bytes per sandbox process (Windows job object / POSIX rlimit)
PARAMETER_TYPES = {"number", "integer", "string", "boolean", "array"}

MAX_CODE_LINES = 300
MAX_CODE_CHARS = 15_000
MAX_OUTPUT_CHARS = 100_000
SANDBOX_TIMEOUT = 5            # seconds per call
MAX_REPAIRS = 2
MAX_EXAMPLES = 4
MAX_TOOLS = 200

_registry_lock = threading.Lock()

# The program that runs inside the sandbox process. It receives {"code", "calls"} as JSON
# on stdin and prints {"results": [...]} as JSON. It never reads files or the network.
_RUNNER = r'''
import builtins, io, json, sys, types
ALLOWED = set(%(allowed)r)
SAFE = %(safe)r
LIMIT = %(limit)d
REMOVED = %(removed)r
real_import = builtins.__import__
proxies = {}

def make_proxy(module):
    """
    Make a restricted copy of a module: only its public functions and classes.

    Inputs:
        module (module): The real, allowed module (e.g. math).

    Returns:
        module: A new module object without private names, submodules (no calendar.sys)
                or the names listed in REMOVED.
    """
    proxy = types.ModuleType(module.__name__)
    for key in dir(module):
        if key.startswith("_") or key in REMOVED.get(module.__name__, ()):
            continue
        value = getattr(module, key)
        if not isinstance(value, types.ModuleType):
            setattr(proxy, key, value)
    return proxy

def guarded_import(name, globals=None, locals=None, fromlist=(), level=0):
    """
    Replacement for __import__ inside the sandbox: allowed modules only, as restricted copies.

    Inputs:
        name (str): Module name; globals, locals, fromlist, level: as for __import__.

    Returns:
        module: The restricted copy made by make_proxy().

    Raises:
        ImportError: If the module is not allowed (or is a relative/dotted import).
    """
    if level != 0 or "." in name or name not in ALLOWED:
        raise ImportError("module '%%s' is not allowed in a learned tool" %% name)
    if name not in proxies:
        proxies[name] = make_proxy(real_import(name))
    return proxies[name]

payload = json.loads(sys.stdin.read())
safe_builtins = {name: getattr(builtins, name) for name in SAFE if hasattr(builtins, name)}
safe_builtins["__import__"] = guarded_import
env = {"__builtins__": safe_builtins, "__name__": "learned_tool"}
real_stdout = sys.stdout
sys.stdout = io.StringIO()                       # the tool's own print() output is ignored
results = []
try:
    exec(compile(payload["code"], "learned_tool.py", "exec"), env)
    function = env.get("run")
    if not callable(function):
        raise RuntimeError("the code does not define run()")
    for inputs in payload["calls"]:
        try:
            value = function(**inputs)
            results.append({"ok": True, "value": value})
        except Exception as error:
            results.append({"ok": False, "error": "%%s: %%s" %% (type(error).__name__, error)})
except Exception as error:
    results = [{"ok": False, "error": "%%s: %%s" %% (type(error).__name__, error)}] * len(payload["calls"])
sys.stdout = real_stdout
text = json.dumps({"results": results}, default=str)
if len(text) > LIMIT:
    text = json.dumps({"results": [{"ok": False, "error": "the result is too large"}] * len(results)})
sys.stdout.write(text)
'''


# ---------------------------------------------------------------------------
# Deciding whether a question deserves a tool
# ---------------------------------------------------------------------------
_NOT_WORTHY = re.compile(
    r"\b(why|explain|opinion|think|feel|story|poem|joke|essay|history of|who (?:is|was|are)|meaning of|advice"
    r"|recommend|suggest|news|latest|weather|stock price|price of|review|summari[sz]e|translate|describe|compare"
    r"|what do you|tell me about|write (?:a|an|me|my))\b", re.IGNORECASE)
_WORTHY = re.compile(
    r"\b(convert|calculat|compute|how many|how much|count|format|between|difference|valid|check if|is it a"
    r"|split|reverse|sort|average|total|percentage|ratio|days?|weeks?|months?|years?|age|bmi|score|grade"
    r"|encode|decode|checksum|parse|extract|round|units?|miles?|km|kg|pounds?|celsius|fahrenheit|°|isbn|iban"
    r"|luhn|palindrome|anagram|vowels?|words?|characters?|letters?)\b|\d", re.IGNORECASE)


def is_tool_worthy(question, used_tools=False):
    """
    Guess whether a small Python tool could answer questions like this one.

    Good candidates are precise, repeatable tasks (conversions, date maths,
    formulas, text processing, validity checks). Opinions, explanations,
    creative writing and current events are not.

    Inputs:
        question (str):    The user's question.
        used_tools (bool): True if existing tools already answered it.

    Returns:
        dict: {"worthy": bool, "reason": str}
    """
    if not isinstance(question, str) or not question.strip():
        return {"worthy": False, "reason": "There is no question."}
    if used_tools:
        return {"worthy": False, "reason": "Existing tools already answered it."}
    if _NOT_WORTHY.search(question):
        return {"worthy": False, "reason": "It asks for an explanation, opinion, writing or current information."}
    if len(question.split()) < 3:
        return {"worthy": False, "reason": "The question is too short to design a tool from."}
    if _WORTHY.search(question):
        return {"worthy": True, "reason": "It is a precise, repeatable task that code can do exactly."}
    return {"worthy": False, "reason": "It does not look like a calculation, conversion or check."}


# ---------------------------------------------------------------------------
# Layer 1: reading the code without running it
# ---------------------------------------------------------------------------
def _contains_call(node):
    """
    Check whether an expression calls anything (constants at the top level may not).

    Inputs:
        node (ast.AST): An expression.

    Returns:
        bool: True if it contains a function call.
    """
    return any(isinstance(child, ast.Call) for child in ast.walk(node))


def check_code_safety(code):
    """
    Check generated tool code WITHOUT running it (safety layer 1).

    Inputs:
        code (str): Python source code of a tool.

    Returns:
        dict: {"safe": bool, "problems": list[str] (each with a line number when known)}
    """
    problems = []
    if not isinstance(code, str) or not code.strip():
        return {"safe": False, "problems": ["The code is empty."]}
    if len(code) > MAX_CODE_CHARS or code.count("\n") + 1 > MAX_CODE_LINES:
        return {"safe": False, "problems": [f"The code is longer than {MAX_CODE_LINES} lines / {MAX_CODE_CHARS} characters."]}
    try:
        tree = ast.parse(code)
    except SyntaxError as error:
        return {"safe": False, "problems": [f"Line {error.lineno}: syntax error: {error.msg}"]}

    def problem(node, message):
        """
        Record one problem with its line number.

        Inputs:
            node (ast.AST): Where the problem is.
            message (str):  What is wrong.

        Returns:
            None.
        """
        problems.append(f"Line {getattr(node, 'lineno', '?')}: {message}")

    has_run = False
    for node in tree.body:
        if isinstance(node, ast.FunctionDef):
            has_run = has_run or node.name == "run"
        elif isinstance(node, (ast.Import, ast.ImportFrom)):
            pass
        elif isinstance(node, (ast.Assign, ast.AnnAssign)):
            if node.value is not None and _contains_call(node.value):
                problem(node, "top-level values must be plain constants (no function calls)")
        elif isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant) and isinstance(node.value.value, str):
            pass                                     # a docstring
        else:
            problem(node, f"only imports, constants and functions are allowed at the top level "
                          f"(found {type(node).__name__})")
    if not has_run:
        problems.append("The code must define a function called run().")

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name.split(".")[0] not in ALLOWED_MODULES:
                    problem(node, f"import of '{alias.name}' is not allowed")
        elif isinstance(node, ast.ImportFrom):
            if node.level or not node.module or node.module.split(".")[0] not in ALLOWED_MODULES:
                problem(node, f"import from '{node.module or '.'}' is not allowed")
            if any(alias.name == "*" for alias in node.names):
                problem(node, "'import *' is not allowed")
            for alias in node.names:
                if alias.name.startswith("_"):
                    problem(node, f"importing '{alias.name}' is not allowed")
        elif isinstance(node, ast.Name):
            if node.id in FORBIDDEN_NAMES or node.id.startswith("__"):
                problem(node, f"'{node.id}' is not allowed")
        elif isinstance(node, ast.Attribute):
            if node.attr.startswith("_"):
                problem(node, f"attribute '{node.attr}' is not allowed (names starting with '_')")
            elif node.attr in FORBIDDEN_ATTRIBUTES:
                problem(node, f"attribute '{node.attr}' is not allowed")
        elif isinstance(node, ast.Constant) and isinstance(node.value, str) and "__" in node.value:
            problem(node, "text containing '__' is not allowed")
        elif isinstance(node, (ast.ClassDef, ast.AsyncFunctionDef, ast.Await, ast.AsyncFor, ast.AsyncWith,
                               ast.Global, ast.Nonlocal, ast.With)):
            problem(node, f"{type(node).__name__} is not allowed in a learned tool")
        elif isinstance(node, (ast.FunctionDef, ast.Lambda)):
            arguments = node.args
            for argument in arguments.args + arguments.kwonlyargs + [arguments.vararg, arguments.kwarg]:
                if argument is not None and argument.arg.startswith("_"):
                    problem(node, f"argument '{argument.arg}' is not allowed")
            if isinstance(node, ast.FunctionDef) and node.decorator_list:
                problem(node, "decorators are not allowed")
    return {"safe": not problems, "problems": problems}


# ---------------------------------------------------------------------------
# Layer 2: running code in a separate, restricted process
# ---------------------------------------------------------------------------
def _python_program():
    """
    The real Python interpreter to start the sandbox with.

    In a Windows virtual environment, python.exe is a small launcher that
    starts the real interpreter as a second process, which the sandbox's
    "one process only" limit would block. The sandbox needs no installed
    packages (it runs with -S), so the base interpreter is used directly.

    Inputs:
        None.

    Returns:
        str: Path of the Python program.
    """
    base = getattr(sys, "_base_executable", None)
    if base and os.path.isfile(base):
        return base
    return sys.executable


def _posix_limits():
    """
    (Linux/macOS) Limit the sandbox process's memory and stop it from creating processes.

    Inputs:
        None (runs inside the child process before Python starts).

    Returns:
        None.
    """
    try:
        import resource
        resource.setrlimit(resource.RLIMIT_AS, (MEMORY_LIMIT, MEMORY_LIMIT))
        resource.setrlimit(resource.RLIMIT_NPROC, (0, 0))
    except (ImportError, ValueError, OSError):
        pass


def _windows_job(process):
    """
    (Windows) Put the sandbox process in a job object: memory cap, one process only, killed with the job.

    Inputs:
        process (subprocess.Popen): The sandbox process (just started, still waiting for its input).

    Returns:
        int | None: The job handle (close it with _close_job), or None if limits could not be set.
    """
    try:
        import ctypes
        from ctypes import wintypes

        class IoCounters(ctypes.Structure):
            """
            Windows IO_COUNTERS structure (part of the job limit information).

            Inputs:
                None (filled by Windows).

            Output:
                A ctypes structure.
            """
            _fields_ = [(name, ctypes.c_ulonglong) for name in
                        ("ReadOperationCount", "WriteOperationCount", "OtherOperationCount",
                         "ReadTransferCount", "WriteTransferCount", "OtherTransferCount")]

        class BasicLimits(ctypes.Structure):
            """
            Windows JOBOBJECT_BASIC_LIMIT_INFORMATION structure.

            Inputs:
                None (fields set below).

            Output:
                A ctypes structure.
            """
            _fields_ = [("PerProcessUserTimeLimit", ctypes.c_int64), ("PerJobUserTimeLimit", ctypes.c_int64),
                        ("LimitFlags", wintypes.DWORD), ("MinimumWorkingSetSize", ctypes.c_size_t),
                        ("MaximumWorkingSetSize", ctypes.c_size_t), ("ActiveProcessLimit", wintypes.DWORD),
                        ("Affinity", ctypes.c_size_t), ("PriorityClass", wintypes.DWORD),
                        ("SchedulingClass", wintypes.DWORD)]

        class ExtendedLimits(ctypes.Structure):
            """
            Windows JOBOBJECT_EXTENDED_LIMIT_INFORMATION structure.

            Inputs:
                None (fields set below).

            Output:
                A ctypes structure.
            """
            _fields_ = [("BasicLimitInformation", BasicLimits), ("IoInfo", IoCounters),
                        ("ProcessMemoryLimit", ctypes.c_size_t), ("JobMemoryLimit", ctypes.c_size_t),
                        ("PeakProcessMemoryUsed", ctypes.c_size_t), ("PeakJobMemoryUsed", ctypes.c_size_t)]

        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel32.CreateJobObjectW.restype = wintypes.HANDLE
        kernel32.CreateJobObjectW.argtypes = [ctypes.c_void_p, wintypes.LPCWSTR]
        kernel32.SetInformationJobObject.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD]
        kernel32.AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]
        kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
        job = kernel32.CreateJobObjectW(None, None)
        if not job:
            return None
        info = ExtendedLimits()
        info.BasicLimitInformation.LimitFlags = 0x100 | 0x2000 | 0x8   # process memory | kill on close | process count
        info.BasicLimitInformation.ActiveProcessLimit = 1
        info.ProcessMemoryLimit = MEMORY_LIMIT
        if not kernel32.SetInformationJobObject(job, 9, ctypes.byref(info), ctypes.sizeof(info)) or \
                not kernel32.AssignProcessToJobObject(job, int(process._handle)):
            kernel32.CloseHandle(job)
            return None
        return job
    except Exception:            # limits are an extra layer; the other protections still apply
        return None


def _close_job(job):
    """
    Close a Windows job handle (also ends anything still running in it).

    Inputs:
        job (int | None): The handle from _windows_job().

    Returns:
        None.
    """
    if job:
        try:
            import ctypes
            from ctypes import wintypes
            kernel32 = ctypes.WinDLL("kernel32")
            kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
            kernel32.CloseHandle(job)
        except Exception:
            pass


def run_in_sandbox(code, inputs_list, timeout=SANDBOX_TIMEOUT):
    """
    Run a tool's run(**inputs) for each set of inputs in a separate, restricted Python process.

    Inputs:
        code (str):               The tool's source code (should already pass check_code_safety).
        inputs_list (list[dict]): One dict of inputs per call.
        timeout (float):          Seconds allowed per call (the whole batch gets timeout x calls, max 60).

    Returns:
        dict: {"results": list[dict] - per call {"ok": True, "value": ...} or {"ok": False, "error": str},
               "seconds": float}

    Raises:
        ToolboxError: If the inputs are not a list of dicts.
    """
    if not isinstance(inputs_list, list) or not all(isinstance(item, dict) for item in inputs_list):
        raise ToolboxError("inputs_list must be a list of dicts.")
    if not inputs_list:
        return {"results": [], "seconds": 0.0}
    runner = _RUNNER % {"allowed": sorted(ALLOWED_MODULES), "safe": SAFE_BUILTINS, "limit": MAX_OUTPUT_CHARS,
                        "removed": SANDBOX_REMOVED}
    try:
        payload = json.dumps({"code": code, "calls": inputs_list})
    except (TypeError, ValueError) as error:
        raise ToolboxError(f"The inputs cannot be sent to the tool: {error}") from None
    environment = {"PYTHONIOENCODING": "utf-8", "PYTHONHASHSEED": "0"}
    if os.name == "nt":
        environment["SYSTEMROOT"] = os.environ.get("SYSTEMROOT", r"C:\Windows")
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0
    limit = min(timeout * len(inputs_list) + 2, 60)
    started = time.time()
    failure = None
    stdout = stderr = ""
    process = None
    with tempfile.TemporaryDirectory(prefix="learned_tool_") as folder:
        try:
            process = subprocess.Popen([_python_program(), "-I", "-S", "-c", runner], stdin=subprocess.PIPE,
                                       stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8",
                                       cwd=folder, env=environment, creationflags=flags,
                                       preexec_fn=_posix_limits if os.name != "nt" else None)
        except OSError as error:
            failure = f"the sandbox could not start: {error}"
        else:
            job = _windows_job(process) if os.name == "nt" else None   # memory cap, no child processes
            try:
                stdout, stderr = process.communicate(payload, timeout=limit)
            except subprocess.TimeoutExpired:
                process.kill()
                process.communicate()
                failure = f"the tool took longer than {limit:.0f} seconds and was stopped"
            finally:
                _close_job(job)
    seconds = round(time.time() - started, 3)
    if failure:
        return {"results": [{"ok": False, "error": failure}] * len(inputs_list), "seconds": seconds}
    try:
        data = json.loads((stdout or "")[:MAX_OUTPUT_CHARS + 1000])
        results = data["results"]
        if len(results) != len(inputs_list):
            raise ValueError("wrong number of results")
    except (ValueError, KeyError, TypeError):
        detail = (stderr or stdout or "").strip().splitlines()[-1:]
        if not detail:
            detail = [f"it stopped unexpectedly (exit code {process.returncode}); it may have used more than "
                      f"{MEMORY_LIMIT // 1048576} MB of memory"]
        results = [{"ok": False, "error": f"the tool crashed: {detail[0][:300]}"}] * len(inputs_list)
    return {"results": results, "seconds": seconds}


def _to_float(value):
    """
    Read a value as a number if possible ("3.5" -> 3.5, "1/2" -> 0.5, "75,000" -> 75000.0).

    Inputs:
        value (any): A number or text.

    Returns:
        float | None: The number, or None if it is not one.
    """
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        text = value.strip().replace(",", "")
        try:
            if re.fullmatch(r"-?\d+/\d+", text):
                top, bottom = text.split("/")
                return int(top) / int(bottom)
            return float(text)
        except (ValueError, ZeroDivisionError):
            return None
    return None


def results_match(actual, expected):
    """
    Compare a tool's result with an expected value (numbers with tolerance, text loosely).

    If the tool returned a dict with "result" and the expected value is not a
    dict, the "result" value is compared.

    Inputs:
        actual (any):   What the tool returned.
        expected (any): What the example expects.

    Returns:
        bool: True if they match.
    """
    if isinstance(actual, dict) and not isinstance(expected, dict) and "result" in actual:
        actual = actual["result"]
    if isinstance(expected, dict) and isinstance(actual, dict):
        return all(key in actual and results_match(actual[key], value) for key, value in expected.items())
    if isinstance(expected, (list, tuple)) and isinstance(actual, (list, tuple)):
        return len(expected) == len(actual) and all(results_match(a, e) for a, e in zip(actual, expected))
    if isinstance(expected, bool) or isinstance(actual, bool):
        truth = {"true": True, "yes": True, "false": False, "no": False}
        a = truth.get(str(actual).strip().lower(), actual) if not isinstance(actual, bool) else actual
        e = truth.get(str(expected).strip().lower(), expected) if not isinstance(expected, bool) else expected
        return a is e
    a_num, e_num = _to_float(actual), _to_float(expected)
    if a_num is not None and e_num is not None:
        # an expected value written with d decimals (22.86) matches within half its last decimal place
        written = str(expected).strip().replace(",", "")
        decimals = len(written.split(".", 1)[1]) if re.fullmatch(r"-?\d+\.\d{1,6}", written) else 0
        tolerance = 0.5 * 10 ** -decimals if decimals else 0
        return abs(a_num - e_num) <= max(1e-6, 1e-6 * abs(e_num), tolerance + 1e-9 if decimals else 0)
    return " ".join(str(actual).lower().split()) == " ".join(str(expected).lower().split())


def test_code(code, examples):
    """
    Check the code (layer 1), then run every example in the sandbox and compare results.

    Inputs:
        code (str):            The tool's source code.
        examples (list[dict]): [{"inputs": dict, "expected": any}, ...]

    Returns:
        dict: {"safe": bool, "problems": list[str], "passed": int, "total": int, "all_passed": bool,
               "details": list[dict] - per example {"inputs", "expected", "actual" or "error", "passed"}}
    """
    safety = check_code_safety(code)
    report = {"safe": safety["safe"], "problems": safety["problems"], "passed": 0, "total": len(examples or []),
              "all_passed": False, "details": []}
    if not safety["safe"] or not examples:
        return report
    run = run_in_sandbox(code, [example.get("inputs", {}) for example in examples])
    for example, outcome in zip(examples, run["results"]):
        detail = {"inputs": example.get("inputs", {}), "expected": example.get("expected")}
        if outcome["ok"]:
            detail["actual"] = outcome["value"]
            detail["passed"] = results_match(outcome["value"], example.get("expected"))
        else:
            detail["error"] = outcome["error"]
            detail["passed"] = False
        report["passed"] += detail["passed"]
        report["details"].append(detail)
    report["all_passed"] = report["passed"] == report["total"]
    return report


# ---------------------------------------------------------------------------
# Asking the model for a design and for code
# ---------------------------------------------------------------------------
SPEC_INSTRUCTIONS = (
    "You design small, reusable Python tools. From the user's question and the answer, design ONE general "
    "tool that answers this KIND of question for any inputs (not only these numbers). Reply with ONLY a JSON "
    "object, no other text:\n"
    '{"name": "snake_case_name", "description": "one sentence: what it does", '
    '"parameters": {"type": "object", "properties": {"input_name": {"type": "number|integer|string|boolean|array", '
    '"description": "what it is, with units"}}, "required": ["input_name"]}, '
    '"examples": [{"inputs": {"input_name": 1}, "expected": "the result value"}]}\n'
    "Rules: 2 to 4 examples, the first one taken from this question; 'expected' is the value the tool returns as "
    "its result; pure computation only - no internet, files, randomness or the current date/time (if today's "
    "date matters, make the date an input)."
)

CODE_INSTRUCTIONS = (
    "Write the Python code for this tool. Rules:\n"
    "1. Define def run(<the inputs as named parameters; give optional ones defaults>) that returns a dict "
    "{\"result\": value} (you may add an \"explanation\" key).\n"
    "2. Only import from: {allowed}.\n"
    "3. No classes, no files, no network, no system access, no eval/exec/open/getattr, and no names or "
    "attributes starting with '_'.\n"
    "4. Check the inputs and raise ValueError with a clear message for bad input.\n"
    "5. Every function has a docstring with Inputs: and Returns: sections.\n"
    "6. Deterministic: the same inputs always give the same result.\n"
    "Reply with ONLY the code inside one ```python block."
)


def _check_name(name):
    """
    Check a learned tool name: snake_case, 3-40 characters, starting with a letter.

    Inputs:
        name (str): The proposed name.

    Returns:
        str: The name.

    Raises:
        ToolboxError: If the name is not valid.
    """
    if not isinstance(name, str) or not re.fullmatch(r"[a-z][a-z0-9_]{2,39}", name):
        raise ToolboxError(f"A tool name must be snake_case, 3-40 characters, starting with a letter; got {name!r}.")
    return name


def _extract_json(text):
    """
    Pull the first JSON object out of a model reply (which may wrap it in text or ``` fences).

    Inputs:
        text (str): The model's reply.

    Returns:
        dict: The parsed object.

    Raises:
        ToolboxError: If no valid JSON object is found (the message quotes the start of the reply).
    """
    original = text or ""
    text = re.sub(r"<think>.*?</think>", "", original, flags=re.S).strip()
    sources = [block for block in re.findall(r"```(?:json)?\s*(.*?)```", text, re.S)] + [text]
    decoder = json.JSONDecoder()
    for source in sources:
        for match in list(re.finditer(r"\{", source))[:8]:
            try:                                          # strict JSON first
                value, _ = decoder.raw_decode(source, match.start())
                if isinstance(value, dict):
                    return value
            except ValueError:
                pass
            chunk = _balanced_object(source, match.start())
            value = _forgiving_parse(chunk) if chunk else None
            if isinstance(value, dict):
                return value
    start = " ".join(text.split())[:160] or "(empty reply)"
    raise ToolboxError(f"The model's design was not valid JSON (it began: {start!r}).")


def _balanced_object(text, start):
    """
    Cut out the {...} object starting at a position, respecting quoted strings.

    Inputs:
        text (str):  The text.
        start (int): Index of the opening "{".

    Returns:
        str | None: The object text, or None if it is not closed.
    """
    depth, quote, escaped = 0, None, False
    for index in range(start, len(text)):
        char = text[index]
        if quote:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == quote:
                quote = None
        elif char in "\"'":
            quote = char
        elif char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
            if depth == 0:
                return text[start:index + 1]
    return None


def _forgiving_parse(chunk):
    """
    Parse a nearly-JSON object written by a small model: trailing commas, single quotes,
    Python True/False/None or JSON true/false/null.

    Inputs:
        chunk (str): The object text.

    Returns:
        dict | None: The object, or None if it still cannot be read.
    """
    cleaned = re.sub(r",\s*([}\]])", r"\1", chunk)
    try:
        value = json.loads(cleaned)
        return value if isinstance(value, dict) else None
    except ValueError:
        pass
    pythonish = re.sub(r"\btrue\b", "True", re.sub(r"\bfalse\b", "False", re.sub(r"\bnull\b", "None", cleaned)))
    try:
        value = ast.literal_eval(pythonish)          # literals only: never runs code
        return value if isinstance(value, dict) else None
    except (ValueError, SyntaxError, MemoryError, RecursionError):
        return None


def _extract_code(text):
    """
    Pull Python code out of a model reply (from a ```python block, or the whole reply).

    Inputs:
        text (str): The model's reply.

    Returns:
        str: The code.

    Raises:
        ToolboxError: If the reply contains no code.
    """
    text = re.sub(r"<think>.*?</think>", "", text or "", flags=re.S)
    blocks = re.findall(r"```(?:python|py)?\s*\n(.*?)```", text, re.S)
    code = max(blocks, key=len) if blocks else text
    code = code.strip("\n")
    if "def run" not in code:
        raise ToolboxError("The model's reply did not contain a run() function.")
    return code + "\n"


def validate_spec(spec):
    """
    Check and tidy a tool design (name, description, parameters, examples).

    Inputs:
        spec (dict): {"name", "description", "parameters", "examples"} from the model.

    Returns:
        dict: The cleaned design.

    Raises:
        ToolboxError: If something essential is missing or wrong.
    """
    if not isinstance(spec, dict):
        raise ToolboxError("The tool design must be a JSON object.")
    name = _check_name(str(spec.get("name", "")).strip().lower())
    description = " ".join(str(spec.get("description", "")).split())
    if not 10 <= len(description) <= 400:
        raise ToolboxError("The tool needs a one-sentence description (10-400 characters).")
    parameters = spec.get("parameters")
    if not isinstance(parameters, dict) or not isinstance(parameters.get("properties"), dict):
        raise ToolboxError("The tool design needs 'parameters' with 'properties'.")
    properties = {}
    for key, value in parameters["properties"].items():
        if not re.fullmatch(r"[a-z][a-z0-9_]{0,39}", str(key)) or not isinstance(value, dict):
            raise ToolboxError(f"Input name {key!r} must be snake_case.")
        kind = value.get("type", "string")
        if kind not in PARAMETER_TYPES:
            raise ToolboxError(f"Input '{key}' has type {kind!r}; use one of {sorted(PARAMETER_TYPES)}.")
        properties[key] = {"type": kind, "description": " ".join(str(value.get("description", key)).split())[:200]}
        if kind == "array":
            properties[key]["items"] = value.get("items") if isinstance(value.get("items"), dict) else {}
    if not properties:
        raise ToolboxError("The tool needs at least one input.")
    required = [key for key in parameters.get("required", []) if key in properties]
    examples = spec.get("examples")
    if not isinstance(examples, list) or len(examples) < 2:
        raise ToolboxError("The tool design needs at least 2 examples.")
    cleaned = []
    for example in examples[:MAX_EXAMPLES]:
        if not isinstance(example, dict) or not isinstance(example.get("inputs"), dict) or "expected" not in example:
            raise ToolboxError("Each example needs 'inputs' (an object) and 'expected'.")
        unknown = set(example["inputs"]) - set(properties)
        if unknown:
            raise ToolboxError(f"An example uses unknown inputs: {sorted(unknown)}.")
        cleaned.append({"inputs": example["inputs"], "expected": example["expected"]})
    return {"name": name, "description": description,
            "parameters": {"type": "object", "properties": properties, "required": required}, "examples": cleaned}


def _accepts_json_mode(ask_model):
    """
    Check whether an ask_model function accepts a json_mode=True option.

    Inputs:
        ask_model (callable): The model function.

    Returns:
        bool: True if it has a json_mode parameter.
    """
    try:
        import inspect
        return "json_mode" in inspect.signature(ask_model).parameters
    except (TypeError, ValueError):
        return False


def _ask(ask_model, messages, json_mode=False):
    """
    Call the model function safely.

    Inputs:
        ask_model (callable): ask_model(messages) -> str, optionally ask_model(messages, json_mode=True)
                              to make the model reply with valid JSON only.
        messages (list[dict]): Chat messages.
        json_mode (bool):     Ask for a JSON-only reply when the function supports it.

    Returns:
        str: The reply.

    Raises:
        ToolboxError: If the model call fails or returns nothing.
    """
    if not callable(ask_model):
        raise ToolboxError("ask_model must be a function that takes chat messages and returns text.")
    try:
        if json_mode and _accepts_json_mode(ask_model):
            reply = ask_model(messages, json_mode=True)
        else:
            reply = ask_model(messages)
    except ToolboxError:
        raise
    except KeyboardInterrupt:
        raise
    except Exception as error:
        text = str(error)
        if "flagged" in text.lower() and "safety" in text.lower():
            raise ToolboxError("The AI provider's safety filter refused this request (a false alarm is possible "
                               "with code). Try /learn again, or describe the tool in other words.") from None
        if type(error).__name__ in ("APIConnectionError", "APITimeoutError", "ConnectionError", "TimeoutError"):
            raise ToolboxError(f"The AI model could not be reached: {type(error).__name__}: {text[:200]}") from None
        raise ToolboxError(f"The AI model request failed: {type(error).__name__}: {text[:300]}") from None
    if not isinstance(reply, str) or not reply.strip():
        raise ToolboxError("The AI model returned an empty reply.")
    return reply


def draft_spec(question, answer, ask_model):
    """
    Ask the model to design a tool for questions like this one.

    If the first design is unusable (no valid JSON, too few examples ...), the
    model is asked once more with the exact problem.

    Inputs:
        question (str):       The user's question.
        answer (str):         The answer the model gave without a tool (used for the first example).
        ask_model (callable): ask_model(messages) -> str.

    Returns:
        dict: The validated design (see validate_spec).

    Raises:
        ToolboxError: If the model's design is unusable.
    """
    content = f"Question: {question.strip()}\nAnswer given: {str(answer or '').strip()[:1500]}"
    messages = [{"role": "system", "content": SPEC_INSTRUCTIONS}, {"role": "user", "content": content}]
    reply = _ask(ask_model, messages, json_mode=True)
    try:
        return validate_spec(_extract_json(reply))
    except ToolboxError as error:
        # small models often get one detail wrong (e.g. a single example): ask once more, saying what to fix
        messages += [{"role": "assistant", "content": reply},
                     {"role": "user", "content": f"That design has a problem: {error} Reply again with ONLY the "
                                                 "corrected JSON object (2 to 4 examples)."}]
        return validate_spec(_extract_json(_ask(ask_model, messages, json_mode=True)))


def draft_code(spec, ask_model, previous_code=None, feedback=None):
    """
    Ask the model to write (or fix) the code for a tool design.

    Inputs:
        spec (dict):               A validated design.
        ask_model (callable):      ask_model(messages) -> str.
        previous_code (str | None): Code to fix, if this is a repair.
        feedback (str | None):     What was wrong with previous_code.

    Returns:
        str: The code.

    Raises:
        ToolboxError: If the reply contains no usable code.
    """
    rules = CODE_INSTRUCTIONS.replace("{allowed}", ", ".join(sorted(ALLOWED_MODULES)))
    design = json.dumps({key: spec[key] for key in ("name", "description", "parameters", "examples")}, indent=1)
    content = f"Tool design:\n{design}"
    if previous_code:
        content += f"\n\nThis code has problems:\n```python\n{previous_code}\n```\nProblems:\n{feedback}\nFix them."
    reply = _ask(ask_model, [{"role": "system", "content": rules}, {"role": "user", "content": content}])
    return _extract_code(reply)


REVIEW_INSTRUCTIONS = (
    "You settle a disagreement between a tool's test and its code. For the given inputs, work out the true answer "
    "yourself, carefully and step by step: for example go through the input item by item (letter by letter, "
    "number by number) and keep a running count. Only after that, decide which is right: the EXPECTED value "
    "written in the test, or the value the CODE returned. Reply with ONLY a JSON object, with the steps FIRST: "
    '{"steps": "your item-by-item working", "true_answer": "the value you worked out", '
    '"correct": "code" or "expected", "reason": "one short sentence"}'
)


def review_failures(spec, code, report, ask_model, limit=2):
    """
    For examples where the code returned a value different from the expected one, ask the model which is right.

    Small and large models alike sometimes write a wrong expected value (often copied from a
    wrong answer). Without this check, correct code would fail its test and be "repaired" towards
    the wrong value.

    Inputs:
        spec (dict):          The tool design (its examples may be corrected by the caller).
        code (str):           The tool's code.
        report (dict):        A test_code() result for that code.
        ask_model (callable): ask_model(messages) -> str.
        limit (int):          Most disagreements to review (default 2).

    Returns:
        list[dict]: One entry per example judged to have a WRONG expected value:
                    {"index": int, "inputs": dict, "old_expected": any, "new_expected": any, "reason": str}
    """
    corrections = []
    for index, detail in enumerate(report.get("details", [])):
        if len(corrections) >= limit or detail.get("passed") or "error" in detail:
            continue
        actual = detail.get("actual")
        if isinstance(actual, dict) and "result" in actual and not isinstance(detail["expected"], dict):
            actual = actual["result"]
        content = (f"Tool: {spec['description']}\nInputs: {json.dumps(detail['inputs'], ensure_ascii=False)}\n"
                   f"EXPECTED value in the test: {json.dumps(detail['expected'], ensure_ascii=False, default=str)}\n"
                   f"Value the CODE returned: {json.dumps(actual, ensure_ascii=False, default=str)}\n"
                   f"Code:\n```python\n{code}\n```")
        try:
            reply = _ask(ask_model, [{"role": "system", "content": REVIEW_INSTRUCTIONS},
                                     {"role": "user", "content": content}], json_mode=True)
            verdict = _extract_json(reply)
        except ToolboxError:
            continue
        if str(verdict.get("correct", "")).strip().lower() == "code":
            corrections.append({"index": index, "inputs": detail["inputs"], "old_expected": detail["expected"],
                                "new_expected": actual, "reason": " ".join(str(verdict.get("reason", "")).split())[:300]})
    return corrections


def _feedback(report):
    """
    Describe what was wrong with a code attempt, for the model to fix.

    Inputs:
        report (dict): A test_code() result.

    Returns:
        str: A short list of problems and failed examples.
    """
    lines = list(report["problems"])
    for detail in report["details"]:
        if not detail["passed"]:
            got = detail.get("error") or f"returned {json.dumps(detail.get('actual'), default=str)[:200]}"
            lines.append(f"inputs {json.dumps(detail['inputs'])}: expected {json.dumps(detail['expected'], default=str)}, {got}")
    return "\n".join(lines[:15])


def create_tool(question, answer, ask_model, max_repairs=MAX_REPAIRS, progress=None):
    """
    Learn a tool for a question: design, code, safety check, sandbox tests, repairs. NOT saved.

    Inputs:
        question (str):         The user's question.
        answer (str):           The answer the model gave without a tool.
        ask_model (callable):   ask_model(messages) -> str.
        max_repairs (int):      How many times failed code is sent back for fixing (0-5, default 2).
        progress (callable | None): Called with short status texts ("Designing the tool...").

    Returns:
        dict: {
            "spec": dict      - name, description, parameters, examples,
            "code": str       - the final code,
            "report": dict    - test_code() result for the final code,
            "ok": bool        - True when the code is safe and every example passed,
            "attempts": int   - how many code versions were written,
            "question": str,
            "similar": list[str] - already learned tools that look similar (possible duplicates),
            "corrections": list[dict] - examples whose EXPECTED value was judged wrong and replaced by the
                           code's result (see review_failures); shown to the user before saving
        }

    Raises:
        ToolboxError: If the design is unusable, the model fails, or inputs are invalid.
    """
    if not isinstance(question, str) or not question.strip():
        raise ToolboxError("Give the question to learn from.")
    if isinstance(max_repairs, bool) or not isinstance(max_repairs, int) or not 0 <= max_repairs <= 5:
        raise ToolboxError("max_repairs must be a whole number from 0 to 5.")

    def say(text):
        """
        Report progress if a progress function was given.

        Inputs:
            text (str): The status text.

        Returns:
            None.
        """
        if callable(progress):
            try:
                progress(text)
            except Exception:
                pass

    say("Designing the tool (name, inputs, examples)...")
    spec = draft_spec(question, answer, ask_model)
    similar = [tool["name"] for tool in find_tools(f"{spec['name'].replace('_', ' ')} {spec['description']}", limit=3)]
    say(f"Writing the code for '{spec['name']}'...")
    code = draft_code(spec, ask_model)
    attempts = 1
    report = test_code(code, spec["examples"])
    corrections = []
    # The code passes some examples but not others: maybe the EXPECTED values are wrong, not the code.
    # Ask before repairing, so correct code is never "fixed" towards a wrong value.
    if report["safe"] and not report["all_passed"] and report["passed"] >= 1:
        say("Checking the failed examples: is the code wrong, or the expected value?")
        corrections = review_failures(spec, code, report, ask_model)
        for correction in corrections:
            spec["examples"][correction["index"]]["expected"] = correction["new_expected"]
        if corrections:
            report = test_code(code, spec["examples"])
    repair_error = None
    while not (report["safe"] and report["all_passed"]) and attempts <= max_repairs:
        say(f"Fixing the code (attempt {attempts + 1}): " + (_feedback(report).split("\n")[0][:100]))
        try:
            new_code = draft_code(spec, ask_model, previous_code=code, feedback=_feedback(report))
        except ToolboxError as error:          # keep the best version so far; the user can still decide
            repair_error = str(error)
            break
        attempts += 1
        new_report = test_code(new_code, spec["examples"])
        if new_report["safe"] and (new_report["passed"] >= report["passed"] or not report["safe"]):
            code, report = new_code, new_report          # never replace a better version with a worse one
        elif not report["safe"]:
            code, report = new_code, new_report
    result = {"spec": spec, "code": code, "report": report, "ok": report["safe"] and report["all_passed"],
              "attempts": attempts, "question": question.strip(), "similar": similar, "corrections": corrections}
    if repair_error:
        result["repair_error"] = repair_error
    return result


def disagreements(candidate):
    """
    The failed examples where the code ran fine but returned a different value (so either may be wrong).

    Inputs:
        candidate (dict): A create_tool() result.

    Returns:
        list[dict]: [{"index": int, "inputs": dict, "expected": any, "actual": any}] - empty when the code
                    is unsafe, crashed on an example, or passed everything.
    """
    report = candidate.get("report") or {}
    if not report.get("safe"):
        return []
    found = []
    for index, detail in enumerate(report.get("details", [])):
        if detail.get("passed") or "error" in detail:
            continue
        actual = detail.get("actual")
        if isinstance(actual, dict) and "result" in actual and not isinstance(detail["expected"], dict):
            actual = actual["result"]
        found.append({"index": index, "inputs": detail["inputs"], "expected": detail["expected"], "actual": actual})
    return found


def accept_code_results(candidate, indexes, reason="confirmed by the user"):
    """
    Replace the expected values of some examples with what the code returned (after the user said the code is right),
    then test again.

    Inputs:
        candidate (dict):      A create_tool() result (changed in place).
        indexes (list[int]):   Example indexes from disagreements() to correct.
        reason (str):          Why, recorded in candidate["corrections"].

    Returns:
        dict: The same candidate with updated "spec", "report", "ok" and "corrections".

    Raises:
        ToolboxError: If an index is not a disagreement.
    """
    cases = {case["index"]: case for case in disagreements(candidate)}
    for index in indexes:
        if index not in cases:
            raise ToolboxError(f"Example {index + 1} is not a disagreement that can be corrected.")
        case = cases[index]
        candidate["spec"]["examples"][index]["expected"] = case["actual"]
        candidate.setdefault("corrections", []).append({"index": index, "inputs": case["inputs"],
                                                        "old_expected": case["expected"],
                                                        "new_expected": case["actual"], "reason": reason})
    candidate["report"] = test_code(candidate["code"], candidate["spec"]["examples"])
    candidate["ok"] = candidate["report"]["safe"] and candidate["report"]["all_passed"]
    return candidate


# ---------------------------------------------------------------------------
# Saving, listing and using learned tools
# ---------------------------------------------------------------------------
def _ensure_folder():
    """
    Create toolbox/learned/ with a short guide file, if missing.

    Inputs:
        None.

    Returns:
        None.

    Raises:
        ToolboxError: If the folder cannot be created.
    """
    try:
        LEARNED_FOLDER.mkdir(parents=True, exist_ok=True)
        guide = LEARNED_FOLDER / "README.txt"
        if not guide.exists():
            guide.write_text(
                "toolbox/learned - tools the assistant has learned\n\n"
                "Each .py file here was written by the AI model, checked for safety, tested and approved by you.\n"
                "They are never imported: toolbox/tool_learning.py runs them in a restricted sandbox process.\n"
                "registry.json holds their descriptions, inputs, examples and fingerprints.\n"
                "Editing a file by hand disables it until you re-approve it (/learned approve <name>).\n",
                encoding="utf-8")
    except OSError as error:
        raise ToolboxError(f"Could not create {LEARNED_FOLDER}: {error}") from None


def _load_registry():
    """
    Read the registry of learned tools.

    Inputs:
        None.

    Returns:
        dict: name -> entry; empty if the file is missing or damaged.
    """
    try:
        with open(REGISTRY_FILE, encoding="utf-8") as handle:
            data = json.load(handle)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def _save_registry(registry):
    """
    Write the registry atomically (never leaves a half-written file).

    Inputs:
        registry (dict): name -> entry.

    Returns:
        None.

    Raises:
        ToolboxError: If it cannot be written.
    """
    _ensure_folder()
    temporary = REGISTRY_FILE.with_suffix(".tmp")
    try:
        with open(temporary, "w", encoding="utf-8") as handle:
            json.dump(registry, handle, indent=1, ensure_ascii=False, default=str)
        os.replace(temporary, REGISTRY_FILE)
    except (OSError, TypeError, ValueError) as error:
        raise ToolboxError(f"Could not save the learned-tools registry: {error}") from None


def _fingerprint(text):
    """
    SHA-256 fingerprint of a tool file's text.

    Inputs:
        text (str): File contents.

    Returns:
        str: Hex digest.
    """
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _add_missing_docstrings(code, spec):
    """
    Give every function in generated code a docstring (with Inputs and Returns) if it has none.

    Inputs:
        code (str):  The generated code.
        spec (dict): The tool design (used to describe run()).

    Returns:
        str: The code with docstrings added where they were missing.
    """
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return code
    lines = code.split("\n")
    inserts = []
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and not ast.get_docstring(node):
            indent = " " * node.body[0].col_offset
            if node.name == "run":
                inputs = "\n".join(f"{indent}    {key} ({value['type']}): {value['description']}"
                                   for key, value in spec["parameters"]["properties"].items())
                text = [f'{indent}"""', f"{indent}{spec['description']}", "", f"{indent}Inputs:", inputs, "",
                        f"{indent}Returns:", f'{indent}    dict: {{"result": the answer}}', f'{indent}"""']
            else:
                text = [f'{indent}"""', f"{indent}Helper used by run().", "", f"{indent}Inputs:",
                        f"{indent}    See the parameters of {node.name}().", "", f"{indent}Returns:",
                        f"{indent}    The computed value.", f'{indent}"""']
            inserts.append((node.body[0].lineno - 1, text))
    for line_number, text in sorted(inserts, reverse=True):
        lines[line_number:line_number] = text
    return "\n".join(lines)


def _tool_file_text(candidate):
    """
    Build the full text of a learned tool file: header comment, then the code with docstrings.

    Inputs:
        candidate (dict): A create_tool() result.

    Returns:
        str: The file contents.
    """
    spec = candidate["spec"]
    inputs = "\n".join(f"    {key} ({value['type']}): {value['description']}"
                       for key, value in spec["parameters"]["properties"].items())
    examples = "\n".join(f"    run({', '.join(f'{k}={v!r}' for k, v in ex['inputs'].items())}) -> "
                         f"{json.dumps(ex['expected'], default=str)}" for ex in spec["examples"])
    question = candidate.get("question", "").replace('"""', "'''")[:300]
    header = (f'"""\ntoolbox/learned/{spec["name"]}.py\n\n'
              f"LEARNED TOOL - written by the AI model, checked, tested and approved on "
              f"{datetime.now().strftime('%Y-%m-%d %H:%M')}.\nLearned from the question:\n    \"{question}\"\n\n"
              f"What it does:\n    {spec['description']}\n\nInputs:\n{inputs}\n\n"
              f"Output:\n    dict: {{\"result\": the answer}} (sometimes with an \"explanation\").\n\n"
              f"Examples (tested):\n{examples}\n\n"
              "This file is never imported. toolbox/tool_learning.py runs it in a restricted sandbox process.\n"
              "Do not edit it by hand: an edited tool is disabled until re-approved (/learned approve "
              f"{spec['name']}).\n" + '"""\n\n')
    code = candidate["code"]
    try:
        tree = ast.parse(code)
        if ast.get_docstring(tree):                    # drop the model's own module docstring (ours replaces it)
            first = tree.body[0]
            code_lines = code.split("\n")
            code = "\n".join(code_lines[first.end_lineno:]).lstrip("\n")
    except SyntaxError:
        pass
    return header + _add_missing_docstrings(code, spec).rstrip() + "\n"


def save_tool(candidate, replace=False):
    """
    Save an approved tool (only call this after the user said yes).

    The code is checked and tested again before saving.

    Inputs:
        candidate (dict): A create_tool() result.
        replace (bool):   Overwrite a learned tool with the same name (default False).

    Returns:
        dict: {"name": str, "file": str, "tests": "passed/total"}

    Raises:
        ToolboxError: If the candidate is invalid, unsafe, fails its tests, or the name is taken.
    """
    if not isinstance(candidate, dict) or "spec" not in candidate or "code" not in candidate:
        raise ToolboxError("save_tool needs a result of create_tool().")
    spec = validate_spec(candidate["spec"])
    text = _tool_file_text(dict(candidate, spec=spec))
    report = test_code(text, spec["examples"])
    if not report["safe"]:
        raise ToolboxError("The tool is not safe: " + "; ".join(report["problems"][:5]))
    if not report["all_passed"]:
        raise ToolboxError(f"The tool passed only {report['passed']} of {report['total']} tests; it was not saved.")
    with _registry_lock:
        registry = _load_registry()
        if spec["name"] in registry and not replace:
            raise ToolboxError(f"A learned tool called '{spec['name']}' already exists.")
        if spec["name"] not in registry and len(registry) >= MAX_TOOLS:
            raise ToolboxError(f"There are already {MAX_TOOLS} learned tools; delete some first.")
        _ensure_folder()
        path = LEARNED_FOLDER / f"{spec['name']}.py"
        try:
            path.write_text(text, encoding="utf-8")
        except OSError as error:
            raise ToolboxError(f"Could not save the tool: {error}") from None
        registry[spec["name"]] = {
            "name": spec["name"], "description": spec["description"], "parameters": spec["parameters"],
            "examples": spec["examples"], "question": candidate.get("question", ""), "file": path.name,
            "sha256": _fingerprint(text), "enabled": True, "created": datetime.now().isoformat(timespec="seconds"),
            "uses": 0, "last_error": None}
        _save_registry(registry)
    return {"name": spec["name"], "file": str(path), "tests": f"{report['passed']}/{report['total']}"}


def list_tools(include_disabled=True):
    """
    List the learned tools.

    Inputs:
        include_disabled (bool): Also list disabled tools (default True).

    Returns:
        list[dict]: [{"name", "description", "enabled", "uses", "created", "parameters"}], sorted by name.
    """
    registry = _load_registry()
    tools = []
    for name, entry in sorted(registry.items()):
        if not include_disabled and not entry.get("enabled"):
            continue
        tools.append({key: entry.get(key) for key in ("name", "description", "enabled", "uses", "created",
                                                       "parameters", "last_error")})
    return tools


def get_tool(name):
    """
    Get everything about one learned tool, including its code and whether it was edited.

    Inputs:
        name (str): Tool name.

    Returns:
        dict: The registry entry plus "code" (str) and "intact" (bool: file unchanged since approval).

    Raises:
        ToolboxError: If there is no such tool.
    """
    registry = _load_registry()
    if name not in registry:
        raise ToolboxError(f"There is no learned tool called '{name}'.")
    entry = dict(registry[name])
    try:
        code = (LEARNED_FOLDER / entry["file"]).read_text(encoding="utf-8")
    except (OSError, KeyError):
        code = ""
    entry["code"] = code
    entry["intact"] = bool(code) and _fingerprint(code) == entry.get("sha256")
    return entry


def find_tools(query, limit=3):
    """
    Find enabled learned tools whose name, description or inputs match a question.

    Inputs:
        query (str): The question.
        limit (int): Most tools to return (default 3).

    Returns:
        list[dict]: [{"name", "description", "parameters", "score"}], best first; empty if none match.
    """
    try:
        from .document_search import _tokens       # same word normalisation as the document search
    except Exception:                               # pragma: no cover
        def _tokens(text):
            """
            Fallback tokenizer: lower-case words.

            Inputs:
                text (str): Text.

            Returns:
                list[str]: Words.
            """
            return re.findall(r"[a-z0-9]+", text.lower())
    if not isinstance(query, str) or not query.strip():
        return []
    wanted = set(_tokens(query))
    if not wanted:
        return []
    registry = {name: entry for name, entry in _load_registry().items() if entry.get("enabled")}
    documents = {}
    for name, entry in registry.items():
        text = " ".join([name.replace("_", " "), entry.get("description", ""),
                         " ".join(k.replace("_", " ") + " " + v.get("description", "")
                                  for k, v in entry.get("parameters", {}).get("properties", {}).items()),
                         entry.get("question", "")])
        documents[name] = set(_tokens(text))
    frequency = {}
    for terms in documents.values():
        for term in terms:
            frequency[term] = frequency.get(term, 0) + 1
    scored = []
    for name, terms in documents.items():
        shared = wanted & terms
        name_terms = set(_tokens(name.replace("_", " ")))
        score = sum(1 / frequency[term] for term in shared) + 0.5 * len(wanted & name_terms)
        if len(shared) >= 2 or (shared & name_terms):
            entry = registry[name]
            scored.append({"name": name, "description": entry["description"], "parameters": entry["parameters"],
                           "score": round(score, 3)})
    scored.sort(key=lambda item: -item["score"])
    return scored[:max(1, int(limit))]


def _convert_inputs(entry, inputs):
    """
    Check and convert inputs for a learned tool against its parameter types.

    Inputs:
        entry (dict):  The tool's registry entry.
        inputs (dict): Input name -> value (numbers may arrive as text).

    Returns:
        dict: The converted inputs.

    Raises:
        ToolboxError: If an input is unknown, missing or of the wrong type.
    """
    if not isinstance(inputs, dict):
        raise ToolboxError("The inputs must be an object (name -> value).")
    properties = entry["parameters"]["properties"]
    unknown = set(inputs) - set(properties)
    if unknown:
        raise ToolboxError(f"Unknown inputs {sorted(unknown)}; expected: {', '.join(properties)}.")
    missing = [key for key in entry["parameters"].get("required", []) if key not in inputs]
    if missing:
        raise ToolboxError(f"Missing inputs: {', '.join(missing)}.")
    converted = {}
    for key, value in inputs.items():
        kind = properties[key]["type"]
        if kind in ("number", "integer"):
            number = _to_float(value)
            if number is None:
                raise ToolboxError(f"'{key}' must be a number, got {value!r}.")
            if kind == "integer":
                if number != int(number):
                    raise ToolboxError(f"'{key}' must be a whole number, got {value!r}.")
                number = int(number)
            elif number == int(number) and not isinstance(value, float):
                number = int(number)
            converted[key] = number
        elif kind == "boolean":
            if isinstance(value, bool):
                converted[key] = value
            elif str(value).strip().lower() in ("true", "yes", "1", "false", "no", "0"):
                converted[key] = str(value).strip().lower() in ("true", "yes", "1")
            else:
                raise ToolboxError(f"'{key}' must be true or false, got {value!r}.")
        elif kind == "array":
            if isinstance(value, str):
                value = [item.strip() for item in value.split(",") if item.strip()]
            if not isinstance(value, list):
                raise ToolboxError(f"'{key}' must be a list, got {value!r}.")
            converted[key] = value
        else:
            converted[key] = value if isinstance(value, str) else str(value)
    return converted


def run_tool(name, inputs):
    """
    Use a learned tool: check it is enabled and unedited, check the inputs, run it in the sandbox.

    Inputs:
        name (str):    Tool name.
        inputs (dict): Input name -> value.

    Returns:
        dict: The tool's result, e.g. {"result": 42}, plus "tool": name.

    Raises:
        ToolboxError: If the tool is unknown, disabled, edited since approval, the inputs
                      are invalid, or the tool fails.
    """
    entry = get_tool(name)
    if not entry.get("enabled"):
        raise ToolboxError(f"The learned tool '{name}' is disabled (/learned enable {name}).")
    if not entry["intact"]:
        raise ToolboxError(f"The learned tool '{name}' was changed after it was approved, so it will not run. "
                           f"Check it, then re-approve it with /learned approve {name}.")
    converted = _convert_inputs(entry, inputs)
    outcome = run_in_sandbox(entry["code"], [converted])["results"][0]
    with _registry_lock:
        registry = _load_registry()
        if name in registry:
            registry[name]["uses"] = int(registry[name].get("uses", 0)) + 1
            registry[name]["last_error"] = None if outcome["ok"] else outcome["error"]
            try:
                _save_registry(registry)
            except ToolboxError:
                pass
    if not outcome["ok"]:
        raise ToolboxError(f"The learned tool '{name}' failed: {outcome['error']}")
    value = outcome["value"]
    result = dict(value) if isinstance(value, dict) else {"result": value}
    result["tool"] = name
    return result


def retest_tool(name):
    """
    Run a learned tool's saved examples again.

    Inputs:
        name (str): Tool name.

    Returns:
        dict: A test_code() report plus "intact" (bool).

    Raises:
        ToolboxError: If there is no such tool.
    """
    entry = get_tool(name)
    report = test_code(entry["code"], entry.get("examples", []))
    report["intact"] = entry["intact"]
    return report


def set_enabled(name, enabled):
    """
    Switch a learned tool on or off.

    Inputs:
        name (str):     Tool name.
        enabled (bool): True to enable, False to disable.

    Returns:
        dict: {"name": str, "enabled": bool}

    Raises:
        ToolboxError: If there is no such tool or enabled is not True/False.
    """
    if not isinstance(enabled, bool):
        raise ToolboxError("enabled must be True or False.")
    with _registry_lock:
        registry = _load_registry()
        if name not in registry:
            raise ToolboxError(f"There is no learned tool called '{name}'.")
        registry[name]["enabled"] = enabled
        _save_registry(registry)
    return {"name": name, "enabled": enabled}


def approve_tool(name):
    """
    Re-approve a learned tool after its file was edited: check safety and tests again, then store the new fingerprint.

    Inputs:
        name (str): Tool name.

    Returns:
        dict: {"name": str, "tests": "passed/total"}

    Raises:
        ToolboxError: If the edited code is unsafe or fails its tests.
    """
    entry = get_tool(name)
    report = test_code(entry["code"], entry.get("examples", []))
    if not report["safe"]:
        raise ToolboxError("The edited tool is not safe: " + "; ".join(report["problems"][:5]))
    if not report["all_passed"]:
        raise ToolboxError(f"The edited tool passed only {report['passed']} of {report['total']} tests.")
    with _registry_lock:
        registry = _load_registry()
        registry[name]["sha256"] = _fingerprint(entry["code"])
        registry[name]["enabled"] = True
        _save_registry(registry)
    return {"name": name, "tests": f"{report['passed']}/{report['total']}"}


def delete_tool(name):
    """
    Delete a learned tool (its file and registry entry).

    Inputs:
        name (str): Tool name.

    Returns:
        dict: {"name": str, "deleted": True}

    Raises:
        ToolboxError: If there is no such tool or the file cannot be removed.
    """
    with _registry_lock:
        registry = _load_registry()
        if name not in registry:
            raise ToolboxError(f"There is no learned tool called '{name}'.")
        entry = registry.pop(name)
        try:
            (LEARNED_FOLDER / entry.get("file", f"{name}.py")).unlink(missing_ok=True)
        except OSError as error:
            raise ToolboxError(f"Could not delete the tool file: {error}") from None
        _save_registry(registry)
    return {"name": name, "deleted": True}
