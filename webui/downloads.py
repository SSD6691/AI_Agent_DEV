"""
webui/downloads.py

The "Download chat" box of the web app, shared by the Chat page (the current chat) and
My account -> History (a saved conversation).

What happens in this file:
  - download_box(chat, key) draws: a format picker (Word, PDF, Excel, PowerPoint, web page, Markdown, text,
    CSV, JSON, PNG, JPEG), a "Leave out generated passwords and PINs" checkbox (ticked by default),
    a "Prepare file" button and, once prepared, the download button.
  - The file is built by toolbox/chat_export.py only when "Prepare file" is pressed (building a PDF or
    pictures on every page refresh would slow the app down). A prepared file is kept for that exact
    chat, format and checkbox; any change asks to prepare again.
  - Errors are shown as a friendly message; they never break the page.
"""

import hashlib

import streamlit as st

from toolbox import ToolboxError, chat_export


def _signature(chat, fmt, hide):
    """
    A short fingerprint of what a prepared file was built from.

    Inputs:
        chat (dict): The chat.
        fmt (str):   The format key.
        hide (bool): Whether secrets are left out.

    Returns:
        str: A hex fingerprint.
    """
    parts = [fmt, str(hide), chat.get("role", ""), chat.get("look", "")]
    parts += [f"{m['who']}|{m['text']}|{len(m['qr'])}" for m in chat.get("messages", [])]
    return hashlib.sha256("\n".join(parts).encode("utf-8", "replace")).hexdigest()[:24]


def download_box(chat, key):
    """
    Draw the download controls for a chat.

    Inputs:
        chat (dict): A chat from chat_export.make_chat().
        key (str):   A unique key prefix for the widgets (e.g. "chat" or "history").

    Returns:
        None.
    """
    if not chat.get("messages"):
        st.caption("Nothing to download yet.")
        return
    formats = list(chat_export.FORMATS)
    fmt = st.selectbox("Format", formats, format_func=lambda f: chat_export.FORMATS[f][0], key=f"{key}_export_fmt")
    hide = st.checkbox("Leave out generated passwords and PINs", value=True, key=f"{key}_export_hide",
                       help="Answers with a generated password, PIN or Wi-Fi QR code are replaced by a short note.")
    signature = _signature(chat, fmt, hide)
    store = f"{key}_export_file"
    if st.button("Prepare file", icon=":material/description:", key=f"{key}_export_go"):
        try:
            with st.spinner("Preparing the file…"):
                data, name, mime = chat_export.export(chat, fmt, hide_secrets=hide)
            st.session_state[store] = {"signature": signature, "data": data, "name": name, "mime": mime}
        except ToolboxError as error:
            st.session_state.pop(store, None)
            st.error(str(error))
        except Exception as error:                     # never let a download break the page
            st.session_state.pop(store, None)
            st.error(f"Could not prepare the file: {type(error).__name__}")
    ready = st.session_state.get(store)
    if ready and ready.get("signature") == signature:
        st.download_button(f"Download {ready['name']}", data=ready["data"], file_name=ready["name"],
                           mime=ready["mime"], icon=":material/download:", key=f"{key}_export_dl",
                           type="primary")
    elif ready:
        st.caption("The chat or the choice changed – press **Prepare file** again.")
