"""Phase 3 tests: learning inside assistant_5 (scripted chat sessions with a fake model).

How to run (from any folder):  python tests/test_learning_chat.py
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
import shutil
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace as NS

ROOT = PROJECT_ROOT
sys.path.insert(0, ROOT)
os.chdir(ROOT)
with contextlib.redirect_stdout(io.StringIO()):
    import assistant_5 as a5
from toolbox import tool_learning as tl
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
        print("FAIL", label, "-> got", repr(got)[:400], "expected", repr(expected)[:200])


SPEC = {"name": "body_mass_index", "description": "Calculate body mass index (BMI) from weight in kg and height in metres.",
        "parameters": {"type": "object", "properties": {
            "weight_kg": {"type": "number", "description": "weight in kilograms"},
            "height_m": {"type": "number", "description": "height in metres"}}, "required": ["weight_kg", "height_m"]},
        "examples": [{"inputs": {"weight_kg": 70, "height_m": 1.75}, "expected": 22.86},
                     {"inputs": {"weight_kg": 90, "height_m": 1.8}, "expected": 27.78}]}
CODE = ("```python\ndef run(weight_kg, height_m):\n    if weight_kg <= 0 or height_m <= 0:\n"
        "        raise ValueError('weight and height must be positive')\n"
        "    return {'result': round(weight_kg / height_m ** 2, 2)}\n```")
BAD_CODE = "```python\nimport os\ndef run(weight_kg, height_m):\n    return {'result': 0}\n```"
QUESTION = "What is my BMI if I weigh 70 kg and I am 1.75 m tall?"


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

    def create(self, model, messages, tools=None, **options):
        """
        Return the next scripted reply as a chat response (or raise the scripted error); record the request.

        Inputs:
            model (str) model name
            messages (list[dict]) chat messages
            tools (list | None) tool descriptions sent with the request
            **options (dict) other request options, e.g. response_format

        Returns:
            object: shaped like an OpenAI chat completion (.choices[0].message, .usage).
        """
        self.requests.append({"messages": json.loads(json.dumps(messages)),
                              "tools": [t["function"]["name"] for t in tools or []]})
        step = self.script.pop(0)
        if isinstance(step, BaseException):
            raise step
        calls = None
        if isinstance(step, tuple):
            calls = [NS(id=f"c{i}", function=NS(name=n, arguments=json.dumps(a))) for i, (n, a) in enumerate(step[1])]
            step = step[0]
        return NS(choices=[NS(message=NS(content=step, tool_calls=calls))])


def session(inputs, script, learn_mode="ask"):
    """
    Run a scripted chat session: feed the typed inputs one by one and capture everything printed.

    Inputs:
        inputs (list[str]) what the user types, one item per prompt
        script (list) scripted replies in order: text, (text, [(tool, args)]) for tool calls, or an exception to raise
        learn_mode (str) learning mode: ask, auto or off

    Returns:
        The captured output text (and, where the test needs to inspect requests, the fake client).
    """
    feed = iter(inputs)
    real = builtins.input
    builtins.input = lambda prompt="": (print(prompt, end=""), next(feed))[1]   # echo prompts like a terminal
    os.environ["AI_WELCOME"] = "off"
    a5.STATE.update(memory=True, redact=False, last_groups=[], learn_mode=learn_mode, last_question="", last_answer="")
    client = FakeClient(script)
    buffer = io.StringIO()
    try:
        with contextlib.redirect_stdout(buffer):
            a5.chat_loop(client, "m", "http://x", "a helpful assistant")
    finally:
        builtins.input = real
    return client, buffer.getvalue()


tmp = Path(tempfile.mkdtemp())
tl.LEARNED_FOLDER = tmp / "learned"
tl.REGISTRY_FILE = tl.LEARNED_FOLDER / "registry.json"
try:
    # 1. answered without a tool -> hint; /learn -> preview -> approve -> saved; then the tool is used
    client, out = session(
        [QUESTION, "/learn", "y", "And for 90 kg and 1.8 m?", "quit"],
        ["Your BMI is about 22.86.",                                 # AI answers by itself
         json.dumps(SPEC), CODE,                                    # /learn: design + code
         ("", [("learned_body_mass_index", {"weight_kg": 90, "height_m": 1.8})]),   # next question uses it
         "Your BMI is 27.78."])
    check("hint shown", "💡 The AI answered this by itself" in out, True)
    check("preview shown", all(s in out for s in ["🧠 Tool: body_mass_index", "Tests: 2/2 passed", "Safety: OK",
                                                  "✓ run(weight_kg=70, height_m=1.75)", "1 | def run("]), True)
    check("saved", ("🧠 Saved 'body_mass_index'" in out, [t["name"] for t in tl.list_tools()]),
          (True, ["body_mass_index"]))
    last = client.requests[-2]
    check("learned tool offered to the model", "learned_body_mass_index" in last["tools"], True)
    check("learned rule in prompt", "Learned tools" in last["messages"][0]["content"], True)
    check("learned tool used", "[🧠 learned: body_mass_index" in out and "27.78" in out, True)
    check("no hint when a tool was used", out.count("💡"), 1)
    check("learn design request has the question", QUESTION in client.requests[1]["messages"][1]["content"], True)
    check("uses counted", tl.get_tool("body_mass_index")["uses"], 1)

    # 2. declining does not save; /learn with a description; replace prompt
    client, out = session(["/learn bmi from weight and height", "y", "n", "quit"], [json.dumps(SPEC), CODE])
    check("replace asked and declined", ("already exists. Replace it?" in out, "Not saved." in out), (True, True))
    if "already exists" not in out:
        print("DEBUG replace session output:\n" + out[-2500:])
    tl.delete_tool("body_mass_index")
    client, out = session([QUESTION, "/learn", "n", "quit"], ["About 22.86.", json.dumps(SPEC), CODE])
    check("declined", ("Not saved." in out, tl.list_tools()), (True, []))

    # 3. a tool that fails its checks is never offered for saving
    client, out = session([QUESTION, "/learn", "quit"],
                          ["About 22.86.", json.dumps(SPEC), BAD_CODE, BAD_CODE, BAD_CODE])
    check("unsafe not saved", ("NOT saved" in out, "Save this tool?" in out, "import of 'os'" in out, tl.list_tools()),
          (True, False, True, []))

    # 4. auto mode learns right away; off mode never offers
    client, out = session([QUESTION, "y", "quit"], ["About 22.86.", json.dumps(SPEC), CODE], learn_mode="auto")
    check("auto mode", ("🧠 Learning a tool for" in out, "🧠 Saved" in out, "💡" in out), (True, True, False))
    tl.delete_tool("body_mass_index")
    client, out = session([QUESTION, "quit"], ["About 22.86."], learn_mode="off")
    check("off mode", "💡" in out, False)

    # 5. no hint for chit-chat, explanations, or answers from tools/files
    client, out = session(["Explain why the sky is blue", "quit"], ["Because of Rayleigh scattering."])
    check("no hint for explanation", "💡" in out, False)
    client, out = session(["What is 17% of 2340?", "quit"],
                          [("", [("calculate", {"expression": "0.17 * 2340"})]), "It is 397.8."])
    check("no hint after tool use", ("397.8" in out, "💡" in out), (True, False))
    client, out = session(["What is the net pay in my payslip?", "quit"], ["Net pay is 50,000."])
    check("no hint when file passages were used", "💡" in out, False)

    # 5b. live-test finding: "word" in the payslip ("IN WORDS") must not pull it into a vowel question
    client, out = session(["How many vowels are in the word encyclopedia?", "and in banana?", "quit"],
                          ["It has 5 vowels.", "Banana has 3 vowels."])
    check("no payslip passages for vowels", "[📁 files: found" in out, False)
    check("hint shown for vowels", "💡" in out, True)
    check("fallback follow-up gets no passages", all("<<<FILE CONTENT" not in m["content"]
                                                     for r in client.requests for m in r["messages"] if m.get("content")),
          True)
    client, out = session(["What is the net pay in my payslip?", "and what percentage went to income tax?", "quit"],
                          ["Net pay is 50,000.", "About 6%."])
    check("real file follow-up keeps passages", out.count("[📁 files: found"), 2)

    # 5c. code and example disagree -> the user decides (c = code) -> saved with the correction shown
    vowel_spec = {"name": "count_vowels", "description": "Count the vowels (a, e, i, o, u) in a word.",
                  "parameters": {"type": "object", "properties": {"word": {"type": "string", "description": "word"}},
                                 "required": ["word"]},
                  "examples": [{"inputs": {"word": "encyclopedia"}, "expected": 6},
                               {"inputs": {"word": "hello"}, "expected": 2}]}
    vowel_code = "```python\ndef run(word):\n    return {'result': sum(1 for ch in word.lower() if ch in 'aeiou')}\n```"
    client, out = session(["How many vowels are in the word encyclopedia?", "/learn", "c", "y", "quit"],
                          ["It has 6 vowels.", json.dumps(vowel_spec), vowel_code,
                           '{"steps": "...", "correct": "expected"}', vowel_code, vowel_code])
    check("user decides", ("the CODE says 5, the EXAMPLE says 6" in out, "Tests now: 2/2 passed" in out,
                           "🧠 Saved 'count_vowels'" in out), (True, True, True))
    tl.delete_tool("count_vowels")

    # 6. /learn problems are reported, chat continues
    client, out = session(["/learn", "quit"], [])
    check("nothing to learn", "Ask a question first" in out, True)
    client, out = session([QUESTION, "/learn", "quit"], ["About 22.86.", "this is not json at all", "nor this"])
    check("bad design reported", "not valid JSON" in out, True)
    client, out = session([QUESTION, "/learn", "quit"], ["About 22.86.", KeyboardInterrupt()])
    check("Ctrl+C cancels learning", "Learning cancelled - nothing was saved" in out, True)

    # 7. /learned management
    session([QUESTION, "/learn", "y", "quit"], ["About 22.86.", json.dumps(SPEC), CODE])
    for command, must in [("/learned", "body_mass_index"), ("/learned info body_mass_index", "Learned from"),
                          ("/learned test body_mass_index", "2/2 tests passed"),
                          ("/learned disable body_mass_index", "disabled"), ("/learned", "[disabled]"),
                          ("/learned enable body_mass_index", "enabled"), ("/learned mode off", "off"),
                          ("/learned mode ask", "ask")]:
        check(f"command {command}", must in a5.handle_command(command), True)
    tool_file = tl.LEARNED_FOLDER / "body_mass_index.py"
    tool_file.write_text(tool_file.read_text(encoding="utf-8") + "\n# edited\n", encoding="utf-8")
    args, result = a5.run_tool("learned_body_mass_index", {"weight_kg": 70, "height_m": 1.75})
    check("edited tool refused through the chat", "changed after it was approved" in result.get("error", ""), True)
    check("approve via command", "re-approved" in a5.handle_command("/learned approve body_mass_index"), True)
    check("tool works again", a5.run_tool("learned_body_mass_index", {"weight_kg": 70, "height_m": 1.75})[1]["result"],
          22.86)
    feed = iter(["n"])
    builtins.input, real = (lambda prompt="": next(feed)), builtins.input
    try:
        check("delete declined", a5.handle_command("/learned delete body_mass_index"), "Not deleted.")
        feed = iter(["y"])
        check("delete confirmed", a5.handle_command("/learned delete body_mass_index"), "🧠 body_mass_index deleted.")
    finally:
        builtins.input = real
    for bad in ["/learned info", "/learned frobnicate x", "/learned mode sometimes", "/learned info nothing"]:
        try:
            a5.handle_command(bad)
            check(f"bad {bad}", "no error", "error")
        except (a5.CommandError, a5.ToolboxError):
            pass
    check("learning mode default", (os.environ.pop("LEARN_MODE", None), a5.learning_mode_default()), (None, "ask"))
    os.environ["LEARN_MODE"] = "AUTO"
    check("learning mode env", a5.learning_mode_default(), "auto")
    os.environ.pop("LEARN_MODE")
    banner = io.StringIO()
    with contextlib.redirect_stdout(banner):
        a5.print_tools()
    check("banner shows learning", "🧠 Learning" in banner.getvalue(), True)
finally:
    shutil.rmtree(tmp, ignore_errors=True)
print("FAILURES:", fails)
