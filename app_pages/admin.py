"""
app_pages/admin.py

"Admin" page of the web app (admin accounts only; the role is re-checked in the database on every run).

Tabs:
    Overview          - key numbers (accounts, tokens, AI calls, waiting requests), tokens per day,
                        the biggest users and usage per AI model. The panels are parallel fragments,
                        so their database queries load at the same time.
    Renewal requests  - approve (add tokens, or start a fresh allowance; any amount) or reject the
                        requests users sent; the user is e-mailed the decision.
    Users             - find an account; set or add to its allowance (or make it unlimited),
                        suspend / re-activate it, make it an admin or a normal user.
    Audit log         - every admin action and important account change.
    Models            - default OpenAI / local / picture models, which models users may pick, the Ollama
                        server, installed models (delete) and downloads with live progress, GPU and disk.
    E-mail            - the mail settings (password never shown), the outbox (e-mails saved while
                        SMTP is not set up) and a test e-mail.
    Literature        - the free public-domain texts of the literature catalogue: status and download
                        (parallel, with a progress bar; recorded in the audit log).
    Languages         - translations by language pair and engine; the latest literature questions.
    Translation engines - the rules-first translator (toolbox/anuvada): the Sanskrit data and dictionary
                        (status, set-up), the phrase book, saved AI answers (count, clear) and approved
                        translations; fonts for downloads (the optional Chinese / Japanese / Korean ... fonts),
                        and the optional offline translator IndicTrans2: packages, token, models, device and
                        downloading the models (all recorded in the audit log).

Accounts become admins through ADMIN_EMAILS (comma-separated e-mails in the secrets / .env) or
here, by another admin. This file is run by st.navigation (app.py) as a page script.
"""

import streamlit as st

from toolbox import APP_NAME, ToolboxError, auth, database, indictrans, mailer, quotas
from toolbox.literature import texts as literature_texts
from webui import history, models as model_ui, session


def _when(value):
    """
    A short date/time for tables.

    Inputs:
        value (datetime | None): The time.

    Returns:
        str: "YYYY-MM-DD HH:MM" or "".
    """
    try:
        return value.strftime("%Y-%m-%d %H:%M") if value else ""
    except AttributeError:
        return str(value or "")


# ---------------------------------------------------------------------------
# Overview (parallel fragments: each panel queries the database on its own thread)
# ---------------------------------------------------------------------------
@st.fragment(parallel=True)
def key_numbers():
    """
    Accounts, tokens and calls in the last 30 days, and waiting renewal requests.

    Inputs:
        None.

    Returns:
        None.
    """
    try:
        from datetime import datetime, timedelta, timezone
        since = datetime.now(timezone.utc) - timedelta(days=30)
        recent = database.usage_summary(since=since)
        total = database.usage_summary()
        pending = len(quotas.pending_requests())
        columns = st.columns(4)
        columns[0].metric("Accounts", f"{database.count_users():,}", border=True)
        columns[1].metric("Tokens (30 days)", f"{recent['total_tokens']:,}", border=True,
                          help=f"All time: {total['total_tokens']:,} tokens")
        columns[2].metric("AI calls (30 days)", f"{recent['calls']:,}", border=True,
                          help=f"Input {recent['input_tokens']:,} · output {recent['output_tokens']:,}")
        columns[3].metric("Waiting requests", pending, border=True)
        if recent.get("cost_estimate"):
            st.caption(f"Estimated OpenAI cost (30 days): about ${recent['cost_estimate']:.2f}")
    except ToolboxError as error:
        st.error(f"Could not load the key numbers: {error}")


@st.fragment(parallel=True)
def usage_chart():
    """
    Tokens per day for all users (last 30 days).

    Inputs:
        None.

    Returns:
        None.
    """
    try:
        days = database.usage_by_day(days=30)
        st.markdown("##### Tokens per day (all users, last 30 days)")
        if days:
            st.bar_chart([{"day": d["day"], "input": d["input_tokens"], "output": d["output_tokens"]} for d in days],
                         x="day", y=["input", "output"], x_label="Day", y_label="Tokens",
                         alt="Bar chart of input and output tokens used per day by all users")
        else:
            st.caption("No usage yet.")
    except ToolboxError as error:
        st.error(f"Could not load the chart: {error}")


@st.fragment(parallel=True)
def top_users():
    """
    The accounts that used the most tokens.

    Inputs:
        None.

    Returns:
        None.
    """
    try:
        rows = database.usage_by_user(limit=20)
        st.markdown("##### Biggest users")
        st.dataframe([{"e-mail": r["email"], "calls": r["calls"], "input": r["input_tokens"],
                       "output": r["output_tokens"], "total": r["total_tokens"],
                       "allowance": "unlimited" if r["quota_tokens"] is None else r["quota_tokens"],
                       "used of allowance": r["used_tokens"]} for r in rows],
                     hide_index=True, alt="Accounts that used the most tokens")
    except ToolboxError as error:
        st.error(f"Could not load the users: {error}")


@st.fragment(parallel=True)
def model_usage():
    """
    Usage per AI model.

    Inputs:
        None.

    Returns:
        None.
    """
    try:
        rows = database.usage_by_model()
        st.markdown("##### Per AI model")
        st.dataframe([{"AI": f"{r['provider']} {r['model']}", "calls": r["calls"], "input": r["input_tokens"],
                       "output": r["output_tokens"], "total": r["total_tokens"],
                       "cost (est.)": round(r["cost_estimate"] or 0, 4)} for r in rows],
                     hide_index=True, alt="Tokens and estimated cost per AI model")
    except ToolboxError as error:
        st.error(f"Could not load the models: {error}")


def overview_tab():
    """
    The dashboard: four independent panels loaded in parallel.

    Inputs:
        None.

    Returns:
        None.
    """
    with st.skeleton(height=130):
        key_numbers()
    with st.skeleton(height=330):
        usage_chart()
    left, right = st.columns(2)
    with left, st.skeleton(height=300):
        top_users()
    with right, st.skeleton(height=300):
        model_usage()
    with st.skeleton(height=260):
        page_answers()


def page_answers():
    """
    Answers on every page, for everyone: per page and per layer, how many, how fast and how many tokens.

    Inputs:
        None.

    Returns:
        None.
    """
    try:
        rows = database.page_results_summary()
        st.markdown("##### Answers on every page")
        if not rows:
            st.caption("No answers saved yet.")
            return
        total = sum(r["answers"] for r in rows)
        free = sum(r["answers"] for r in rows if r["layer"] in ("rules", "cache", "saved", "command", "tool"))
        st.caption(f"{total:,} answers · {free / total:.0%} without any AI (no tokens)")
        st.dataframe([{"page": history.PAGE_LABELS.get(r["page"], r["page"]),
                       "answered by": history.LAYER_LABELS.get(r["layer"], r["layer"]), "answers": r["answers"],
                       "failed": r["failed"],
                       "average time (s)": round(r["avg_latency_ms"] / 1000, 2) if r["avg_latency_ms"] is not None
                       else None, "input tokens": r["input_tokens"], "output tokens": r["output_tokens"],
                       "total tokens": r["total_tokens"]} for r in rows],
                     hide_index=True, width="stretch", alt="Answers per page and per answering layer")
    except ToolboxError as error:
        st.error(f"Could not load the answers: {error}")


# ---------------------------------------------------------------------------
# Renewal requests
# ---------------------------------------------------------------------------
def requests_tab(admin):
    """
    Approve or reject waiting token renewal requests; show decided ones.

    Inputs:
        admin (dict): The signed-in admin.

    Returns:
        None.
    """
    pending = quotas.pending_requests()
    if not pending:
        st.success("No requests are waiting.")
    for request in pending:
        rid = request["id"]
        try:
            info = quotas.status(request["user_id"])
        except ToolboxError:
            info = None
        with st.container(border=True, key=f"request_{rid}"):
            st.markdown(f"**{request['email']}** asks for **{int(request['requested_tokens']):,}** tokens "
                        f"· sent {_when(request['created_at'])}")
            if request.get("reason"):
                st.caption(f"Reason: {request['reason']}")
            if info:
                st.caption("Now: " + quotas.describe(info))
            granted = st.number_input("Tokens to grant", min_value=1, max_value=quotas.MAX_REQUEST,
                                      value=int(request["requested_tokens"]), step=1_000, key=f"grant_{rid}")
            fresh = st.checkbox("Start a fresh allowance (used tokens back to 0, allowance = this amount)",
                                key=f"fresh_{rid}")
            note = st.text_input("Note for the user (optional)", max_chars=500, key=f"note_{rid}")
            left, right = st.columns(2)
            if left.button("Approve", type="primary", icon=":material/check:", key=f"approve_{rid}"):
                try:
                    quotas.decide_renewal(admin["id"], rid, True, granted_tokens=int(granted), note=note,
                                          reset_usage=fresh)
                    st.toast(f"Approved – {request['email']} was e-mailed.", icon=":material/check:")
                    st.rerun()
                except ToolboxError as error:
                    st.error(str(error))
            if right.button("Reject", icon=":material/close:", key=f"reject_{rid}"):
                try:
                    quotas.decide_renewal(admin["id"], rid, False, note=note)
                    st.toast(f"Rejected – {request['email']} was e-mailed.", icon=":material/close:")
                    st.rerun()
                except ToolboxError as error:
                    st.error(str(error))
    decided = [r for r in database.list_renewal_requests(limit=100) if r["status"] != "pending"]
    if decided:
        st.markdown("##### Decided")
        st.dataframe([{"decided": _when(r.get("decided_at")), "e-mail": r["email"], "asked": r["requested_tokens"],
                       "status": r["status"], "granted": r.get("granted_tokens"), "note": r.get("admin_note") or ""}
                      for r in decided], hide_index=True, alt="Token renewal requests that were already decided")


# ---------------------------------------------------------------------------
# Users
# ---------------------------------------------------------------------------
def users_tab(admin):
    """
    Find an account and change its allowance, status or role.

    Inputs:
        admin (dict): The signed-in admin.

    Returns:
        None.
    """
    search = st.text_input("Find an account (e-mail or name)", key="admin_search", placeholder="e.g. alex@")
    users = database.list_users(search=search.strip() or None, limit=200)
    st.dataframe([{"e-mail": u["email"], "name": u.get("display_name") or "", "role": u["role"],
                   "status": u["status"], "confirmed": bool(u["is_verified"]),
                   "allowance": "unlimited" if u.get("quota_tokens") is None else u["quota_tokens"],
                   "used": u.get("used_tokens") or 0, "last sign-in": _when(u.get("last_login_at"))}
                  for u in users], hide_index=True, alt="Accounts with role, status and token allowance")
    if not users:
        return
    labels = {u["id"]: u["email"] for u in users}
    chosen = st.selectbox("Manage account", list(labels), format_func=labels.get, key="admin_user")
    target = database.get_user(chosen)
    if not target:
        return
    myself = target["id"] == admin["id"]
    info = quotas.status(target["id"])
    with st.container(border=True, key="manage_user"):
        st.markdown(f"**{target['email']}** · {target['role']} · {target['status']}")
        st.caption("Now: " + quotas.describe(info))
        st.markdown("###### Token allowance")
        unlimited = st.checkbox("No limit", value=info["unlimited"], key=f"unlimited_{chosen}")
        amount = st.number_input("Allowance (tokens)", min_value=0, max_value=1_000_000_000, step=10_000,
                                 value=int(info["quota_tokens"] or database.DEFAULT_QUOTA), key=f"amount_{chosen}",
                                 disabled=unlimited)
        reset = st.checkbox("Also set used tokens back to 0", key=f"reset_{chosen}")
        left, right = st.columns(2)
        if left.button("Save allowance", type="primary", key=f"save_quota_{chosen}"):
            try:
                quotas.set_user_quota(admin["id"], target["id"], None if unlimited else int(amount), reset_usage=reset)
                st.toast("Allowance saved.", icon=":material/check:")
                st.rerun()
            except ToolboxError as error:
                st.error(str(error))
        extra = right.number_input("Add tokens", min_value=1, max_value=quotas.MAX_REQUEST, value=10_000, step=1_000,
                                   key=f"extra_{chosen}")
        if right.button("Add", key=f"grant_tokens_{chosen}", disabled=info["unlimited"]):
            try:
                quotas.grant_tokens(admin["id"], target["id"], int(extra))
                st.toast(f"Added {int(extra):,} tokens.", icon=":material/check:")
                st.rerun()
            except ToolboxError as error:
                st.error(str(error))
        st.markdown("###### Account")
        left, right = st.columns(2)
        suspended = target["status"] == "suspended"
        if left.button("Re-activate" if suspended else "Suspend", key=f"status_{chosen}", disabled=myself,
                       icon=":material/play_circle:" if suspended else ":material/block:",
                       help="You cannot suspend your own account." if myself else None):
            database.update_user(target["id"], status="active" if suspended else "suspended")
            database.audit(admin["id"], "activate_user" if suspended else "suspend_user", target=f"user:{chosen}")
            st.rerun()
        is_admin = target["role"] == "admin"
        if right.button("Make normal user" if is_admin else "Make admin", key=f"role_{chosen}", disabled=myself,
                        icon=":material/shield_person:",
                        help="You cannot change your own role." if myself else None):
            database.update_user(target["id"], role="user" if is_admin else "admin")
            database.audit(admin["id"], "set_role", target=f"user:{chosen}",
                           details={"role": "user" if is_admin else "admin"})
            st.rerun()


# ---------------------------------------------------------------------------
# Audit log and e-mail
# ---------------------------------------------------------------------------
def audit_tab():
    """
    The latest admin actions and account changes.

    Inputs:
        None.

    Returns:
        None.
    """
    rows = database.list_audit(limit=300)
    if not rows:
        st.caption("Nothing recorded yet.")
        return
    st.dataframe([{"when": _when(r["at"]), "who": r.get("actor_email") or "", "action": r["action"],
                   "target": r.get("target") or "", "details": str(r.get("details") or "")} for r in rows],
                 hide_index=True, alt="Audit log of admin actions and account changes")


def email_tab(admin):
    """
    Mail settings, a connection check (sends nothing), a test e-mail and the outbox.

    Inputs:
        admin (dict): The signed-in admin.

    Returns:
        None.
    """
    settings = mailer.settings_summary()
    if settings["configured"]:
        st.success(f"E-mail is set up: {settings['user']} via {settings['host']}:{settings['port']}.")
    else:
        st.warning("E-mail is not set up: codes and notifications are saved in the outbox below instead of being "
                   "sent. Set SMTP_USER and SMTP_PASSWORD (for Gmail an App Password) in the secrets or .env.")
    if st.button("Check the connection (sends nothing)", icon=":material/lan:", key="check_mail"):
        outcome = mailer.check_connection()
        (st.success if outcome["ok"] else st.error)(outcome["message"])
    if st.button("Send me a test e-mail", icon=":material/outgoing_mail:", key="test_mail"):
        try:
            subject, text, html_body = mailer.notification_email(f"Test e-mail from {APP_NAME}",
                                                                 ["If you can read this, e-mail sending works."])
            result = mailer.send_email(admin["email"], subject, text, html_body)
            st.success("Sent." if result["delivered"] else "Saved to the outbox (e-mail is not set up).")
        except ToolboxError as error:
            st.error(str(error))
    messages = mailer.read_outbox(20)
    if messages:
        st.markdown("##### Outbox (newest first)")
        st.caption("These e-mails were saved instead of sent. They can contain sign-in codes – keep this page private.")
        for message in messages:
            with st.expander(f"To {message['to']} · {message['subject']}"):
                st.text(message["text"])


def literature_tab(admin):
    """
    The free public-domain texts of the literature catalogue: which are downloaded, and downloading them.

    Inputs:
        admin (dict): The signed-in admin.

    Returns:
        None.
    """
    rows = literature_texts.text_status()
    st.caption("Only public-domain texts are offered (Project Gutenberg). They are saved in data/literature on "
               "this server, which is never committed. Visitors search them in the chat (/books passages, /ask-book).")
    st.dataframe([{"text": r["title"], "language": r["language"], "works": ", ".join(r["works"]) or "related",
                   "downloaded": "✓" if r["present"] else "–", "KB": r["bytes"] // 1024} for r in rows],
                 hide_index=True, key="lit_admin_table")
    again = st.checkbox("Download again even if present", key="lit_admin_force")
    if st.button("Download the free texts", icon=":material/download:", key="lit_admin_download"):
        wanted = [r["id"] for r in rows if not r["own"] and (again or not r["present"])]
        if not wanted:
            st.info("Everything is already downloaded.")
            return
        bar = st.progress(0.0, text="Downloading…")
        done = []

        def progress(result):
            """Advance the bar. Inputs: one download result. Returns: None."""
            done.append(result)
            bar.progress(len(done) / len(wanted), text=f"{len(done)} of {len(wanted)}: {result['id']}")

        results = literature_texts.download_texts(wanted, force=again, on_progress=progress)
        failed = [r for r in results if r["status"] == "error"]
        database.audit(admin["id"], "download_literature",
                       details=f"{len(results) - len(failed)} ok, {len(failed)} failed")
        if failed:
            st.error("; ".join(f"{r['id']}: {r['error']}" for r in failed))
        else:
            st.success(f"Downloaded {len(results)} text(s).")


def languages_tab():
    """
    How the language features are used: translations by language pair and engine, and the latest literature
    questions (schema 3).

    Inputs:
        None.

    Returns:
        None.
    """
    stats = database.translation_stats()
    st.markdown("**Translations** by language pair and engine")
    if stats:
        st.dataframe([{"from": r["source"], "to": r["target"], "engine": r["engine"], "translations": r["count"],
                       "characters": r["characters"], "tokens": r["tokens"]} for r in stats[:200]],
                     hide_index=True, key="lang_stats")
    else:
        st.caption("No translations yet.")
    questions = database.list_literature_queries(limit=50)
    st.markdown("**Literature questions** (Ask the Rishi about a work)")
    if questions:
        st.dataframe([{"when": _when(q["at"]), "user": q["email"], "work": q["work_id"], "question": q["question"][:120],
                       "sources": len(q["citations"] or [])} for q in questions], hide_index=True, key="lit_questions")
    else:
        st.caption("No literature questions yet.")


def fonts_section(admin):
    """
    Fonts for downloads: which optional fonts (Chinese, Japanese, Korean, Thai, Sinhala ...) are missing, and
    downloading them (Indian and Arabic-script fonts are bundled).

    Inputs:
        admin (dict): The signed-in admin.

    Returns:
        None.
    """
    from toolbox.languages import fonts as font_registry
    missing = font_registry.missing_fonts()
    st.markdown("**Fonts for downloads** - the Indian scripts, Urdu and Arabic are bundled. "
                + (f"{len(missing)} optional font file(s) are missing; until they are downloaded those scripts are "
                   "left out of PDF and picture downloads." if missing else "Every optional font is downloaded."))
    if missing and st.button("Download the missing fonts", icon=":material/font_download:", key="fonts_download"):
        with st.spinner("Downloading fonts (Chinese, Japanese and Korean are 10-20 MB each)…"):
            results = font_registry.download_fonts()
        database.audit(admin["id"], "download_fonts",
                       details=f"{len(results['downloaded'])} ok, {len(results['failed'])} failed")
        if results["failed"]:
            st.error("; ".join(f"{name}: {reason[:120]}" for name, reason in results["failed"].items()))
        else:
            st.success(f"Downloaded {len(results['downloaded'])} font file(s).")
    st.divider()


def rules_section(admin):
    """
    The rules-first translator: what is installed, the set-up, saved answers and approved translations.

    Inputs:
        admin (dict): The signed-in admin.

    Returns:
        None.
    """
    from toolbox.anuvada import lexicon, pipeline, sanskrit
    st.markdown("**📏 Rules first** – every translation is worked out by rules before IndicTrans2 or the AI: the "
                "phrase book, approved translations, Sanskrit sandhi-viccheda with grammar and meanings, "
                "dictionaries. The AI's answers are kept, so the same text always gives the same translation.")
    info = pipeline.status()
    words = info["lexicon"]["counts"]
    stats = database.translation_cache_stats()
    approved = len(database.list_translation_memory(limit=10_000))
    st.dataframe([
        {"part": "Sanskrit word list and sandhi rules (vidyut, MIT)",
         "status": "ready" if info["sanskrit"]["ready"] else info["sanskrit"]["reason"]},
        {"part": "Monier-Williams dictionary (CC BY-NC-SA 3.0, non-commercial)",
         "status": f"{words.get('sanskrit · Monier-Williams', 0):,} headwords" if words else "not built"},
        {"part": "Project phrase book (verses and phrases)", "status": f"{info['phrases']} entries"},
        {"part": "Saved AI answers", "status": f"{stats['answers']:,} kept · used again {stats['hits']:,} times"},
        {"part": "Approved translations", "status": f"{approved:,}"}], hide_index=True, key="rules_table")
    left, right = st.columns(2)
    if left.button("Set up the Sanskrit data", icon=":material/download:", key="rules_setup",
                   disabled=info["sanskrit"]["ready"] and bool(words),
                   help="Downloads vidyut's data (about 80 MB) and builds the Monier-Williams dictionary (about 50 MB)."):
        try:
            with st.spinner("Downloading and building (about a minute)…"):
                if not sanskrit.ready():
                    sanskrit.setup()
                built = lexicon.build_monier_williams()
            database.audit(admin["id"], "anuvada_setup", details=f"{built['headwords']} headwords")
            st.success(f"Ready: {built['headwords']:,} dictionary headwords.")
        except ToolboxError as error:
            st.error(str(error))
    if right.button("Clear saved answers", icon=":material/delete_sweep:", key="rules_clear_cache",
                    disabled=not stats["answers"],
                    help="The next translation of every text asks the AI again (for example after changing the model)."):
        removed = database.clear_translation_cache()
        database.audit(admin["id"], "clear_translation_cache", details=f"{removed} answers")
        st.success(f"Removed {removed:,} saved answers.")
    if approved:
        with st.expander(f"Approved translations ({approved})", icon=":material/task_alt:"):
            st.dataframe([{"from": r["source"], "to": r["target"], "text": r["source_text"][:120],
                           "translation": r["target_text"][:120], "at": _when(r["at"])}
                          for r in database.list_translation_memory(limit=200)], hide_index=True, key="rules_memory")
    st.divider()


def engines_tab(admin):
    """
    The translation engines: the rules-first translator, fonts, and the optional offline IndicTrans2.

    Inputs:
        admin (dict): The signed-in admin.

    Returns:
        None.
    """
    try:
        rules_section(admin)
    except Exception as error:                         # the rules section must not hide the rest of the tab
        st.error(f"The rules section could not be shown: {type(error).__name__}: {str(error)[:200]}")
    fonts_section(admin)
    info = indictrans.status()
    st.markdown("**IndicTrans2** (AI4Bharat, MIT licence) translates between the 22 Indian languages and English "
                "on this server, free and offline. In *Auto* mode it is used instead of the small local model "
                "when OpenAI is not available.")
    st.dataframe([{"model": name, "direction": which, "downloaded": "✓" if info["models"][which] else "–"}
                  for which, name in indictrans.MODELS.items()], hide_index=True, key="engines_table")
    st.caption(f"Packages: {'installed' if info['packages'] else 'missing: ' + ', '.join(info['missing'])} · "
               f"device: {info['device'] or '-'} · HF_TOKEN: {'set' if info['token'] else 'not set'}")
    if info["ready"]:
        st.success(info["reason"])
    else:
        st.info(info["reason"])
    if not info["packages"]:
        st.code("pip install -r requirements-indictrans.txt", language="bash")
        return
    if not info["token"]:
        st.caption("The models are gated: sign in on huggingface.co, accept the terms on each model page, create a "
                   "read token and put it in the secrets / .env as HF_TOKEN.")
    if st.button("Download the IndicTrans2 models", icon=":material/download:", key="engines_download",
                 disabled=all(info["models"].values())):
        wanted = [which for which, ok in info["models"].items() if not ok]
        bar = st.progress(0.0, text="Downloading (about 1.2 GB in total)…")
        done = []

        def progress(result):
            """Advance the bar. Inputs: one download result. Returns: None."""
            done.append(result)
            bar.progress(len(done) / len(wanted), text=f"{len(done)} of {len(wanted)}: {result['direction']}")

        try:
            results = indictrans.download_models(wanted, on_progress=progress)
        except ToolboxError as error:
            st.error(str(error))
            return
        failed = [r for r in results if r["status"] == "error"]
        database.audit(admin["id"], "download_indictrans", details=f"{len(results) - len(failed)} ok, {len(failed)} failed")
        if failed:
            st.error("; ".join(f"{r['direction']}: {r['error']}" for r in failed))
        else:
            st.success("Downloaded. IndicTrans2 is ready.")


def render():
    """
    Draw the Admin page (stops for non-admins).

    Inputs:
        None.

    Returns:
        None.
    """
    session.apply_look()
    user = session.refresh_user()
    if not user or not auth.is_admin(user):
        st.error("This page is for admins only.")
        st.stop()
    st.title("Admin")
    if not mailer.is_configured():                     # visitors cannot receive sign-up or login codes yet
        st.warning("E-mail is not set up, so sign-up and login codes are saved in the outbox instead of being sent. "
                   "Add SMTP_USER and SMTP_PASSWORD (for Gmail a 16-letter App Password) to .env or the app's "
                   "secrets and restart – see the E-mail tab.", icon=":material/mail_lock:")
    tabs = st.tabs(["Overview", "Renewal requests", "Users", "Models", "Audit log", "E-mail", "Literature", "Translation engines", "Languages"])
    with tabs[0]:
        overview_tab()
    for tab, part in zip(tabs[1:], (lambda: requests_tab(user), lambda: users_tab(user),
                                    lambda: model_ui.admin_models_tab(user), audit_tab, lambda: email_tab(user),
                                    lambda: literature_tab(user), lambda: engines_tab(user), languages_tab)):
        with tab:
            try:
                part()
            except ToolboxError as error:
                st.error(f"This part could not be loaded: {error}")


render()
