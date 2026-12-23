"""
toolbox/mailer.py

Sends the app's e-mails: sign-up verification codes, one-time login codes (OTP), password-reset
codes and notifications (for example "your token renewal was approved").

How it works
  - Mail goes out through SMTP. The settings come from environment variables (app.py copies
    Streamlit secrets into the environment, assistant_5.py reads .env):
        SMTP_HOST      default "smtp.gmail.com"
        SMTP_PORT      default 587 (STARTTLS); 465 = SSL from the start
        SMTP_USER      the sending account, e.g. "yourname@gmail.com"
        SMTP_PASSWORD  for Gmail: a 16-character App Password (NOT the normal Gmail password)
        MAIL_FROM      the From address (default: SMTP_USER)
        MAIL_FROM_NAME the From name (default: the app name, "विद्यावर्धिनी सखा")
        APP_URL        the web app's address, mentioned in e-mails (optional)
  - MAIL_OUTBOX_ONLY=1 saves every e-mail to the outbox even when SMTP is set up (used by the tests).
  - When SMTP is NOT configured, nothing is sent: the e-mail is saved as an .eml file in the
    outbox folder (MAIL_OUTBOX_DIR, default data/outbox) so the owner can still see codes while
    setting things up. The result says {"delivered": False, "method": "outbox", ...}.
  - A Gmail App Password is shown by Google in four groups ("abcd efgh ijkl mnop"); the spaces are removed
    automatically, so it can be pasted as shown.
  - A dropped connection or a time-out is tried once more after a short pause (codes must arrive).
  - check_connection() logs in to the mail server without sending anything (Admin → E-mail).
  - Notifications that nobody waits for can be sent in the background (a small thread pool), so
    the web page does not freeze while the mail server answers. Codes are sent directly, so the
    user is told at once if sending failed.

Main functions (all return plain dicts; problems raise MailError, a ToolboxError):
  is_configured()                         -> bool
  check_connection()                      -> {"ok": bool, "message": str} (logs in, sends nothing)
  settings_summary()                      -> dict (no password)
  send_email(to, subject, text, html=None) -> {"delivered", "method", "to", "path"?}
  send_in_background(to, subject, text, html=None) -> concurrent.futures.Future
  code_email(purpose, code, minutes)      -> (subject, text, html)
  send_code(to, purpose, code, minutes)   -> send_email() result
  read_outbox(limit=20)                   -> list of {"to", "subject", "text", "path"} (newest first)

Example:
  from toolbox import mailer
  mailer.send_code("someone@example.com", "login", "482913", 10)
"""

import html as html_lib
import os
import re
import smtplib
import ssl
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from email import policy
from email.message import EmailMessage
from email.parser import BytesParser
from email.utils import formataddr, make_msgid
from pathlib import Path

from toolbox import APP_NAME, ToolboxError

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_OUTBOX = PROJECT_ROOT / "data" / "outbox"
SMTP_TIMEOUT = 20                     # seconds to wait for the mail server
EMAIL_PATTERN = re.compile(r"^[A-Za-z0-9._%+\-']+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$")

PURPOSE_TEXT = {
    "verify_email": ("Confirm your email address", "Use this code to confirm your email address and finish signing up"),
    "login": ("Your sign-in code", "Use this code to sign in"),
    "reset_password": ("Reset your password", "Use this code to choose a new password"),
}

_executor = None
_executor_lock = threading.Lock()
_outbox_lock = threading.Lock()


class MailError(ToolboxError):
    """
    An e-mail could not be sent (bad address, mail server refused, network problem).

    Inputs (constructor):
        message (str): A clear explanation for the user (never contains the SMTP password).

    Output:
        The exception object.
    """


def _setting(name, default=""):
    """
    Read one mail setting from the environment (trimmed).

    Inputs:
        name (str):    The environment variable.
        default (str): Value when it is missing or empty.

    Returns:
        str: The value.
    """
    return (os.environ.get(name) or "").strip() or default


def _password():
    """
    The SMTP password; spaces are removed when it is a Gmail App Password (Google shows it as 4 groups of 4).

    Inputs:
        None.

    Returns:
        str: The password.
    """
    password = _setting("SMTP_PASSWORD")
    compact = password.replace(" ", "")
    if "gmail" in _setting("SMTP_HOST", "smtp.gmail.com").lower() and len(compact) == 16:
        return compact
    return password


def is_configured():
    """
    Whether real e-mail sending is set up (SMTP_USER and SMTP_PASSWORD are present). MAIL_OUTBOX_ONLY=1 forces
    the outbox whatever the settings say (the test suites use it, so they never send real e-mail).

    Inputs:
        None.

    Returns:
        bool: True when e-mails will really be sent.
    """
    if _setting("MAIL_OUTBOX_ONLY").lower() in ("1", "true", "yes", "on"):
        return False
    return bool(_setting("SMTP_USER") and _setting("SMTP_PASSWORD"))


def settings_summary():
    """
    The current mail settings for display (the password is never included).

    Inputs:
        None.

    Returns:
        dict: {"configured": bool, "host": str, "port": int, "user": str, "from": str, "outbox": str}
    """
    try:
        port = int(_setting("SMTP_PORT", "587"))
    except ValueError:
        port = 587
    return {"configured": is_configured(), "host": _setting("SMTP_HOST", "smtp.gmail.com"), "port": port,
            "user": _setting("SMTP_USER"), "from": _setting("MAIL_FROM", _setting("SMTP_USER")),
            "outbox": str(_outbox_folder())}


def _outbox_folder():
    """
    The folder where unsent e-mails are saved.

    Inputs:
        None.

    Returns:
        Path: MAIL_OUTBOX_DIR or data/outbox.
    """
    custom = _setting("MAIL_OUTBOX_DIR")
    return Path(custom) if custom else DEFAULT_OUTBOX


def _mask(text):
    """
    Remove the SMTP password from a message (mail servers sometimes echo what they received).

    Inputs:
        text (str): The text.

    Returns:
        str: The text with the password replaced.
    """
    secret = _setting("SMTP_PASSWORD")
    text = str(text)
    if secret:
        text = text.replace(secret, "…(hidden)")
    return text[:300]


def _clean_address(address):
    """
    Check an e-mail address (also blocks header injection with line breaks).

    Inputs:
        address (str): The address.

    Returns:
        str: The trimmed address.

    Raises:
        MailError: If it is not a valid single address.
    """
    value = str(address or "").strip()
    if not value or len(value) > 254 or any(ch in value for ch in "\r\n,;<>") or not EMAIL_PATTERN.match(value):
        raise MailError(f"'{value[:60]}' is not a valid e-mail address.")
    return value


def _build_message(to, subject, text, html=None):
    """
    Build the e-mail (plain text, plus an HTML version when given).

    Inputs:
        to (str):          Recipient (already checked).
        subject (str):     Subject line.
        text (str):        Plain-text body.
        html (str | None): HTML body.

    Returns:
        EmailMessage: The message.
    """
    sender = _setting("MAIL_FROM", _setting("SMTP_USER", "assistant5@localhost"))
    message = EmailMessage()
    message["From"] = formataddr((_setting("MAIL_FROM_NAME", APP_NAME), sender))
    message["To"] = to
    message["Subject"] = " ".join(str(subject or "").split())[:200]       # no line breaks in headers
    message["Message-ID"] = make_msgid(domain=sender.split("@")[-1] if "@" in sender else "localhost")
    message.set_content(str(text or ""))
    if html:
        message.add_alternative(html, subtype="html")
    return message


def _save_to_outbox(message):
    """
    Save an e-mail as an .eml file instead of sending it.

    Inputs:
        message (EmailMessage): The message.

    Returns:
        str: The file path.

    Raises:
        MailError: If the file cannot be written.
    """
    folder = _outbox_folder()
    try:
        with _outbox_lock:
            folder.mkdir(parents=True, exist_ok=True)
            stamp = time.strftime("%Y%m%d-%H%M%S")
            index = len(list(folder.glob(f"{stamp}-*.eml")))
            path = folder / f"{stamp}-{index:03d}.eml"
            path.write_bytes(message.as_bytes(policy=policy.SMTP))
    except OSError as error:
        raise MailError(f"Could not save the e-mail to the outbox: {error}") from None
    return str(path)


def send_email(to, subject, text, html=None):
    """
    Send one e-mail (or save it to the outbox when SMTP is not configured).

    Inputs:
        to (str):          Recipient address.
        subject (str):     Subject line.
        text (str):        Plain-text body.
        html (str | None): Optional HTML body.

    Returns:
        dict: {"delivered": bool, "method": "smtp" | "outbox", "to": str, "path": str (outbox only)}

    Raises:
        MailError: If the address is invalid or the mail server refuses / cannot be reached.
    """
    to = _clean_address(to)
    message = _build_message(to, subject, text, html)
    if not is_configured():
        return {"delivered": False, "method": "outbox", "to": to, "path": _save_to_outbox(message)}
    host = _setting("SMTP_HOST", "smtp.gmail.com")
    try:
        port = int(_setting("SMTP_PORT", "587"))
    except ValueError:
        raise MailError("SMTP_PORT must be a number (587 or 465).") from None
    try:
        for attempt in range(2):                       # one more try after a dropped connection or time-out
            try:
                _deliver(host, port, message)
                break
            except (smtplib.SMTPServerDisconnected, smtplib.SMTPConnectError, TimeoutError, ConnectionError):
                if attempt:
                    raise
                time.sleep(2)
    except smtplib.SMTPAuthenticationError:
        raise MailError("The mail server refused the login. For Gmail, SMTP_PASSWORD must be an App Password "
                        "(Google Account -> Security -> 2-Step Verification -> App passwords).") from None
    except smtplib.SMTPRecipientsRefused:
        raise MailError(f"The mail server refused the address {to}.") from None
    except (smtplib.SMTPException, OSError, ssl.SSLError) as error:
        raise MailError(f"The e-mail could not be sent ({type(error).__name__}: {_mask(error)}).") from None
    return {"delivered": True, "method": "smtp", "to": to}


def _deliver(host, port, message=None):
    """
    Open the SMTP connection, log in and (when a message is given) send it.

    Inputs:
        host (str):                    The mail server.
        port (int):                    465 = SSL from the start; anything else = STARTTLS.
        message (EmailMessage | None): The e-mail (None = only log in).

    Returns:
        None.

    Raises:
        smtplib.SMTPException, OSError, ssl.SSLError: Whatever the server or network reports.
    """
    user, password = _setting("SMTP_USER"), _password()
    context = ssl.create_default_context()
    if port == 465:
        with smtplib.SMTP_SSL(host, port, timeout=SMTP_TIMEOUT, context=context) as server:
            server.login(user, password)
            if message is not None:
                server.send_message(message)
        return
    with smtplib.SMTP(host, port, timeout=SMTP_TIMEOUT) as server:
        server.ehlo()
        server.starttls(context=context)
        server.ehlo()
        server.login(user, password)
        if message is not None:
            server.send_message(message)


def check_connection():
    """
    Check the mail settings by logging in to the mail server - nothing is sent.

    Inputs:
        None.

    Returns:
        dict: {"ok": bool, "message": str (what worked or what to fix; never the password)}.
    """
    if not is_configured():
        return {"ok": False, "message": "E-mail is not set up: add SMTP_USER and SMTP_PASSWORD to .env (or the "
                                        "app's secrets) and restart the app."}
    host = _setting("SMTP_HOST", "smtp.gmail.com")
    try:
        port = int(_setting("SMTP_PORT", "587"))
        _deliver(host, port)
        return {"ok": True, "message": f"Logged in to {host}:{port} as {_setting('SMTP_USER')} - codes will be sent."}
    except ValueError:
        return {"ok": False, "message": "SMTP_PORT must be a number (587 or 465)."}
    except smtplib.SMTPAuthenticationError:
        return {"ok": False, "message": "The mail server refused the login. For Gmail, SMTP_PASSWORD must be a "
                                        "16-letter App Password (myaccount.google.com/apppasswords), not the normal "
                                        "password, and 2-Step Verification must be on."}
    except (smtplib.SMTPException, OSError, ssl.SSLError) as error:
        return {"ok": False, "message": f"Could not reach the mail server ({type(error).__name__}: {_mask(error)})."}


def _get_executor():
    """
    The shared background pool for e-mails (2 threads; created on first use).

    Inputs:
        None.

    Returns:
        ThreadPoolExecutor: The pool.
    """
    global _executor
    with _executor_lock:
        if _executor is None:
            _executor = ThreadPoolExecutor(max_workers=2, thread_name_prefix="mailer")
        return _executor


def send_in_background(to, subject, text, html=None):
    """
    Send an e-mail without waiting (for notifications). Errors are kept in the returned future.

    Inputs:
        to (str):          Recipient address.
        subject (str):     Subject line.
        text (str):        Plain-text body.
        html (str | None): Optional HTML body.

    Returns:
        concurrent.futures.Future: Its result() is the send_email() result (or raises MailError).
    """
    return _get_executor().submit(send_email, to, subject, text, html)


def _wrap_html(heading, body_html):
    """
    A simple, accessible HTML e-mail layout.

    Inputs:
        heading (str):   The heading (plain text; escaped here).
        body_html (str): Inner HTML (already safe).

    Returns:
        str: The HTML document.
    """
    app_url = _setting("APP_URL")
    footer = (f'<p style="color:#555;font-size:13px">Open the app: <a href="{html_lib.escape(app_url)}">'
              f'{html_lib.escape(app_url)}</a></p>') if app_url else ""
    return ('<!doctype html><html><body style="margin:0;background:#f4f4f7;font-family:Segoe UI,Arial,sans-serif">'
            '<div style="max-width:520px;margin:24px auto;background:#ffffff;border-radius:12px;padding:28px;'
            'color:#1f2937">'
            f'<h1 style="font-size:20px;margin:0 0 16px">{html_lib.escape(heading)}</h1>{body_html}{footer}'
            '<p style="color:#555;font-size:13px">If you did not ask for this, you can ignore this e-mail.</p>'
            '</div></body></html>')


def code_email(purpose, code, minutes=10):
    """
    The subject and bodies of a one-time code e-mail.

    Inputs:
        purpose (str): "verify_email", "login" or "reset_password".
        code (str):    The code (digits).
        minutes (int): Minutes until it expires.

    Returns:
        tuple[str, str, str]: (subject, plain text, html)

    Raises:
        MailError: If the purpose is unknown or the code is not digits.
    """
    if purpose not in PURPOSE_TEXT:
        raise MailError(f"Unknown e-mail purpose {purpose!r}.")
    code = str(code)
    if not code.isdigit():
        raise MailError("The code must contain only digits.")
    subject, line = PURPOSE_TEXT[purpose]
    subject = f"{subject}: {code}"
    text = (f"{line}:\n\n    {code}\n\nThe code expires in {minutes} minutes and works once.\n"
            f"Never share it with anyone - {APP_NAME} will never ask you for it.\n\n"
            "If you did not ask for this, you can ignore this e-mail.")
    if _setting("APP_URL"):
        text += f"\n\nOpen the app: {_setting('APP_URL')}"
    spaced = " ".join(code)
    html = _wrap_html(PURPOSE_TEXT[purpose][0],
                      f'<p>{html_lib.escape(line)}:</p>'
                      f'<p style="font-size:32px;font-weight:700;letter-spacing:6px;background:#eef2ff;'
                      f'color:#312e81;padding:14px 18px;border-radius:8px;text-align:center" '
                      f'aria-label="Code {html_lib.escape(spaced)}">{html_lib.escape(code)}</p>'
                      f'<p>The code expires in {int(minutes)} minutes and works once. Never share it.</p>')
    return subject, text, html


def send_code(to, purpose, code, minutes=10):
    """
    Send a one-time code e-mail (directly, so the caller learns at once whether it worked).

    Inputs:
        to (str):      Recipient.
        purpose (str): "verify_email", "login" or "reset_password".
        code (str):    The code.
        minutes (int): Minutes until it expires.

    Returns:
        dict: send_email() result.

    Raises:
        MailError: If sending fails.
    """
    subject, text, html = code_email(purpose, code, minutes)
    return send_email(to, subject, text, html)


def notification_email(heading, lines):
    """
    The plain-text and HTML bodies of a short notification.

    Inputs:
        heading (str):     The heading (also used as the subject).
        lines (list[str]): Paragraphs (plain text).

    Returns:
        tuple[str, str, str]: (subject, plain text, html)
    """
    paragraphs = [str(line) for line in (lines or [])]
    text = heading + "\n\n" + "\n\n".join(paragraphs)
    if _setting("APP_URL"):
        text += f"\n\nOpen the app: {_setting('APP_URL')}"
    html = _wrap_html(heading, "".join(f"<p>{html_lib.escape(p)}</p>" for p in paragraphs))
    return heading, text, html


def read_outbox(limit=20):
    """
    Read the newest e-mails saved in the outbox (for the owner while SMTP is not set up, and for tests).

    Inputs:
        limit (int): Most e-mails to return.

    Returns:
        list[dict]: [{"to", "subject", "text", "path"}], newest first.
    """
    folder = _outbox_folder()
    if not folder.is_dir():
        return []
    found = []
    for path in sorted(folder.glob("*.eml"), reverse=True)[:max(int(limit), 0)]:
        try:
            message = BytesParser(policy=policy.default).parsebytes(path.read_bytes())
            body = message.get_body(preferencelist=("plain",))
            found.append({"to": message["To"], "subject": message["Subject"],
                          "text": body.get_content() if body else "", "path": str(path)})
        except (OSError, ValueError, LookupError):
            continue
    return found
