"""
tests/test_web_engine.py

Phase 1 (web) tests for assistant_5's engine: everything the Streamlit app relies on.
    - emit(): events go to a handler (web) or are printed (terminal)
    - new_state(): independent conversation states
    - visitor isolation: each visitor's own files folder and index; Input_Files is never reachable
    - no files: no file tools or search; the model is told no files were shared; file commands hint
    - files are optional: a direct question never gets file passages, even when files exist
    - many files of different types at once; questions across several files; the "Ask about" filter

How to run (from any folder):  python tests/test_web_engine.py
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

import contextlib
import io
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace as NS

sys.path.insert(0, PROJECT_ROOT)
os.chdir(PROJECT_ROOT)
with contextlib.redirect_stdout(io.StringIO()):
    import assistant_5 as a5
from toolbox import document_search, ToolboxError
from sample_files import use_sample_input_folder   # fictional payslip; never real files
SAMPLE_FOLDER, PAYSLIP = use_sample_input_folder()

fails = 0


def check(label, got, expected):
    """
    Compare a result with the expected value; print and count a failure when they differ.

    Inputs:
        label (str): name of the check, printed if it fails
        got (any): the value the code produced
        expected (any): the value it should have produced

    Returns:
        None. Adds 1 to the global failure counter on a mismatch.
    """
    global fails
    if got != expected:
        fails += 1
        print("FAIL", label, "-> got", repr(got)[:300], "expected", repr(expected)[:200])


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
            script (list) scripted replies in order

        Returns:
            None.
        """
        self.script, self.requests = list(script), []
        self.chat = NS(completions=NS(create=self.create))

    def create(self, model=None, messages=None, **options):
        """
        Return the next scripted reply as a chat response, recording the request.

        Inputs:
            model (str) model name (ignored)
            messages (list[dict]) chat messages
            **options (dict) other request options, e.g. tools

        Returns:
            object: shaped like an OpenAI chat completion.
        """
        self.requests.append({"messages": json.loads(json.dumps(messages)),
                              "tools": [t["function"]["name"] for t in options.get("tools") or []]})
        step = self.script.pop(0)
        calls = None
        if isinstance(step, tuple):
            calls = [NS(id=f"c{i}", function=NS(name=n, arguments=json.dumps(a))) for i, (n, a) in enumerate(step[1])]
            step = step[0]
        return NS(choices=[NS(message=NS(content=step, tool_calls=calls))])


def visitor(folder, events=None):
    """
    Make a web-visitor conversation state with its own files folder and index.

    Inputs:
        folder (Path): the visitor's upload folder
        events (list | None): collects emitted events (None = print them)

    Returns:
        dict: the visitor's state (use it as assistant_5.STATE while the visitor's request runs)
    """
    return a5.new_state(web=True, files_folder=str(folder), index=document_search.DocumentIndex(folder),
                        emit=events.append if events is not None else None,
                        no_files_hint="upload them in the 📁 Your files panel")


def ask(state, question, script):
    """
    Answer one question as a given visitor, with a fake AI.

    Inputs:
        state (dict): the visitor's state
        question (str): the question
        script (list): scripted AI replies

    Returns:
        tuple: (reply text, FakeClient with the recorded requests)
    """
    a5.STATE = state
    client = FakeClient(script)
    history = [{"role": "system", "content": ""}, {"role": "user", "content": question}]
    reply = a5.get_ai_reply(client, "m", history, "a helpful assistant", question)
    return reply, client


original_state = a5.STATE
root = Path(tempfile.mkdtemp())
try:
    # ---------------- new_state and emit ----------------
    one, two = a5.new_state(), a5.new_state()
    one["last_groups"].append("files")
    check("states are independent", two["last_groups"], [])
    try:
        a5.new_state(colour="red")
        check("unknown setting refused", "no error", "KeyError")
    except KeyError:
        pass
    events = []
    a5.STATE = a5.new_state(emit=events.append)
    a5.emit("tool", "   [🧮 line]", {"name": "calculate"})
    check("emit to handler", events, [{"kind": "tool", "text": "   [🧮 line]", "data": {"name": "calculate"}}])
    a5.STATE = a5.new_state()
    printed = io.StringIO()
    with contextlib.redirect_stdout(printed):
        a5.emit("notice", "hello terminal")
    check("emit prints without handler", printed.getvalue(), "hello terminal\n")
    a5.STATE = a5.new_state(emit=lambda event: 1 / 0)
    with contextlib.redirect_stdout(io.StringIO()) as fallback:
        a5.emit("notice", "still shown")
    check("broken handler falls back to print", fallback.getvalue(), "still shown\n")

    # ---------------- two visitors, isolated; Input_Files unreachable ----------------
    folder_a, folder_b, empty = root / "visitor_a", root / "visitor_b", root / "visitor_c"
    for folder in (folder_a, folder_b, empty):
        folder.mkdir()
    (folder_a / "alpha_notes.txt").write_text("Project Falcon launch code is ORANGE-42.", encoding="utf-8")
    (folder_b / "beta_notes.txt").write_text("The beta budget is 9,500 euros.", encoding="utf-8")
    state_a, state_b = visitor(folder_a), visitor(folder_b)
    a5.STATE = state_a
    check("A lists only A", [f["file"] for f in a5.tool_list_files()["files"]], ["alpha_notes.txt"])
    found = a5.tool_search_files("launch code")
    check("A finds A", ("ORANGE-42" in found["passages"], found["sources"]), (True, ["alpha_notes.txt, line 1"]))
    check("A cannot find B", a5.tool_search_files("beta budget euros")["passages"], "")
    result = a5.run_tool("read_file", {"name": "beta_notes.txt"})[1]
    check("A cannot read B", ("error" in result, "9,500" in json.dumps(result)), (True, False))
    check("A cannot read Input_Files", "error" in a5.run_tool("read_file", {"name": PAYSLIP})[1], True)
    check("A cannot search payslip", "50000" in a5.tool_search_files("net pay")["passages"], False)
    a5.STATE = state_b
    check("B lists only B", [f["file"] for f in a5.tool_list_files()["files"]], ["beta_notes.txt"])
    check("B cannot find A", a5.tool_search_files("launch code ORANGE")["passages"], "")
    check("B /files shows own files", "beta_notes.txt" in a5.handle_command("/files") and
          "alpha" not in a5.handle_command("/files"), True)
    check("image lookup stays in B", "No file matches" in a5.run_tool("ask_image", {"name": "alpha_notes"})[1]["error"], True)
    a5.STATE = original_state
    check("terminal still uses Input_Files", [f["file"] for f in a5.tool_list_files()["files"]], [PAYSLIP])

    # ---------------- no files: no file tools or search; model told; commands hint ----------------
    events = []
    state_c = visitor(empty, events)
    reply, client = ask(state_c, "What is 15% of 240?",
                        [("", [("calculate", {"expression": "0.15 * 240"})]), "It is 36."])
    check("direct question without files", (reply, any(t in client.requests[0]["tools"] for t in
                                                         ("list_files", "search_files", "read_file", "ask_image"))),
          ("It is 36.", False))
    check("tool event data", [(e["kind"], e["data"].get("name")) for e in events], [("tool", "calculate")])
    check("tool event result", events[0]["data"]["result"]["result"], 36)
    reply, client = ask(state_c, "Summarise my report please", ["I don't have your report yet - please upload it."])
    first = client.requests[0]
    check("file question without files", ("has not shared any files" in first["messages"][0]["content"],
                                          "upload them in the 📁 Your files panel" in first["messages"][0]["content"],
                                          any(t in first["tools"] for t in ("search_files", "read_file")),
                                          "<<<FILE CONTENT" in first["messages"][-1]["content"]),
          (True, True, False, False))
    a5.STATE = state_c
    for command in ["/read report", "/search budget", "/image photo.png", "/summary report", "/ask report total?"]:
        try:
            if command.split()[0] in a5.AI_COMMANDS:
                a5.run_ai_command(FakeClient([]), "m", "a helper", command)
            else:
                a5.handle_command(command)
            check(f"no-files hint for {command}", "no error", "hint")
        except a5.CommandError as error:
            check(f"no-files hint for {command}", "I don't have any files from you yet" in str(error), True)

    # ---------------- files are optional: direct question with files gets no passages ----------------
    reply, client = ask(state_a, "Tell me a joke about cats", ["Why did the cat sit on the computer?"])
    check("direct question with files: no passages", "<<<FILE CONTENT" in client.requests[0]["messages"][-1]["content"],
          False)
    check("files not marked missing", a5.STATE["files_missing"], False)

    # ---------------- many files of different types at once; cross-file question ----------------
    mixed = root / "mixed"
    mixed.mkdir()
    import docx, openpyxl
    from PIL import Image
    d = docx.Document()
    d.add_heading("Invoice March", level=1)
    d.add_paragraph("Invoice March total due: 1,890 rupees.")
    d.save(mixed / "invoice_march.docx")
    (mixed / "invoice_april.txt").write_text("Invoice April total due: 640 rupees.", encoding="utf-8")
    wb = openpyxl.Workbook()
    wb.active.append(["Region", "Sales"])
    wb.active.append(["North", 5100])
    wb.save(mixed / "sales.xlsx")
    (mixed / "people.csv").write_text("name,city\nRavi,Pune\n", encoding="utf-8")
    (mixed / "notes.md").write_text("# Notes\nRemember the team lunch on Friday.\n", encoding="utf-8")
    Image.new("RGB", (120, 80), (250, 215, 0)).save(mixed / "sunflower.png")
    events = []
    state_m = visitor(mixed, events)
    a5.STATE = state_m
    report = a5.files_index().refresh()
    check("six types indexed", (report["files"], sorted(report["added"])),
          (6, ["invoice_april.txt", "invoice_march.docx", "notes.md", "people.csv", "sales.xlsx", "sunflower.png"]))
    reply, client = ask(state_m, "Compare the total due in invoice march and invoice april",
                        ["March is 1,890 and April is 640."])
    files_event = next(e for e in events if e["kind"] == "files")
    sources = {source.split(",")[0] for source in files_event["data"]["sources"]}
    check("cross-file passages", sources >= {"invoice_march.docx", "invoice_april.txt"}, True)
    sent = client.requests[0]["messages"][-1]["content"]
    check("both totals sent", ("1,890" in sent, "640" in sent), (True, True))

    # ---------------- "Ask about" filter: only one file ----------------
    state_m["file_filter"] = "invoice_april.txt"
    events.clear()
    reply, client = ask(state_m, "What is the total due in the invoice?", ["640 rupees."])
    files_event = next(e for e in events if e["kind"] == "files")
    check("filter limits sources", {s.split(",")[0] for s in files_event["data"]["sources"]}, {"invoice_april.txt"})
    check("filtered search tool", a5.tool_search_files("total due")["sources"], ["invoice_april.txt, line 1"])
    state_m["file_filter"] = None

    # ---------------- QR event ----------------
    events.clear()
    a5.STATE = state_m
    a5.run_tool("password_qr_code", {"text": "Secret-123"})
    qr = [e for e in events if e["kind"] == "qr"]
    check("qr event", (len(qr), "█" in qr[0]["data"]["terminal"] or "▀" in qr[0]["data"]["terminal"]), (1, True))
finally:
    a5.STATE = original_state
    shutil.rmtree(root, ignore_errors=True)
print("FAILURES:", fails)
