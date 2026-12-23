"""
toolbox/ai_provider.py

Connects an assistant to AI models through a CHAIN of providers: OpenAI
first (fast, capable, large context), and a local Ollama model as the
fallback when OpenAI cannot be used (no internet, invalid key, quota or
billing problem, rate limit, server error or timeout).

More cloud providers join the chain when their API key is set (placeholders until then - nothing about them
is shown without a key): Anthropic Claude (ANTHROPIC_API_KEY), Google Gemini (GEMINI_API_KEY or
GOOGLE_API_KEY), Groq (GROQ_API_KEY) and OpenRouter (OPENROUTER_API_KEY), all through their OpenAI-compatible
addresses. Each key is checked at start-up without spending tokens (a model listing; OpenRouter's key page),
and a provider whose key is wrong is left out of the model picker. ANTHROPIC_MODEL, GEMINI_MODEL, GROQ_MODEL
and OPENROUTER_MODEL choose their model (default: the catalogue's recommendation, toolbox/model_catalog.py).

Designed to be called by other scripts (assistant_5.py): functions return
results and never print; messages for the user go to an optional
notify(text) callback.

What this file provides:
    Provider                  - one AI server + model (OpenAI, Ollama or any
                                OpenAI-compatible server); the API key is kept
                                private and never shown.
    load_providers(env=None)  - build the providers from the environment (.env):
                                OPENAI_API_KEY, OPENAI_MODEL, OPENAI_BASE_URL and
                                BASE_URL, API_KEY, MODEL (Ollama), in PROVIDER_ORDER.
    check_provider(provider)  - is it reachable, is the key valid, which model?
                                (OpenAI: models.list(), which uses no tokens)
    choose_openai_model(ids)  - the first moderately priced model the account has.
    classify_error(error)     - should a failed request move to the next provider?
    mask_secrets(text)        - hide API keys in any text.
    capture_usage()           - "with capture_usage() as usage:" adds up the tokens (input, output, total), the
                                number of AI calls, the time spent waiting for the AI, the providers and models
                                of every AI call made inside the block - also from worker threads started with
                                toolbox.parallel (they copy the caller's context). The pages use it to save each
                                answer's tokens and latency (database.page_results).
    ProviderChain             - sends requests to the first working provider and
                                switches automatically. It looks like an OpenAI
                                client (chain.chat.completions.create(...)), so
                                existing code works unchanged. Also: usage counting,
                                a spending guard and a manual override.

How each model is called (toolbox/model_catalog.py knows every model in the app's list):
    - Most models: Chat Completions as it is.
    - Luna / Terra / gpt-5.6-sol models: reasoning_effort="none" is added, because OpenAI refuses
      tools together with their default reasoning in Chat Completions.
    - gpt-6.2-sol, gpt-6-astra, gpt-6.3-astra, gpt-5.3-codex, gpt-5.4-pro: tools only work in the newer
      Responses API, so the request is translated (to_responses_request) and the answer is translated
      back (from_responses) into the usual shape - the rest of the program does not notice.
    - Self-repair for models that are not in the catalogue yet: when OpenAI refuses a request with a
      known message ("set reasoning_effort to 'none'", "use /v1/responses", "use max_completion_tokens",
      "temperature is not supported"), the request is fixed, retried once, and the fix is remembered
      for that model (repair_request / LEARNED).
    - chain.set_model("openai", "gpt-6-luna") switches the model while the program runs (each web
      visitor has their own chain, so one person's choice never changes another's).

How switching works:
    - A request goes to the active provider (the first in the order that is not
      "cooling down").
    - If it fails with an "unavailable" error (connection, timeout, invalid key,
      no permission, rate limit or quota, model not found, 5xx server error),
      the SAME request is sent to the next provider and notify() says why.
    - The failed provider cools down for STICKY_SECONDS (no repeated slow
      failures), then is tried again.
    - A "bad request" (a mistake in the request itself) is NOT retried elsewhere:
      it is raised, so problems are never hidden.
    - Spending guard: when a cloud provider has used max_session_tokens tokens in
      this session, it is skipped (with a notice) and the local model is used.

Settings per provider (defaults in PROVIDER_DEFAULTS): timeout, how many
characters of file passages and of conversation memory to send. Cloud
models have far more room than a small local model.

Safety: the API key lives only in the environment (.env). It is never
printed, logged, returned or put in error messages (mask_secrets).
All functions raise ToolboxError with a clear message on invalid input.
"""

import contextlib
import contextvars
import json
import os
import re
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from types import SimpleNamespace

from . import model_catalog, parallel
from .errors import ToolboxError

try:
    import openai
    OPENAI_AVAILABLE = True
except ImportError:                       # pragma: no cover - openai is a project requirement
    openai = None
    OPENAI_AVAILABLE = False

DEFAULT_OPENAI_BASE_URL = "https://api.openai.com/v1"
# Other cloud providers (OpenAI-compatible addresses): name -> key settings, address, model setting
CLOUD_SETTINGS = {
    "anthropic": {"keys": ("ANTHROPIC_API_KEY",), "url": "https://api.anthropic.com/v1/", "model": "ANTHROPIC_MODEL"},
    "gemini": {"keys": ("GEMINI_API_KEY", "GOOGLE_API_KEY"),
               "url": "https://generativelanguage.googleapis.com/v1beta/openai/", "model": "GEMINI_MODEL"},
    "groq": {"keys": ("GROQ_API_KEY",), "url": "https://api.groq.com/openai/v1", "model": "GROQ_MODEL"},
    "openrouter": {"keys": ("OPENROUTER_API_KEY",), "url": "https://openrouter.ai/api/v1", "model": "OPENROUTER_MODEL"},
}
PROVIDER_NAMES = {"openai": "OpenAI", "ollama": "Ollama", "server": "AI server", "anthropic": "Claude",
                  "gemini": "Gemini", "groq": "Groq", "openrouter": "OpenRouter"}
DEFAULT_OLLAMA_BASE_URL = "http://localhost:11434/v1"

# Cheapest capable models first (toolbox/model_catalog.py: official prices; the account's own list decides)
OPENAI_MODEL_PREFERENCE = list(model_catalog.OPENAI_ORDER)
MAX_REPAIRS = 3                           # request fixes tried for one provider before giving up

_USAGE_CAPTURE = contextvars.ContextVar("usage_capture", default=None)    # the open capture_usage() box
_CAPTURE_LOCK = threading.Lock()
STICKY_SECONDS = 600                      # how long a failed provider is skipped
DEFAULT_MAX_SESSION_TOKENS = 300_000      # spending guard for cloud providers
CHECK_TIMEOUT = 10                        # seconds for a start-up health check
LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1", "0.0.0.0", "host.docker.internal"}

PROVIDER_DEFAULTS = {
    "openai": {"timeout": 120, "context_chars": 6000, "history_chars": 30000},
    "ollama": {"timeout": 600, "context_chars": 2500, "history_chars": 9000},
}

_local_slots = {}                          # base_url -> semaphore: requests a local server may run at once
LEARNED = {}                               # (base_url, model) -> {"options": {...}, "drop": set(), "api": str}
_learned_lock = threading.Lock()
_local_slots_lock = threading.Lock()
_KEY_PATTERN = re.compile(r"\b(sk-(?:proj-|svcacct-|admin-)?)[A-Za-z0-9_\-]{8,}")


def mask_secrets(text, secrets=()):
    """
    Hide API keys in a text: known secrets and anything that looks like an OpenAI key.

    Inputs:
        text (str):              Any text (an error message, a description ...).
        secrets (iterable[str]): Exact secret values to hide as well.

    Returns:
        str: The text with keys replaced by "sk-…(hidden)".
    """
    text = "" if text is None else str(text)
    for secret in secrets or ():
        if secret and len(secret) >= 8:
            text = text.replace(secret, "…(hidden key)")
    return _KEY_PATTERN.sub(lambda match: match.group(1) + "…(hidden)", text)


def _is_local(base_url):
    """
    Check whether a server URL points at this computer.

    Inputs:
        base_url (str): The server URL.

    Returns:
        bool: True for localhost-style hosts.
    """
    try:
        return (urllib.parse.urlparse(base_url).hostname or "").lower() in LOCAL_HOSTS
    except ValueError:
        return False


class Provider:
    """
    One AI server and model reached through the OpenAI-compatible API.

    Inputs (constructor):
        name (str):      "openai", "ollama" or another short name.
        base_url (str):  Server URL, e.g. "https://api.openai.com/v1".
        api_key (str):   API key (kept private; never shown).
        model (str):     Model name; "" lets check_provider choose (OpenAI).
        timeout (float | None):       Seconds per request (default from PROVIDER_DEFAULTS).
        context_chars (int | None):   Characters of file passages to send.
        history_chars (int | None):   Characters of conversation memory to send.
        client (object | None):       A ready client (used by tests); normally created on demand.

    Output:
        A provider object with .name, .base_url, .model, .cloud (bool), .label,
        .status (dict from the last check), .client() and the size settings.
    """

    def __init__(self, name, base_url, api_key, model, timeout=None, context_chars=None, history_chars=None,
                 client=None):
        """
        Store the settings (no network access yet).

        Inputs:
            See the class description.

        Returns:
            None.

        Raises:
            ToolboxError: If the name, URL or key is missing.
        """
        if not name or not base_url:
            raise ToolboxError("A provider needs a name and a server URL.")
        if not api_key:
            raise ToolboxError(f"The provider '{name}' needs an API key.")
        cloud_default = PROVIDER_DEFAULTS["openai"] if not _is_local(str(base_url)) else PROVIDER_DEFAULTS["ollama"]
        defaults = PROVIDER_DEFAULTS.get(name, cloud_default)   # Claude, Gemini ... get the cloud sizes
        self.name = name
        # "localhost" makes Windows try IPv6 first, which Ollama does not listen on: about 2 s lost per
        # connection. 127.0.0.1 is the same computer and connects at once.
        self.base_url = base_url.rstrip("/").replace("://localhost:", "://127.0.0.1:")
        self._api_key = api_key
        self.model = (model or "").strip()
        self.cloud = not _is_local(self.base_url)
        self.timeout = float(timeout or defaults["timeout"])
        self.context_chars = int(context_chars or defaults["context_chars"])
        self.history_chars = int(history_chars or defaults["history_chars"])
        self._client = client
        self.status = {"available": None, "reason": "not checked yet"}
        self.model_ids = []                       # the account's models (cloud providers, from the key check)
        self.cooldown_until = 0.0

    @property
    def label(self):
        """
        A short display name, e.g. "OpenAI gpt-4.1-mini" or "Ollama qwen3:4b".

        Inputs:
            None.

        Returns:
            str: The label.
        """
        return f"{PROVIDER_NAMES.get(self.name, self.name)} {self.model or '(model not chosen)'}".strip()

    def secrets(self):
        """
        The secret values this provider holds (for mask_secrets).

        Inputs:
            None.

        Returns:
            tuple[str]: The API key.
        """
        return (self._api_key,)

    def client(self):
        """
        The OpenAI-compatible client for this provider (created on first use; no automatic retries).

        Inputs:
            None.

        Returns:
            object: An openai.OpenAI client (or the test client given to the constructor).

        Raises:
            ToolboxError: If the openai library is missing.
        """
        if self._client is None:
            if not OPENAI_AVAILABLE:
                raise ToolboxError("The openai library is missing: pip install openai")
            self._client = openai.OpenAI(base_url=self.base_url, api_key=self._api_key, timeout=self.timeout,
                                         max_retries=0)
        return self._client

    def __repr__(self):
        """
        A safe description for debugging (never includes the key).

        Inputs:
            None.

        Returns:
            str: E.g. "Provider(openai, https://api.openai.com/v1, gpt-4.1-mini)".
        """
        return f"Provider({self.name}, {self.base_url}, {self.model or '?'})"


def load_providers(env=None):
    """
    Build the providers from environment settings, in PROVIDER_ORDER (default "openai,ollama").

    OpenAI is included only when OPENAI_API_KEY is set. Ollama (or any local
    OpenAI-compatible server) comes from BASE_URL, API_KEY and MODEL. Claude, Gemini, Groq and OpenRouter
    are included only when their key is set (CLOUD_SETTINGS); providers not named in PROVIDER_ORDER come last.

    Inputs:
        env (dict | None): Settings to read; None = os.environ.

    Returns:
        list[Provider]: The providers in the order they should be tried (may be empty).

    Raises:
        ToolboxError: If PROVIDER_ORDER names an unknown provider.
    """
    env = os.environ if env is None else env
    found = {}
    openai_key = (env.get("OPENAI_API_KEY") or "").strip()
    if openai_key:
        found["openai"] = Provider("openai", (env.get("OPENAI_BASE_URL") or DEFAULT_OPENAI_BASE_URL).strip(),
                                   openai_key, (env.get("OPENAI_MODEL") or "").strip(),
                                   timeout=_number(env.get("OPENAI_TIMEOUT")))
    local_url = (env.get("BASE_URL") or "").strip()
    local_model = (env.get("MODEL") or "").strip()
    if local_url and local_model:
        name = "ollama" if _is_local(local_url) else "server"
        found[name] = Provider(name, local_url, (env.get("API_KEY") or "ollama").strip(), local_model,
                               timeout=_number(env.get("AI_TIMEOUT")))
    for name, setting in CLOUD_SETTINGS.items():          # placeholders: only providers with a key are added
        key = next(((env.get(k) or "").strip() for k in setting["keys"] if (env.get(k) or "").strip()), "")
        if key:
            found[name] = Provider(name, setting["url"], key, (env.get(setting["model"]) or "").strip(),
                                   timeout=_number(env.get("AI_TIMEOUT")))
    order = [part.strip().lower() for part in (env.get("PROVIDER_ORDER") or "openai,ollama,server").split(",")
             if part.strip()]
    unknown = [name for name in order if name not in ("openai", "ollama", "server", *CLOUD_SETTINGS)]
    if unknown:
        raise ToolboxError(f"PROVIDER_ORDER has unknown names: {', '.join(unknown)} "
                           f"(use openai, ollama, server, {', '.join(CLOUD_SETTINGS)}).")
    providers = [found[name] for name in order if name in found]
    providers += [provider for name, provider in found.items() if provider not in providers]
    return providers


def _number(text):
    """
    Read an optional number setting.

    Inputs:
        text (str | None): The setting.

    Returns:
        float | None: The number, or None when missing or not a number.
    """
    try:
        return float(text) if text not in (None, "") else None
    except ValueError:
        return None


def choose_openai_model(available_ids, preferred=None):
    """
    Pick the model to use from the models the account can access.

    Inputs:
        available_ids (iterable[str]): Model ids from models.list().
        preferred (str | None):        A model the user asked for (OPENAI_MODEL).

    Returns:
        str | None: The chosen model id, or None if none of the candidates is available.
    """
    ids = set(available_ids or [])
    if preferred:
        return preferred if preferred in ids else None
    for candidate in OPENAI_MODEL_PREFERENCE:
        if candidate in ids:
            return candidate
    return None


def classify_error(error, secrets=()):
    """
    Decide whether a failed request should be tried on the next provider, and say why simply.

    Inputs:
        error (Exception):       The exception raised by the client.
        secrets (iterable[str]): Secrets to hide in the reason.

    Returns:
        tuple[bool, str]: (switch to the next provider?, short reason for the user)
    """
    message = mask_secrets(getattr(error, "message", None) or str(error), secrets)
    if OPENAI_AVAILABLE:
        if isinstance(error, openai.APITimeoutError):
            return True, "it took too long to answer"
        if isinstance(error, openai.APIConnectionError):
            return True, "it cannot be reached (internet or server down)"
        if isinstance(error, openai.AuthenticationError):
            return True, "the API key is invalid or revoked"
        if isinstance(error, openai.PermissionDeniedError):
            return True, "the key has no permission for this model or region"
        if isinstance(error, openai.RateLimitError):
            if "quota" in message.lower() or "billing" in message.lower():
                return True, "the account's quota or billing limit is used up"
            return True, "too many requests right now (rate limit)"
        if isinstance(error, openai.NotFoundError):
            return True, "the model was not found on this server"
        if isinstance(error, openai.APIStatusError):
            status = getattr(error, "status_code", 0) or 0
            if status >= 500:
                return True, f"server error {status}"
            return False, f"the request was refused ({status}): {message[:200]}"
    if isinstance(error, (ConnectionError, TimeoutError, OSError)):
        return True, f"it cannot be reached ({type(error).__name__})"
    return False, f"{type(error).__name__}: {message[:200]}"


def _http_json(url, headers, timeout):
    """
    GET a JSON document (the cloud providers' free key and model checks). Tests replace this function.

    Inputs:
        url (str):       The address.
        headers (dict):  Request headers (the key; never logged).
        timeout (float): Seconds to wait.

    Returns:
        dict: The parsed JSON.

    Raises:
        urllib.error.HTTPError: 401 / 403 for a wrong key, other codes for other problems.
        urllib.error.URLError, OSError, ValueError: When it cannot be reached or read.
    """
    request = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.loads(response.read(5_000_000))


def cloud_model_ids(provider, timeout=CHECK_TIMEOUT):
    """
    Check a Claude / Gemini / Groq / OpenRouter key without spending tokens and list the account's models.

    Inputs:
        provider (Provider): A provider named in CLOUD_SETTINGS.
        timeout (float):     Seconds to wait.

    Returns:
        list[str]: Model ids (Gemini's "models/" prefix removed).

    Raises:
        ToolboxError: "the API key was refused" for a wrong key; other problems with a short reason.
    """
    key = provider.secrets()[0] if provider.secrets() else ""
    try:
        if provider.name == "anthropic":
            data = _http_json("https://api.anthropic.com/v1/models?limit=100",
                              {"x-api-key": key, "anthropic-version": "2023-06-01"}, timeout)
            return [item.get("id", "") for item in data.get("data", []) if item.get("id")]
        if provider.name == "openrouter":
            _http_json("https://openrouter.ai/api/v1/key", {"Authorization": f"Bearer {key}"}, timeout)
            data = _http_json("https://openrouter.ai/api/v1/models", {"Authorization": f"Bearer {key}"}, timeout)
            return [item.get("id", "") for item in data.get("data", []) if item.get("id")]
        client = provider.client()
        listing = client.with_options(timeout=timeout).models.list() if hasattr(client, "with_options") \
            else client.models.list()
        ids = [getattr(item, "id", "") for item in getattr(listing, "data", listing)]
        return [i[len("models/"):] if i.startswith("models/") else i for i in ids if i]
    except urllib.error.HTTPError as error:
        if error.code in (401, 403):
            raise ToolboxError("the API key was refused (wrong, expired or not activated)") from None
        raise ToolboxError(f"the key check failed (HTTP {error.code})") from None


def check_provider(provider, timeout=CHECK_TIMEOUT):
    """
    Check a provider at start-up: reachable? key valid? model available? (chooses the OpenAI model)

    OpenAI-compatible servers are checked with models.list() (no tokens used);
    Ollama with its /api/tags list of installed models.

    Inputs:
        provider (Provider): The provider (its .model may be set here; .status is updated).
        timeout (float):     Seconds to wait.

    Returns:
        dict: {"available": bool, "reason": str, "model": str | None, "models_seen": int}
    """
    status = {"available": False, "reason": "", "model": provider.model or None, "models_seen": 0}
    try:
        if provider.name in CLOUD_SETTINGS:
            from toolbox import model_catalog
            ids = cloud_model_ids(provider, timeout)
            provider.model_ids = ids
            status["models_seen"] = len(ids)
            chosen = model_catalog.choose_cloud_model(provider.name, ids, provider.model or None)
            if chosen:
                provider.model = chosen
                status.update(available=True, reason="ready", model=chosen)
            else:
                status["reason"] = "the key works, but none of the catalogue's models is available"
        elif provider.name == "ollama":
            root = provider.base_url[:-3] if provider.base_url.endswith("/v1") else provider.base_url
            with urllib.request.urlopen(root + "/api/tags", timeout=timeout) as response:
                names = [item.get("name", "") for item in json.loads(response.read(2_000_000)).get("models", [])]
            status["models_seen"] = len(names)
            wanted = provider.model if ":" in provider.model else provider.model + ":latest"
            if provider.model in names or wanted in names:
                status.update(available=True, reason="ready")
            else:
                status["reason"] = f"model '{provider.model}' is not installed (ollama pull {provider.model})"
        else:
            client = provider.client()
            listing = client.with_options(timeout=timeout).models.list() if hasattr(client, "with_options") \
                else client.models.list()
            ids = [item.id for item in getattr(listing, "data", listing)]
            status["models_seen"] = len(ids)
            chosen = choose_openai_model(ids, provider.model or None) if provider.name == "openai" else \
                (provider.model if provider.model in ids or not ids else None)
            if chosen:
                provider.model = chosen
                status.update(available=True, reason="ready", model=chosen)
            elif provider.model:
                status["reason"] = f"the account cannot use the model '{provider.model}'"
            else:
                status["reason"] = ("none of the moderately priced models is available to this account ("
                                    + ", ".join(OPENAI_MODEL_PREFERENCE) + "); set OPENAI_MODEL in .env")
    except (urllib.error.URLError, OSError, ValueError) as error:
        status["reason"] = f"cannot be reached ({type(error).__name__})"
    except ToolboxError as error:
        status["reason"] = str(error)
    except Exception as error:                     # openai errors and anything unexpected
        status["reason"] = classify_error(error, provider.secrets())[1]
    provider.status = {"available": status["available"], "reason": status["reason"], "checked": time.time()}
    # a provider that failed the check is skipped for a while, then tried again (it may come back)
    provider.cooldown_until = 0.0 if status["available"] else time.time() + STICKY_SECONDS
    return status


# ---------------------------------------------------------------------------
# Calling each model the way it needs
# ---------------------------------------------------------------------------
def _learned(provider):
    """
    What was learned about calling this provider's current model (fixes that worked before).

    Inputs:
        provider (Provider): The provider.

    Returns:
        dict: {"options": dict, "drop": set, "api": str | None} (a fresh entry when nothing was learned).
    """
    key = (provider.base_url, provider.model)
    with _learned_lock:
        return LEARNED.setdefault(key, {"options": {}, "drop": set(), "api": None})


def is_openai_api(provider):
    """
    Whether the provider is OpenAI's own API (only then are OpenAI-specific settings added).

    Inputs:
        provider (Provider): The provider.

    Returns:
        bool: True for the OpenAI provider / api.openai.com.
    """
    return provider.name == "openai" or "api.openai.com" in provider.base_url


def uses_responses(provider):
    """
    Whether this provider's model must be called through the Responses API.

    Inputs:
        provider (Provider): The provider.

    Returns:
        bool: True for models such as gpt-6.3-astra (catalogue) or models that asked for it (learned).
    """
    if not is_openai_api(provider):
        return False
    learned = _learned(provider)
    if learned["api"]:
        return learned["api"] == "responses"
    return model_catalog.api_mode(provider.model) == "responses"


def request_settings(provider, options):
    """
    The request options for this provider's model: the caller's options plus what the model needs.

    Inputs:
        provider (Provider): The provider.
        options (dict):      The caller's options (tools, response_format ...).

    Returns:
        dict: The options to send (a new dict).
    """
    settings = dict(options)
    if is_openai_api(provider):
        if not uses_responses(provider):
            for key, value in model_catalog.request_options(provider.model).items():
                settings.setdefault(key, value)
        learned = _learned(provider)
        settings.update(learned["options"])
        for key in learned["drop"]:
            settings.pop(key, None)
    elif not provider.cloud:                 # local models: hidden "thinking" off where the model allows it
        for key, value in model_catalog.local_request_options(provider.model).items():
            settings.setdefault(key, value)
    return settings


def repair_request(error, provider, settings):
    """
    Fix a request that OpenAI refused because of a setting, and remember the fix for this model.

    Inputs:
        error (Exception):   The refusal.
        provider (Provider): The provider.
        settings (dict):     The options that were sent (changed in place).

    Returns:
        str | None: What was fixed ("reasoning_effort", "responses", "max_completion_tokens", "temperature",
                    "dropped reasoning_effort"), or None when this error cannot be fixed by changing settings.
    """
    if not is_openai_api(provider):
        return None
    message = (getattr(error, "message", None) or str(error)).lower()
    learned = _learned(provider)
    responses_now = uses_responses(provider)
    with _learned_lock:
        if (not responses_now and "reasoning_effort" in message and "'none'" in message
                and "does not support 'none'" not in message and settings.get("reasoning_effort") != "none"):
            settings["reasoning_effort"] = "none"
            learned["options"]["reasoning_effort"] = "none"
            return "reasoning_effort"
        if not responses_now and ("v1/responses" in message or "does not support 'none'" in message
                                  or "does not support 'minimal'" in message):
            learned["api"] = "responses"
            learned["options"].pop("reasoning_effort", None)
            settings.pop("reasoning_effort", None)
            return "responses"
        if "max_tokens" in message and "max_completion_tokens" in message and "max_tokens" in settings:
            settings["max_completion_tokens"] = settings.pop("max_tokens")
            return "max_completion_tokens"
        if ("temperature" in message and ("unsupported" in message or "not support" in message)
                and "temperature" in settings):
            settings.pop("temperature")
            learned["drop"].add("temperature")
            return "temperature"
        if "reasoning_effort" in message and ("unrecognized" in message or "unknown" in message
                                              or "not supported" in message) and "reasoning_effort" in settings:
            settings.pop("reasoning_effort")
            learned["drop"].add("reasoning_effort")
            return "dropped reasoning_effort"
    return None


def _field(item, name, default=None):
    """
    Read a field from an SDK object or a dict.

    Inputs:
        item (object | dict): The item.
        name (str):           The field.
        default (any):        Value when missing.

    Returns:
        any: The value.
    """
    if isinstance(item, dict):
        return item.get(name, default)
    return getattr(item, name, default)


def _content_parts(content):
    """
    Translate a chat message's content into Responses API content.

    Inputs:
        content (str | list): Chat content (text, or parts with "text" / "image_url").

    Returns:
        str | list: Text, or a list of {"type": "input_text" | "input_image", ...} parts.
    """
    if not isinstance(content, list):
        return "" if content is None else str(content)
    parts = []
    for part in content:
        kind = _field(part, "type")
        if kind == "text":
            parts.append({"type": "input_text", "text": str(_field(part, "text", ""))})
        elif kind == "image_url":
            image = _field(part, "image_url", {})
            parts.append({"type": "input_image", "image_url": _field(image, "url", image if isinstance(image, str)
                                                                    else "")})
    return parts


def to_responses_request(messages, options):
    """
    Translate a Chat Completions request into a Responses API request.

    Inputs:
        messages (list[dict]): Chat messages (system, user, assistant with tool_calls, tool results).
        options (dict):        Chat options: tools, response_format, max_tokens / max_completion_tokens,
                               temperature (others are left out).

    Returns:
        dict: Keyword arguments for client.responses.create(...) except the model.
    """
    instructions, items = [], []
    for message in messages or []:
        role = _field(message, "role")
        content = _field(message, "content")
        if role in ("system", "developer"):
            if content:
                instructions.append(content if isinstance(content, str) else str(content))
        elif role == "tool":
            items.append({"type": "function_call_output", "call_id": str(_field(message, "tool_call_id", "")),
                          "output": content if isinstance(content, str) else json.dumps(content, default=str)})
        elif role == "assistant":
            if content:
                items.append({"role": "assistant", "content": content if isinstance(content, str) else str(content)})
            for call in _field(message, "tool_calls") or []:
                function = _field(call, "function", {})
                items.append({"type": "function_call", "call_id": str(_field(call, "id", "")),
                              "name": str(_field(function, "name", "")),
                              "arguments": _field(function, "arguments", "") or "{}"})
        else:
            items.append({"role": "user", "content": _content_parts(content)})
    request = {"input": items, "store": False}
    if instructions:
        request["instructions"] = "\n\n".join(instructions)
    tools = []
    for tool in options.get("tools") or []:
        function = _field(tool, "function", {})
        tools.append({"type": "function", "name": _field(function, "name"),
                      "description": _field(function, "description", "") or "",
                      "parameters": _field(function, "parameters", {"type": "object", "properties": {}}),
                      "strict": False})
    if tools:
        request["tools"] = tools
    response_format = options.get("response_format")
    if isinstance(response_format, dict) and response_format.get("type") == "json_object":
        request["text"] = {"format": {"type": "json_object"}}
    limit = options.get("max_completion_tokens") or options.get("max_tokens")
    if limit:
        request["max_output_tokens"] = int(limit)
    if "temperature" in options:
        request["temperature"] = options["temperature"]
    return request


def from_responses(response):
    """
    Translate a Responses API answer into the Chat Completions shape the program uses.

    Inputs:
        response (object): The client.responses.create(...) result.

    Returns:
        SimpleNamespace: .choices[0].message (.content, .tool_calls, .role), .usage (prompt_tokens,
                         completion_tokens, total_tokens, completion_tokens_details) and .model.
    """
    texts, calls = [], []
    for item in _field(response, "output", None) or []:
        kind = _field(item, "type")
        if kind == "message":
            for part in _field(item, "content", None) or []:
                if _field(part, "type") in ("output_text", "text"):
                    texts.append(str(_field(part, "text", "")))
        elif kind == "function_call":
            calls.append(SimpleNamespace(id=str(_field(item, "call_id", "") or _field(item, "id", "")),
                                         type="function",
                                         function=SimpleNamespace(name=str(_field(item, "name", "")),
                                                                  arguments=_field(item, "arguments", "") or "{}")))
    usage = _field(response, "usage", None)
    input_tokens = int(_field(usage, "input_tokens", 0) or 0)
    output_tokens = int(_field(usage, "output_tokens", 0) or 0)
    details = _field(usage, "output_tokens_details", None)
    reasoning = int(_field(details, "reasoning_tokens", 0) or 0)
    message = SimpleNamespace(role="assistant", content="".join(texts) if texts else ("" if calls else ""),
                              tool_calls=calls or None)
    return SimpleNamespace(
        choices=[SimpleNamespace(index=0, message=message, finish_reason="tool_calls" if calls else "stop")],
        usage=SimpleNamespace(prompt_tokens=input_tokens, completion_tokens=output_tokens,
                              total_tokens=int(_field(usage, "total_tokens", 0) or input_tokens + output_tokens),
                              completion_tokens_details=SimpleNamespace(reasoning_tokens=reasoning)),
        model=_field(response, "model", None))


def send_request(provider, messages, settings):
    """
    Send one request to one provider, through the API its model needs.

    Inputs:
        provider (Provider):   The provider.
        messages (list[dict]): Chat messages.
        settings (dict):       Options from request_settings().

    Returns:
        object: A response in the Chat Completions shape.

    Raises:
        Exception: Whatever the client raises.
    """
    client = provider.client()
    if uses_responses(provider):
        if not hasattr(client, "responses"):
            raise ToolboxError(f"{provider.model} needs the Responses API, which this client does not have "
                               "(pip install -U openai).")
        request = to_responses_request(messages, settings)
        if "timeout" in settings:                       # a per-request time limit (provider_timeouts)
            request["timeout"] = settings["timeout"]
        return from_responses(client.responses.create(model=provider.model, **request))
    return client.chat.completions.create(model=provider.model, messages=messages, **settings)


class _Completions:
    """
    The chain's stand-in for client.chat.completions, so code written for the OpenAI client works unchanged.

    Inputs (constructor):
        chain (ProviderChain): The chain that does the work.

    Output:
        An object with .create(**kwargs) -> response.
    """

    def __init__(self, chain):
        """
        Remember the chain.

        Inputs:
            chain (ProviderChain): The chain.

        Returns:
            None.
        """
        self._chain = chain

    def create(self, model=None, messages=None, **options):
        """
        Send a chat request through the chain (the model argument is ignored: each provider uses its own).

        Inputs:
            model (str | None):    Ignored (kept for compatibility with the OpenAI client).
            messages (list[dict]): Chat messages.
            **options:             tools, response_format, temperature, max_tokens ...

        Returns:
            object: The response from whichever provider answered.

        Raises:
            Exception: The last provider's error when every provider failed.
        """
        return self._chain.complete(messages or [], **options)


class _NoSlot:
    """
    A do-nothing context manager (cloud providers handle many requests at once).

    Inputs (constructor):
        None.

    Output:
        An object usable in a "with" block.
    """

    def __enter__(self):
        """
        Enter the with block.

        Inputs:
            None.

        Returns:
            _NoSlot: self.
        """
        return self

    def __exit__(self, *exc):
        """
        Leave the with block.

        Inputs:
            *exc: Exception details (ignored).

        Returns:
            bool: False (errors are not swallowed).
        """
        return False


def local_slot(provider):
    """
    Limit how many requests run at once on a local AI server (OLLAMA_PARALLEL, default 1).

    A small local model on one machine gets slower - not faster - when several web visitors use it
    at the same moment, and may run out of memory; requests therefore queue up. Cloud providers
    are not limited.

    Inputs:
        provider (Provider): The provider about to be called.

    Returns:
        context manager: A semaphore for local servers, a do-nothing object for cloud ones.
    """
    if getattr(provider, "cloud", True):
        return _NoSlot()
    try:
        size = max(1, int((os.environ.get("OLLAMA_PARALLEL") or "1").strip()))
    except ValueError:
        size = 1
    with _local_slots_lock:
        key = (provider.base_url, size)
        if key not in _local_slots:
            _local_slots[key] = threading.BoundedSemaphore(size)
        return _local_slots[key]


@contextlib.contextmanager
def capture_usage():
    """
    Add up the token usage of every AI call made inside a "with" block (for saving one answer's numbers).

    Inputs:
        None.

    Returns:
        A context manager giving a dict that fills in while the block runs:
        {"calls": int, "input_tokens": int, "output_tokens": int, "total_tokens": int,
         "ai_latency_ms": int (summed over the calls), "providers": [names in order], "models": [names in order]}.
    """
    box = {"calls": 0, "input_tokens": 0, "output_tokens": 0, "total_tokens": 0, "ai_latency_ms": 0,
           "providers": [], "models": []}
    token = _USAGE_CAPTURE.set(box)
    try:
        yield box
    finally:
        _USAGE_CAPTURE.reset(token)


def _add_to_capture(provider, counts, latency_ms):
    """
    Add one AI call to the open capture_usage() box, if there is one (never raises).

    Inputs:
        provider (Provider):     Who answered.
        counts (dict):           {"prompt_tokens", "completion_tokens", "total_tokens"}.
        latency_ms (int | None): How long the call took.

    Returns:
        None.
    """
    box = _USAGE_CAPTURE.get()
    if box is None:
        return
    try:
        with _CAPTURE_LOCK:                            # parallel translation pieces add at the same time
            box["calls"] += 1
            box["input_tokens"] += counts["prompt_tokens"]
            box["output_tokens"] += counts["completion_tokens"]
            box["total_tokens"] += counts["total_tokens"]
            box["ai_latency_ms"] += int(latency_ms or 0)
            if provider.name not in box["providers"]:
                box["providers"].append(provider.name)
            if provider.model not in box["models"]:
                box["models"].append(provider.model)
    except Exception:                                  # counting must never break an answer
        pass


class ProviderChain:
    """
    Sends chat requests to the first working provider and switches automatically on failure.

    Inputs (constructor):
        providers (list[Provider]):  Providers in the order to try.
        max_session_tokens (int):    Spending guard for cloud providers (default 300,000).
        sticky_seconds (float):      How long a failed provider is skipped (default 600).
        notify (callable | None):    Called with short messages for the user (switches, guard).
        on_usage (callable | None):  Called after EVERY successful AI call with a dict:
                                     {"provider", "model", "input_tokens", "output_tokens", "total_tokens",
                                      "latency_ms"} plus everything in chain.context (e.g. purpose,
                                     user_id, conversation_id). Used to write token usage to the database.
        before_call (callable | None): Called before every AI call with chain.context; it may raise
                                     ToolboxError to stop the call (used for token quotas).

    Output:
        A chain object. Use chain.chat.completions.create(...) like an OpenAI client, or
        chain.complete(...). Also: .active(), .force(name), .usage(), .describe(), .check_all(),
        and .context (a dict the caller fills: purpose, user_id, conversation_id ...).
    """

    def __init__(self, providers, max_session_tokens=DEFAULT_MAX_SESSION_TOKENS, sticky_seconds=STICKY_SECONDS,
                 notify=None, on_usage=None, before_call=None):
        """
        Set up the chain.

        Inputs:
            See the class description.

        Returns:
            None.

        Raises:
            ToolboxError: If there are no providers or the settings are invalid.
        """
        if not providers:
            raise ToolboxError("No AI provider is configured: set OPENAI_API_KEY and/or BASE_URL + MODEL in .env.")
        if isinstance(max_session_tokens, bool) or not isinstance(max_session_tokens, int) or max_session_tokens < 0:
            raise ToolboxError("max_session_tokens must be a whole number (0 or more).")
        self.providers = list(providers)
        self.max_session_tokens = max_session_tokens
        self.sticky_seconds = float(sticky_seconds)
        self.notify = notify
        self.on_usage = on_usage
        self.before_call = before_call
        self.context = {"purpose": "chat"}        # filled by the caller; passed to on_usage / before_call
        self._usage_hook_warned = False
        self.forced = None                        # name chosen with force(), or None for automatic
        self._usage = {p.name: {"requests": 0, "prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0}
                       for p in self.providers}
        self._guard_announced = False
        self._lock = threading.Lock()
        self.last_provider = None
        self.chat = SimpleNamespace(completions=_Completions(self))

    # ----- information -----
    def _say(self, text):
        """
        Pass a message to the notify callback (never fails).

        Inputs:
            text (str): The message.

        Returns:
            None.
        """
        if callable(self.notify):
            try:
                self.notify(text)
            except Exception:
                pass

    def check_all(self):
        """
        Health-check every provider (see check_provider).

        Inputs:
            None.

        Returns:
            list[dict]: One status per provider, with "provider" (its label) added.
        """
        def check(provider):
            """
            Check one provider and label its status.

            Inputs:
                provider (Provider): The provider.

            Returns:
                dict: Its status with "provider" and "name" added.
            """
            status = check_provider(provider)
            status["provider"] = provider.label
            status["name"] = provider.name
            return status

        # The checks wait on the network, so they run at the same time (start-up is as slow as the
        # slowest check, not the sum of all of them). The order of the results stays the same.
        results = []
        for provider, (outcome, value) in zip(self.providers, parallel.map_threads(check, self.providers)):
            if outcome == "ok":
                results.append(value)
            else:
                results.append({"available": False, "reason": f"check failed: {type(value).__name__}",
                                "provider": provider.label, "name": provider.name})
        return results

    def _over_budget(self, provider):
        """
        Check the spending guard for a cloud provider.

        Inputs:
            provider (Provider): The provider.

        Returns:
            bool: True if it is a cloud provider and the session's tokens reached the limit.
        """
        return provider.cloud and self.max_session_tokens > 0 and \
            self._usage[provider.name]["total_tokens"] >= self.max_session_tokens

    def _candidates(self):
        """
        The providers to try for the next request, in order.

        A forced provider comes alone. Otherwise: providers that are not cooling
        down, not over budget and not known to be unavailable; if that leaves
        none, everything that is not over budget is tried anyway.

        Inputs:
            None.

        Returns:
            list[Provider]: The providers to try.
        """
        if self.forced:
            return [p for p in self.providers if p.name == self.forced]
        now = time.time()
        usable = [p for p in self.providers if p.cooldown_until <= now and not self._over_budget(p)]
        if not usable:
            usable = [p for p in self.providers if not self._over_budget(p)]
        return usable

    def active(self):
        """
        The provider the next request will go to first.

        Inputs:
            None.

        Returns:
            Provider | None: The provider, or None if none can be used.
        """
        candidates = self._candidates()
        return candidates[0] if candidates else None

    def force(self, name):
        """
        Use only one provider ("openai", "ollama"), or None/"auto" to switch automatically again.

        Inputs:
            name (str | None): Provider name, "auto" or None.

        Returns:
            str: A short confirmation.

        Raises:
            ToolboxError: If no provider has that name.
        """
        if name in (None, "", "auto"):
            self.forced = None
            for provider in self.providers:
                provider.cooldown_until = 0.0
            return "Automatic: " + " → ".join(p.label for p in self.providers)
        names = [p.name for p in self.providers]
        if name not in names:
            raise ToolboxError(f"No provider called '{name}'. Available: {', '.join(names)}, auto.")
        self.forced = name
        return f"Only {next(p.label for p in self.providers if p.name == name)} will be used (/provider auto to undo)."

    def set_model(self, name, model):
        """
        Use another model on one provider from now on (e.g. set_model("openai", "gpt-6-luna")).

        Inputs:
            name (str):  The provider ("openai", "ollama" ...).
            model (str): The model id.

        Returns:
            str: A short confirmation, e.g. "OpenAI gpt-6-luna".

        Raises:
            ToolboxError: If there is no such provider or the model name is not valid.
        """
        clean = model_catalog.clean_model_name(model)
        if not clean:
            raise ToolboxError(f"'{str(model)[:60]}' is not a valid model name.")
        provider = next((p for p in self.providers if p.name == name), None)
        if provider is None:
            raise ToolboxError(f"No provider called '{name}'. Available: {', '.join(p.name for p in self.providers)}.")
        with self._lock:
            provider.model = clean
            provider.status = {"available": None, "reason": "not checked yet"}
            provider.cooldown_until = 0.0
        return provider.label

    def add_provider(self, provider):
        """
        Add a provider to the end of the chain (e.g. a local Ollama model chosen with /model).

        Inputs:
            provider (Provider): The provider (its name must be new in this chain).

        Returns:
            Provider: The provider.

        Raises:
            ToolboxError: If the chain already has a provider with that name.
        """
        with self._lock:
            if any(p.name == provider.name for p in self.providers):
                raise ToolboxError(f"The chain already has a provider called '{provider.name}'.")
            self.providers.append(provider)
            self._usage[provider.name] = {"requests": 0, "prompt_tokens": 0, "completion_tokens": 0,
                                          "total_tokens": 0}
        return provider

    def model_of(self, name):
        """
        The model a provider uses now.

        Inputs:
            name (str): The provider name.

        Returns:
            str | None: The model, or None when there is no such provider.
        """
        provider = next((p for p in self.providers if p.name == name), None)
        return provider.model if provider else None

    def usage(self):
        """
        Tokens used in this session, per provider.

        Inputs:
            None.

        Returns:
            dict: name -> {"label", "requests", "prompt_tokens", "completion_tokens", "total_tokens",
                           "limit" (cloud only)}
        """
        report = {}
        for provider in self.providers:
            entry = dict(self._usage[provider.name], label=provider.label)
            if provider.cloud:
                entry["limit"] = self.max_session_tokens
            report[provider.name] = entry
        return report

    def describe(self):
        """
        One line for a banner, e.g. "OpenAI gpt-4.1-mini ✓ (fallback: Ollama qwen3:4b ✓)".

        Inputs:
            None.

        Returns:
            str: The description.
        """
        parts = []
        for provider in self.providers:
            state = provider.status.get("available")
            mark = "✓" if state else ("✗ " + provider.status.get("reason", "")) if state is False else "?"
            parts.append(f"{provider.label} {mark}".strip())
        first, rest = parts[0], parts[1:]
        return first + (f"  (fallback: {'; '.join(rest)})" if rest else "")

    # ----- requests -----
    def _record(self, provider, response, latency_ms=None):
        """
        Add a response's token usage to the session totals and pass it to the on_usage hook.

        Inputs:
            provider (Provider):     Who answered.
            response (object):       The chat completion response.
            latency_ms (int | None): How long the call took.

        Returns:
            None.
        """
        usage = getattr(response, "usage", None)
        counts = {key: int((getattr(usage, key, 0) if usage is not None else 0) or 0)
                  for key in ("prompt_tokens", "completion_tokens", "total_tokens")}
        if not counts["total_tokens"]:
            counts["total_tokens"] = counts["prompt_tokens"] + counts["completion_tokens"]
        with self._lock:
            entry = self._usage[provider.name]
            entry["requests"] += 1
            for key, value in counts.items():
                entry[key] += value
        _add_to_capture(provider, counts, latency_ms)
        if callable(self.on_usage):
            event = dict(self.context)
            event.update(provider=provider.name, model=provider.model, input_tokens=counts["prompt_tokens"],
                         output_tokens=counts["completion_tokens"], total_tokens=counts["total_tokens"],
                         latency_ms=latency_ms)
            try:
                self.on_usage(event)
            except Exception as error:            # recording must never break an answer
                if not self._usage_hook_warned:
                    self._usage_hook_warned = True
                    self._say(f"⚠ Token usage could not be recorded ({type(error).__name__}: "
                              f"{mask_secrets(str(error))[:120]})")
        if self._over_budget(provider) and not self._guard_announced:
            self._guard_announced = True
            self._say(f"⚠ {provider.label} reached this session's limit of {self.max_session_tokens:,} tokens; "
                      "the local model will be used from now on (MAX_SESSION_TOKENS in .env).")

    def complete(self, messages, **options):
        """
        Send one chat request to the first working provider, switching on "unavailable" errors.

        If a provider refuses JSON mode (response_format), the request is repeated on the
        same provider without it.

        Inputs:
            messages (list[dict]): Chat messages.
            **options:             tools, response_format, temperature, max_tokens ... (model is chosen per provider).
                                   Two options are for the chain itself:
                                   provider_order (list[str]): try these providers first, in this order
                                       (e.g. ["ollama", "openai"] on the Calculator and अनुवाद pages); a forced
                                       provider (force()) still wins;
                                   provider_timeouts (dict): seconds per provider for this request
                                       (e.g. {"ollama": 45}); a provider that runs out of time is skipped and the
                                       next one answers.

        Returns:
            object: The chat completion response (its .provider_label attribute names who answered).

        Raises:
            ToolboxError: If no provider can be used at all.
            Exception:    The original error when the request itself is bad, or the last
                          provider's error when every provider failed.
        """
        options.pop("model", None)
        order = options.pop("provider_order", None) or []
        timeouts = options.pop("provider_timeouts", None) or {}
        if not options.get("tools"):
            options.pop("tools", None)
        if callable(self.before_call):
            self.before_call(dict(self.context))       # may raise ToolboxError (e.g. token quota used up)
        candidates = self._candidates()
        if order and not self.forced:                   # this request's own order (stable for the others)
            rank = {name: number for number, name in enumerate(order)}
            candidates = sorted(candidates, key=lambda p: rank.get(p.name, len(rank)))
        if not candidates:
            raise ToolboxError("No AI provider can be used right now (all failed or the token limit was reached).")
        last_error = None
        for index, provider in enumerate(candidates):
            if not provider.model:
                last_error = ToolboxError(f"{provider.name} has no model (set OPENAI_MODEL or MODEL in .env).")
                continue
            attempt = request_settings(provider, options)
            if timeouts.get(provider.name):
                attempt["timeout"] = timeouts[provider.name]
            for _ in range(2 + MAX_REPAIRS):      # extra passes only when a setting was refused and fixed
                try:
                    started = time.time()
                    with local_slot(provider):         # a local server (Ollama) answers one request at a time
                        response = send_request(provider, messages, attempt)
                    self._record(provider, response, latency_ms=int((time.time() - started) * 1000))
                    provider.status = {"available": True, "reason": "ready", "checked": time.time()}
                    self.last_provider = provider
                    try:
                        response.provider_label = provider.label
                    except Exception:
                        pass
                    return response
                except KeyboardInterrupt:
                    raise
                except Exception as error:
                    fixed = repair_request(error, provider, attempt)
                    if fixed:                       # e.g. the model needs reasoning_effort="none": retry fixed
                        if fixed == "responses":
                            attempt = request_settings(provider, options)
                            if timeouts.get(provider.name):
                                attempt["timeout"] = timeouts[provider.name]
                        continue
                    if "response_format" in attempt and OPENAI_AVAILABLE and isinstance(error, openai.BadRequestError):
                        attempt.pop("response_format")
                        continue
                    switch, reason = classify_error(error, provider.secrets())
                    if not switch:
                        raise
                    last_error = error
                    provider.cooldown_until = time.time() + self.sticky_seconds
                    provider.status = {"available": False, "reason": reason, "checked": time.time()}
                    following = candidates[index + 1].label if index + 1 < len(candidates) else None
                    self._say(f"⚠ {provider.label} unavailable ({reason})" +
                              (f" → using {following}" if following else " - no other provider left"))
                    break
        raise last_error
