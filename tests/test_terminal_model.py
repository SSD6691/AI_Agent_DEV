"""
tests/test_terminal_model.py

Tests for choosing the AI model in the terminal assistant (assistant_5.py), with a fake AI chain and a
fake Ollama server - no network, nothing really downloaded:
  - /model: what is in use + the recommended OpenAI and local models
  - /model list openai | ollama: every model, the current one marked, unusable local models explained
  - /model NAME: OpenAI and local models (provider worked out from the name), "openai NAME"/"ollama NAME",
    mismatches refused, models without tools refused, /model auto
  - a local model that is not on this computer: the plan is shown, "n" cancels, "y" downloads with a
    progress bar and switches; a chain without a local provider gets one
  - --model start option exists; /model is refused in the web engine and in app.py (the sidebar is used)

How to run (from any folder):  python tests/test_terminal_model.py
It needs no network and no AI model and prints "FAILURES: 0" when everything passes.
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
import http.server
import io
import json
import os
import socketserver
import sys
import threading
import time
from types import SimpleNamespace as NS

sys.path.insert(0, PROJECT_ROOT)
os.chdir(PROJECT_ROOT)
for name in ("DEFAULT_OPENAI_MODEL", "DEFAULT_OLLAMA_MODEL"):
    os.environ.pop(name, None)
with contextlib.redirect_stdout(io.StringIO()):
    import assistant_5 as a5
from toolbox import ai_provider as ap, model_catalog, model_policy, ollama_manager as om

fails = 0
SMALL = {"gpu": "GTX 1650", "vram_gb": 4.0, "ram_gb": 15.8, "disk_free_gb": 57.9, "models_folder": "x"}
INSTALLED = {"qwen3:4b": ["completion", "tools", "thinking"]}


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
        print(f"FAIL {label}: got {got!r}, expected {expected!r}")


def refused(label, function, contains=""):
    """
    Check that a call raises CommandError / ToolboxError with some text in the message.

    Inputs:
        label (str): name of the check
        function (callable): called with no arguments
        contains (str): text the message must contain

    Returns:
        None.
    """
    global fails
    try:
        function()
    except (a5.CommandError, a5.ToolboxError) as error:
        if contains.lower() not in str(error).lower():
            fails += 1
            print(f"FAIL {label}: {error!r} does not contain {contains!r}")
        return
    fails += 1
    print(f"FAIL {label}: no error raised")


class FakeOllama(http.server.BaseHTTPRequestHandler):
    """
    A tiny Ollama stand-in: /api/version, /api/tags and a quick /api/pull.

    Inputs (constructor):
        Supplied by http.server.

    Output:
        A request handler.
    """

    def do_GET(self):
        """
        Version and installed models.

        Inputs:
            None.

        Returns:
            None.
        """
        data = {"version": "test"} if self.path == "/api/version" else {"models": [
            {"name": n, "size": 2_500_000_000, "capabilities": c} for n, c in INSTALLED.items()]}
        body = json.dumps(data).encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        """
        A quick download.

        Inputs:
            None.

        Returns:
            None.
        """
        name = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0))).get("model")
        self.send_response(200)
        self.end_headers()
        for done in (1, 2, 3, 4):
            self.wfile.write((json.dumps({"status": "pulling", "digest": "sha256:a", "total": 4,
                                          "completed": done}) + "\n").encode())
            self.wfile.flush()
            time.sleep(0.02)
        INSTALLED[name] = ["completion", "tools", "vision"]
        self.wfile.write(b'{"status": "success"}\n')

    def log_message(self, *args):
        """
        Stay quiet.

        Inputs:
            *args: Ignored.

        Returns:
            None.
        """


class Server(socketserver.ThreadingMixIn, socketserver.TCPServer):
    """
    A threaded test server.

    Inputs (constructor):
        address, handler: As for socketserver.TCPServer.

    Output:
        The server.
    """
    daemon_threads = True


def fake_chain(with_local=True):
    """
    A chain with a fake OpenAI provider (and a fake local one).

    Inputs:
        with_local (bool): Include an Ollama provider.

    Returns:
        ai_provider.ProviderChain: The chain.
    """
    client = NS(chat=NS(completions=NS(create=lambda **k: None)), models=NS(list=lambda: NS(data=[])))
    providers = [ap.Provider("openai", "https://api.openai.com/v1", "test-key-not-real", "gpt-6-luna", client=client)]
    if with_local:
        providers.append(ap.Provider("ollama", "http://localhost:11434/v1", "ollama", "qwen3:4b", client=client))
    return ap.ProviderChain(providers)


def run(command):
    """
    Run a terminal command and capture what it prints.

    Inputs:
        command (str): E.g. "/model list openai".

    Returns:
        tuple[str, str]: (the command's result text, printed output)
    """
    printed = io.StringIO()
    with contextlib.redirect_stdout(printed):
        result = a5.handle_command(command)
    return result, printed.getvalue()


server = Server(("127.0.0.1", 0), FakeOllama)
threading.Thread(target=server.serve_forever, daemon=True).start()
os.environ["OLLAMA_URL"] = f"http://127.0.0.1:{server.server_address[1]}"
real = (om.registry_size, model_catalog.detect_hardware, model_policy.openai_model_ids, model_policy.settings,
        a5.read_input)
om.registry_size = lambda name, timeout=15: 3.32
model_catalog.detect_hardware = lambda refresh=False: dict(SMALL)
model_policy.openai_model_ids = lambda provider, refresh=False: {"gpt-6-luna", "gpt-4o-mini", "gpt-5.4"}
model_policy.settings = lambda engine=None: {"default_openai_model": None, "default_ollama_model": None,
                                             "picture_model": None, "allowed_openai_models": [], "allow_premium": False}
saved_state = dict(a5.STATE)

try:
    a5.STATE["chain"] = chain = fake_chain()
    a5.STATE["web"] = False

    # ---------------- /model and lists ----------------
    text, _ = run("/model")
    check("shows the model in use", "Answering now: OpenAI gpt-6-luna" in text, True)
    check("recommends an OpenAI model", "Recommended OpenAI model: gpt-6-luna · ⭐ Recommended" in text, True)
    check("recommends a local model", "Recommended local model:  qwen3:4b-instruct · ⭐ Recommended" in text, True)
    text, _ = run("/model list openai")
    check("openai list marks the current model", " ▶ gpt-6-luna · ⭐ Recommended" in text, True)
    check("openai list shows unavailable models", "gpt-6.3-astra" in text and "not on this account" in text, True)
    text, _ = run("/model list ollama")
    check("local list shows this computer", "GTX 1650 4 GB" in text, True)
    check("local list marks the current model", " ▶ qwen3:4b" in text, True)
    check("unusable local models explained", "gemma3:4b" in text and "(cannot be the assistant)" in text, True)
    refused("bad list name", lambda: run("/model list azure"), "Usage")

    # ---------------- switching ----------------
    text, _ = run("/model gpt-4o-mini")
    check("switch to an OpenAI model", (chain.model_of("openai"), chain.forced, "Now using OpenAI gpt-4o-mini" in text),
          ("gpt-4o-mini", "openai", True))
    text, _ = run("/model qwen3:4b")
    check("switch to an installed local model", (chain.model_of("ollama"), chain.forced), ("qwen3:4b", "ollama"))
    text, _ = run("/model openai gpt-5.4")
    check("'openai NAME' form", chain.model_of("openai"), "gpt-5.4")
    refused("provider and name disagree", lambda: run("/model openai qwen3:4b"), "not an OpenAI model")
    refused("model without tools", lambda: run("/model gemma3:4b"), "cannot be the assistant")
    refused("invalid name", lambda: run("/model bad;name"), "not a valid model name")
    text, _ = run("/model auto")
    check("/model auto", (chain.forced, "Automatic" in text), (None, True))

    # ---------------- a local model that must be downloaded ----------------
    a5.read_input = lambda prompt: "n"
    refused("user says no", lambda: run("/model qwen3.5:4b"), "cancelled")
    check("nothing downloaded", om.is_installed("qwen3.5:4b"), False)
    questions = []
    a5.read_input = lambda prompt: questions.append(prompt) or "y"
    text, printed = run("/model qwen3.5:4b")
    check("asked with the size", questions and "Download qwen3.5:4b (3.3 GB)?" in questions[0], True)
    check("plan shown (GPU warning)", "partly on the CPU" in printed, True)
    check("progress bar shown", "█" in printed, True)
    check("downloaded and switched", (om.is_installed("qwen3.5:4b"), chain.model_of("ollama"), chain.forced),
          (True, "qwen3.5:4b", "ollama"))

    a5.STATE["chain"] = no_local = fake_chain(with_local=False)
    text, _ = run("/model qwen3:4b")
    check("local provider added when missing", (no_local.model_of("ollama"), no_local.forced), ("qwen3:4b", "ollama"))
    check("added provider uses the Ollama address", no_local.providers[-1].base_url, os.environ["OLLAMA_URL"] + "/v1")

    # ---------------- start option, name guessing, web ----------------
    check("--model option", a5.parse_arguments(["--model", "gpt-6-luna"]).model, "gpt-6-luna")
    check("guess provider", [a5.guess_provider(n) for n in ("gpt-6-luna", "o3-mini", "qwen3:4b", "glm-ocr")],
          ["openai", "openai", "ollama", "ollama"])
    a5.STATE["web"] = True
    refused("web engine refuses /model", lambda: run("/model gpt-4o-mini"), "sidebar")
    a5.STATE["web"] = False
    import app
    check("app refuses /model", app.command_allowed("/model gpt-4o-mini")[0], False)
except Exception as error:                                    # an unexpected crash counts as a failure
    import traceback
    traceback.print_exc()
    fails += 1
    print(f"FAIL unexpected error: {type(error).__name__}: {error}")
finally:
    (om.registry_size, model_catalog.detect_hardware, model_policy.openai_model_ids, model_policy.settings,
     a5.read_input) = real
    a5.STATE.clear()
    a5.STATE.update(saved_state)
    server.shutdown()

print(f"FAILURES: {fails}")
sys.exit(1 if fails else 0)
