"""
tests/test_cloud_providers.py

Tests for the extra AI providers - Anthropic Claude, Google Gemini, Groq and OpenRouter - and the refreshed model
catalogue (toolbox/ai_provider.py, toolbox/model_catalog.py, toolbox/model_policy.py, webui/models.py,
assistant_5.guess_provider), with stand-in servers - no network, no real keys:
  - placeholders: a provider joins the chain only when its key is set (GOOGLE_API_KEY works for Gemini too);
    PROVIDER_ORDER can name them; unknown names are refused; they get the cloud context sizes
  - the key check spends no tokens: Anthropic's model list, OpenRouter's key page, models.list() for Gemini and
    Groq ("models/" prefix removed); a refused key (401) marks the provider unavailable with a clear reason; the
    default model comes from the catalogue (or ANTHROPIC_MODEL / GEMINI_MODEL ...)
  - the catalogue: Claude prices and tiers, free Gemini / Groq / OpenRouter models, picker rows (non-chat models
    such as embeddings and TTS left out), labels, cost estimates, premium rules; qwen4 is known and too big for a
    small computer
  - local-model settings are never sent to cloud providers (Groq's qwen model gets none)
  - a question answered through a Gemini stand-in, with its usage counted
  - who may pick what (model_policy), and /model names (guess_provider)
  - the page (Streamlit AppTest): the picker shows a cloud provider only when its key check passed; its models are
    listed; Admin → Models lists all four, placeholders included

How to run (from any folder):  python tests/test_cloud_providers.py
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

import io
import logging
import os
import shutil
import sys
import tempfile
import urllib.error
from pathlib import Path
from types import SimpleNamespace as NS

DB_FOLDER = tempfile.mkdtemp(prefix="assistant5_cloud_test_")
os.environ["DATABASE_URL"] = f"sqlite:///{(Path(DB_FOLDER) / 'cloud.db').as_posix()}"
os.environ["MAIL_OUTBOX_ONLY"] = "1"
sys.path.insert(0, PROJECT_ROOT)
os.chdir(PROJECT_ROOT)
logging.getLogger("streamlit").setLevel(logging.ERROR)

from toolbox import ToolboxError, ai_provider as ap, auth, database, model_catalog as mc, model_policy

fails = 0
APP_FILE = str(Path(PROJECT_ROOT) / "app.py")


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


class StandIn:
    """
    A stand-in OpenAI-compatible client: lists models and answers chat requests.

    Inputs (constructor):
        ids (list[str]): The model ids models.list() returns.

    Output:
        An object with .models.list(), .chat.completions.create(...) and .calls.
    """

    def __init__(self, ids=()):
        """Set up the stand-in. Inputs: ids. Returns: None."""
        self.ids, self.calls = list(ids), []
        self.models = NS(list=lambda: NS(data=[NS(id=i) for i in self.ids]))
        self.chat = NS(completions=NS(create=self.create))

    def create(self, model=None, messages=None, **options):
        """
        Answer one chat request.

        Inputs:
            model (str | None): The model.
            messages (list):    The messages.
            **options:          Recorded.

        Returns:
            object: A chat-completion-like response with usage.
        """
        self.calls.append(dict(options, model=model))
        return NS(choices=[NS(message=NS(content="Hello from the stand-in", tool_calls=None))], model=model,
                  usage=NS(prompt_tokens=12, completion_tokens=3, total_tokens=15))


def provider(name, client, model=""):
    """
    A cloud provider using a stand-in client.

    Inputs:
        name (str):       A CLOUD_SETTINGS key.
        client (StandIn): The client.
        model (str):      The model ("" = chosen by the check).

    Returns:
        ai_provider.Provider: The provider.
    """
    return ap.Provider(name, ap.CLOUD_SETTINGS[name]["url"], f"{name}-test-key-not-real", model, client=client)


try:
    # ---------------- placeholders ----------------
    check("no keys: no cloud providers", [p.name for p in ap.load_providers({"OPENAI_API_KEY": "sk-test-not-real-1"})],
          ["openai"])
    providers = ap.load_providers({"OPENAI_API_KEY": "sk-test-not-real-1", "GOOGLE_API_KEY": "g", "GROQ_API_KEY": "q",
                                   "ANTHROPIC_API_KEY": "a", "OPENROUTER_API_KEY": "o", "PROVIDER_ORDER": "openai",
                                   "GROQ_MODEL": "openai/gpt-oss-20b"})
    check("keys add providers (after PROVIDER_ORDER)", [p.name for p in providers],
          ["openai", "anthropic", "gemini", "groq", "openrouter"])
    by_name = {p.name: p for p in providers}
    check("cloud context sizes", (by_name["gemini"].cloud, by_name["gemini"].context_chars), (True, 6000))
    check("model setting kept", by_name["groq"].model, "openai/gpt-oss-20b")
    check("labels", by_name["anthropic"].label.split(" ")[0], "Claude")
    ordered = ap.load_providers({"GEMINI_API_KEY": "g", "OPENAI_API_KEY": "sk-test-not-real-1",
                                 "PROVIDER_ORDER": "gemini,openai"})
    check("PROVIDER_ORDER can name them", [p.name for p in ordered], ["gemini", "openai"])
    try:
        ap.load_providers({"PROVIDER_ORDER": "openai,klingon"})
        check("unknown name refused", "no error", "ToolboxError")
    except ToolboxError as error:
        check("unknown name refused", "gemini" in str(error), True)

    # ---------------- key checks (no tokens) ----------------
    calls = []
    real_http = ap._http_json

    def fake_http(url, headers, timeout):
        """
        A stand-in for the free key and model pages.

        Inputs:
            url (str): The address. headers (dict): The headers. timeout (float): Ignored.

        Returns:
            dict: The page.

        Raises:
            urllib.error.HTTPError: 401 for the key "bad".
        """
        calls.append((url, sorted(headers)))
        if any(value in ("bad", "Bearer bad") for value in headers.values()):
            raise urllib.error.HTTPError(url, 401, "Unauthorized", None, None)
        if "anthropic" in url:
            return {"data": [{"id": "claude-sonnet-5-5"}, {"id": "claude-haiku-5-5"}]}
        if url.endswith("/key"):
            return {"data": {"label": "test"}}
        return {"data": [{"id": "meta/llama:free"}, {"id": "paid/model"}, {"id": "z/free-one:free"}]}

    ap._http_json = fake_http
    try:
        claude = ap.Provider("anthropic", ap.CLOUD_SETTINGS["anthropic"]["url"], "good", "")
        status = ap.check_provider(claude)
        check("Claude key checked with the model list", (status["available"], claude.model, status["models_seen"],
                                                         calls[0][1]), (True, "claude-haiku-5-5", 2,
                                                                        ["anthropic-version", "x-api-key"]))
        router = ap.Provider("openrouter", ap.CLOUD_SETTINGS["openrouter"]["url"], "good", "")
        status = ap.check_provider(router)
        check("OpenRouter: key page, then a free model", (status["available"], router.model,
                                                          [u for u, _ in calls[-2:]][0].endswith("/key")),
              (True, "meta/llama:free", True))
        wrong = ap.Provider("anthropic", ap.CLOUD_SETTINGS["anthropic"]["url"], "bad", "")
        status = ap.check_provider(wrong)
        check("a refused key", (status["available"], "refused" in status["reason"], wrong.cooldown_until > 0),
              (False, True, True))
    finally:
        ap._http_json = real_http
    gemini = provider("gemini", StandIn(["models/gemini-flash-latest", "models/text-embedding-004",
                                         "models/gemini-flash-lite-latest"]))
    status = ap.check_provider(gemini)
    check("Gemini: models.list, prefix removed, free default", (status["available"], gemini.model, gemini.model_ids[0]),
          (True, "gemini-flash-lite-latest", "gemini-flash-latest"))
    asked = provider("gemini", StandIn(["models/gemini-flash-latest"]), model="gemini-flash-latest")
    check("GEMINI_MODEL respected", (ap.check_provider(asked)["model"]), "gemini-flash-latest")
    groq = provider("groq", StandIn(["llama-3.3-70b-versatile", "whisper-large-v3"]))
    check("Groq default", ap.check_provider(groq)["model"], "llama-3.3-70b-versatile")

    # ---------------- the catalogue ----------------
    check("Claude default", mc.choose_cloud_model("anthropic"), "claude-haiku-5-5")
    check("Claude prices", (mc.cloud_info("anthropic", "claude-sonnet-5-5")["input"],
                            mc.estimate_cost("claude-sonnet-5-5", 1_000_000, 100_000, "anthropic")), (2.0, 3.0))
    check("free tiers cost nothing", (mc.estimate_cost("gemini-flash-latest", 5000, 500, "gemini"),
                                      mc.estimate_cost("llama-3.3-70b-versatile", 5000, 500, "groq")), (0.0, 0.0))
    check("unknown price", mc.estimate_cost("gemini-pro-latest", 10, 10, "gemini"), None)
    rows = mc.cloud_choices("gemini", ["gemini-flash-latest", "gemini-2.5-flash-preview-tts", "text-embedding-004",
                                       "gemma-4-27b-it"])
    check("non-chat models left out", [r["name"] for r in rows], ["gemini-flash-latest", "gemma-4-27b-it"])
    check("OpenRouter lists free models", [r["name"] for r in mc.cloud_choices("openrouter", ["a/b", "c/d:free"])],
          ["c/d:free"])
    check("premium rules", (mc.is_premium("claude-opus-5-5", "anthropic"), mc.is_premium("claude-haiku-5-5", "anthropic"),
                            mc.is_premium("c/d:free", "openrouter"), mc.is_premium("unknown/x", "openrouter")),
          (True, False, False, True))
    check("labels", (mc.label("gemini", "gemini-flash-latest").endswith("free tier"),
                     "per answer" in mc.label("anthropic", "claude-haiku-5-5")), (True, True))
    check("qwen4 known", (mc.ollama_info("qwen4")["size_gb"], "vision" in mc.ollama_info("qwen4")["caps"]), (37.0, True))
    check("qwen4 too big for a small computer", mc.fit("qwen4", {"vram_gb": 4, "ram_gb": 16}), "too_big")

    # ---------------- settings sent ----------------
    groq.model = "qwen/qwen3-32b"
    check("no local-model settings for a cloud provider", "reasoning_effort" in ap.request_settings(groq, {}), False)
    local = ap.Provider("ollama", "http://localhost:11434/v1", "ollama", "qwen3.5:4b")
    check("local thinking switch still sent to Ollama", ap.request_settings(local, {}).get("reasoning_effort"), "none")

    # ---------------- answering through a cloud provider ----------------
    client = StandIn(["models/gemini-flash-latest"])
    chain = ap.ProviderChain([provider("gemini", client, "gemini-flash-latest")], max_session_tokens=50_000)
    with ap.capture_usage() as usage:
        reply = chain.chat.completions.create(model=None, messages=[{"role": "user", "content": "hi"}])
    check("answered by Gemini", (reply.choices[0].message.content, usage["providers"], usage["total_tokens"],
                                 getattr(reply, "provider_label", "")),
          ("Hello from the stand-in", ["gemini"], 15, "Gemini gemini-flash-latest"))

    # ---------------- who may pick what; /model names ----------------
    policy = dict(model_policy.settings(), allow_premium=False)
    check("users: cheap yes, premium no", (model_policy.may_use({"role": "user"}, "anthropic", "claude-haiku-5-5", policy)[0],
                                           model_policy.may_use({"role": "user"}, "anthropic", "claude-opus-5-5", policy)[0]),
          (True, False))
    check("admins may use premium", model_policy.may_use({"role": "admin"}, "anthropic", "claude-opus-5-5", policy)[0],
          True)
    import assistant_5 as a5
    check("/model names", [a5.guess_provider(n) for n in ("claude-haiku-5-5", "gemini-flash-latest", "x/y:free",
                                                          "llama-3.3-70b-versatile", "gpt-6-luna", "qwen3:4b")],
          ["anthropic", "gemini", "openrouter", "groq", "openai", "ollama"])

    # ---------------- the page ----------------
    from streamlit.testing.v1 import AppTest
    admin = auth.public_user(database.create_user("cloud-admin@example.com", role="admin", is_verified=True))
    openai_provider = ap.Provider("openai", "https://api.openai.com/v1", "sk-test-not-real-1234567890", "gpt-6-luna",
                                  client=StandIn(["gpt-6-luna"]))
    openai_provider.status = {"available": True, "reason": "ready"}
    ready = provider("gemini", StandIn(), "gemini-flash-latest")
    ready.status, ready.model_ids = {"available": True, "reason": "ready"}, ["gemini-flash-latest", "gemini-flash-lite-latest"]
    refused = provider("groq", StandIn(), "llama-3.3-70b-versatile")
    refused.status = {"available": False, "reason": "the API key was refused"}
    app = AppTest.from_file(APP_FILE, default_timeout=120)
    app.session_state["_test_chain"] = ap.ProviderChain([openai_provider, ready, refused], max_session_tokens=50_000)
    app.session_state["user"] = admin
    app.run()
    check("page runs", [str(e.value)[:200] for e in app.exception], [])
    check("picker: Gemini (valid key) yes, Groq (refused key) no",
          app.segmented_control(key="pick_provider").options, ["Automatic", "OpenAI", "Gemini"])
    app.segmented_control(key="pick_provider").set_value("gemini").run()
    check("no error after picking Gemini", ([str(w.value)[:120] for w in app.sidebar.warning],
                                            [str(e.value)[:200] for e in app.exception]), ([], []))
    check("Gemini models are the account's", sorted(o.split(" · ")[0] for o in app.selectbox(key="pick_gemini_model").options),
          ["gemini-flash-latest", "gemini-flash-lite-latest"])
    check("switched to Gemini", app.session_state["_test_chain"].forced, "gemini")
    app.switch_page("app_pages/admin.py").run()
    table = next((df for df in app.dataframe if "provider" in df.value.columns and "status" in df.value.columns), None)
    check("Admin lists all four", list(table.value["provider"]) if table is not None else None,
          ["Claude", "Gemini", "Groq", "OpenRouter"])
    statuses = list(table.value["status"]) if table is not None else []
    check("placeholders and states", (statuses[0].startswith("placeholder"), statuses[1][:1] in ("✅", "k"),
                                      statuses[2].startswith("⚠")) if statuses else None, (True, True, True))
except Exception as error:                                    # an unexpected crash counts as a failure
    import traceback
    traceback.print_exc()
    fails += 1
    print(f"FAIL unexpected error: {type(error).__name__}: {error}")
finally:
    try:
        for cached in list(database._engines.values()):
            cached.dispose()
        database.reset_engines()
    except Exception:
        pass
    shutil.rmtree(DB_FOLDER, ignore_errors=True)

print(f"FAILURES: {fails}")
sys.exit(1 if fails else 0)
