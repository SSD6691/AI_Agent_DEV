"""
app_pages/password.py

The 🔐 Strong password page of the web app (signed-in users): makes passwords, passphrases and PINs with the
operating system's secure random generator (toolbox/password_generator.py) and checks how strong a password is.
No AI is used; your history keeps only the kind and strength of what was made, never the password.

What the page shows:
    Look      - the cryptographic "matrix" theme (toolbox/page_themes.py): green on black, a monospace font,
                falling code (katakana, digits, binary) behind the page and a padlock emblem.
    Kind      - Password, Passphrase, PIN or "Check a password".
    Password  - length (8-128), uppercase / lowercase / digits / symbols, leave out look-alike characters
                (0 O 1 l I ...), how many to make (1-10).
    Passphrase- number of words (4-20), separator, capital letters, an added number.
    PIN       - length (4-12); weak patterns (1234, 1111, years ...) are refused automatically.
    Check     - a password typed into a hidden field: its strength, estimated crack time and advice. It is
                checked on this computer only.
    Results   - each one in a copy box with its strength, entropy (bits) and estimated crack time.

How it works:
    - Generation and checking are done by toolbox/password_generator.py; its errors (for example a length too
      short for the chosen characters) are shown as messages.
    - The results live only in this visit's session; they are never written to the database or the logs.
    - The left panel is drawn by app.py on every page; the look follows the visitor's role and text size.

This file is run by st.navigation (app.py) as a page script; it calls render() at the end.
"""

import streamlit as st

from toolbox import ToolboxError, password_generator as pg
from toolbox import page_themes
from webui import history, session

KINDS = {"password": "Password", "passphrase": "Passphrase", "pin": "PIN", "check": "Check a password"}
STRENGTH_ICONS = {"Very weak": "🔴", "Weak": "🟠", "Reasonable": "🟡", "Strong": "🟢", "Very strong": "🟢"}


def strength_line(result):
    """
    One caption line about a password's strength.

    Inputs:
        result (dict): A password_generator result with "strength", "entropy_bits" and "estimated_crack_time".

    Returns:
        str: E.g. "🟢 Very strong · 104.9 bits · billions of years to guess".
    """
    strength = result.get("strength", "")
    return (f"{STRENGTH_ICONS.get(strength, '')} {strength} · {result.get('entropy_bits', 0)} bits · "
            f"{result.get('estimated_crack_time', '')} to guess")


def password_options():
    """
    The options for a password and the Generate action.

    Inputs:
        None.

    Returns:
        list[dict] | None: The made passwords (one dict per password), or None before Generate is pressed.

    Raises:
        ToolboxError: For impossible options (for example no character type chosen).
    """
    with st.form("pw_password_form", border=True):
        length = st.slider("Length", pg.MIN_PRESET_LENGTH, pg.MAX_LENGTH, pg.DEFAULT_LENGTH, key="pw_length")
        row = st.container(horizontal=True)
        upper = row.checkbox("A-Z", value=True, key="pw_upper")
        lower = row.checkbox("a-z", value=True, key="pw_lower")
        digits = row.checkbox("0-9", value=True, key="pw_digits")
        symbols = row.checkbox("Symbols !@#$", value=True, key="pw_symbols")
        ambiguous = st.checkbox("Leave out look-alike characters (0 O 1 l I | ` ' \")", key="pw_ambiguous")
        count = st.number_input("How many", 1, 10, 1, key="pw_count")
        if not st.form_submit_button("Generate", type="primary", icon=":material/password:"):
            return None
    result = pg.generate_password(length=int(length), uppercase=upper, lowercase=lower, digits=digits,
                                  symbols=symbols, exclude_ambiguous=ambiguous, count=int(count))
    return split_many(result, "password", "passwords")


def split_many(result, single, plural):
    """
    Turn a generator result (one item, or several under a plural key) into a list of single results.

    Inputs:
        result (dict): The generator's answer.
        single (str):  The key of one item, e.g. "password".
        plural (str):  The key of several items, e.g. "passwords".

    Returns:
        list[dict]: [{single: value, "strength", "entropy_bits", "estimated_crack_time", ...}].
    """
    if plural in result and isinstance(result[plural], list):
        shared = {k: v for k, v in result.items() if k != plural}
        return [{**shared, single: value} if not isinstance(value, dict) else {**shared, **value}
                for value in result[plural]]
    return [result]


def passphrase_options():
    """
    The options for a passphrase and the Generate action.

    Inputs:
        None.

    Returns:
        list[dict] | None: The made passphrase, or None before Generate is pressed.
    """
    with st.form("pw_phrase_form", border=True):
        words = st.slider("Words", 4, 20, 6, key="pw_words")
        separator = st.segmented_control("Separator", ["-", ".", "_", " "], default="-", key="pw_separator",
                                         required=True, format_func=lambda s: "space" if s == " " else s)
        row = st.container(horizontal=True)
        capitalize = row.checkbox("Capital letters", key="pw_capitalize")
        number = row.checkbox("Add a number", key="pw_number")
        if not st.form_submit_button("Generate", type="primary", icon=":material/key:"):
            return None
    return [pg.generate_passphrase(words=int(words), separator=separator or "-", capitalize=capitalize,
                                   add_number=number)]


def pin_options():
    """
    The options for a PIN and the Generate action.

    Inputs:
        None.

    Returns:
        list[dict] | None: The made PIN(s), or None before Generate is pressed.
    """
    with st.form("pw_pin_form", border=True):
        length = st.slider("Digits", 4, 12, 6, key="pw_pin_length")
        count = st.number_input("How many", 1, 10, 1, key="pw_pin_count")
        if not st.form_submit_button("Generate", type="primary", icon=":material/pin:"):
            return None
    return split_many(pg.generate_pin(length=int(length), count=int(count)), "pin", "pins")


def check_tab():
    """
    Check how strong a typed password is (on this computer only).

    Inputs:
        None.

    Returns:
        None.
    """
    password = st.text_input("Password to check", type="password", key="pw_check_text", max_chars=pg.MAX_LENGTH,
                             help="Checked here only: it is not sent to any AI and not saved.")
    if not password:
        st.caption("Type a password to see its strength.")
        return
    result = pg.check_password_strength(password)
    with st.container(border=True):
        st.markdown(f"**{strength_line(result)}**")
        kinds = [name for key, name in (("has_uppercase", "A-Z"), ("has_lowercase", "a-z"), ("has_digits", "0-9"),
                                        ("has_symbols", "symbols")) if result.get(key)]
        st.caption(f"{result.get('length', len(password))} characters · uses: {', '.join(kinds) or 'nothing'}")
        for tip in result.get("suggestions") or []:
            st.markdown(f"- {tip}")


def show_results(results, key):
    """
    Show made passwords, passphrases or PINs, each in a copy box with its strength.

    Inputs:
        results (list[dict]): From the options functions.
        key (str):            "password", "passphrase" or "pin".

    Returns:
        None.
    """
    for result in results:
        with st.container(border=True):
            st.code(str(result.get(key, "")), language=None)
            st.caption(strength_line(result))
            if result.get("warning"):
                st.caption(f"ℹ️ {result['warning']}")


def render():
    """
    Draw the Strong password page.

    Inputs:
        None.

    Returns:
        None.
    """
    ss = st.session_state
    themed = session.apply_tool_theme("matrix")       # toolbox/page_themes.py
    if not session.refresh_user():
        st.stop()
    st.title("Strong password", anchor=False)
    if themed:
        st.html(page_themes.banner_html("matrix"))
    st.caption("Made with your computer's secure random generator. Nothing is sent to an AI; your history keeps "
               "only the kind and strength, never the password itself.")
    kind = st.segmented_control("Kind", list(KINDS), format_func=KINDS.get, key="pw_kind", default="password",
                                required=True)
    try:
        if kind == "check":
            check_tab()
            return
        maker = {"password": password_options, "passphrase": passphrase_options, "pin": pin_options}[kind]
        started = history.timer()
        made = maker()
        if made is not None:
            ss.pw_results = {"kind": kind, "items": made}
            strengths = ", ".join(str(item.get("strength", "")) for item in made)
            history.record("password", f"Make {len(made)} {kind}(s)",                 # never the secret itself
                           f"[generated {kind} left out] · strength: {strengths}", started=started,
                           details={"kind": kind, "count": len(made),
                                    "length": made[0].get("length") or made[0].get("words")})
        if ss.get("pw_results") and ss.pw_results["kind"] == kind:
            show_results(ss.pw_results["items"], kind)
    except ToolboxError as error:
        st.error(str(error), icon=":material/error:")
    except Exception as error:                         # a generator problem must not break the page
        st.error(f"This could not be made: {type(error).__name__}: {str(error)[:200]}")


render()
