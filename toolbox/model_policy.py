"""
toolbox/model_policy.py

The rules for choosing AI models, shared by the web app and the terminal:
which models a person may use, which one they start with, and the admin's settings.

Admin settings (stored with toolbox/database.set_setting, falling back to .env):
    default_openai_model   the OpenAI model new sessions use        (.env DEFAULT_OPENAI_MODEL / OPENAI_MODEL;
                                                                      empty = the recommended model)
    default_ollama_model   the local model                          (.env DEFAULT_OLLAMA_MODEL / MODEL)
    picture_model          the local model that describes pictures  (.env PICTURE_MODEL / VISION_MODEL)
    allowed_openai_models  the OpenAI models users may pick         (empty = every model that is not premium)
    allow_premium          let users pick expensive models too       (.env ALLOW_PREMIUM_MODELS=true)

Who may use what:
    - Admins may use every model, and only admins may download local models in the web app.
    - Users may use the allowed OpenAI models (premium models only when allow_premium is on or the model
      is in the allowed list) and local models that are already downloaded and can use tools.

Main functions (problems raise ToolboxError with a clear message):
    settings()                                      -> dict of the five settings
    save_settings(admin_id, **values)               -> the new settings
    may_use(user, provider, model, policy, installed) -> (bool, reason)
    starting_choice(user, policy, installed)        -> (provider, model) a session starts with
    apply_choice(chain, user, provider, model, policy, installed) -> confirmation text
    openai_model_ids(provider, refresh=False)       -> set of model ids the account can use (cached 1 hour)
    apply_picture_model(policy)                     -> the picture model now in use (sets VISION_MODEL)

Example:
    policy = model_policy.settings()
    model_policy.apply_choice(chain, user, "openai", "gpt-6-luna", policy)
"""

import os
import threading
import time

from toolbox import ToolboxError, database, model_catalog

PROVIDERS = ("auto", "openai", "ollama", *model_catalog.CLOUD_PROVIDERS)
TRUE_WORDS = ("1", "true", "yes", "on")
_ids_cache = {}                       # base_url -> (time, set of ids)
_ids_lock = threading.Lock()
IDS_SECONDS = 3600


def _env(*names):
    """
    The first non-empty environment setting among several names.

    Inputs:
        *names (str): Setting names, in order of preference.

    Returns:
        str | None: The value, or None.
    """
    for name in names:
        value = (os.environ.get(name) or "").strip()
        if value:
            return value
    return None


def settings(engine=None):
    """
    The admin's model settings (database first, then .env, then built-in defaults).

    Inputs:
        engine (Engine | None): Database engine.

    Returns:
        dict: {"default_openai_model": str | None, "default_ollama_model": str | None,
               "picture_model": str | None, "allowed_openai_models": list[str] (empty = all non-premium),
               "allow_premium": bool}
    """
    try:
        stored = database.all_settings(engine=engine)
    except ToolboxError:
        stored = {}
    allowed = stored.get("allowed_openai_models")
    premium = stored.get("allow_premium")
    return {"default_openai_model": stored.get("default_openai_model") or _env("DEFAULT_OPENAI_MODEL", "OPENAI_MODEL"),
            "default_ollama_model": stored.get("default_ollama_model") or _env("DEFAULT_OLLAMA_MODEL", "MODEL"),
            "picture_model": stored.get("picture_model") or _env("PICTURE_MODEL", "VISION_MODEL"),
            "allowed_openai_models": [m for m in allowed if isinstance(m, str)] if isinstance(allowed, list) else [],
            "allow_premium": bool(premium) if premium is not None else
            (_env("ALLOW_PREMIUM_MODELS") or "").lower() in TRUE_WORDS}


def save_settings(admin_id, engine=None, **values):
    """
    Store model settings (admins only; every change is in the audit log).

    Inputs:
        admin_id (int):          The admin.
        engine (Engine | None):  Database engine.
        **values:                Any of the five settings; None or "" clears a setting.

    Returns:
        dict: settings() after the change.

    Raises:
        ToolboxError: If the caller is not an admin, a name is unknown, or a model name is invalid.
    """
    admin = database.get_user(admin_id, engine=engine) if isinstance(admin_id, int) else None
    if not admin or admin.get("role") != "admin" or admin.get("status") != "active":
        raise ToolboxError("Only an admin can change the model settings.")
    for key, value in values.items():
        if key in ("default_openai_model", "default_ollama_model", "picture_model"):
            clean = model_catalog.clean_model_name(value) if value else ""
            if value and not clean:
                raise ToolboxError(f"'{str(value)[:60]}' is not a valid model name.")
            database.set_setting(key, clean or None, admin_id=admin_id, engine=engine)
        elif key == "allowed_openai_models":
            names = [model_catalog.clean_model_name(m) for m in (value or [])]
            if any(not n for n in names):
                raise ToolboxError("The allowed models contain an invalid name.")
            database.set_setting(key, sorted(set(names)) or None, admin_id=admin_id, engine=engine)
        elif key == "allow_premium":
            database.set_setting(key, bool(value), admin_id=admin_id, engine=engine)
        else:
            raise ToolboxError(f"Unknown model setting '{key}'.")
    return settings(engine=engine)


def _is_admin(user):
    """
    Whether a user dict is an active admin.

    Inputs:
        user (dict | None): The user.

    Returns:
        bool: True for admins (None = the terminal owner, who counts as admin).
    """
    if user is None:
        return True
    return user.get("role") == "admin" and user.get("status", "active") == "active"


def may_use(user, provider, model, policy=None, installed=None):
    """
    Whether a person may use a model, and why not.

    Inputs:
        user (dict | None):          The signed-in user (None = the terminal owner).
        provider (str):              "openai", "ollama" or a cloud provider ("anthropic", "gemini", "groq",
                                     "openrouter").
        model (str):                 The model.
        policy (dict | None):        settings() (None = read them).
        installed (list | None):     Installed local models (Ollama only; None = do not check).

    Returns:
        tuple[bool, str]: (allowed?, reason when not)
    """
    policy = policy or settings()
    if not model_catalog.clean_model_name(model):
        return False, "That is not a valid model name."
    if provider == "openai":
        if _is_admin(user):
            return True, ""
        allowed = policy["allowed_openai_models"]
        if allowed:
            return (model in allowed), ("" if model in allowed else "An admin has not allowed this model.")
        if model_catalog.is_premium(model) and not policy["allow_premium"]:
            return False, "This model is expensive, so only admins may use it (an admin can allow it)."
        return True, ""
    if provider in model_catalog.CLOUD_PROVIDERS:     # Claude, Gemini, Groq, OpenRouter
        if _is_admin(user):
            return True, ""
        if model_catalog.is_premium(model, provider) and not policy["allow_premium"]:
            return False, "This model is expensive, so only admins may use it (an admin can allow it)."
        return True, ""
    if provider == "ollama":
        if not model_catalog.is_chat_model("ollama", model):
            return False, "This model cannot use tools (or is not a chat model), so it cannot be the assistant."
        if installed is not None and not _is_admin(user):
            from toolbox import ollama_manager
            if not ollama_manager.is_installed(model, names=installed):
                return False, "This model is not downloaded yet - ask an admin to download it."
        return True, ""
    return False, f"Unknown provider '{provider}'."


def starting_choice(user, policy=None, installed=None):
    """
    The provider and model a session starts with: the user's saved choice when still allowed, else the defaults.

    Inputs:
        user (dict | None):       The signed-in user (None = terminal owner).
        policy (dict | None):     settings() (None = read them).
        installed (list | None):  Installed local models (None = do not check).

    Returns:
        tuple[str, str | None]: (provider "auto" | "openai" | "ollama", model or None for the default)
    """
    policy = policy or settings()
    provider = (user or {}).get("preferred_provider") or "auto"
    model = (user or {}).get("preferred_model")
    if provider in PROVIDERS and provider != "auto" and model:
        allowed, _ = may_use(user, provider, model, policy, installed)
        if allowed:
            return provider, model
    return "auto", None


def apply_choice(chain, user, provider, model=None, policy=None, installed=None):
    """
    Switch a provider chain to a person's choice (only if they may use it).

    Inputs:
        chain (ProviderChain):    The person's own chain.
        user (dict | None):       The user (None = terminal owner).
        provider (str):           "auto", "openai" or "ollama".
        model (str | None):       The model (None = the default for that provider).
        policy (dict | None):     settings() (None = read them).
        installed (list | None):  Installed local models (None = do not check).

    Returns:
        str: A confirmation, e.g. "OpenAI gpt-6-luna" or "Automatic: OpenAI gpt-6-luna → Ollama qwen3:4b".

    Raises:
        ToolboxError: If the choice is not allowed or the provider is not configured.
    """
    policy = policy or settings()
    if provider not in PROVIDERS:
        raise ToolboxError(f"Choose one of: {', '.join(PROVIDERS)}.")
    names = [p.name for p in chain.providers]
    if provider == "auto":
        for name, key in (("openai", "default_openai_model"), ("ollama", "default_ollama_model")):
            if name in names and policy.get(key) and may_use(user, name, policy[key], policy, None)[0]:
                chain.set_model(name, policy[key])
        return chain.force("auto")
    if provider not in names:
        from toolbox.ai_provider import PROVIDER_NAMES
        raise ToolboxError(f"{PROVIDER_NAMES.get(provider, provider)} is not set up on this server (no valid API key).")
    model = model or policy.get(f"default_{provider}_model") or chain.model_of(provider)
    allowed, reason = may_use(user, provider, model, policy, installed)
    if not allowed:
        raise ToolboxError(reason)
    chain.set_model(provider, model)
    chain.force(provider)
    return next(p.label for p in chain.providers if p.name == provider)


def openai_model_ids(provider, refresh=False):
    """
    The model ids an OpenAI account can use (models.list - no tokens; remembered for an hour).

    Inputs:
        provider (Provider): The OpenAI provider.
        refresh (bool):      Ask again now.

    Returns:
        set[str] | None: The ids, or None when they cannot be listed (then every model counts as available).
    """
    key = getattr(provider, "base_url", "")
    with _ids_lock:
        cached = _ids_cache.get(key)
        if cached and not refresh and time.time() - cached[0] < IDS_SECONDS:
            return set(cached[1])
    try:
        listing = provider.client().models.list()
        ids = {item.id for item in getattr(listing, "data", listing)}
    except Exception:                                  # offline, bad key ...: do not block the picker
        return None
    with _ids_lock:
        _ids_cache[key] = (time.time(), ids)
    return set(ids)


def apply_picture_model(policy=None):
    """
    Use the admin's picture model for describing images (sets VISION_MODEL for toolbox/image_reader).

    Inputs:
        policy (dict | None): settings() (None = read them).

    Returns:
        str | None: The picture model now in use, or None when none is set (image_reader's default).
    """
    policy = policy or settings()
    model = policy.get("picture_model")
    if model:
        os.environ["VISION_MODEL"] = model
    return model or os.environ.get("VISION_MODEL")
