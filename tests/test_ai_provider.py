"""Phase 1 tests: toolbox/ai_provider.py with fake clients and the real openai exception classes (no network).

How to run (from any folder):  python tests/test_ai_provider.py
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

import sys
import time
from types import SimpleNamespace as NS

import httpx2 as httpx
import openai

sys.path.insert(0, PROJECT_ROOT)
from toolbox import ai_provider as ap, ToolboxError

fails = 0
FAKE_KEY = "sk-" + "proj-" + "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789abcdefghij"   # fake; built in parts so secret scanners do not flag it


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


def raises(label, f, kind=ToolboxError, contains=None):
    """
    Check that calling f raises the expected error (and, optionally, that its message contains some text).

    Inputs:
        label (str) name of the check, printed if it fails
        f (callable) a function that is expected to raise an error
        kind (type) the exception type that is expected
        contains (str | None) text the error message must contain

    Returns:
        The error (or its message) when it was raised as expected; None otherwise (a failure is counted).
    """
    global fails
    try:
        f()
    except kind as e:
        if contains and contains.lower() not in str(e).lower():
            fails += 1
            print("FAIL", label, "message lacks", repr(contains), "->", e)
        return e
    except Exception as e:
        fails += 1
        print("FAIL", label, "wrong error", type(e).__name__, e)
        return None
    fails += 1
    print("FAIL", label, "no error")


REQUEST = httpx.Request("POST", "https://api.openai.com/v1/chat/completions")


def status_error(cls, code, message):
    """
    Create a real openai HTTP error object with a status code.

    Inputs:
        cls (type) the openai error class to create
        code (int) HTTP status code
        message (str) error message

    Returns:
        Exception: the error object.
    """
    return cls(message, response=httpx.Response(code, request=REQUEST), body=None)


ERRORS = {
    "auth": status_error(openai.AuthenticationError, 401, f"Incorrect API key provided: {FAKE_KEY}"),
    "permission": status_error(openai.PermissionDeniedError, 403, "no access"),
    "quota": status_error(openai.RateLimitError, 429, "You exceeded your current quota, check billing"),
    "rate": status_error(openai.RateLimitError, 429, "Rate limit reached"),
    "notfound": status_error(openai.NotFoundError, 404, "model not found"),
    "server": status_error(openai.InternalServerError, 500, "oops"),
    "connection": openai.APIConnectionError(request=REQUEST),
    "timeout": openai.APITimeoutError(request=REQUEST),
    "bad": status_error(openai.BadRequestError, 400, "invalid 'messages'"),
}


class FakeClient:
    """
    A stand-in for an AI client: plays back scripted replies and records every request.

    Inputs (constructor):
        script (list) scripted replies in order: text, (text, [(tool, args)]) for tool calls, or an exception to raise
        models (iterable[str] | None) model ids that models.list() should report

    Output:
        An object used in place of the real one in the tests.
    """

    def __init__(self, script, models=("gpt-4o-mini", "gpt-4.1-mini", "whisper-1")):
        """
        Store the script and set up the attributes the code under test expects.

        Inputs:
            script (list) scripted replies in order: text, (text, [(tool, args)]) for tool calls, or an exception to raise
            models (iterable[str] | None) model ids that models.list() should report

        Returns:
            None.
        """
        self.script, self.calls, self.models_ids = list(script), [], list(models)
        self.chat = NS(completions=NS(create=self.create))
        self.models = NS(list=self.list_models)

    def list_models(self):
        """
        Return the fake model list, or raise a scripted error first if one is queued.

        Inputs:
            None.

        Returns:
            object: with .data, a list of objects with .id
        """
        step = self.script.pop(0) if self.script and isinstance(self.script[0], Exception) else None
        if step:
            raise step
        return NS(data=[NS(id=i) for i in self.models_ids])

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
        self.calls.append({"model": model, "options": options})
        step = self.script.pop(0)
        if isinstance(step, Exception):
            raise step
        return NS(choices=[NS(message=NS(content=step, tool_calls=None))],
                  usage=NS(prompt_tokens=100, completion_tokens=20, total_tokens=120))


def provider(name, script, model="m", url=None, models=None):
    """
    Build an ai_provider.Provider that uses a FakeClient instead of the network.

    Inputs:
        name (str) provider name, e.g. 'openai' or 'ollama'
        script (list) scripted replies in order: text, (text, [(tool, args)]) for tool calls, or an exception to raise
        model (str) model name
        url (str | None) server URL (default depends on the provider)
        models (iterable[str] | None) model ids that models.list() should report

    Returns:
        Provider: the provider.
    """
    url = url or ("https://api.openai.com/v1" if name == "openai" else "http://localhost:11434/v1")
    client = FakeClient(script, models) if models is not None else FakeClient(script)
    return ap.Provider(name, url, FAKE_KEY if name == "openai" else "ollama", model, client=client)


# ---------------- masking ----------------
check("mask key pattern", ap.mask_secrets(f"bad key {FAKE_KEY} here"), "bad key sk-proj-…(hidden) here")
check("mask exact secret", ap.mask_secrets("token abcdefghijkl", ["abcdefghijkl"]), "token …(hidden key)")
p = provider("openai", [])
check("repr hides key", FAKE_KEY in repr(p) or FAKE_KEY in p.label, False)
check("cloud detection", (p.cloud, provider("ollama", []).cloud), (True, False))

# ---------------- classification ----------------
expected = {"auth": True, "permission": True, "quota": True, "rate": True, "notfound": True, "server": True,
            "connection": True, "timeout": True, "bad": False}
for key, should_switch in expected.items():
    switch, reason = ap.classify_error(ERRORS[key], [FAKE_KEY])
    check(f"classify {key}", switch, should_switch)
    check(f"no key in reason {key}", FAKE_KEY in reason, False)
check("quota wording", "quota" in ap.classify_error(ERRORS["quota"])[1], True)
check("rate wording", "rate limit" in ap.classify_error(ERRORS["rate"])[1], True)

# ---------------- model choice ----------------
# cheapest capable first (model_catalog.OPENAI_ORDER); gpt-6-luna leads when the account has it
check("choose cheapest available", ap.choose_openai_model(["gpt-4o", "gpt-4o-mini", "gpt-4.1-mini"]), "gpt-4o-mini")
check("choose fallback", ap.choose_openai_model(["gpt-4o", "gpt-4o-mini"]), "gpt-4o-mini")
check("choose preferred", ap.choose_openai_model(["gpt-4o", "gpt-4o-mini"], "gpt-4o"), "gpt-4o")
check("preferred missing", ap.choose_openai_model(["gpt-4o-mini"], "gpt-9"), None)
check("none available", ap.choose_openai_model(["dall-e-3"]), None)

# ---------------- load_providers ----------------
env = {"OPENAI_API_KEY": FAKE_KEY, "BASE_URL": "http://localhost:11434/v1", "API_KEY": "ollama", "MODEL": "qwen3:4b"}
providers = ap.load_providers(env)
check("load order", [x.name for x in providers], ["openai", "ollama"])
check("openai defaults", (providers[0].base_url, providers[0].model, providers[0].timeout, providers[0].context_chars),
      ("https://api.openai.com/v1", "", 120.0, 6000))
check("ollama defaults", (providers[1].model, providers[1].timeout, providers[1].history_chars), ("qwen3:4b", 600.0, 9000))
check("order override", [x.name for x in ap.load_providers(dict(env, PROVIDER_ORDER="ollama,openai"))], ["ollama", "openai"])
check("no openai key", [x.name for x in ap.load_providers({k: v for k, v in env.items() if k != "OPENAI_API_KEY"})],
      ["ollama"])
raises("bad order", lambda: ap.load_providers(dict(env, PROVIDER_ORDER="openai,klingon")), contains="unknown")
check("empty env", ap.load_providers({}), [])
raises("no providers", lambda: ap.ProviderChain([]), contains="No AI provider")

# ---------------- check_provider ----------------
p = provider("openai", [], model="")
status = ap.check_provider(p)
check("check chooses model", (status["available"], p.model, status["models_seen"]), (True, "gpt-4o-mini", 3))
p = provider("openai", [ERRORS["auth"]], model="")
status = ap.check_provider(p)
check("check invalid key", (status["available"], "invalid" in status["reason"], FAKE_KEY in status["reason"]),
      (False, True, False))
check("failed check cools down", p.cooldown_until > time.time(), True)
p = provider("openai", [], model="", models=["dall-e-3"])
check("check no cheap model", "OPENAI_MODEL" in ap.check_provider(p)["reason"], True)
p = provider("openai", [], model="gpt-4o", models=["gpt-4o-mini"])
check("check wanted model missing", "cannot use the model" in ap.check_provider(p)["reason"], True)

# ---------------- chain: success, failover, stickiness ----------------
notes = []
openai_p = provider("openai", ["hello from openai"])
ollama_p = provider("ollama", ["hello from ollama"])
chain = ap.ProviderChain([openai_p, ollama_p], notify=notes.append)
r = chain.chat.completions.create(model="ignored", messages=[{"role": "user", "content": "hi"}], tools=[])
check("first provider answers", (r.choices[0].message.content, r.provider_label), ("hello from openai", "OpenAI m"))
check("model per provider, empty tools dropped", openai_p.client().calls[0], {"model": "m", "options": {}})
for key in ["auth", "quota", "connection", "timeout", "server", "notfound"]:
    o = provider("openai", [ERRORS[key]])
    l = provider("ollama", ["local answer"])
    notes = []
    chain = ap.ProviderChain([o, l], notify=notes.append)
    r = chain.complete([{"role": "user", "content": "hi"}])
    check(f"failover on {key}", (r.choices[0].message.content, chain.last_provider.name), ("local answer", "ollama"))
    check(f"notice on {key}", len(notes) == 1 and notes[0].startswith("⚠ OpenAI m unavailable") and
          "using Ollama m" in notes[0] and FAKE_KEY not in notes[0], True)
o = provider("openai", [ERRORS["connection"], "back again"])
l = provider("ollama", ["local 1", "local 2"])
chain = ap.ProviderChain([o, l], sticky_seconds=600)
chain.complete([])
check("sticky: skips failed provider", (chain.complete([]).choices[0].message.content, len(o.client().calls)), ("local 2", 1))
o.cooldown_until = time.time() - 1
check("retried after cooldown", chain.complete([]).choices[0].message.content, "back again")
o = provider("openai", [ERRORS["bad"]])
chain = ap.ProviderChain([o, provider("ollama", ["x"])])
raises("bad request not hidden", lambda: chain.complete([]), kind=openai.BadRequestError)
o = provider("openai", [ERRORS["auth"]])
l = provider("ollama", [ERRORS["connection"]])
chain = ap.ProviderChain([o, l], notify=lambda t: None)
raises("all fail -> last error", lambda: chain.complete([]), kind=openai.APIConnectionError)

# JSON mode refused -> repeated without it on the same provider
o = provider("openai", [status_error(openai.BadRequestError, 400, "response_format not supported"), '{"a": 1}'])
chain = ap.ProviderChain([o])
r = chain.complete([], response_format={"type": "json_object"})
check("json mode fallback", (r.choices[0].message.content, "response_format" in o.client().calls[1]["options"]),
      ('{"a": 1}', False))

# ---------------- usage and spending guard ----------------
notes = []
o = provider("openai", ["a", "b", "c"])
l = provider("ollama", ["local"])
chain = ap.ProviderChain([o, l], max_session_tokens=240, notify=notes.append)
chain.complete([])
chain.complete([])
check("usage counted", chain.usage()["openai"]["total_tokens"], 240)
check("guard notice", any("limit of 240 tokens" in n for n in notes), True)
check("guard switches to local", chain.complete([]).choices[0].message.content, "local")
check("local not limited", "limit" in chain.usage()["ollama"], False)

# ---------------- force and describe ----------------
o = provider("openai", ["cloud"])
l = provider("ollama", ["local"])
chain = ap.ProviderChain([o, l])
check("force local", "Only Ollama" in chain.force("ollama"), True)
check("forced goes local", chain.complete([]).choices[0].message.content, "local")
check("auto again", chain.force("auto").startswith("Automatic"), True)
check("auto goes cloud", chain.complete([]).choices[0].message.content, "cloud")
raises("force unknown", lambda: chain.force("gemini"), contains="No provider")
o.status = {"available": True}
l.status = {"available": False, "reason": "model not installed"}
check("describe", chain.describe(), "OpenAI m ✓  (fallback: Ollama m ✗ model not installed)")
check("active", chain.active().name, "openai")
print("FAILURES:", fails)
