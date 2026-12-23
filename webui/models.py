"""
webui/models.py

The AI-model parts of the web app (Streamlit):
    apply_starting_choice()  - when a session starts: use the account's saved model (if still allowed),
                               otherwise the admin's defaults.
    model_picker()           - sidebar "🧠 AI model": Automatic / OpenAI / Ollama, a model list with
                               price, size and fit, an info card, and (admins) a download button with
                               live progress for local models that are not on the computer yet.
    download_progress()      - the live progress card of a running Ollama download (updates every second).
    admin_models_tab(admin)  - Admin page tab: default models, picture model, which models users may pick,
                               the Ollama server, installed models (delete), downloads, GPU and disk.

Rules (who may use which model) come from toolbox/model_policy.py, model facts from
toolbox/model_catalog.py, downloads from toolbox/ollama_manager.py. Choices are applied in widget
callbacks, so a choice that is not allowed is refused cleanly and the picker returns to the last one.
"""

import time

import streamlit as st

from toolbox import ToolboxError, auth, database, model_catalog, model_policy, ollama_manager
from webui import session

PROVIDER_LABELS = {"auto": "Automatic", "openai": "OpenAI", "ollama": "Ollama", "anthropic": "Claude",
                   "gemini": "Gemini", "groq": "Groq", "openrouter": "OpenRouter"}


# ---------------------------------------------------------------------------
# Shared facts (cached briefly so every rerun stays fast)
# ---------------------------------------------------------------------------
@st.cache_data(ttl=15, show_spinner=False)
def installed_local_models():
    """
    The models downloaded on this computer (re-checked every 15 seconds).

    Inputs:
        None.

    Returns:
        list[str]: Model names (empty when Ollama is not running).
    """
    return ollama_manager.installed_names()


@st.cache_data(ttl=600, show_spinner=False)
def hardware():
    """
    This computer's GPU, memory and disk (re-checked every 10 minutes).

    Inputs:
        None.

    Returns:
        dict: toolbox/model_catalog.detect_hardware() result.
    """
    return model_catalog.detect_hardware()


def _chain():
    """
    The visitor's provider chain.

    Inputs:
        None.

    Returns:
        ProviderChain | None: The chain, or None when no AI is configured.
    """
    return st.session_state.get("chain")


def _openai_ids(chain):
    """
    The OpenAI models this server's account can use (None = could not be listed).

    Inputs:
        chain (ProviderChain): The chain.

    Returns:
        set[str] | None: Model ids.
    """
    provider = next((p for p in chain.providers if p.name == "openai"), None)
    if provider is None or "_test_chain" in st.session_state:
        return None
    return model_policy.openai_model_ids(provider)


def _remember(provider, model):
    """
    Remember the applied choice in the session and on the account.

    Inputs:
        provider (str):     "auto", "openai" or "ollama".
        model (str | None): The model.

    Returns:
        None.
    """
    ss = st.session_state
    ss.model_provider, ss.model_name = provider, model
    if ss.get("user"):
        try:
            session.save_preferences(preferred_provider=provider, preferred_model=model)
        except ToolboxError:
            pass


# ---------------------------------------------------------------------------
# Session start
# ---------------------------------------------------------------------------
def apply_starting_choice():
    """
    Apply the account's saved model (or the admin's defaults) once per session.

    Inputs:
        None.

    Returns:
        str | None: The confirmation text, or None when nothing was applied.
    """
    ss = st.session_state
    chain, user = _chain(), ss.get("user")
    if chain is None or not user or ss.get("model_applied_for") == user["id"]:
        return None
    ss.model_applied_for = user["id"]
    policy = model_policy.settings()
    model_policy.apply_picture_model(policy)
    provider, model = model_policy.starting_choice(user, policy, installed_local_models())
    try:
        text = model_policy.apply_choice(chain, user, provider, model, policy, installed_local_models())
    except ToolboxError:
        provider, model = "auto", None
        text = model_policy.apply_choice(chain, user, "auto", None, policy)
    ss.model_provider, ss.model_name = provider, model or (chain.model_of(provider) if provider != "auto" else None)
    if provider == "ollama" and ss.model_name:
        ollama_manager.preload(ss.model_name)    # load it now, so the first question does not wait
    return text


# ---------------------------------------------------------------------------
# Sidebar picker
# ---------------------------------------------------------------------------
def _options(provider, chain, user, policy):
    """
    The models a person can pick for a provider, best first.

    Inputs:
        provider (str):        "openai" or "ollama".
        chain (ProviderChain): The chain.
        user (dict):           The signed-in user.
        policy (dict):         model_policy.settings().

    Returns:
        tuple[list[str], dict]: (model names, name -> label)
    """
    admin = auth.is_admin(user) if user else False
    if provider in model_catalog.CLOUD_PROVIDERS:      # Claude, Gemini, Groq, OpenRouter: the account's models
        entry = next((p for p in chain.providers if p.name == provider), None)
        ids = list(getattr(entry, "model_ids", []) or []) or None
        rows = model_catalog.cloud_choices(provider, ids)
        names = [r["name"] for r in rows if model_policy.may_use(user, provider, r["name"], policy)[0]]
        current = chain.model_of(provider)
        if current and current not in names and (admin or model_policy.may_use(user, provider, current, policy)[0]):
            names.insert(0, current)
        recommended = model_catalog.choose_cloud_model(provider, ids)
        labels = {n: model_catalog.label(provider, n, recommended=recommended) for n in names}
        return names, labels
    if provider == "openai":
        ids = _openai_ids(chain)
        recommended = model_catalog.recommend_openai(ids, policy["allowed_openai_models"] or None)
        rows = [r for r in model_catalog.openai_choices(ids) if r["available"]]
        names = [r["name"] for r in rows if model_policy.may_use(user, "openai", r["name"], policy)[0]]
        current = chain.model_of("openai")
        if current and current not in names and (admin or model_policy.may_use(user, "openai", current, policy)[0]):
            names.insert(0, current)
        labels = {n: model_catalog.label("openai", n, recommended=recommended) for n in names}
        return names, labels
    installed = installed_local_models()
    hw = hardware()
    recommended = model_catalog.recommend_ollama(installed, hw)
    rows = [r for r in model_catalog.ollama_choices(installed, hw) if r["usable"]]
    names = [r["name"] for r in rows if admin or r["installed"]]
    labels = {r["name"]: model_catalog.label("ollama", r["name"], installed=r["installed"], hardware=hw,
                                             recommended=recommended) for r in rows}
    current = chain.model_of("ollama")
    if current and current not in names:
        names.insert(0, current)
        labels.setdefault(current, f"{current} · ✓ installed")
    return names, labels


def _on_pick():
    """
    Widget callback: apply the provider / model just picked (refused choices are rolled back).

    Inputs:
        None (reads the picker widgets from the session).

    Returns:
        None.
    """
    ss = st.session_state
    chain, user = _chain(), ss.get("user")
    provider = ss.get("pick_provider") or "auto"
    model = ss.get(f"pick_{provider}_model") if provider != "auto" else None
    ss.pop("pick_error", None)
    ss.pop("pick_download", None)
    if provider == "ollama" and model and not ollama_manager.is_installed(model, names=installed_local_models()):
        if auth.is_admin(user):
            ss.pick_download = model                  # shown as a download card; applied when it is ready
            return
        ss.pick_error = "This model is not downloaded yet - ask an admin to download it."
    else:
        try:
            model_policy.apply_choice(chain, user, provider, model, model_policy.settings(), installed_local_models())
            # save the model actually in use (when only the provider was switched, its default model)
            _remember(provider, chain.model_of(provider) if provider != "auto" else None)
            if provider == "ollama":                 # load it now, so the first question does not wait
                ollama_manager.preload(chain.model_of("ollama"))
            return
        except ToolboxError as error:
            ss.pick_error = str(error)
    ss.pick_provider = ss.get("model_provider") or "auto"            # roll back to the last good choice
    if ss.get("model_name") and ss.pick_provider != "auto":
        ss[f"pick_{ss.pick_provider}_model"] = ss.model_name


def _info_card(provider, model):
    """
    A short description of the chosen model.

    Inputs:
        provider (str): "openai" or "ollama".
        model (str):    The model.

    Returns:
        None.
    """
    if provider in model_catalog.CLOUD_PROVIDERS:
        info = model_catalog.cloud_info(provider, model)
        if info:
            money = ("free tier (daily / per-minute limits)" if info["free"] else "billing needed" if info["input"] is None
                     else f"${info['input']:.2f} in / ${info['output']:.2f} out per 1M tokens")
            st.caption(f"{info['why']}. {money} (approximate - see the provider's price page).")
        else:
            st.caption("Listed by the provider; not in this app's catalogue, so its price is unknown.")
        return
    if provider == "openai":
        info = model_catalog.openai_info(model)
        if info:
            cost = model_catalog.answer_cost(model)
            st.caption(f"{info['why']}. ${info['input']:.2f} in / ${info['output']:.2f} out per 1M tokens"
                       + (f" · ≈ ${cost:.4f} per answer" if cost is not None else ""))
        return
    info = model_catalog.ollama_info(model)
    if info:
        st.caption(f"{info['why']}. Runs on this computer, free · "
                   f"{model_catalog.FIT_TEXT.get(model_catalog.fit(model, hardware()), '')}.")


def model_picker():
    """
    The sidebar "🧠 AI model" section.

    Inputs:
        None.

    Returns:
        None.
    """
    ss = st.session_state
    chain, user = _chain(), ss.get("user")
    if chain is None:
        return
    policy = model_policy.settings()
    names = [p.name for p in chain.providers]
    # a cloud provider is shown only when its key check did not fail (a model switch marks it "not checked yet")
    ready = {p.name for p in chain.providers if p.name not in model_catalog.CLOUD_PROVIDERS
             or (p.status or {}).get("available") is not False}
    providers = ["auto"] + [n for n in ("openai", "ollama", *model_catalog.CLOUD_PROVIDERS) if n in names and n in ready]
    st.markdown("### 🧠 AI model")
    if ss.get("pick_sync"):                    # a finished download asks the picker to show its model
        ss.pick_provider, ss.pick_ollama_model = "ollama", ss.pop("pick_sync")
    if "pick_provider" not in ss:
        ss.pick_provider = ss.get("model_provider") or "auto"
    if ss.pick_provider not in providers:
        ss.pick_provider = "auto"
    st.segmented_control("Use", providers, format_func=PROVIDER_LABELS.get, key="pick_provider", required=True,
                         on_change=_on_pick, help="Automatic: OpenAI first, the local model when OpenAI is not "
                                                  "available. Or choose one and its model.")
    provider = ss.pick_provider
    if provider == "auto":
        active = chain.active()
        st.caption("Now answering: " + (active.label if active else "no AI available"))
    else:
        options, labels = _options(provider, chain, user, policy)
        key = f"pick_{provider}_model"
        if key not in ss or ss[key] not in options:
            current = chain.model_of(provider)
            ss[key] = current if current in options else (options[0] if options else None)
        if options:
            st.selectbox("Model", options, format_func=lambda n: labels.get(n, n), key=key, on_change=_on_pick)
            _info_card(provider, ss[key])
        else:
            st.caption("No local models are downloaded yet." if provider == "ollama" else "No models available.")
        if provider == "openai" and not auth.is_admin(user) and not policy["allow_premium"]:
            st.caption("Expensive models are available to admins only.")
    if ss.get("pick_error"):
        st.warning(ss.pick_error)
    if ss.get("pick_download"):
        download_card(ss.pick_download, apply_when_done=True)
    elif ollama_manager.download_status().get("running"):
        download_progress()


# ---------------------------------------------------------------------------
# Downloads
# ---------------------------------------------------------------------------
def download_card(model, apply_when_done=False):
    """
    The plan and the Download button for a local model that is not on this computer (admins).

    Inputs:
        model (str):             The model.
        apply_when_done (bool):  Switch to the model when its download finishes.

    Returns:
        None.
    """
    status = ollama_manager.download_status()
    if status.get("running"):
        download_progress(apply_model=model if apply_when_done else None)
        return
    try:
        plan = ollama_manager.plan_download(model, hardware())
    except ToolboxError as error:
        st.error(str(error))
        return
    if plan["installed"]:                      # downloaded meanwhile: switch to it (sidebar) and stop here
        if apply_when_done:
            _finish_download(plan["name"])
        return
    with st.container(border=True, key="download_card"):
        size = f"{plan['size_gb']:.1f} GB" if plan["size_gb"] else "size unknown"
        st.markdown(f"**{plan['name']}** is not on this computer yet ({size}, {plan['fit_text']}).")
        for warning in plan["warnings"]:
            st.caption("⚠ " + warning)
        if st.button(f"Download {plan['name']}", icon=":material/download:", type="primary",
                     disabled=not plan["can_download"], key="start_download"):
            try:
                ollama_manager.start_download(plan["name"])
                st.session_state.download_apply = plan["name"] if apply_when_done else None
                st.rerun()
            except ToolboxError as error:
                st.error(str(error))


def _finish_download(model):
    """
    A local model finished downloading: switch the visitor to it and refresh the whole page.

    Inputs:
        model (str): The downloaded model.

    Returns:
        None (the page is re-run).
    """
    ss = st.session_state
    installed_local_models.clear()
    ss.pop("pick_download", None)
    ss.pop("download_apply", None)
    try:
        model_policy.apply_choice(_chain(), ss.get("user"), "ollama", model, model_policy.settings(),
                                  installed_local_models())
        _remember("ollama", model)
        ss.pick_sync = model                     # the picker shows it on the next run (widgets cannot change now)
    except ToolboxError as error:
        ss.pick_error = str(error)
    st.rerun(scope="app")


@st.fragment(run_every=1)
def download_progress(apply_model=None):
    """
    Live progress of the running download (this part of the page refreshes every second).

    Inputs:
        apply_model (str | None): Switch to this model when its download finishes.

    Returns:
        None.
    """
    ss = st.session_state
    status = ollama_manager.download_status()
    target = apply_model or ss.get("download_apply")
    if status.get("running"):
        st.progress(min(status.get("percent", 0) / 100, 1.0), text=ollama_manager.format_progress(status))
        if st.button("Stop download", icon=":material/stop_circle:", key="cancel_download"):
            ollama_manager.cancel_download()
        return
    if status.get("status") == "done" and target and status.get("model") == ollama_manager.normalise(target):
        _finish_download(status["model"])
    elif status.get("status") == "done":
        installed_local_models.clear()
        st.success(f"{status.get('model')} is downloaded and ready.")
    elif status.get("status") == "error":
        st.error(status.get("error") or "The download failed.")
    elif status.get("status") == "cancelled":
        st.info("Download stopped. It continues where it stopped when you start it again.")


# ---------------------------------------------------------------------------
# Admin page: the Models tab
# ---------------------------------------------------------------------------
def cloud_providers_table(chain):
    """
    Admin view of the other cloud providers: which keys are set, whether they work, and which model each uses.
    Providers without a key are placeholders here; visitors never see them.

    Inputs:
        chain (ProviderChain | None): The admin's chain.

    Returns:
        None.
    """
    from toolbox.ai_provider import CLOUD_SETTINGS
    providers = {p.name: p for p in (chain.providers if chain is not None else [])}
    rows = []
    for name, setting in CLOUD_SETTINGS.items():
        entry = providers.get(name)
        if entry is None:
            state, model = f"placeholder – add {setting['keys'][0]} to .env (or the secrets) and restart", "–"
        elif (entry.status or {}).get("available"):
            state, model = "✅ ready – shown to visitors", entry.model or "–"
        elif (entry.status or {}).get("available") is None:
            state, model = "key set – not checked yet", entry.model or "–"
        else:
            state, model = f"⚠ {(entry.status or {}).get('reason') or 'not available'} – hidden", entry.model or "–"
        rows.append({"provider": PROVIDER_LABELS.get(name, name), "status": state, "model": model,
                     "models on the account": len(getattr(entry, "model_ids", []) or []) if entry else 0})
    st.markdown("#### Cloud providers")
    st.caption("Claude, Gemini, Groq and OpenRouter appear in the model picker only when their API key is set and "
               "valid (checked without spending tokens). Choose their model with ANTHROPIC_MODEL, GEMINI_MODEL, "
               "GROQ_MODEL or OPENROUTER_MODEL, or in the picker.")
    st.dataframe(rows, hide_index=True, width="stretch", alt="Cloud providers: key status and model")


def admin_models_tab(admin):
    """
    Default models, picture model, allowed models, the Ollama server, installed models and downloads.

    Inputs:
        admin (dict): The signed-in admin.

    Returns:
        None.
    """
    policy = model_policy.settings()
    chain = _chain()
    ids = _openai_ids(chain) if chain is not None else None
    installed = installed_local_models()
    hw = hardware()
    openai_names = [r["name"] for r in model_catalog.openai_choices(ids) if r["available"]]
    local_rows = model_catalog.ollama_choices(installed, hw)
    local_chat = [r["name"] for r in local_rows if r["usable"] and r["installed"]]
    vision = [r["name"] for r in local_rows if r["installed"] and "vision" in r["caps"]]

    cloud_providers_table(chain)
    st.markdown("#### Defaults")
    auto_label = f"Automatic (recommended: {model_catalog.recommend_openai(ids) or '–'})"
    with st.form("model_defaults"):
        openai_options = [""] + openai_names
        default_openai = st.selectbox("Default OpenAI model", openai_options,
                                      index=openai_options.index(policy["default_openai_model"])
                                      if policy["default_openai_model"] in openai_options else 0,
                                      format_func=lambda n: auto_label if not n else model_catalog.label(
                                          "openai", n, recommended=model_catalog.recommend_openai(ids)))
        local_options = [""] + local_chat
        default_local = st.selectbox("Default local (Ollama) model", local_options,
                                     index=local_options.index(policy["default_ollama_model"])
                                     if policy["default_ollama_model"] in local_options else 0,
                                     format_func=lambda n: "From .env (MODEL)" if not n else n)
        picture_options = [""] + vision
        picture = st.selectbox("Picture model (describes images)", picture_options,
                               index=picture_options.index(policy["picture_model"])
                               if policy["picture_model"] in picture_options else 0,
                               format_func=lambda n: f"Recommended: {model_catalog.recommend_picture_model(installed, hw)}"
                               " (download it below)" if not n else n)
        allowed = st.multiselect("OpenAI models users may pick (empty = every model that is not expensive)",
                                 openai_names, default=[m for m in policy["allowed_openai_models"] if m in openai_names])
        premium = st.checkbox("Let users pick expensive models too", value=policy["allow_premium"],
                              help="Expensive: gpt-5.1 and up, Sol, Astra, Codex, Pro. Admins can always use them.")
        save = st.form_submit_button("Save model settings", type="primary", icon=":material/save:")
    if save:
        try:
            model_policy.save_settings(admin["id"], default_openai_model=default_openai or None,
                                       default_ollama_model=default_local or None, picture_model=picture or None,
                                       allowed_openai_models=allowed, allow_premium=premium)
            model_policy.apply_picture_model()
            st.success("Saved. New sessions use these settings.")
        except ToolboxError as error:
            st.error(str(error))

    st.markdown("#### This computer")
    server = ollama_manager.server_status()
    columns = st.columns(3)
    columns[0].metric("GPU", f"{hw['vram_gb']:.0f} GB" if hw.get("vram_gb") else "none", border=True,
                      help=hw.get("gpu") or "No NVIDIA GPU found")
    columns[1].metric("Memory", f"{hw['ram_gb']:.0f} GB" if hw.get("ram_gb") else "?", border=True)
    columns[2].metric("Free disk", f"{hw['disk_free_gb']:.0f} GB" if hw.get("disk_free_gb") else "?", border=True,
                      help=hw.get("models_folder"))
    if server["running"]:
        st.caption(f"Ollama {server['version']} is running at {server['url']} · {server['models']} model(s).")
        loaded = ollama_manager.placement()
        if loaded:
            st.caption("Loaded now: " + " · ".join(f"{row['name']} ({row['gpu_share']:.0%} on the GPU, "
                                                   f"{row['context'] or '?'} tokens context)" for row in loaded))
        warning = ollama_manager.cpu_warning(hw)
        if warning:
            st.warning(warning)
        if st.button("Restart Ollama", icon=":material/restart_alt:", key="restart_ollama",
                     help="Stops every Ollama process and starts it again cleanly (fixes a model stuck on the CPU)."):
            try:
                with st.spinner("Restarting Ollama ..."):
                    ollama_manager.restart_server()
                database.audit(admin["id"], "restart_ollama")
                installed_local_models.clear()
                st.rerun()
            except ToolboxError as error:
                st.error(str(error))
    elif server["installed"]:
        st.warning("Ollama is installed but not running.")
        if st.button("Start Ollama", icon=":material/play_arrow:", key="start_ollama"):
            try:
                ollama_manager.ensure_server()
                installed_local_models.clear()
                st.rerun()
            except ToolboxError as error:
                st.error(str(error))
    else:
        st.info("Ollama is not installed on this server, so local models cannot be used here. "
                + ollama_manager.INSTALL_HINT)

    if server["running"]:
        st.markdown("#### Installed models")
        try:
            models = ollama_manager.installed_models()
        except ToolboxError as error:
            models = []
            st.error(str(error))
        for item in models:
            left, right = st.columns([5, 1])
            left.markdown(f"**{item['name']}** · {item['size_gb']:.1f} GB · {', '.join(item['capabilities']) or '–'}")
            if right.button("", icon=":material/delete:", key=f"delete_{item['name']}", help=f"Delete {item['name']}"):
                try:
                    ollama_manager.delete_model(item["name"])
                    database.audit(admin["id"], "delete_model", target=item["name"])
                    installed_local_models.clear()
                    st.rerun()
                except ToolboxError as error:
                    st.error(str(error))

        st.markdown("#### Download a model")
        candidates = [r["name"] for r in local_rows if not r["installed"]]
        labels = {r["name"]: model_catalog.label("ollama", r["name"], installed=False, hardware=hw,
                                                 recommended=model_catalog.recommend_ollama(installed, hw))
                  for r in local_rows}
        choice = st.selectbox("Model from the list", candidates, format_func=lambda n: labels.get(n, n),
                              key="admin_download_choice")
        custom = st.text_input("…or type another Ollama model name", placeholder="e.g. qwen3:8b",
                               key="admin_download_custom", max_chars=80)
        target = custom.strip() or choice
        if ollama_manager.download_status().get("running"):
            download_progress()
        elif target:
            download_card(target)
