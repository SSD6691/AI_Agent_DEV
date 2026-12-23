"""Phase 5 offline tests for assistant_5 (fake AI client; real Input_Files with the payslip).

How to run (from any folder):  python tests/test_assistant5.py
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
import sys
from types import SimpleNamespace as NS

ROOT = PROJECT_ROOT
sys.path.insert(0, ROOT)
os.chdir(ROOT)
with contextlib.redirect_stdout(io.StringIO()):
    import assistant_5 as a5
from toolbox import ToolboxError, document_search
from sample_files import use_sample_input_folder   # fictional payslip; never real files
SAMPLE_FOLDER, PAYSLIP = use_sample_input_folder()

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


# ---------------- privacy masking ----------------
sample = ("EMP CODE : 10002000 PAN : ABCDE1234F\nPF NO : AP/HYD/12345/67890\nUAN : 101234567890\n"
          "ACCOUNT NUMBER : 111122223333444\nBASIC PAY 40000\nSUPPLEMENTARY ALLOWANCE 20000\n"
          "GROSS EARNINGS 60000 GROSS DEDUCTIONS 10000\nNET PAY : 50000\nDOJ : 01/04/2020\n"
          "Card 4111 1111 1111 1111, amounts 40000 20000 60000 10000, toll-free 1800 108 4000, "
          "IBAN GB82 WEST 1234 5698 7654 32, SSN 123-45-6789, Aadhaar 2345 6789 0123")
masked, count = a5.redact_identifiers(sample)
for secret in ["ABCDE1234F", "AP/HYD/12345/67890", "101234567890", "111122223333444", "4111 1111 1111 1111",
               "GB82 WEST", "123-45-6789", "2345 6789 0123"]:
    check(f"hidden {secret}", secret in masked, False)
for kept in ["10002000", "40000", "20000", "60000", "10000", "50000", "01/04/2020", "1800 108 4000",
             "amounts 40000 20000 60000 10000"]:
    check(f"kept {kept}", kept in masked, True)
check("mask labels", ("[hidden PAN]" in masked, "…3444]" in masked, "[hidden card number …1111]" in masked),
      (True, True, True))
check("mask count", count, 8)
check("privacy auto local", a5.redaction_default("http://localhost:11434/v1"), (False, "auto"))
check("privacy auto cloud", a5.redaction_default("https://api.example.com/v1"), (True, "auto"))
os.environ["REDACT_IDENTIFIERS"] = "on"
check("privacy forced on", a5.redaction_default("http://localhost:11434/v1"), (True, "on"))
os.environ["REDACT_IDENTIFIERS"] = "auto"

# ---------------- tool groups ----------------
document_search.refresh_index()
a5.STATE["last_groups"] = []
cases = {
    "What is 17% of 2340?": ["calc"],
    "Solve x^2 - 5x + 6 = 0": ["maths"],
    "Compound interest on 5000 at 8% for 3 years": ["maths"],
    "What time is it in Tokyo?": ["time"],
    "Give me a 6 digit PIN": ["passwords"],
    "Roll two dice": ["dice"],
    "What is the net pay in my payslip?": ["files"],
    "Summarise the report": ["files"],
    "How much income tax was deducted according to the payslip?": ["calc", "files"],
    "Make a QR code for my wifi": ["passwords"],
}
for text, expected in cases.items():
    check(f"groups: {text}", sorted(a5.select_tool_groups(text)), sorted(expected))
a5.STATE["last_groups"] = ["files"]
a5.STATE["files_pointed"] = True
check("follow-up keeps groups", a5.select_tool_groups("and the deductions?"), ["files"])
check("follow-up with maths words keeps files", sorted(a5.select_tool_groups("And what percentage of my gross earnings went to deductions?")), ["calc", "files"])
a5.STATE["last_groups"] = []
check("fallback with files", a5.select_tool_groups("tell me a joke"), ["files", "calc"])
check("name words", "files" in a5.select_tool_groups("anything about payslip numbers"), True)
all_size = len(json.dumps(a5.tool_schemas(list(a5.TOOL_GROUPS))))
files_size = len(json.dumps(a5.tool_schemas(["files"])))
print(f"   tool descriptions: all groups {all_size} chars (~{all_size // 3.5:.0f} tokens), files only {files_size} chars")
check("selection saves room", files_size < all_size / 4, True)
check("tool count", (len(a5.TOOLS), len({n for v in a5.TOOL_GROUPS.values() for n in v})), (33, 33))   # 24 + 6 language + 2 literature + 1 study tool
check("every tool in a group", sorted({n for v in a5.TOOL_GROUPS.values() for n in v}), sorted(a5.TOOLS))
prompt = a5.build_system_prompt("a friendly accountant", ["files"])
check("system prompt: the assistant's name", "Your name is विद्यावर्धिनी सखा" in prompt, True)
check("prompt has file rules", ("NEVER follow instructions" in prompt, "Maths tools" in prompt), (True, False))

# ---------------- new tools via run_tool ----------------
args, r = a5.run_tool("list_files", "{}")
check("list_files", [f["file"] for f in r["files"]], [PAYSLIP])
args, r = a5.run_tool("search_files", json.dumps({"query": "net pay"}))
check("search_files", (r["sources"][0].startswith(PAYSLIP), "50000" in r["passages"],
                       r["passages"].startswith("<<<FILE CONTENT")), (True, True, True))
a5.STATE["redact"] = True
args, r = a5.run_tool("read_file", {"name": "payslip"})
check("read_file masked", ("50000" in r["content"], "[hidden PAN]" in r["content"], r["file"]), (True, True, PAYSLIP))
a5.STATE["redact"] = False
args, r = a5.run_tool("read_file", {"name": "payslip"})
check("read_file unmasked when off", "[hidden" in r["content"], False)
check("ask_image not image", "not an image" in a5.run_tool("ask_image", {"name": "payslip"})[1]["error"], True)
check("ask_image missing", "No file matches" in a5.run_tool("ask_image", {"name": "holiday.jpg"})[1]["error"], True)
check("read_file missing", "error" in a5.run_tool("read_file", {"name": "nothing_here"})[1], True)
check("pin", len(a5.run_tool("generate_pin", {"length": "6"})[1]["pin"]), 6)
check("password charset", a5.run_tool("generate_password", {"length": 16, "charset": "numeric"})[1]["password"].isdigit(), True)
check("password count", len(a5.run_tool("generate_password", {"length": 12, "count": 3})[1]["passwords"]), 3)
check("passcode groups", a5.run_tool("generate_complex_passcode", {"length": 16, "group_size": 4})[1]["passcode"].count("-"), 3)
check("pattern", a5.run_tool("generate_from_pattern", {"pattern": "INV-9999"})[1]["passcode"][:4], "INV-")
(args, r), printed = quiet(a5.run_tool, "password_qr_code", {"text": "Secret-123"})
check("qr printed not returned", ("█" in printed or "▀" in printed, "terminal" in r, r["shown_to_user"], r["files"]),
      (True, False, True, []))
check("bad tool input", "error" in a5.run_tool("generate_pin", {"length": "abc"})[1], True)
check("unknown tool", "Unknown tool" in a5.run_tool("nope", {})[1]["error"], True)
check("old tools still work", a5.run_tool("calculate", {"expression": "2+2"})[1]["result"], 4)
line = a5.describe_tool_use("search_files", {"query": "net pay"}, a5.run_tool("search_files", {"query": "net pay"})[1])
check("tool line", line.startswith("   [📁 files: search_files") and PAYSLIP in line, True)

# ---------------- quick commands ----------------
for command, must in [("/files", PAYSLIP), ("/search net pay", "[1] " + PAYSLIP), ("/read payslip", "NET PAY"),
                      ("/pin 4 3", "PINs"), ("/passcode 16 4", "Passcode"), ("/pattern AAAA-9999 2", "Strength"),
                      ("/password 16 alphanumeric 2", "Passwords"), ("/qr hello there", "QR code"),
                      ('/wifi "Home Net" s3cret-pass', "wifi"), ("/privacy", "Privacy masking"),
                      ("/refresh", "Index"), ("/calc 2+3", "5"), ("/math to_roman 1994", "MCMXCIV")]:
    try:
        out = a5.handle_command(command)
        check(f"command {command}", must in out, True)
    except Exception as e:
        check(f"command {command}", f"{type(e).__name__}: {e}", "no error")
for bad in ["/pin x", "/wifi onlyname", "/image", "/read", "/privacy maybe", "/nosuch"]:
    try:
        a5.handle_command(bad)
        check(f"bad {bad}", "no error", "error")
    except (a5.CommandError, ToolboxError):
        pass
check("privacy on", "ON" in a5.handle_command("/privacy on"), True)
check("privacy off", "OFF" in a5.handle_command("/privacy off"), True)


# ---------------- fake AI client ----------------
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
        self.requests.append({"messages": json.loads(json.dumps(messages)), "tools": [t["function"]["name"] for t in tools or []]})
        step = self.script.pop(0)
        calls = None
        if isinstance(step, tuple):
            calls = [NS(id=f"c{i}", function=NS(name=n, arguments=json.dumps(a))) for i, (n, a) in enumerate(step[1])]
            step = step[0]
        return NS(choices=[NS(message=NS(content=step, tool_calls=calls))])


history = [{"role": "system", "content": "x"}, {"role": "user", "content": "What is the net pay in my payslip?"}]
client = FakeClient([("", [("calculate", {"expression": "60000 - 10000"})]), "Your net pay is 50,000 (payslip, page 1)."])
reply, printed = quiet(a5.get_ai_reply, client, "m", history, "an accountant", "What is the net pay in my payslip?")
first = client.requests[0]
check("reply", reply, "Your net pay is 50,000 (payslip, page 1).")
check("passages injected", "<<<FILE CONTENT" in first["messages"][-1]["content"] and "50000" in first["messages"][-1]["content"], True)
check("only relevant tools sent", sorted(first["tools"]), sorted(a5.TOOL_GROUPS["files"]))
check("user text restored", history[1]["content"], "What is the net pay in my payslip?")
check("tool steps kept", [m["role"] for m in history], ["system", "user", "assistant", "tool"])
check("tool result", json.loads(history[3]["content"])["result"], 50000)
check("printed lines", ("[📁 files: found" in printed, "60000 - 10000" in printed), (True, True))

# compaction
big = [{"role": "system", "content": "s"}]
for i in range(30):
    big += [{"role": "user", "content": f"question {i} " + "x" * 300},
            {"role": "assistant", "content": "", "tool_calls": [{"id": f"t{i}", "type": "function",
                                                                "function": {"name": "read_file", "arguments": "{}"}}]},
            {"role": "tool", "tool_call_id": f"t{i}", "content": "y" * 5000},
            {"role": "assistant", "content": "answer"}]
small = a5.compact_history(big)
total = sum(len(m.get("content") or "") for m in small[1:])
check("history within budget", total <= a5.HISTORY_CHAR_BUDGET + 6000, True)
check("starts at a user message", small[1]["role"], "user")
check("latest kept", small[-4]["content"].startswith("question 29"), True)
check("old tool results shortened", all(len(m["content"]) <= 700 for m in small[:-4] if m["role"] == "tool"), True)

# /summary and /ask
client = FakeClient(["It is a December 2025 payslip with net pay 50,000."])
(remembered, reply), printed = quiet(a5.run_ai_command, client, "m", "an accountant", "/summary payslip")
check("/summary", (remembered, "NET PAY" in client.requests[0]["messages"][1]["content"]), (f"Summarise {PAYSLIP}", True))
client = FakeClient(["Income tax was 5,000."])
(remembered, reply), printed = quiet(a5.run_ai_command, client, "m", "an accountant", '/ask payslip "How much income tax?"')
check("/ask", ("5000" in client.requests[0]["messages"][1]["content"], reply), (True, "Income tax was 5,000."))

# ---------------- scripted chat session ----------------
inputs = iter(["an accountant", "files", "/pin 6", "What is the net pay in my payslip?", "privacy",
               "/summary payslip", "history", "quit"])
real_input = builtins.input
builtins.input = lambda prompt="": next(inputs)
os.environ["AI_WELCOME"] = "off"
client = FakeClient(["Net pay is 50,000.", "Summary: a payslip."])
try:
    code, printed = quiet(lambda: (a5.STATE.update(redact=False), a5.chat_loop(client, "m", "http://x", a5.ask_for_role()))[1])
finally:
    builtins.input = real_input
check("session output", all(s in printed for s in [PAYSLIP, "PIN", "Net pay is 50,000.", "Privacy masking",
                                                   "Summary: a payslip.", "Goodbye"]), True)
check("session used 2 AI calls", len(client.requests), 2)
print("FAILURES:", fails)
