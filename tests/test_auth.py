"""
tests/test_auth.py

Tests for user accounts (toolbox/auth.py) and e-mail sending (toolbox/mailer.py).

Everything runs on a throwaway SQLite database and a temporary outbox folder; no real e-mail is
sent (a fake SMTP server class stands in for smtplib). Checked here:
  - password hashing (salted, verifies, damaged hashes refused) and the password rules
  - sign up -> code e-mailed -> confirm -> signed in; unconfirmed accounts cannot use a password
  - one-time code sign-in (OTP), wrong codes, 5-try limit, expiry, single use, resend wait, hourly limit
  - forgot password -> reset with code; change password; accounts without a password
  - no account enumeration: unknown e-mails get the same answer
  - lockout after 5 failed sign-ins; suspended accounts; ADMIN_EMAILS promotion; Google sign-in
  - mailer: outbox when SMTP is not set up, STARTTLS + login with SMTP set up, friendly
    App Password error, header-injection refused, background sending, password never in errors

How to run (from any folder):  python tests/test_auth.py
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

import os
import re
import shutil
import smtplib
import sys
import tempfile
from datetime import timedelta
from pathlib import Path

TEMP_FOLDER = tempfile.mkdtemp(prefix="assistant5_auth_test_")
os.environ["DATABASE_URL"] = f"sqlite:///{(Path(TEMP_FOLDER) / 'auth.db').as_posix()}"
os.environ["MAIL_OUTBOX_DIR"] = str(Path(TEMP_FOLDER) / "outbox")
os.environ["MAIL_OUTBOX_ONLY"] = "1"                  # never send real e-mail, whatever .env says
os.environ["AUTH_SECRET"] = "test-secret-for-hashing-codes"
for name in ("SMTP_USER", "SMTP_PASSWORD", "SMTP_HOST", "SMTP_PORT", "MAIL_FROM", "ADMIN_EMAILS",
             "SHOW_CODES_WITHOUT_EMAIL", "APP_URL", "OWNER_EMAIL"):
    os.environ.pop(name, None)

sys.path.insert(0, PROJECT_ROOT)
from toolbox import auth, database as db, mailer, ToolboxError

fails = 0
GOOD = "orange kettle 42 river"
OTHER = "silver piano 77 meadow"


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


def fails_with(label, function, reason=None, contains=""):
    """
    Check that a call raises AuthError/ToolboxError (optionally with a given .reason and message text).

    Inputs:
        label (str): name of the check
        function (callable): called with no arguments
        reason (str | None): the expected AuthError.reason (None = do not check)
        contains (str): text the message must contain

    Returns:
        ToolboxError | None: The error raised (None when the check failed).
    """
    global fails
    try:
        function()
    except ToolboxError as error:
        if reason is not None and getattr(error, "reason", None) != reason:
            fails += 1
            print(f"FAIL {label}: reason {getattr(error, 'reason', None)!r}, expected {reason!r} ({error})")
        elif contains and contains.lower() not in str(error).lower():
            fails += 1
            print(f"FAIL {label}: {error!r} does not contain {contains!r}")
        return error
    except Exception as error:
        fails += 1
        print(f"FAIL {label}: raised {type(error).__name__}: {error}")
        return None
    fails += 1
    print(f"FAIL {label}: no error raised")
    return None


def last_code(email):
    """
    The code in the newest outbox e-mail sent to an address.

    Inputs:
        email (str): The recipient.

    Returns:
        str | None: The 6-digit code, or None.
    """
    for message in mailer.read_outbox(50):
        if message["to"] == email:
            found = re.search(r"\b(\d{6})\b", message["text"])
            return found.group(1) if found else None
    return None


def allow_new_code():
    """
    Skip the 60-second resend wait (by making the newest codes look older).

    Inputs:
        None.

    Returns:
        None.
    """
    with db.get_engine().begin() as connection:
        connection.execute(db.auth_codes.update().values(created_at=db._now() - timedelta(minutes=2)))


def clear_failures():
    """
    Forget all recorded login failures (so lockout tests start clean).

    Inputs:
        None.

    Returns:
        None.
    """
    with db.get_engine().begin() as connection:
        connection.execute(db.login_events.delete().where(db.login_events.c.success.is_(False)))


class FakeSMTP:
    """
    Stands in for smtplib.SMTP / SMTP_SSL: records what the code does, can refuse the login.

    Inputs (constructor):
        host (str), port (int), timeout (float), context (ssl.SSLContext | None) - like smtplib.

    Output:
        An object usable in a "with" block, recording calls in FakeSMTP.log.
    """
    log = []
    refuse_login = False
    passwords = []
    drop_first = 0                                     # connections that drop before the login (retry test)

    def __init__(self, host, port, timeout=None, context=None):
        """
        Record the connection.

        Inputs:
            See the class description.

        Returns:
            None.
        """
        FakeSMTP.log.append(("connect", host, port))
        if FakeSMTP.drop_first:                         # the network drops this connection
            FakeSMTP.drop_first -= 1
            raise smtplib.SMTPServerDisconnected("Connection unexpectedly closed")

    def __enter__(self):
        """
        Enter the with block.

        Inputs:
            None.

        Returns:
            FakeSMTP: self.
        """
        return self

    def __exit__(self, *exc):
        """
        Leave the with block.

        Inputs:
            *exc: Exception details (ignored).

        Returns:
            bool: False (errors are not swallowed).
        """
        return False

    def ehlo(self):
        """
        Record EHLO.

        Inputs:
            None.

        Returns:
            None.
        """
        FakeSMTP.log.append(("ehlo",))

    def starttls(self, context=None):
        """
        Record STARTTLS.

        Inputs:
            context (ssl.SSLContext | None): The TLS context.

        Returns:
            None.
        """
        FakeSMTP.log.append(("starttls", context is not None))

    def login(self, user, password):
        """
        Record the login (or refuse it like Gmail does without an App Password).

        Inputs:
            user (str): The user.
            password (str): The password.

        Returns:
            None.

        Raises:
            smtplib.SMTPAuthenticationError: When refuse_login is set.
        """
        if FakeSMTP.refuse_login:
            raise smtplib.SMTPAuthenticationError(535, b"Username and Password not accepted")
        FakeSMTP.log.append(("login", user))
        FakeSMTP.passwords.append(password)

    def send_message(self, message):
        """
        Record the message.

        Inputs:
            message (EmailMessage): The e-mail.

        Returns:
            None.
        """
        FakeSMTP.log.append(("send", message["To"], message["Subject"]))


try:
    # ---------------- passwords ----------------
    stored = auth.hash_password(GOOD)
    check("hash format", stored.startswith("scrypt$"), True)
    check("password not in hash", GOOD in stored, False)
    check("salted", auth.hash_password(GOOD) != stored, True)
    check("verify right", auth.verify_password(GOOD, stored), True)
    check("verify wrong", auth.verify_password(OTHER, stored), False)
    check("damaged hash", auth.verify_password(GOOD, "scrypt$bad"), False)
    check("no hash", auth.verify_password(GOOD, None), False)
    check("good password accepted", auth.password_problems(GOOD, "sam@example.com"), [])
    check("short refused", bool(auth.password_problems("abc12", "")), True)
    check("weak refused", bool(auth.password_problems("password123", "")), True)
    check("email name refused", bool(auth.password_problems("samwise-gamgee-42!", "samwise@example.com")), True)
    check("empty refused", auth.password_problems("", ""), ["Please enter a password."])
    check("code is 6 digits", bool(re.fullmatch(r"\d{6}", auth.generate_code())), True)

    # ---------------- mailer (outbox mode) ----------------
    check("not configured", mailer.is_configured(), False)
    result = mailer.send_email("test@example.com", "Hello", "Body text")
    check("saved to outbox", (result["delivered"], result["method"]), (False, "outbox"))
    check("outbox readable", mailer.read_outbox(1)[0]["subject"], "Hello")
    fails_with("header injection refused", lambda: mailer.send_email("a@example.com\r\nBcc: x@evil.com", "s", "t"))
    fails_with("two addresses refused", lambda: mailer.send_email("a@example.com, b@example.com", "s", "t"))
    subject, text, html = mailer.code_email("login", "012345", 10)
    check("code in subject", subject.endswith("012345"), True)
    check("leading zero kept", "012345" in text and "012345" in html, True)
    fails_with("bad purpose", lambda: mailer.code_email("spam", "123456"))
    check("background send", mailer.send_in_background("bg@example.com", "Later", "x").result(timeout=10)["to"],
          "bg@example.com")

    # ---------------- sign up and confirm ----------------
    signup = auth.sign_up("Sam@Example.com", GOOD, display_name="Sam")
    check("signup code sent", signup["code_sent"], True)
    check("signup delivery outbox", signup["delivery"], "outbox")
    check("no dev code by default", "dev_code" in signup, False)
    check("signup user unverified", signup["user"]["is_verified"], False)
    check("no hash in public user", "password_hash" in signup["user"], False)
    code = last_code("sam@example.com")
    check("code e-mailed", bool(code), True)
    fails_with("password before confirming", lambda: auth.sign_in_password("sam@example.com", GOOD), "unverified")
    fails_with("weak signup", lambda: auth.sign_up("weak@example.com", "password1"), "weak_password")
    fails_with("bad email", lambda: auth.sign_up("not-an-email", GOOD), "invalid")
    fails_with("resend too soon", lambda: auth.resend_verification("sam@example.com"), "wait")
    wrong = "000000" if code != "000000" else "111111"
    fails_with("wrong confirm code", lambda: auth.verify_email("sam@example.com", wrong), "invalid",
               contains="4 tries left")
    user = auth.verify_email("sam@example.com", code[:3] + " " + code[3:])        # spaces are fine
    check("confirmed", user["is_verified"], True)
    check("confirmed user email", user["email"], "sam@example.com")
    fails_with("code used once", lambda: auth.sign_in_code("sam@example.com", code), "expired")
    fails_with("signup again refused", lambda: auth.sign_up("sam@example.com", GOOD), "exists")
    check("quota created", db.get_quota(user["id"])["quota_tokens"], db.DEFAULT_QUOTA)

    # ---------------- password sign-in ----------------
    clear_failures()
    check("password sign-in", auth.sign_in_password("SAM@example.com", GOOD)["id"], user["id"])
    check("last login set", db.get_user(user["id"])["last_login_at"] is not None, True)
    error = fails_with("wrong password", lambda: auth.sign_in_password("sam@example.com", OTHER), "invalid")
    error2 = fails_with("unknown email", lambda: auth.sign_in_password("ghost@example.com", GOOD), "invalid")
    check("same message for both", str(error) == str(error2), True)

    # ---------------- lockout ----------------
    clear_failures()
    for _ in range(5):
        fails_with("failing", lambda: auth.sign_in_password("sam@example.com", OTHER), "invalid")
    fails_with("locked after 5", lambda: auth.sign_in_password("sam@example.com", GOOD), "locked")
    fails_with("otp also locked", lambda: auth.sign_in_code("sam@example.com", "123456"), "locked")
    clear_failures()
    check("unlocked later", auth.sign_in_password("sam@example.com", GOOD)["id"], user["id"])

    # ---------------- one-time code sign-in ----------------
    unknown = auth.request_login_code("ghost@example.com")
    known = auth.request_login_code("sam@example.com")
    check("same message (no enumeration)", unknown["message"], known["message"])
    check("unknown sends nothing", unknown["code_sent"], False)
    check("known sends code", known["code_sent"], True)
    otp = last_code("sam@example.com")
    check("otp sign-in", auth.sign_in_code("sam@example.com", otp)["id"], user["id"])
    allow_new_code()
    auth.request_login_code("sam@example.com")
    otp = last_code("sam@example.com")
    bad = "000000" if otp != "000000" else "111111"
    clear_failures()
    for attempt in range(4):
        fails_with(f"wrong otp {attempt}", lambda: auth.sign_in_code("sam@example.com", bad), "invalid")
    fails_with("fifth wrong otp kills code", lambda: auth.sign_in_code("sam@example.com", bad), "expired")
    clear_failures()
    fails_with("right code after limit", lambda: auth.sign_in_code("sam@example.com", otp), "expired")
    allow_new_code()
    auth.request_login_code("sam@example.com")
    otp = last_code("sam@example.com")
    with db.get_engine().begin() as connection:              # expire it
        connection.execute(db.auth_codes.update().where(db.auth_codes.c.used_at.is_(None))
                           .values(expires_at=db._now() - timedelta(seconds=1)))
    fails_with("expired otp", lambda: auth.sign_in_code("sam@example.com", otp), "expired")
    allow_new_code()
    first_code = (auth.request_login_code("sam@example.com"), last_code("sam@example.com"))[1]
    allow_new_code()
    auth.request_login_code("sam@example.com")
    second_code = last_code("sam@example.com")
    if first_code != second_code:
        clear_failures()
        fails_with("older code retired", lambda: auth.sign_in_code("sam@example.com", first_code), "invalid")
    clear_failures()
    check("newest code works", auth.sign_in_code("sam@example.com", second_code)["id"], user["id"])
    allow_new_code()
    fails_with("hourly limit", lambda: auth.request_login_code("sam@example.com"), "wait", contains="hour")

    # ---------------- forgot / reset / change password ----------------
    check("reset for unknown: same answer", auth.request_password_reset("ghost@example.com")["code_sent"], False)
    auth.request_password_reset("sam@example.com")
    reset_code = last_code("sam@example.com")
    fails_with("weak new password", lambda: auth.reset_password("sam@example.com", reset_code, "short"),
               "weak_password")
    clear_failures()
    check("reset signs in", auth.reset_password("sam@example.com", reset_code, OTHER)["id"], user["id"])
    fails_with("old password gone", lambda: auth.sign_in_password("sam@example.com", GOOD), "invalid")
    clear_failures()
    check("new password works", auth.sign_in_password("sam@example.com", OTHER)["id"], user["id"])
    fails_with("change: wrong current", lambda: auth.change_password(user["id"], GOOD, "violet canyon 31 harbor"),
               "invalid")
    auth.change_password(user["id"], OTHER, "violet canyon 31 harbor")
    check("changed password works", auth.sign_in_password("sam@example.com", "violet canyon 31 harbor")["id"],
          user["id"])
    check("audit has reset+change",
          {"reset_password", "change_password"} <= {row["action"] for row in db.list_audit()}, True)

    # ---------------- Google sign-in, admins, suspension ----------------
    os.environ["ADMIN_EMAILS"] = "boss@example.com, other@example.com"
    fails_with("unverified google refused", lambda: auth.google_sign_in("x@example.com", email_verified=False),
               "unverified")
    boss = auth.google_sign_in("Boss@Example.com", name="The Boss")
    check("google creates verified user", boss["is_verified"], True)
    check("admin from ADMIN_EMAILS", boss["role"], "admin")
    check("is_admin", auth.is_admin(boss), True)
    check("google user has no password", boss["has_password"], False)
    fails_with("no-password account", lambda: auth.sign_in_password("boss@example.com", GOOD), "no_password")
    auth.change_password(boss["id"], None, "amber lantern 58 valley")
    clear_failures()
    check("set password for google user", auth.sign_in_password("boss@example.com", "amber lantern 58 valley")["id"],
          boss["id"])
    check("google again same user", auth.google_sign_in("boss@example.com")["id"], boss["id"])
    db.update_user(user["id"], status="suspended")
    clear_failures()
    fails_with("suspended refused", lambda: auth.sign_in_password("sam@example.com", "violet canyon 31 harbor"),
               "suspended")
    check("suspended gets no codes", auth.request_login_code("sam@example.com")["code_sent"], False)
    db.update_user(user["id"], status="active")
    check("sam is not admin", auth.is_admin(db.get_user(user["id"])), False)

    # ---------------- show codes only when allowed ----------------
    os.environ["SHOW_CODES_WITHOUT_EMAIL"] = "true"
    dev = auth.sign_up("dev@example.com", GOOD)
    check("dev code shown when allowed", dev.get("dev_code"), last_code("dev@example.com"))
    os.environ.pop("SHOW_CODES_WITHOUT_EMAIL")

    # ---------------- real SMTP path (fake server) ----------------
    real_smtp, real_ssl = smtplib.SMTP, smtplib.SMTP_SSL
    smtplib.SMTP, smtplib.SMTP_SSL = FakeSMTP, FakeSMTP
    try:
        os.environ.update(SMTP_USER="sender@gmail.com", SMTP_PASSWORD="abcd efgh ijkl mnop")
        os.environ["MAIL_OUTBOX_ONLY"] = "1"
        check("MAIL_OUTBOX_ONLY forces the outbox", mailer.is_configured(), False)
        os.environ.pop("MAIL_OUTBOX_ONLY")
        check("configured", mailer.is_configured(), True)
        check("summary hides password", "abcd" in str(mailer.settings_summary()), False)
        before = len(mailer.read_outbox(100))
        allow_new_code()
        sent = auth.request_password_reset("dev@example.com")
        check("sent by smtp", sent["delivery"], "smtp")
        check("no dev code with smtp", "dev_code" in sent, False)
        steps = [entry[0] for entry in FakeSMTP.log]
        check("smtp steps", steps, ["connect", "ehlo", "starttls", "ehlo", "login", "send"])
        check("smtp host/port", FakeSMTP.log[0], ("connect", "smtp.gmail.com", 587))
        check("tls verified context", FakeSMTP.log[2], ("starttls", True))
        check("nothing in outbox", len(mailer.read_outbox(100)), before)
        check("Gmail app password used without spaces", FakeSMTP.passwords[-1], "abcdefghijklmnop")
        FakeSMTP.log.clear()
        check("connection check logs in and sends nothing", (mailer.check_connection()["ok"],
                                                             [entry[0] for entry in FakeSMTP.log]),
              (True, ["connect", "ehlo", "starttls", "ehlo", "login"]))
        FakeSMTP.log.clear()
        FakeSMTP.drop_first = 1
        real_sleep = mailer.time.sleep
        mailer.time.sleep = lambda seconds: None
        mailer.send_email("x@example.com", "s", "t")
        mailer.time.sleep = real_sleep
        check("a dropped connection is tried once more", [e[0] for e in FakeSMTP.log].count("send"), 1)
        FakeSMTP.log.clear()
        os.environ["SMTP_PORT"] = "465"
        mailer.send_email("x@example.com", "s", "t")
        check("port 465 uses SSL", [entry[0] for entry in FakeSMTP.log], ["connect", "login", "send"])
        os.environ.pop("SMTP_PORT")
        FakeSMTP.refuse_login = True
        error = fails_with("app password hint", lambda: mailer.send_email("x@example.com", "s", "t"),
                           contains="App Password")
        check("password not in error", "abcd efgh" in str(error), False)
        allow_new_code()
        check("connection check explains a refused login", ("App Password" in mailer.check_connection()["message"],
                                                            mailer.check_connection()["ok"]), (True, False))
        fails_with("auth reports mail failure", lambda: auth.request_login_code("dev@example.com"), "email")
        check("unsent code not usable", db.get_active_code(db.get_user_by_email("dev@example.com")["id"], "login"),
              None)
    finally:
        smtplib.SMTP, smtplib.SMTP_SSL = real_smtp, real_ssl
        FakeSMTP.refuse_login = False
        for name in ("SMTP_USER", "SMTP_PASSWORD", "SMTP_PORT"):
            os.environ.pop(name, None)

    # ---------------- login events recorded ----------------
    with db.get_engine().connect() as connection:
        methods = {row[0] for row in connection.execute(db.sa.select(db.login_events.c.method).distinct())}
    check("login methods recorded", {"password", "otp", "register", "reset", "google"} <= methods, True)

except Exception as error:                                    # an unexpected crash counts as a failure
    import traceback
    traceback.print_exc()
    fails += 1
    print(f"FAIL unexpected error: {type(error).__name__}: {error}")
finally:
    try:
        for cached in list(db._engines.values()):
            cached.dispose()
        db.reset_engines()
    except Exception:
        pass
    shutil.rmtree(TEMP_FOLDER, ignore_errors=True)

print(f"FAILURES: {fails}")
sys.exit(1 if fails else 0)
