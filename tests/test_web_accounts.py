"""
tests/test_web_accounts.py

Tests for the account pages of the web app (Streamlit AppTest, fake AI, throwaway database and
e-mail outbox - no network, no real e-mail):
  - Sign in page: create an account -> confirm the e-mail with the code from the outbox -> signed in;
    sign in with an e-mailed one-time code; forgot password -> reset with a code -> signed in;
    ADMIN_EMAILS makes an account an admin
  - My account: token numbers, a renewal request (admins are e-mailed), profile and look
    preferences saved on the account, password change
  - Admin: only admins get the page; approving a renewal request adds the tokens and e-mails the
    user; suspending an account signs that user out on their next click
  - Sign out returns to the sign-in page

How to run (from any folder):  python tests/test_web_accounts.py
It needs no network and no AI model and prints "FAILURES: 0" when everything passes.
"""


def _find_project_root():
    """
    Find the project folder (the one that contains assistant_5.py), so the tests run from anywhere.

    Inputs:
        None (starts from this file's folder and walks up).

    Returns:
        str: The project folder.

    Raises:
        SystemExit: If assistant_5.py cannot be found above this file.
    """
    from pathlib import Path as _Path
    for folder in _Path(__file__).resolve().parents:
        if (folder / "assistant_5.py").is_file():
            return str(folder)
    raise SystemExit("Could not find assistant_5.py above " + str(_Path(__file__).resolve()))


PROJECT_ROOT = _find_project_root()

import logging
import os
import re
import shutil
import sys
import tempfile
from datetime import timedelta
from pathlib import Path
from types import SimpleNamespace as NS

sys.path.insert(0, PROJECT_ROOT)
os.chdir(PROJECT_ROOT)
logging.getLogger("streamlit").setLevel(logging.ERROR)
TEMP = tempfile.mkdtemp(prefix="assistant5_accounts_test_")
os.environ["DATABASE_URL"] = f"sqlite:///{(Path(TEMP) / 'accounts.db').as_posix()}"
os.environ["MAIL_OUTBOX_DIR"] = str(Path(TEMP) / "outbox")
os.environ["MAIL_OUTBOX_ONLY"] = "1"                  # never send real e-mail, whatever .env says
os.environ["AUTH_SECRET"] = "accounts-test-secret"
os.environ["ADMIN_EMAILS"] = "boss@example.com"
for name in ("SMTP_USER", "SMTP_PASSWORD", "SHOW_CODES_WITHOUT_EMAIL", "DEFAULT_TOKEN_QUOTA"):
    os.environ.pop(name, None)

from streamlit.testing.v1 import AppTest

from toolbox import ai_provider as ap, auth, database, mailer, quotas

fails = 0
APP_FILE = str(Path(PROJECT_ROOT) / "app.py")
GOOD = "orange kettle 42 river"


def check(label, got, expected):
    """
    Compare a result with the expected value; print and count a failure when they differ.

    Inputs:
        label (str): name of the check, printed if it fails
        got (any): the value the code produced
        expected (any): the value it should have produced

    Returns:
        None. Adds 1 to the global failure counter on a mismatch.
    """
    global fails
    if got != expected:
        fails += 1
        print(f"FAIL {label}: got {got!r}, expected {expected!r}")


def fake_chain():
    """
    A provider chain whose AI always answers "ok" (40 input + 10 output tokens).

    Inputs:
        None.

    Returns:
        ai_provider.ProviderChain: The chain.
    """
    def create(model, messages, **options):
        """
        Answer "ok".

        Inputs:
            model (str): Ignored.
            messages (list): Ignored.
            **options: Ignored.

        Returns:
            object: A chat completion.
        """
        return NS(choices=[NS(message=NS(content="ok", tool_calls=None))],
                  usage=NS(prompt_tokens=40, completion_tokens=10, total_tokens=50))

    client = NS(chat=NS(completions=NS(create=create)), models=NS(list=lambda: NS(data=[])))
    provider = ap.Provider("openai", "https://api.openai.com/v1", "test-key-not-real", "gpt-4.1-mini", client=client)
    provider.status = {"available": True, "reason": "ready"}
    return ap.ProviderChain([provider])


def open_app(user=None):
    """
    Open the app in AppTest (signed in as `user`, or on the sign-in page).

    Inputs:
        user (dict | None): A public user, or None.

    Returns:
        AppTest: The app after its first run.
    """
    at = AppTest.from_file(APP_FILE, default_timeout=60)
    at.session_state["_test_chain"] = fake_chain()
    if user:
        at.session_state["user"] = user
    at.run()
    return at


def text_of(at):
    """
    All visible text (Markdown, captions, alerts) joined.

    Inputs:
        at (AppTest): The app.

    Returns:
        str: The text.
    """
    parts = []
    for kind in ("markdown", "caption", "error", "warning", "info", "success", "title"):
        try:
            parts += [str(element.value) for element in getattr(at, kind)]
        except Exception:
            pass
    return "\n".join(parts)


def code_for(email):
    """
    The newest code e-mailed to an address (read from the outbox).

    Inputs:
        email (str): The recipient.

    Returns:
        str | None: The 6-digit code.
    """
    for message in mailer.read_outbox(100):
        if message["to"] == email:
            found = re.search(r"\b(\d{6})\b", message["subject"])
            return found.group(1) if found else None
    return None


def field(at, label, index=0):
    """
    A text input by its label (index picks among inputs with the same label).

    Inputs:
        at (AppTest): The app.
        label (str): The label.
        index (int): Which one, in page order.

    Returns:
        object: The AppTest text input.
    """
    return [t for t in at.text_input if t.label == label][index]


def button(at, label, index=0):
    """
    A button (or form submit button) by its label.

    Inputs:
        at (AppTest): The app.
        label (str): The label.
        index (int): Which one, in page order.

    Returns:
        object: The AppTest button.
    """
    return [b for b in at.button if b.label == label][index]


def allow_new_code():
    """
    Skip the 60-second wait between codes (make existing codes look older).

    Inputs:
        None.

    Returns:
        None.
    """
    with database.get_engine().begin() as connection:
        connection.execute(database.auth_codes.update().values(created_at=database._now() - timedelta(minutes=2)))


try:
    # ---------------- create an account, confirm the e-mail ----------------
    at = open_app()
    check("sign-in page", [t.label for t in at.tabs][:4], ["Sign in", "E-mail me a code", "Create account",
                                                          "Forgot password"])
    check("no chat before signing in", len(at.chat_input), 0)
    field(at, "Your name (optional)").set_value("Alex")
    at.text_input(key="signup_email").set_value("Alex@Example.com")
    field(at, "Password", 1).set_value(GOOD)
    field(at, "Password again").set_value(GOOD)
    button(at, "Create account").click().run()
    check("account created, waiting for the code", at.session_state.get("signin_verify_email"), "alex@example.com")
    check("outbox notice", "outbox" in text_of(at), True)
    check("honest: no e-mail was sent, no 'on its way'", ("no e-mail was sent" in text_of(at),
                                                         any("on its way" in str(m.value) for m in at.success)),
          (True, False))
    field(at, "6-digit code").set_value("000000" if code_for("alex@example.com") != "000000" else "111111")
    button(at, "Confirm and sign in").click().run()
    check("wrong code refused", "not right" in text_of(at), True)
    field(at, "6-digit code").set_value(code_for("alex@example.com"))
    button(at, "Confirm and sign in").click().run()
    check("confirmed and signed in", (at.session_state.user["email"], at.session_state.user["is_verified"],
                                      len(at.chat_input)), ("alex@example.com", True, 1))
    check("not an admin", at.session_state.admin, False)
    alex = at.session_state.user

    # ---------------- sign out ----------------
    at.button(key="sign_out").click().run()
    check("signed out", (at.session_state.get("user"), len(at.chat_input)), (None, 0))
    check("signed-out message", "signed out" in text_of(at), True)

    # ---------------- one-time code sign-in ----------------
    at = open_app()
    at.text_input(key="otp_email").set_value("alex@example.com")
    button(at, "E-mail me a code").click().run()
    check("code requested", at.session_state.get("signin_otp_email"), "alex@example.com")
    field(at, "6-digit code").set_value(code_for("alex@example.com"))
    button(at, "Sign in", 1).click().run()
    check("signed in with a code", at.session_state.user["email"], "alex@example.com")

    # ---------------- forgot password ----------------
    at = open_app()
    allow_new_code()
    at.text_input(key="reset_email").set_value("alex@example.com")
    button(at, "E-mail me a reset code").click().run()
    field(at, "6-digit code").set_value(code_for("alex@example.com"))
    field(at, "New password").set_value("silver piano 77 meadow")
    field(at, "New password again").set_value("silver piano 77 meadow")
    button(at, "Save the new password").click().run()
    check("reset and signed in", at.session_state.user["email"], "alex@example.com")
    check("new password works", auth.sign_in_password("alex@example.com", "silver piano 77 meadow")["id"], alex["id"])

    # ---------------- ADMIN_EMAILS makes an admin ----------------
    database.create_user("boss@example.com", password_hash=auth.hash_password(GOOD), is_verified=True)
    boss_app = open_app()
    boss_app.text_input(key="signin_email").set_value("boss@example.com")
    field(boss_app, "Password").set_value(GOOD)
    button(boss_app, "Sign in").click().run()
    check("admin from ADMIN_EMAILS", (boss_app.session_state.user["role"], boss_app.session_state.admin),
          ("admin", True))
    boss = boss_app.session_state.user

    # ---------------- My account ----------------
    at = open_app(auth.public_user(database.get_user(alex["id"])))
    at.switch_page("app_pages/account.py").run()
    check("account page", ("My account" in text_of(at), [e.value for e in at.exception]), (True, []))
    check("token numbers shown", any(m.label == "Allowance" for m in at.metric), True)
    at.number_input[0].set_value(20_000)
    at.text_area[0].set_value("Finishing my project")
    button(at, "Send request").click().run()
    pending = quotas.pending_requests()
    check("renewal request stored", [(r["email"], r["requested_tokens"]) for r in pending],
          [("alex@example.com", 20_000)])
    check("pending request shown", "waiting for an admin" in text_of(at), True)
    field(at, "Favourite assistant role (used when the chat starts)").set_value("a patient maths teacher")
    next(r for r in at.radio if r.label == "Page look").set_value("standard")
    next(s for s in at.select_slider if s.label == "Text size").set_value("large")
    button(at, "Save").click().run()
    saved = database.get_user(alex["id"])
    check("preferences saved", (saved["preferred_role"], saved["theme_mode"], saved["font_size"]),
          ("a patient maths teacher", "standard", "large"))
    check("preferences in use", (at.session_state.pref_look, at.session_state.pref_font), ("standard", "large"))
    field(at, "Current password").set_value("silver piano 77 meadow")
    field(at, "New password").set_value("violet canyon 31 harbor")
    field(at, "New password again").set_value("violet canyon 31 harbor")
    button(at, "Change password").click().run()
    check("password changed", auth.sign_in_password("alex@example.com", "violet canyon 31 harbor")["id"], alex["id"])
    again = open_app()
    again.text_input(key="signin_email").set_value("alex@example.com")
    field(again, "Password").set_value("violet canyon 31 harbor")
    button(again, "Sign in").click().run()
    check("favourite role used on sign-in", again.session_state.role, "a patient maths teacher")
    check("saved look used on sign-in", (again.session_state.pref_look, again.session_state.pref_font),
          ("standard", "large"))

    # ---------------- Admin ----------------
    check("normal users get no admin rights", again.session_state.admin, False)
    boss_app.switch_page("app_pages/admin.py").run()
    check("admin banner while e-mail is not set up", any("E-mail is not set up" in str(w.value)
                                                         for w in boss_app.warning), True)
    check("admin page opens", ("Admin" in text_of(boss_app), [e.value for e in boss_app.exception]), (True, []))
    check("dashboard numbers", any(m.label == "Waiting requests" for m in boss_app.metric), True)
    request_id = pending[0]["id"]
    boss_app.number_input(key=f"grant_{request_id}").set_value(30_000)
    boss_app.text_input(key=f"note_{request_id}").set_value("Enjoy")
    boss_app.button(key=f"approve_{request_id}").click().run()
    decided = database.list_renewal_requests(user_id=alex["id"])[0]
    check("request approved with the chosen amount", (decided["status"], decided["granted_tokens"]),
          ("approved", 30_000))
    check("allowance increased", database.get_quota(alex["id"])["quota_tokens"], database.DEFAULT_QUOTA + 30_000)
    import time as _time
    for _ in range(50):                                   # the e-mail is sent in the background
        if any(m["to"] == "alex@example.com" and "approved" in m["subject"] for m in mailer.read_outbox(100)):
            break
        _time.sleep(0.1)
    check("user e-mailed about the decision",
          any(m["to"] == "alex@example.com" and "approved" in m["subject"] for m in mailer.read_outbox(100)), True)
    boss_app.text_input(key="admin_search").set_value("alex")
    boss_app.run()
    boss_app.button(key=f"status_{alex['id']}").click().run()
    check("account suspended", database.get_user(alex["id"])["status"], "suspended")
    again.run()
    check("suspended user is signed out", (again.session_state.get("user"), len(again.chat_input)), (None, 0))
    check("audit trail", {"approve_renewal", "suspend_user"} <= {r["action"] for r in database.list_audit()}, True)
except Exception as error:                                    # an unexpected crash counts as a failure
    import traceback
    traceback.print_exc()
    fails += 1
    print(f"FAIL unexpected error: {type(error).__name__}: {error}")
finally:
    try:
        for cached in list(database._engines.values()):
            cached.dispose()
        database.reset_engines()
    except Exception:
        pass
    shutil.rmtree(TEMP, ignore_errors=True)

print(f"FAILURES: {fails}")
sys.exit(1 if fails else 0)
