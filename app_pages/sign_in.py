"""
app_pages/sign_in.py

The sign-in page of the web app (shown to everyone who is not signed in).

Ways in (all backed by toolbox/auth.py):
    - Sign in:          e-mail + password
    - E-mail me a code: a one-time 6-digit code sent to the registered e-mail (OTP)
    - Create account:   e-mail + password, then confirm the e-mail with the code we send
    - Forgot password:  a reset code by e-mail, then a new password
    - Sign in with Google (only when [auth] is configured in .streamlit/secrets.toml)

Every step shows a clear message; codes are never shown on screen unless the server owner
turned on SHOW_CODES_WITHOUT_EMAIL for local testing while e-mail is not set up.
This file is run by st.navigation (app.py) as a page script; it calls render() at the end.
"""

import streamlit as st

from toolbox import APP_NAME, ToolboxError, auth, avatar, mailer
from webui import session


def show_delivery(result):
    """
    Tell the visitor where their code went (and show it only in local test mode): "sent" only when the e-mail
    really went out, with a reminder to look in the spam folder; a clear warning when e-mail is not set up.

    Inputs:
        result (dict): An auth result with "message", "delivery" and maybe "dev_code".

    Returns:
        None.
    """
    if result.get("delivery") == "outbox":
        st.warning("E-mail sending is not set up on this server yet, so **no e-mail was sent** – the code was saved "
                   "in the server's outbox (data/outbox). Please ask the app owner to set up e-mail.",
                   icon=":material/mail_lock:")
    else:
        st.success(result.get("message") or "A code is on its way to your e-mail.", icon=":material/mark_email_read:")
        st.caption(f"📬 It usually arrives within a minute. Not there? Look in **Spam** or **Promotions**, then press "
                   f"*Send a new code* (after {auth.RESEND_SECONDS} s). The code works for {auth.CODE_MINUTES} minutes.")
    if result.get("dev_code"):
        st.info(f"Local test mode: your code is **{result['dev_code']}**")


def finish(user):
    """
    Start the signed-in session and open the app.

    Inputs:
        user (dict): The public user from toolbox/auth.

    Returns:
        None (the page is re-run).
    """
    for key in ("signin_verify_email", "signin_otp_email", "signin_reset_email"):
        st.session_state.pop(key, None)
    session.set_user(user)
    st.rerun()


def password_tab():
    """
    E-mail + password sign-in (and the e-mail confirmation step for accounts not confirmed yet).

    Inputs:
        None.

    Returns:
        None.
    """
    with st.form("signin_password"):
        email = st.text_input("E-mail", autocomplete="email", key="signin_email")
        password = st.text_input("Password", type="password", autocomplete="current-password")
        submitted = st.form_submit_button("Sign in", type="primary", icon=":material/login:")
    if submitted:
        try:
            finish(auth.sign_in_password(email, password, ip=session.client_ip()))
        except auth.AuthError as error:
            st.error(str(error))
            if error.reason == "unverified":
                st.session_state.signin_verify_email = email.strip().lower()
        except ToolboxError as error:
            st.error(f"Sign-in is not available right now: {error}")


def code_tab():
    """
    One-time code sign-in: ask for the e-mail, send a code, then check the code.

    Inputs:
        None.

    Returns:
        None.
    """
    ss = st.session_state
    if not ss.get("signin_otp_email"):
        with st.form("signin_code_request"):
            email = st.text_input("E-mail", autocomplete="email", key="otp_email")
            sent = st.form_submit_button("E-mail me a code", type="primary", icon=":material/mail:")
        if sent:
            try:
                result = auth.request_login_code(email)
                ss.signin_otp_email = email.strip().lower()
                ss.signin_otp_result = result
                st.rerun()
            except ToolboxError as error:
                st.error(str(error))
        return
    show_delivery(ss.get("signin_otp_result") or {})
    with st.form("signin_code_check"):
        st.caption(f"Code sent to {ss.signin_otp_email}")
        code = st.text_input("6-digit code", max_chars=7, autocomplete="one-time-code")
        go = st.form_submit_button("Sign in", type="primary", icon=":material/login:")
    if go:
        try:
            finish(auth.sign_in_code(ss.signin_otp_email, code, ip=session.client_ip()))
        except ToolboxError as error:
            st.error(str(error))
    left, right = st.columns(2)
    if left.button("Send a new code", key="otp_resend"):
        try:
            ss.signin_otp_result = auth.request_login_code(ss.signin_otp_email)
            st.rerun()
        except ToolboxError as error:
            st.error(str(error))
    if right.button("Use another e-mail", key="otp_other"):
        ss.pop("signin_otp_email", None)
        st.rerun()


def verify_box():
    """
    Confirm a new account's e-mail with the code that was sent (shown after sign-up).

    Inputs:
        None.

    Returns:
        None.
    """
    ss = st.session_state
    email = ss.get("signin_verify_email")
    if not email:
        return
    with st.container(border=True, key="verify_box"):
        st.markdown(f"#### Confirm your e-mail\nEnter the code we sent to **{email}**.")
        if ss.get("signin_verify_result"):
            show_delivery(ss.signin_verify_result)
        with st.form("signin_verify"):
            code = st.text_input("6-digit code", max_chars=7, autocomplete="one-time-code")
            go = st.form_submit_button("Confirm and sign in", type="primary", icon=":material/verified:")
        if go:
            try:
                finish(auth.verify_email(email, code, ip=session.client_ip()))
            except ToolboxError as error:
                st.error(str(error))
        if st.button("Send a new code", key="verify_resend"):
            try:
                ss.signin_verify_result = auth.resend_verification(email)
                st.rerun()
            except ToolboxError as error:
                st.error(str(error))


def signup_tab():
    """
    Create an account (the e-mail is confirmed with a code before it can be used).

    Inputs:
        None.

    Returns:
        None.
    """
    st.caption("Passwords need at least 10 characters. A short sentence such as “orange kettle 42 river” works well.")
    with st.form("signup"):
        name = st.text_input("Your name (optional)", max_chars=120, autocomplete="name")
        email = st.text_input("E-mail", autocomplete="email", key="signup_email")
        password = st.text_input("Password", type="password", autocomplete="new-password")
        again = st.text_input("Password again", type="password", autocomplete="new-password")
        create = st.form_submit_button("Create account", type="primary", icon=":material/person_add:")
    if create:
        if password != again:
            st.error("The two passwords are not the same.")
            return
        try:
            result = auth.sign_up(email, password, display_name=name or None)
            st.session_state.signin_verify_email = result["user"]["email"]
            st.session_state.signin_verify_result = result
            st.rerun()
        except ToolboxError as error:
            st.error(str(error))


def reset_tab():
    """
    Forgot password: send a reset code, then choose a new password with it.

    Inputs:
        None.

    Returns:
        None.
    """
    ss = st.session_state
    if not ss.get("signin_reset_email"):
        with st.form("reset_request"):
            email = st.text_input("E-mail", autocomplete="email", key="reset_email")
            sent = st.form_submit_button("E-mail me a reset code", type="primary", icon=":material/lock_reset:")
        if sent:
            try:
                ss.signin_reset_result = auth.request_password_reset(email)
                ss.signin_reset_email = email.strip().lower()
                st.rerun()
            except ToolboxError as error:
                st.error(str(error))
        return
    show_delivery(ss.get("signin_reset_result") or {})
    with st.form("reset_finish"):
        st.caption(f"Code sent to {ss.signin_reset_email}")
        code = st.text_input("6-digit code", max_chars=7, autocomplete="one-time-code")
        password = st.text_input("New password", type="password", autocomplete="new-password")
        again = st.text_input("New password again", type="password", autocomplete="new-password")
        go = st.form_submit_button("Save the new password", type="primary", icon=":material/key:")
    if go:
        if password != again:
            st.error("The two passwords are not the same.")
        else:
            try:
                finish(auth.reset_password(ss.signin_reset_email, code, password, ip=session.client_ip()))
            except ToolboxError as error:
                st.error(str(error))
    if st.button("Use another e-mail", key="reset_other"):
        ss.pop("signin_reset_email", None)
        st.rerun()


def render():
    """
    Draw the sign-in page.

    Inputs:
        None.

    Returns:
        None.
    """
    ss = st.session_state
    session.apply_look()
    picture = avatar.avatar_data_uri(avatar.make_avatar(theme=session.current_theme(), expression="happy", size=200))
    st.markdown(f'<div class="hero"><img src="{picture}" alt=""><div><h1>{APP_NAME}</h1>'
                '<div class="sub">Sign in to chat with your AI assistant – maths, time, passwords, your files '
                'and more.</div></div></div>', unsafe_allow_html=True)
    if ss.get("flash"):
        st.info(ss.pop("flash"))
    if ss.get("google_error"):
        st.error(ss.pop("google_error"))
    if session.google_configured():
        if st.button("Sign in with Google", icon=":material/account_circle:", type="primary", key="google"):
            st.login()
        st.caption("Or use your e-mail:")
    verify_box()
    tabs = st.tabs(["Sign in", "E-mail me a code", "Create account", "Forgot password"])
    with tabs[0]:
        password_tab()
    with tabs[1]:
        code_tab()
    with tabs[2]:
        signup_tab()
    with tabs[3]:
        reset_tab()
    if not mailer.is_configured():
        st.warning("E-mail sending is not set up on this server yet: sign-up and login codes cannot be e-mailed. "
                   "Sign in with a password, or ask the app owner.", icon=":material/mail_lock:")
    st.caption("Signing in with a password or code lasts while this tab is open; refreshing the page signs you out."
               + (" Google sign-in stays signed in." if session.google_configured() else ""))


render()
