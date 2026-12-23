"""
webui/session.py

The signed-in user of the web app, shared by every page (app.py, app_pages/sign_in.py,
app_pages/account.py, app_pages/admin.py).

What it keeps in st.session_state:
    user        - the signed-in user (toolbox/auth.public_user dict) or None
    admin       - True for admin accounts (checked again against the database on every run)
    pref_look   - "role" (page look follows the assistant's role) or "standard"
    pref_font   - "small" | "medium" | "large" | "x-large"
    flash       - a one-time message shown on the next page (e.g. "You are signed out.")

Main functions:
    set_user(user)            start a signed-in session (loads the saved preferences)
    refresh_user()            re-read the user from the database; signs out suspended/deleted accounts
    sign_out(message=None)    end the session (also signs out of Google), delete the visitor's files
    google_configured()       whether "Sign in with Google" is set up ([auth] in secrets)
    google_signed_in()        whether Streamlit's Google sign-in (st.user) is active
    current_theme()           the look key for the current role / chosen avatar look
    sync_preferences()        copy the sidebar widgets' values into the saved preferences
    apply_look()              add the page look (colours, fonts, text size) to the page
    save_preferences(...)     store preferences on the account
    account_box()             sidebar: who is signed in, token meter, sign-out button
    client_ip()               the visitor's IP address when Streamlit knows it (for the login log)

Custom (password / e-mail code) sign-in lasts while the browser tab is open; a page refresh
starts a new session. Google sign-in (st.login) survives refreshes.
"""

import shutil
import time
from pathlib import Path

import streamlit as st

from toolbox import ToolboxError, auth, avatar, database, hero_themes, personas, quotas, role_themes

LOOKS = {"role": "Match my role", "standard": "Standard"}
SIZES = {"small": "Small", "medium": "Medium", "large": "Large", "x-large": "Extra large"}


def client_ip():
    """
    The visitor's IP address (only for the login log), when Streamlit provides it.

    Inputs:
        None.

    Returns:
        str | None: The address, or None.
    """
    try:
        return getattr(st.context, "ip_address", None)
    except Exception:
        return None


def google_configured():
    """
    Whether "Sign in with Google" is set up (an [auth] section with a client id in the secrets).

    Inputs:
        None.

    Returns:
        bool: True when st.login() can be used.
    """
    try:
        section = st.secrets.get("auth")
        if not section:
            return False
        if section.get("client_id"):
            return True
        return any(isinstance(value, dict) and value.get("client_id") for value in section.values())
    except Exception:
        return False


def google_signed_in():
    """
    Whether the visitor is signed in with Google (Streamlit's st.user).

    Inputs:
        None.

    Returns:
        bool: True when st.user.is_logged_in.
    """
    try:
        return bool(st.user.is_logged_in)
    except Exception:
        return False


def _valid(value, allowed, default):
    """
    Use a stored preference only when it is one of the allowed values.

    Inputs:
        value (any):      The stored value.
        allowed (dict):   Allowed values (keys).
        default (str):    Fallback.

    Returns:
        str: The value or the fallback.
    """
    return value if value in allowed else default


def set_user(user):
    """
    Start a signed-in session for a user and load their saved preferences.

    Inputs:
        user (dict): toolbox/auth.public_user() dict.

    Returns:
        None.
    """
    ss = st.session_state
    ss.user = user
    ss.admin = auth.is_admin(user)
    ss.pref_look = _valid(user.get("theme_mode"), LOOKS, "role")
    ss.pref_font = _valid(user.get("font_size"), SIZES, "medium")
    for key in ("look_mode", "font_size"):              # sidebar widgets start again from the saved values
        ss.pop(key, None)
    if user.get("preferred_role"):
        ss.role = str(user["preferred_role"])[:200]
    ss.signed_in_at = time.time()


def refresh_user():
    """
    Re-read the signed-in user from the database (an admin may have changed or suspended the account).

    Inputs:
        None.

    Returns:
        dict | None: The current user, or None when nobody is signed in or the account was closed
                     (then the session is signed out).
    """
    ss = st.session_state
    user = ss.get("user")
    if not user:
        return None
    try:
        row = database.get_user(user["id"])
    except ToolboxError:
        return user                                     # database hiccup: keep the session
    if not row or row.get("status") != "active":
        sign_out("This account is not active any more. Please contact the app's admin.")
        return None
    fresh = auth.public_user(row)
    ss.user = fresh
    ss.admin = auth.is_admin(fresh)
    return fresh


def sign_out(message=None):
    """
    End the session: forget everything about this visitor, delete their uploaded files, and
    sign out of Google when they used it. Stops the current run.

    Inputs:
        message (str | None): Shown on the sign-in page afterwards.

    Returns:
        None (the page is re-run).
    """
    ss = st.session_state
    folder = ss.get("folder")
    if isinstance(folder, Path):
        shutil.rmtree(folder, ignore_errors=True)
    for key in list(ss.keys()):
        del ss[key]
    ss.flash = message or "You are signed out."
    if google_signed_in():
        st.logout()
    st.rerun()


def current_theme():
    """
    The look in use: the avatar look the visitor chose, or the one that matches the role.

    Inputs:
        None (reads theme_choice and role from the session).

    Returns:
        str: A theme key (toolbox/avatar.THEMES).
    """
    ss = st.session_state
    choice = ss.get("theme_choice", "auto")
    if choice in avatar.THEMES:
        return choice
    role = ss.get("role", "")
    return personas.avatar_theme_for(role) or avatar.detect_theme(role)


def current_look():
    """
    The page look in use: a superhero's own look (colours, fonts, pattern) when the role is a hero and the
    visitor did not pick an avatar look by hand, otherwise the look of current_theme().

    Inputs:
        None (reads theme_choice and role from the session).

    Returns:
        str: A role_themes key, e.g. "hero_batman" or "chef".
    """
    ss = st.session_state
    theme = current_theme()
    if ss.get("theme_choice", "auto") != "auto":
        return theme
    return hero_themes.look_key(ss.get("role", ""), theme)


def hero_outfit():
    """
    The avatar's outfit colour for a superhero role (None for other roles or a hand-picked avatar look).

    Inputs:
        None.

    Returns:
        str | None: "#RRGGBB" or None.
    """
    ss = st.session_state
    if ss.get("theme_choice", "auto") != "auto":
        return None
    return personas.outfit_for(ss.get("role", ""))


def sync_preferences():
    """
    Copy the sidebar's "Page look" / "Text size" widget values into the saved preferences
    (widget values disappear when another page is shown; the preferences stay).

    Inputs:
        None.

    Returns:
        None.
    """
    ss = st.session_state
    ss.setdefault("pref_look", "role")
    ss.setdefault("pref_font", "medium")
    if ss.get("look_mode") in LOOKS:
        ss.pref_look = ss.look_mode
    if ss.get("font_size") in SIZES:
        ss.pref_font = ss.font_size


def apply_tool_theme(kind):
    """
    Add a tool page's own themed look (toolbox/page_themes.py: "matrix", "inception" or "interstellar") with the
    visitor's text size; with the "Standard" page look only the text size is applied.

    Inputs:
        kind (str): The theme.

    Returns:
        bool: True when the themed look is drawn (not "Standard").
    """
    ss = st.session_state
    sync_preferences()
    try:
        from toolbox import page_themes
        st.html(page_themes.theme_css(kind, font_size=ss.pref_font, mode=ss.pref_look))
        if ss.pref_look == "role":
            st.logo(page_themes.emblem_svg(kind, 96), size="large")
    except Exception:                                   # a look must never break the page
        pass
    return ss.pref_look == "role"


def apply_look():
    """
    Add the page look (colours, fonts, background for the role) and the text size to the page.

    Inputs:
        None.

    Returns:
        str: The theme key in use.
    """
    ss = st.session_state
    sync_preferences()
    key = current_look()
    try:
        st.html(role_themes.css(key, font_size=ss.pref_font, mode=ss.pref_look))
    except Exception:                                   # a look must never break the page
        pass
    if ss.pref_look == "role":
        try:                                            # the role's emblem as the app's logo (top of the sidebar)
            st.logo(hero_themes.logo_svg(ss.get("role", ""), current_theme(), size=96), size="large")
        except Exception:
            pass
    return key


def save_preferences(**fields):
    """
    Store preferences on the signed-in account (display_name, preferred_role, theme_mode, font_size).

    Inputs:
        **fields: The fields to change.

    Returns:
        dict: The updated public user.

    Raises:
        ToolboxError: If nobody is signed in or the database refuses the change.
    """
    ss = st.session_state
    user = ss.get("user")
    if not user:
        raise ToolboxError("Please sign in first.")
    row = database.update_user(user["id"], **fields)
    database.audit(user["id"], "update_preferences", target=f"user:{user['id']}", details=sorted(fields))
    ss.user = auth.public_user(row)
    if "theme_mode" in fields:
        ss.pref_look = _valid(fields["theme_mode"], LOOKS, "role")
        ss.pop("look_mode", None)
    if "font_size" in fields:
        ss.pref_font = _valid(fields["font_size"], SIZES, "medium")
        ss.pop("font_size", None)
    return ss.user


def token_meter():
    """
    Show the signed-in user's token allowance (a bar, plus a warning when low or used up).

    Inputs:
        None.

    Returns:
        dict | None: The quotas.status() dict, or None when it cannot be read.
    """
    user = st.session_state.get("user")
    if not user:
        return None
    try:
        info = quotas.status(user["id"])
    except ToolboxError:
        st.caption("Token allowance: not available right now.")
        return None
    if info["unlimited"]:
        st.caption(f"🎟 {quotas.describe(info)}")
        return info
    st.progress(min(info["used_tokens"] / max(int(info["quota_tokens"]), 1), 1.0),
                text=f"🎟 {info['remaining']:,} of {int(info['quota_tokens']):,} tokens left")
    if info["level"] == "exhausted":
        st.error("Your tokens are used up." + (" Your request is waiting for an admin."
                                               if info["pending_request"] else ""))
        st.page_link("app_pages/account.py", label="Request more tokens", icon=":material/add_circle:")
    elif info["level"] == "low":
        st.warning("Your tokens are running low.")
    return info


def account_box():
    """
    The sidebar account box: who is signed in, the token meter and the sign-out button.

    Inputs:
        None.

    Returns:
        None.
    """
    user = st.session_state.get("user")
    if not user:
        return
    with st.sidebar:
        with st.container(border=True, key="account_box"):
            name = user.get("display_name") or user["email"].split("@")[0]
            st.markdown(f"**{name}**" + (" · :blue-badge[Admin]" if auth.is_admin(user) else ""))
            st.caption(user["email"])
            token_meter()
            if st.button("Sign out", icon=":material/logout:", key="sign_out", width="stretch"):
                sign_out()
