"""Phase 3 tests: the provider chain inside assistant_5 (fake providers; no network).

How to run (from any folder):  python tests/test_chain_chat.py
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

import httpx2
import openai

ROOT = PROJECT_ROOT
sys.path.insert(0, ROOT)
os.chdir(ROOT)
with contextlib.redirect_stdout(io.StringIO()):
    import assistant_5 as a5
from toolbox import ai_provider as ap
from sample_files import use_sample_input_folder   # fictional payslip; never real files
SAMPLE_FOLDER, PAYSLIP = use_sample_input_folder()

fails = 0
KEY = "sk-" + "proj-" + "TESTKEYTESTKEYTESTKEYTESTKEY1234567890"   # fake; built in parts for secret scanners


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

    def create(self, model, messages, **options):
        """
        Return the next scripted reply as a chat response (or raise the scripted error); record the request.

        Inputs:
            model (str) model name
            messages (list[dict]) chat messages
            **options (dict) other request options, e.g. response_format

        Returns:
            object: shaped like an OpenAI chat completion (.choices[0].message, .usage).
        """
        self.requests.append({"model": model, "messages": json.loads(json.dumps(messages)),
                              "tools": [t["function"]["name"] for t in options.get("tools") or []], "options": options})
        step = self.script.pop(0)
        if isinstance(step, Exception):
            raise step
        return NS(choices=[NS(message=NS(content=step, tool_calls=None))],
                  usage=NS(prompt_tokens=50, completion_tokens=10, total_tokens=60))


def make_chain(openai_script, ollama_script, notes):
    """
    Build a provider chain from a fake OpenAI provider and a fake Ollama provider.

    Inputs:
        openai_script (list) scripted replies/errors for the fake OpenAI provider
        ollama_script (list) scripted replies/errors for the fake Ollama provider
        notes (list) collects notices from the chain

    Returns:
        tuple: (chain, cloud provider, local provider)
    """
    cloud = ap.Provider("openai", "https://api.openai.com/v1", KEY, "gpt-4.1-mini", client=FakeClient(openai_script))
    local = ap.Provider("ollama", "http://localhost:11434/v1", "ollama", "qwen3:4b", client=FakeClient(ollama_script))
    chain = ap.ProviderChain([cloud, local], notify=lambda t: print(f"   [{t}]"))
    return chain, cloud, local


def session(chain, inputs):
    """
    Run a scripted chat session: feed the typed inputs one by one and capture everything printed.

    Inputs:
        chain (ProviderChain) the provider chain to chat through
        inputs (list[str]) what the user types, one item per prompt

    Returns:
        The captured output text (and, where the test needs to inspect requests, the fake client).
    """
    feed = iter(inputs)
    real = builtins.input
    builtins.input = lambda prompt="": (print(prompt, end=""), next(feed))[1]
    os.environ["AI_WELCOME"] = "off"
    a5.STATE.update(chain=chain, memory=True, last_groups=[], files_pointed=False, learn_mode="ask")
    a5.STATE["redact"], a5.STATE["redact_setting"] = a5.redaction_for_providers(chain.providers)
    out = io.StringIO()
    try:
        with contextlib.redirect_stdout(out):
            a5.chat_loop(chain, "ignored", "servers", "a helpful assistant")
    finally:
        builtins.input = real
    return out.getvalue()


REQ = httpx2.Request("POST", "https://api.openai.com/v1/chat/completions")
try:
    # 1. OpenAI answers: no "via" label, cloud sizes, masking on
    chain, cloud, local = make_chain(["Net pay is ₹104,589 (payslip, page 1)."], [], [])
    out = session(chain, ["What is the net pay in my payslip?", "quit"])
    check("openai answered", ("Net pay is ₹104,589" in out, "[via" in out), (True, False))
    check("cloud sizes", (a5.STATE["context_chars"], a5.STATE["history_chars"]), (6000, 30000))
    sent = cloud.client().requests[0]["messages"][-1]["content"]
    check("masking on for cloud", ("[hidden PAN]" in sent, "50000" in sent), (True, True))
    check("model chosen by provider", cloud.client().requests[0]["model"], "gpt-4.1-mini")

    # 2. OpenAI fails (connection) -> Ollama answers, notice + label, local sizes for the next turn
    chain, cloud, local = make_chain([openai.APIConnectionError(request=REQ)], ["Hello from qwen.", "Again qwen."], [])
    out = session(chain, ["Tell me a joke", "Another one", "quit"])
    check("switch notice", "⚠ OpenAI gpt-4.1-mini unavailable (it cannot be reached" in out and
          "→ using Ollama qwen3:4b" in out, True)
    check("via label", out.count("[via Ollama qwen3:4b]"), 2)
    check("sticky: OpenAI asked once", len(cloud.client().requests), 1)
    check("local sizes after switch", (a5.STATE["context_chars"], a5.STATE["history_chars"]), (2500, 9000))

    # 3. invalid key -> fallback, key never printed
    err = openai.AuthenticationError(f"Incorrect API key provided: {KEY}",
                                     response=httpx2.Response(401, request=REQ), body=None)
    chain, cloud, local = make_chain([err], ["Local answer."], [])
    out = session(chain, ["Hi there", "quit"])
    check("invalid key fallback", ("the API key is invalid" in out, "Local answer." in out, KEY in out), (True, True, False))

    # 4. both fail -> clear error, chat continues
    chain, cloud, local = make_chain([openai.APIConnectionError(request=REQ)], [openai.APIConnectionError(request=REQ)], [])
    out = session(chain, ["Hi", "/pin 4", "quit"])
    check("both fail reported", ("Could not connect" in out, "PIN" in out), (True, True))

    # 5. /learn goes through the chain with JSON mode
    spec = {"name": "count_vowels", "description": "Count the vowels (a, e, i, o, u) in a word or text.",
            "parameters": {"type": "object", "properties": {"text": {"type": "string", "description": "the word"}},
                           "required": ["text"]},
            "examples": [{"inputs": {"text": "encyclopedia"}, "expected": 5}, {"inputs": {"text": "sky"}, "expected": 0}]}
    code = ("```python\ndef run(text):\n    if not isinstance(text, str):\n        raise ValueError('text must be text')\n"
            "    return {'result': sum(1 for ch in text.lower() if ch in 'aeiou')}\n```")
    import tempfile, shutil
    from pathlib import Path
    from toolbox import tool_learning as tl
    tmp = Path(tempfile.mkdtemp())
    tl.LEARNED_FOLDER, tl.REGISTRY_FILE = tmp, tmp / "registry.json"
    try:
        chain, cloud, local = make_chain(["It has 5 vowels.", json.dumps(spec), code], [], [])
        out = session(chain, ["How many vowels are in the word encyclopedia?", "/learn", "y", "quit"])
        check("learned via chain", ("🧠 Saved 'count_vowels'" in out, [t["name"] for t in tl.list_tools()]),
              (True, ["count_vowels"]))
        check("json mode sent to provider", cloud.client().requests[1]["options"].get("response_format"),
              {"type": "json_object"})
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    # 6. commands
    chain, cloud, local = make_chain(["a"], ["b"], [])
    a5.STATE["chain"] = chain
    chain.complete([])
    out = a5.handle_command("/usage")
    check("/usage", ("OpenAI gpt-4.1-mini" in out and "60 total" in out and "limit 300,000" in out), True)
    out = a5.handle_command("/provider ollama")
    check("/provider force", ("Only Ollama qwen3:4b" in out, "Next answer from: Ollama qwen3:4b" in out), (True, True))
    check("forced sizes", a5.STATE["context_chars"], 2500)
    out = a5.handle_command("/provider auto")
    check("/provider auto", ("Automatic" in out, "Next answer from: OpenAI" in out), (True, True))
    check("/provider shows privacy", "Privacy masking" in out, True)

    # 7. privacy rules for chains
    cloud_p = ap.Provider("openai", "https://api.openai.com/v1", KEY, "m")
    local_p = ap.Provider("ollama", "http://localhost:11434/v1", "ollama", "m")
    os.environ.pop("REDACT_IDENTIFIERS", None)
    check("auto: cloud in chain -> on", a5.redaction_for_providers([cloud_p, local_p]), (True, "auto"))
    check("auto: local only -> off", a5.redaction_for_providers([local_p]), (False, "auto"))
    os.environ["REDACT_IDENTIFIERS"] = "off"
    check("forced off", a5.redaction_for_providers([cloud_p]), (False, "off"))
    os.environ.pop("REDACT_IDENTIFIERS")
    a5.STATE["chain"] = ap.ProviderChain([cloud_p, local_p])
    check("/privacy auto with chain", "ON" in a5.handle_command("/privacy auto"), True)

    # 8. banner line
    banner = io.StringIO()
    with contextlib.redirect_stdout(banner):
        a5.print_tools()
    check("banner shows AI", "🤖 AI             OpenAI m" in banner.getvalue(), True)
finally:
    a5.STATE.pop("chain", None)
print("FAILURES:", fails)
