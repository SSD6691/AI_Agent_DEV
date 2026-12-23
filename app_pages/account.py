"""
app_pages/account.py

"My account" page of the web app (signed-in users only).

Tabs:
    Tokens       - the token allowance (used / left), usage per day (input and output tokens) and
                   per AI model, and the renewal request: ask an admin for more tokens, see the
                   status of earlier requests.
    Profile      - name, favourite role (used when the chat starts), page look and text size,
                   all saved on the account.
    Password     - change the password (or set one for accounts made with Google / codes).
    History      - earlier conversations (read-only) and generated items (metadata only - a
                   generated password, PIN or QR code itself is never stored).
    Answers      - every answer on every page (Chat, अनुवाद, Calculator, Strong password, Roll dice, World
                   clock) from database.page_results: the question, the answer, who answered it (rules, a
                   saved answer, OpenAI, Ollama ...), the latency and the input / output / total tokens.

Data comes from toolbox/database.py and toolbox/quotas.py. This file is run by st.navigation
(app.py) as a page script; it calls render() at the end.
"""

import streamlit as st

from toolbox import ToolboxError, auth, chat_export, database, formatting, quotas
from webui import downloads, history, session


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


def tokens_tab(user):
    """
    The allowance, usage charts and the renewal request form.

    Inputs:
        user (dict): The signed-in user.

    Returns:
        None.
    """
    info = quotas.status(user["id"])
    summary = database.usage_summary(user_id=user["id"])
    columns = st.columns(3)
    columns[0].metric("Allowance", "Unlimited" if info["unlimited"] else f"{int(info['quota_tokens']):,}", border=True,
                      help="Tokens your account may use. Every AI call counts: answers, summaries, tool learning.")
    columns[1].metric("Used", f"{info['used_tokens']:,}", border=True)
    columns[2].metric("Left", "∞" if info["unlimited"] else f"{info['remaining']:,}", border=True)
    if not info["unlimited"]:
        st.progress(min(info["used_tokens"] / max(int(info["quota_tokens"]), 1), 1.0), text=quotas.describe(info))
    st.caption(f"All time: {summary['calls']:,} AI calls · {summary['input_tokens']:,} input tokens · "
               f"{summary['output_tokens']:,} output tokens · {summary['total_tokens']:,} in total")

    days = database.usage_by_day(user_id=user["id"], days=30)
    if days:
        st.markdown("##### Tokens per day (last 30 days)")
        st.bar_chart([{"day": d["day"], "input": d["input_tokens"], "output": d["output_tokens"]} for d in days],
                     x="day", y=["input", "output"], x_label="Day", y_label="Tokens",
                     alt="Bar chart of input and output tokens used per day over the last 30 days")
        models = database.usage_by_model(user_id=user["id"])
        st.dataframe([{"AI": f"{m['provider']} {m['model']}", "calls": m["calls"], "input": m["input_tokens"],
                       "output": m["output_tokens"], "total": m["total_tokens"]} for m in models],
                     hide_index=True, alt="Tokens used per AI model")
    else:
        st.caption("No AI usage yet.")

    st.markdown("#### Request more tokens")
    if info["unlimited"]:
        st.caption("Your account has no token limit.")
    elif info["pending_request"]:
        pending = info["pending_request"]
        st.info(f"Your request for **{int(pending['requested_tokens']):,}** tokens (sent {_when(pending['created_at'])}) "
                "is waiting for an admin. You will get an e-mail when it is decided.")
    else:
        with st.form("renewal"):
            tokens = st.number_input("How many tokens?", min_value=1_000, max_value=quotas.MAX_REQUEST,
                                     value=50_000, step=10_000)
            reason = st.text_area("Why do you need them? (optional)", max_chars=1000)
            send = st.form_submit_button("Send request", type="primary", icon=":material/send:")
        if send:
            try:
                result = quotas.request_renewal(user["id"], int(tokens), reason)
                st.success(f"Request sent. {result['admins_notified']} admin(s) were notified by e-mail."
                           if result["admins_notified"] else "Request sent. An admin will review it.")
                st.rerun()
            except ToolboxError as error:
                st.error(str(error))
    history = quotas.user_requests(user["id"])
    if history:
        st.dataframe([{"sent": _when(r["created_at"]), "asked": r["requested_tokens"], "status": r["status"],
                       "granted": r.get("granted_tokens"), "note from admin": r.get("admin_note") or ""}
                      for r in history], hide_index=True, alt="Your token renewal requests and their status")


def profile_tab(user):
    """
    Name, favourite role and look preferences (saved on the account).

    Inputs:
        user (dict): The signed-in user.

    Returns:
        None.
    """
    st.caption(f"{user['email']} · {'admin' if auth.is_admin(user) else 'user'} · member since "
               f"{_when(user.get('created_at'))[:10]} · last sign-in {_when(user.get('last_login_at'))}")
    looks, sizes = list(session.LOOKS), list(session.SIZES)
    with st.form("profile"):
        name = st.text_input("Your name", value=user.get("display_name") or "", max_chars=120)
        role = st.text_input("Favourite assistant role (used when the chat starts)",
                             value=user.get("preferred_role") or "", max_chars=200,
                             placeholder="e.g. a patient maths teacher")
        look = st.radio("Page look", looks, format_func=session.LOOKS.get, horizontal=True,
                        index=looks.index(st.session_state.get("pref_look", "role")))
        size = st.select_slider("Text size", sizes, format_func=session.SIZES.get,
                                value=st.session_state.get("pref_font", "medium"))
        save = st.form_submit_button("Save", type="primary", icon=":material/save:")
    if save:
        try:
            session.save_preferences(display_name=name.strip() or None, preferred_role=role.strip() or None,
                                     theme_mode=look, font_size=size)
            if role.strip():
                st.session_state.role = role.strip()[:200]
            st.success("Saved.")
            st.rerun()
        except ToolboxError as error:
            st.error(str(error))


def password_tab(user):
    """
    Change the password (or set the first one).

    Inputs:
        user (dict): The signed-in user.

    Returns:
        None.
    """
    has_password = bool(user.get("has_password"))
    st.caption("At least 10 characters; a short sentence works well." if has_password else
               "Your account has no password yet (you signed in with Google or a code). Set one here.")
    with st.form("password"):
        current = st.text_input("Current password", type="password", autocomplete="current-password") \
            if has_password else None
        new = st.text_input("New password", type="password", autocomplete="new-password")
        again = st.text_input("New password again", type="password", autocomplete="new-password")
        go = st.form_submit_button("Change password" if has_password else "Set password", type="primary",
                                   icon=":material/key:")
    if go:
        if new != again:
            st.error("The two new passwords are not the same.")
            return
        try:
            st.session_state.user = auth.change_password(user["id"], current, new)
            st.success("Your password was changed.")
        except ToolboxError as error:
            st.error(str(error))


def history_tab(user):
    """
    Earlier conversations (read-only) and generated items (metadata only).

    Inputs:
        user (dict): The signed-in user.

    Returns:
        None.
    """
    conversations = database.list_conversations(user["id"], limit=50)
    if not conversations:
        st.caption("No saved conversations yet.")
    else:
        labels = {c["id"]: f"{_when(c['updated_at'])} · {c.get('title') or 'Conversation'} "
                           f"({c['messages']} messages, {int(c.get('total_tokens') or 0):,} tokens, {c['channel']})"
                  for c in conversations}
        chosen = st.selectbox("Conversation", list(labels), format_func=labels.get, key="history_pick")
        conversation = database.get_conversation(chosen, user_id=user["id"])
        if conversation:
            st.caption(f"Role: {conversation.get('role_text') or 'assistant'}")
            rows = database.get_messages(chosen)
            with st.expander("⬇️ Download this conversation", expanded=False):
                chat = chat_export.make_chat(chat_export.from_database(rows),
                                             conversation.get("title") or "Conversation",
                                             conversation.get("role_text") or "")
                downloads.download_box(chat, f"history_{chosen}")
            for message in rows:
                if message["sender"] == "user":
                    with st.chat_message("user"):
                        st.markdown(message["content"])
                elif message["sender"] == "command":
                    with st.chat_message("user", avatar=":material/terminal:"):
                        st.code(message["content"], language=None)
                else:
                    with st.chat_message("assistant"):
                        st.markdown(formatting.for_streamlit(message["content"]))
                        if message.get("total_tokens"):
                            st.caption(f"{message['input_tokens']:,} in · {message['output_tokens']:,} out · "
                                       f"{message['total_tokens']:,} tokens · {message.get('model') or ''}")
    items = database.list_generated_items(user["id"], limit=50)
    if items:
        st.markdown("##### Generated passwords, PINs and codes")
        st.caption("Only facts are kept (kind, length, strength) – never the password or PIN itself.")
        st.dataframe([{"when": _when(i["at"]), "kind": i["kind"], "length": i.get("length"),
                       "strength": i.get("strength")} for i in items], hide_index=True,
                     alt="Generated passwords, PINs and codes: kind, length and strength only")


def answers_tab(user):
    """
    Every answer the visitor got on every page: totals, a page filter and the table.

    Inputs:
        user (dict): The signed-in user.

    Returns:
        None.
    """
    pages = ["all", *database.PAGES]
    chosen = st.pills("Page", pages, format_func=lambda p: "All pages" if p == "all" else history.PAGE_LABELS[p],
                      key="answers_page", default="all") or "all"
    summary = [row for row in database.page_results_summary(user_id=user["id"])
               if chosen == "all" or row["page"] == chosen]
    answers = sum(row["answers"] for row in summary)
    if not answers:
        st.caption("No answers saved yet – they appear here as you use the pages.")
        return
    by_rules = sum(row["answers"] for row in summary if row["layer"] in ("rules", "cache", "saved", "command", "tool"))
    timed = [(row["avg_latency_ms"], row["answers"]) for row in summary if row["avg_latency_ms"] is not None]
    average = sum(ms * n for ms, n in timed) / max(sum(n for _, n in timed), 1) if timed else None
    row = st.container(horizontal=True)
    row.metric("Answers", f"{answers:,}", border=True)
    row.metric("Without AI", f"{by_rules / answers:.0%}", border=True,
               help="Answered by the rules, a saved answer, a tool or a quick command - no tokens used.")
    row.metric("Average time", f"{average / 1000:.2f} s" if average is not None else "–", border=True)
    row.metric("Tokens", f"{sum(r['total_tokens'] for r in summary):,}", border=True,
               help=f"{sum(r['input_tokens'] for r in summary):,} input · {sum(r['output_tokens'] for r in summary):,} "
                    "output")
    rows = database.list_page_results(user_id=user["id"], page=None if chosen == "all" else chosen, limit=200)
    st.dataframe(history.rows_for_table(rows), hide_index=True, width="stretch",
                 alt="Your answers on every page: question, answer, who answered, latency and tokens")


def render():
    """
    Draw the My account page.

    Inputs:
        None.

    Returns:
        None.
    """
    session.apply_look()
    user = session.refresh_user()
    if not user:
        st.stop()
    st.title("My account")
    tabs = st.tabs(["Tokens", "Profile", "Password", "History", "Answers"])
    parts = (tokens_tab, profile_tab, password_tab, history_tab, answers_tab)
    for tab, part in zip(tabs, parts):
        with tab:
            try:
                part(user)
            except ToolboxError as error:
                st.error(f"This part could not be loaded: {error}")


render()
