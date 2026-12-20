"""
toolbox/ai_provider.py

Connects an assistant to AI models through a CHAIN of providers: OpenAI
first (fast, capable, large context), and a local Ollama model as the
fallback when OpenAI cannot be used (no internet, invalid key, quota or
billing problem, rate limit, server error or timeout).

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
    ProviderChain             - sends requests to the first working provider and
                                switches automatically. It looks like an OpenAI
                                client (chain.chat.completions.create(...)), so
                                existing code works unchanged. Also: usage counting,
                                a spending guard and a manual override.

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

import json
import os
import re
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from types import SimpleNamespace

from . import parallel
from .errors import ToolboxError

try:
    import openai
    OPENAI_AVAILABLE = True
except ImportError:                       # pragma: no cover - openai is a project requirement
    openai = None
    OPENAI_AVAILABLE = False

DEFAULT_OPENAI_BASE_URL = "https://api.openai.com/v1"
DEFAULT_OLLAMA_BASE_URL = "http://localhost:11434/v1"

# Moderately priced, capable models, cheapest-capable first (the account's own list decides)
OPENAI_MODEL_PREFERENCE = ["gpt-4.1-mini", "gpt-4o-mini", "gpt-5-mini", "gpt-4.1-nano", "gpt-5-nano"]

STICKY_SECONDS = 600                      # how long a failed provider is skipped
DEFAULT_MAX_SESSION_TOKENS = 300_000      # spending guard for cloud providers
CHECK_TIMEOUT = 10                        # seconds for a start-up health check
LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1", "0.0.0.0", "host.docker.internal"}

PROVIDER_DEFAULTS = {
    "openai": {"timeout": 120, "context_chars": 6000, "history_chars": 30000},
    "ollama": {"timeout": 600, "context_chars": 2500, "history_chars": 9000},
}

_local_slots = {}                          # base_url -> semaphore: requests a local server may run at once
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
        defaults = PROVIDER_DEFAULTS.get(name, PROVIDER_DEFAULTS["ollama"])
        self.name = name
        self.base_url = base_url.rstrip("/")
        self._api_key = api_key
        self.model = (model or "").strip()
        self.cloud = not _is_local(self.base_url)
        self.timeout = float(timeout or defaults["timeout"])
        self.context_chars = int(context_chars or defaults["context_chars"])
        self.history_chars = int(history_chars or defaults["history_chars"])
        self._client = client
        self.status = {"available": None, "reason": "not checked yet"}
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
        names = {"openai": "OpenAI", "ollama": "Ollama"}
        return f"{names.get(self.name, self.name)} {self.model or '(model not chosen)'}".strip()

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
    OpenAI-compatible server) comes from BASE_URL, API_KEY and MODEL.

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
    order = [part.strip().lower() for part in (env.get("PROVIDER_ORDER") or "openai,ollama,server").split(",")
             if part.strip()]
    unknown = [name for name in order if name not in ("openai", "ollama", "server")]
    if unknown:
        raise ToolboxError(f"PROVIDER_ORDER has unknown names: {', '.join(unknown)} (use openai, ollama).")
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
        if provider.name == "ollama":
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
            **options:             tools, response_format, temperature, max_tokens ... (model is chosen per provider)

        Returns:
            object: The chat completion response (its .provider_label attribute names who answered).

        Raises:
            ToolboxError: If no provider can be used at all.
            Exception:    The original error when the request itself is bad, or the last
                          provider's error when every provider failed.
        """
        options.pop("model", None)
        if not options.get("tools"):
            options.pop("tools", None)
        if callable(self.before_call):
            self.before_call(dict(self.context))       # may raise ToolboxError (e.g. token quota used up)
        candidates = self._candidates()
        if not candidates:
            raise ToolboxError("No AI provider can be used right now (all failed or the token limit was reached).")
        last_error = None
        for index, provider in enumerate(candidates):
            if not provider.model:
                last_error = ToolboxError(f"{provider.name} has no model (set OPENAI_MODEL or MODEL in .env).")
                continue
            attempt = dict(options)
            for _ in range(2):                    # second pass only when JSON mode was refused
                try:
                    started = time.time()
                    with local_slot(provider):         # a local server (Ollama) answers one request at a time
                        response = provider.client().chat.completions.create(model=provider.model,
                                                                             messages=messages, **attempt)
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
