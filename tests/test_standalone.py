"""Phase 1 tests: assistant_5 is stand-alone and keeps every feature of the earlier assistants.

How to run (from any folder):  python tests/test_standalone.py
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

import builtins
import contextlib
import io
import json
import os
import subprocess
import sys
from types import SimpleNamespace as NS

ROOT = PROJECT_ROOT
sys.path.insert(0, ROOT)
os.chdir(ROOT)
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


def quiet(f, *a, **k):
    """
    Run a function while capturing everything it prints.

    Inputs:
        f (callable) a function that is expected to raise an error
        *a (tuple) positional arguments passed on to f
        **k (dict) keyword arguments passed on to f

    Returns:
        tuple: (the function's return value, the captured output text)
    """
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        r = f(*a, **k)
    return r, buf.getvalue()


# ---- 1. assistant_5 imports with every other assistant blocked ----
code = ("import sys; [sys.modules.__setitem__(m, None) for m in "
        "('assistant_4','assistant_3','assistant_2','assistant','hello_ai')]; import assistant_5 as a; "
        "print(len(a.TOOLS), a.TOOLBOX_IMPORT_ERROR)")
r = subprocess.run([sys.executable, "-c", code], cwd=ROOT, capture_output=True, text=True, timeout=120)
check("imports alone", r.stdout.strip(), "32 None")
if r.returncode:
    print(r.stderr[-1500:])
source = open(os.path.join(ROOT, "assistant_5.py"), encoding="utf-8").read()
check("no import of old assistants", any(f"import {m}" in source for m in
                                         ("assistant_4", "assistant_3", "assistant_2", "hello_ai")), False)

with contextlib.redirect_stdout(io.StringIO()):
    # assistant_4 is archived: Python imports it straight from the zip, only to compare results.
    # The archive is not published (Archive/ is in .gitignore), so the comparison is skipped without it.
    ARCHIVE = os.path.join(ROOT, "Archive", "old_assistants_2026-12-20.zip")
    a4 = None
    if os.path.isfile(ARCHIVE):
        sys.path.append(ARCHIVE)
        try:
            import assistant_4 as a4
        except ImportError:
            a4 = None
    import assistant_5 as a5
if a4 is None:
    print("   (Archive/old_assistants_2026-12-20.zip not found: comparison with assistant_4 skipped)")

# ---- 2. every original tool gives the same result ----
same_tools = {
    "calculate": {"expression": "2 * sin(pi / 6) + sqrt(16)"},
    "solve_quadratic": {"a": 1, "b": -5, "c": 6},
    "statistics": {"operation": "mean", "values": [12, 45, 7, 30]},
    "number_theory": {"operation": "prime_factors", "numbers": [360]},
    "derivative": {"expression": "x**3", "x": 2},
    "integral": {"expression": "x**2", "a": 0, "b": 3},
    "find_math_operation": {"query": "roman numerals"},
    "math_operation_help": {"name": "compound_interest"},
    "math": {"operation": "to_roman", "inputs": {"value": 1994}},
    "convert_time": {"time": "14:30", "from_zone": "London", "to_zone": "Tokyo", "date": "2026-01-15"},
    "check_password_strength": {"password": "hello123"},
}
for name, args in same_tools.items():
    if a4 is not None:
        check(f"tool {name}", a5.run_tool(name, dict(args))[1], a4.run_tool(name, dict(args))[1])
    else:
        check(f"tool {name} works", "error" in a5.run_tool(name, dict(args))[1], False)
check("get_time works", "time" in a5.run_tool("get_time", {"zone": "Tokyo"})[1], True)
check("world times", len(a5.run_tool("get_world_times", {})[1]["times"]), 22)
check("passphrase", len(a5.run_tool("generate_passphrase", {"words": 6})[1]["passphrase"].split("-")), 6)
check("dice", a5.run_tool("roll_dice", {})[1]["count"], 2)
check("password old style", len(a5.run_tool("generate_password", {"length": 24})[1]["password"]), 24)
if a4 is not None:
    check("tool lines same", a5.describe_tool_use("calculate", {"expression": "sqrt(8)"},
                                                  a5.run_tool("calculate", {"expression": "sqrt(8)"})[1]),
          a4.describe_tool_use("calculate", {"expression": "sqrt(8)"}, a4.run_tool("calculate", {"expression": "sqrt(8)"})[1]))

# ---- 3. every original quick command gives the same output ----
for command in ["/calc sqrt(8)", "/calc 2 * sin(radians(30)) + sqrt(16)", "/math to_roman 1994",
                "/math compound_interest 5000 8 3 compounds_per_year=4", '/math solve_equation "x^2 - 5x + 6 = 0"',
                "/math find compound interest", "/math help compound_interest", "/math list primary",
                "/strength hello123", "/convert 14:30 London Tokyo"]:
    if a4 is not None:
        check(f"command {command}", a5.handle_command(command), a4.handle_command(command))
    else:
        check(f"command {command} works", bool(a5.handle_command(command)), True)
for command in ["/time Tokyo", "/time", "/password", "/passphrase 8", "/dice 3 20", "/math", "/math coverage"]:
    out = a5.handle_command(command)
    check(f"command {command} works", bool(out) and "Unknown" not in out, True)
check("help includes old and new", all(s in quiet(a5.print_help)[1] for s in
                                       ["/calc", "/math", "/time", "/dice", "/files", "/pin", "memory off", "--ask"]), True)
check("banner includes old and new", all(s in quiet(a5.print_banner)[1] for s in
                                         ["Calculator", "Maths library", "World clock", "Dice", "Files"]), True)


# ---- 4. fake AI client ----
class FakeClient:
    """
    A stand-in for an AI client: plays back scripted replies and records every request.

    Inputs (constructor):
        script (list) scripted replies in order: text, (text, [(tool, args)]) for tool calls, or an exception to raise

    Output:
        An object used in place of the real one in the tests.
    """
    def __init__(self, script):
        """
        Store the script and set up the attributes the code under test expects.

        Inputs:
            script (list) scripted replies in order: text, (text, [(tool, args)]) for tool calls, or an exception to raise

        Returns:
            None.
        """
        self.script, self.requests = list(script), []
        self.chat = NS(completions=NS(create=self.create))

    def create(self, model, messages, tools=None):
        """
        Return the next scripted reply as a chat response (or raise the scripted error); record the request.

        Inputs:
            model (str) model name
            messages (list[dict]) chat messages
            tools (list | None) tool descriptions sent with the request

        Returns:
            object: shaped like an OpenAI chat completion (.choices[0].message, .usage).
        """
        self.requests.append(json.loads(json.dumps(messages)))
        return NS(choices=[NS(message=NS(content=self.script.pop(0), tool_calls=None))])


# one-shot (hello_ai.py)
client = FakeClient(["AI is the science of making machines smart."])
code_, printed = quiet(a5.answer_once, client, "m", "http://x", "a teacher", "What is AI?")
check("one-shot", (code_, "AI is the science" in printed, len(client.requests)), (0, True, 1))
check("one-shot role", "You are a teacher" in client.requests[0][0]["content"], True)
opts = a5.parse_arguments(["--ask", "What is AI?", "--role", "a pirate", "--no-memory", "--no-welcome"])
check("arguments", (opts.ask, opts.role, opts.no_memory, opts.no_welcome), ("What is AI?", "a pirate", True, True))
check("arguments default", vars(a5.parse_arguments([])), {"ask": None, "role": None, "no_memory": False, "no_welcome": False,
                                                             "model": None, "translate": None})


def session(inputs, script, memory=True):
    """
    Run a scripted chat session: feed the typed inputs one by one and capture everything printed.

    Inputs:
        inputs (list[str]) what the user types, one item per prompt
        script (list) scripted replies in order: text, (text, [(tool, args)]) for tool calls, or an exception to raise
        memory (bool) memory on (True) or off (False)

    Returns:
        The captured output text (and, where the test needs to inspect requests, the fake client).
    """
    feed = iter(inputs)
    real = builtins.input
    builtins.input = lambda prompt="": next(feed)
    os.environ["AI_WELCOME"] = "off"
    a5.STATE.update(memory=memory, redact=False, last_groups=[])
    client = FakeClient(script)
    try:
        _, out = quiet(a5.chat_loop, client, "m", "http://x", "a helpful assistant")
    finally:
        builtins.input = real
    return client, out


# memory on (assistant_2): the second request contains the first exchange
client, out = session(["My name is Asha.", "What is my name?", "quit"], ["Nice to meet you, Asha!", "Your name is Asha."])
check("memory on", any("My name is Asha." in m.get("content", "") for m in client.requests[1]), True)
# memory off (assistant.py): the second request does not
client, out = session(["My name is Asha.", "What is my name?", "quit"], ["Hello!", "I don't know your name."], memory=False)
check("memory off", any("My name is Asha." in m.get("content", "") for m in client.requests[1]), False)
check("memory off request size", len(client.requests[1]), 2)
# switching with commands, roles (assistant_3), history, clear, whoami
client, out = session(["memory off", "Hi", "memory on", "Hello again", "whoami", "history", "clear", "role",
                       "a pirate", "Ahoy?", "quit"], ["one", "two", "Arr matey!"])
check("memory commands", ("Memory is OFF" in out, "Memory is ON" in out), (True, True))
check("whoami/clear/role", ("I am a helpful assistant" in out, "Conversation cleared" in out, "I am now a pirate" in out),
      (True, True, True))
check("pirate system prompt", client.requests[-1][0]["content"].startswith("You are a pirate"), True)
check("off-turn not remembered", any(m.get("content") == "Hi" for m in client.requests[1]), False)
check("quit message", "Goodbye" in out, True)
print("FAILURES:", fails)
