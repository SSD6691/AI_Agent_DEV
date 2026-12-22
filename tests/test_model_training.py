"""
tests/test_model_training.py

Tests for training the local model for the Indian languages:
  - level 1 (toolbox/model_training.py): the Modelfile text, saving it, "ollama create" with a stand-in runner
    (success, failure, timeout, no Ollama, colour codes removed), rishi-indic recorded
  - level 2 (toolbox/indic_knowledge.py): the knowledge index, named languages narrowing the grammar, cards and
    free-text passages only from the works found, the INDIC_RETRIEVAL modes, and the reference block reaching
    the chat request (and the remembered message staying as typed)
  - level 3: the dataset builder (training/build_dataset.py: grammar and literature examples, unverified titles
    taught as "not confirmed", sentence-pair files in both directions, duplicates removed, caps, a stable eval
    split, no benchmark sentences), GGUF checks and import, and the keep-only-if-better decision
  - the Colab notebook is valid JSON with Python that parses
  - /train in the terminal and its admin-only actions in the web chat

Everything runs offline: Ollama and the AI are stand-ins, files go to a temporary folder.

How to run (from any folder):  python tests/test_model_training.py
It prints "FAILURES: 0" when everything passes.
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

import ast
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace as NS

TEMP = tempfile.mkdtemp(prefix="assistant5_training_test_")
os.environ["TRAINED_MODELS_DIR"] = str(Path(TEMP) / "models")
os.environ.setdefault("DATABASE_URL", f"sqlite:///{(Path(TEMP) / 'training.db').as_posix()}")
os.environ["AI_WELCOME"] = "off"
sys.path.insert(0, PROJECT_ROOT)
os.chdir(PROJECT_ROOT)
import assistant_5 as a5
from toolbox import ToolboxError, indic_knowledge as knowledge, model_training as mt
from toolbox.languages import report
from training import build_dataset as bd

fails = 0
APP_FILE = str(Path(PROJECT_ROOT) / "app.py")


def check(label, got, expected):
    """
    Compare a result with the expected value; print and count a failure when they differ.

    Inputs:
        label (str):       What is checked.
        got (object):      The actual value.
        expected (object): The expected value.

    Returns:
        None.
    """
    global fails
    if got == expected:
        print(f"ok   {label}")
    else:
        fails += 1
        print(f"FAIL {label}: got {got!r}, expected {expected!r}")


def raises(label, function, *args, errors=(ToolboxError,), **kwargs):
    """
    Check that a call raises one of the given errors.

    Inputs:
        label (str):         What is checked.
        function (callable): The call.
        *args, **kwargs:     Its inputs.
        errors (tuple):      The accepted error types.

    Returns:
        None.
    """
    try:
        function(*args, **kwargs)
    except errors:
        check(label, "raised", "raised")
        return
    except Exception as error:                      # the wrong error type is a failure too
        check(label, type(error).__name__, "/".join(e.__name__ for e in errors))
        return
    check(label, "no error", "/".join(e.__name__ for e in errors))


class Runner:
    """
    A stand-in for the Ollama program.

    Attributes:
        calls (list): The arguments of every call.
    """

    def __init__(self, code=0, output="pulling...\x1b[K\nwriting manifest\x1b[K\nsuccess\x1b[?25h", error=None):
        """
        Set what the program does.

        Inputs:
            code (int):      Exit code.
            output (str):    Output text.
            error (Exception | None): Raised instead of answering.

        Returns:
            None.
        """
        self.code, self.output, self.error, self.calls = code, output, error, []

    def __call__(self, arguments):
        """
        Run.

        Inputs:
            arguments (list[str]): Arguments after "ollama".

        Returns:
            tuple[int, str]: (exit code, output).
        """
        self.calls.append(list(arguments))
        if self.error:
            raise self.error
        return self.code, self.output


class FakeAI:
    """
    A stand-in AI client whose next request goes to a provider with the given name.

    Attributes:
        requests (list): The messages of every request.
    """

    def __init__(self, provider="ollama"):
        """
        Set the provider name.

        Inputs:
            provider (str): "ollama" or "openai".

        Returns:
            None.
        """
        self.provider, self.requests = provider, []
        self.chat = NS(completions=NS(create=self.create))

    def active(self):
        """
        The provider the next request goes to.

        Inputs:
            None.

        Returns:
            object: A provider with a name.
        """
        return NS(name=self.provider)

    def create(self, model=None, messages=None, **kwargs):
        """
        Record the request and answer.

        Inputs:
            model (str | None): Ignored.
            messages (list):    The chat messages.
            **kwargs:           Ignored.

        Returns:
            object: An OpenAI-style response.
        """
        self.requests.append([dict(m) for m in messages])
        return NS(choices=[NS(message=NS(content="Chemmeen was written by Thakazhi [K1].", tool_calls=None))],
                  model="test", usage=NS(prompt_tokens=5, completion_tokens=5, total_tokens=10))


try:
    # ---------------- level 1: Modelfile and ollama create ----------------
    text = mt.modelfile_text("qwen3:4b-instruct")
    check("Modelfile", (text.startswith("FROM qwen3:4b-instruct\n"), "PARAMETER temperature 0.3" in text,
                        "PARAMETER num_ctx 8192" in text, 'SYSTEM """You are the Rishi' in text), (True, True, True, True))
    raises("empty base", mt.modelfile_text, " ")
    raises('instructions with """', mt.modelfile_text, "x", 'say """hi"""')
    check("no SYSTEM when none", "SYSTEM" in mt.modelfile_text("x", None, {}), False)
    raises("bad model name", mt.write_modelfile, "Bad Name!", "FROM x")
    runner = Runner()
    created = mt.create_rishi(runner=runner)
    check("ollama create called", runner.calls[0][:3], ["create", "rishi-indic", "-f"])
    check("created", (created["ok"], created["output"]), (True, "pulling...\nwriting manifest\nsuccess"))
    check("Modelfile saved", Path(created["modelfile"]).read_text(encoding="utf-8").startswith("FROM qwen3"), True)
    check("recorded", mt.trained_models()["rishi-indic"]["level"], 1)
    check("failure reported", mt.create_model("x-model", "Modelfile", Runner(code=1, output="error: no base"))["ok"],
          False)
    check("timeout reported", mt.create_model("x-model", "Modelfile",
                                              Runner(error=subprocess.TimeoutExpired("ollama", 1)))["output"],
          "ollama create took too long.")
    check("no Ollama reported", "Install" in mt.create_model("x-model", "Modelfile",
                                                             Runner(error=ToolboxError("Install Ollama")))["output"], True)

    # ---------------- level 3: GGUF import and the decision ----------------
    gguf = Path(TEMP) / "model.gguf"
    gguf.write_bytes(b"GGUF" + b"\0" * 1_100_000)
    bad = Path(TEMP) / "bad.gguf"
    bad.write_bytes(b"NOPE" + b"\0" * 1_100_000)
    raises("missing file", mt.check_gguf, Path(TEMP) / "none.gguf")
    raises("wrong suffix", mt.check_gguf, Path(TEMP) / "training.db")
    raises("not GGUF", mt.check_gguf, bad)
    small = Path(TEMP) / "small.gguf"
    small.write_bytes(b"GGUF")
    raises("too small", mt.check_gguf, small)
    runner = Runner()
    imported = mt.import_gguf(gguf, runner=runner, copy=True)
    check("import", (imported["ok"], runner.calls[0][1]), (True, "rishi-indic-ft"))
    modelfile = Path(imported["modelfile"]).read_text(encoding="utf-8")
    check("Modelfile points at the copied file", ("rishi-indic-ft" in modelfile.splitlines()[0] and
                                                  modelfile.splitlines()[0].endswith("model.gguf")), True)
    base = {"hindi": {"score": 60.0}, "tamil": {"score": 50.0}, "bodo": {"score": 30.0, "error": "x"}}
    better = mt.decide(base, {"hindi": {"score": 66.0}, "tamil": {"score": 52.0}, "bodo": {"score": 90.0}})
    check("better model kept", (better["keep"], better["compared"], better["better"], better["candidate"]),
          (True, 2, ["hindi", "tamil"], 59.0))
    worse = mt.decide(base, {"hindi": {"score": 55.0}, "tamil": {"score": 50.5}})
    check("worse model dropped", (worse["keep"], worse["worse"]), (False, ["hindi"]))
    check("equal is not better", mt.decide(base, {"hindi": {"score": 60.5}, "tamil": {"score": 50.0}})["keep"], False)
    check("nothing to compare", mt.decide(base, {"urdu": {"score": 90}})["keep"], False)
    mt.record("rishi-indic-ft", {"decision": worse})
    check("decision recorded", "keep the base model" in a5.handle_command("/train decision"), True)

    # ---------------- level 3: the dataset ----------------
    pairs = Path(TEMP) / "pairs"
    pairs.mkdir()
    (pairs / "en-hindi.tsv").write_text("Good morning.\tसुप्रभात।\nGood morning.\tसुप्रभात।\nx\n\t\n"
                                        + "Thank you very much.\tबहुत धन्यवाद।\n", encoding="utf-8")
    (pairs / "en-french.tsv").write_text("Hello\tBonjour\n", encoding="utf-8")
    summary = bd.build(Path(TEMP) / "out", pairs, cap=5000)
    check("sources", sorted(summary["sources"]), ["grammar", "literature", "parallel"])
    check("pairs both ways, duplicates removed", summary["sources"]["parallel"], 4)
    rows = [json.loads(line) for name in ("train.jsonl", "eval.jsonl")
            for line in open(Path(TEMP) / "out" / name, encoding="utf-8")]
    check("all rows written", len(rows), summary["train"] + summary["eval"])
    check("chat format", all([m["role"] for m in r["messages"]] == ["system", "user", "assistant"] for r in rows), True)
    check("unverified titles taught as unconfirmed",
          any("could not confirm" in r["messages"][2]["content"] for r in rows if r["source"] == "literature"), True)
    check("no benchmark sentences", any(s in r["messages"][1]["content"] or s in r["messages"][2]["content"]
                                        for r in rows for s in report.SENTENCES), False)
    check("eval share", 0 < summary["eval"] < summary["train"] / 5, True)
    again = bd.build(Path(TEMP) / "out2", pairs, cap=5000)
    check("stable split", (again["train"], again["eval"]), (summary["train"], summary["eval"]))
    capped = bd.build(Path(TEMP) / "out3", None, cap=3)
    check("cap per language and source", max(capped["languages"].values()) <= 6, True)
    raises("bad cap", bd.build, Path(TEMP) / "out4", None, 0, errors=(ValueError,))
    manifest = json.loads((Path(TEMP) / "out" / "sources.json").read_text(encoding="utf-8"))
    check("licences listed", sorted(manifest["licences"]), ["grammar", "literature", "parallel"])
    check("tidy", bd.tidy(" a\u0000b  c\n"), "ab c")

    # ---------------- level 2: retrieval ----------------
    check("knowledge entries", len(knowledge.knowledge_entries()) > 600, True)
    check("named languages", knowledge.mentioned_languages("Hindi and தமிழ் past tense"), {"hindi", "tamil"})
    _, cites = knowledge.context_block("When do I use ने in Hindi past tense?")
    check("named language narrows grammar", cites, ["Grammar · Hindi · Past tense"])
    block, cites = knowledge.context_block("Who wrote Chemmeen?")
    check("card found", (cites[:1], "Thakazhi" in block, "<<<REFERENCE>>>" in block),
          (["Literature catalogue · Chemmeen"], True, True))
    check("nothing for an empty question", knowledge.context_block(""), ("", []))
    for mode, provider, expected in (("auto", "ollama", True), ("auto", "openai", False), ("on", "openai", True),
                                     ("off", "ollama", False)):
        os.environ["INDIC_RETRIEVAL"] = mode
        check(f"retrieval {mode} with {provider}", knowledge.wanted(FakeAI(provider)), expected)
    os.environ["INDIC_RETRIEVAL"] = "auto"
    ai = FakeAI("ollama")
    history = [{"role": "system", "content": ""}, {"role": "user", "content": "Who wrote Chemmeen?"}]
    reply = a5.get_ai_reply(ai, None, history, "assistant", "Who wrote Chemmeen?")
    sent = ai.requests[0][1]["content"]
    check("reference sent to the local model", ("<<<REFERENCE>>>" in sent, "Literature catalogue · Chemmeen" in sent),
          (True, True))
    check("remembered message unchanged", history[1]["content"], "Who wrote Chemmeen?")
    check("reply", "Thakazhi" in reply, True)
    cloud = FakeAI("openai")
    a5.get_ai_reply(cloud, None, [{"role": "system", "content": ""}, {"role": "user", "content": "Who wrote Chemmeen?"}],
                    "assistant", "Who wrote Chemmeen?")
    check("no reference for OpenAI in auto mode", "<<<REFERENCE>>>" in cloud.requests[0][1]["content"], False)

    # ---------------- notebook and commands ----------------
    notebook = json.loads((Path(PROJECT_ROOT) / "notebooks" / "train_rishi_on_colab.ipynb").read_text(encoding="utf-8"))
    code_cells = ["".join(line for line in cell["source"] if not line.lstrip().startswith(("%", "!")))
                  for cell in notebook["cells"] if cell["cell_type"] == "code"]
    for number, cell in enumerate(code_cells, 1):
        try:
            ast.parse(cell)
            check(f"notebook cell {number} parses", True, True)
        except SyntaxError as error:
            check(f"notebook cell {number} parses", str(error), True)
    check("notebook exports GGUF", any("save_pretrained_gguf" in cell for cell in code_cells), True)
    check("/train", "Level 1" in a5.handle_command("/train"), True)
    raises("/train usage", a5.handle_command, "/train fly", errors=(a5.CommandError,))
    raises("/train import missing file", a5.handle_command, f"/train import {Path(TEMP) / 'nothing.gguf'}")
    from streamlit.testing.v1 import AppTest
    from toolbox import auth, database
    chat = AppTest.from_file(APP_FILE, default_timeout=120)
    chat.session_state["user"] = auth.public_user(database.create_user("trainer@example.com", is_verified=True))
    chat.run()
    chat.chat_input[0].set_value("/train create").run()
    check("visitors cannot train on the server", "needs an admin account" in chat.session_state["messages"][-1]["content"],
          True)
    check("chat has no errors", [e.value for e in chat.exception], [])
    for cached in list(database._engines.values()):
        cached.dispose()
    database.reset_engines()
except Exception as error:                            # an unexpected crash counts as a failure
    import traceback
    traceback.print_exc()
    fails += 1
    print(f"FAIL unexpected error: {type(error).__name__}: {error}")
finally:
    shutil.rmtree(TEMP, ignore_errors=True)

print(f"FAILURES: {fails}")
sys.exit(1 if fails else 0)
