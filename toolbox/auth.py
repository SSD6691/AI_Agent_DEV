"""
toolbox/auth.py

User accounts for the web app: sign up with an e-mail address, confirm it with an e-mailed code,
sign in with a password OR with a one-time code (OTP) sent to the registered e-mail, reset a
forgotten password, change a password, and sign in with Google (Streamlit's st.login).

Security rules built in
  - Passwords are never stored: only a salted scrypt hash (Python standard library).
    Rules: 10-128 characters, rated better than "Weak" by password_generator, and not containing
    the e-mail's name part.
  - One-time codes are 6 random digits, valid for 10 minutes, usable once, and stored only as an
    HMAC hash (key: AUTH_SECRET, or a random key saved in data/auth_secret.key). A code allows
    5 wrong tries, then it stops working.
  - At most one new code per 60 seconds and 5 per hour, per account and purpose.
  - After 5 failed sign-ins within 15 minutes an e-mail address is locked for 15 minutes.
  - "Send me a code" and "forgot password" answer the same way whether or not an account exists,
    so nobody can find out which e-mails are registered.
  - Every attempt is written to the login_events table (toolbox/database.py).
  - Accounts listed in ADMIN_EMAILS (comma separated) become admins when they sign in.
  - Suspended accounts cannot sign in.

When e-mail is not set up (no SMTP settings, see toolbox/mailer.py) codes are saved to the outbox
folder. Only if SHOW_CODES_WITHOUT_EMAIL=true is the code also returned (for local testing).

Main functions (all return plain dicts; problems raise AuthError, a ToolboxError, with a clear
message and a short .reason such as "invalid", "locked", "unverified", "expired", "wait"):
  sign_up(email, password, display_name=None)       -> {"user", "code_sent", "delivery", ...}
  resend_verification(email)                         -> {"message", ...}
  verify_email(email, code)                          -> public user dict (signed in)
  sign_in_password(email, password)                  -> public user dict
  request_login_code(email)                          -> {"message", ...}
  sign_in_code(email, code)                          -> public user dict
  request_password_reset(email)                      -> {"message", ...}
  reset_password(email, code, new_password)          -> public user dict (signed in)
  change_password(user_id, current_password, new_password) -> public user dict
  google_sign_in(email, name=None, email_verified=True)    -> public user dict
  password_problems(password, email="")              -> list of problems (empty = acceptable)
  hash_password(password) / verify_password(password, stored_hash)

Example:
  from toolbox import auth
  auth.sign_up("someone@example.com", "a long passphrase 42")
  user = auth.verify_email("someone@example.com", "482913")
"""

import base64
import hashlib
import hmac
import os
import secrets
from datetime import timedelta
from pathlib import Path

from toolbox import ToolboxError, database, mailer, password_generator

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SECRET_FILE = PROJECT_ROOT / "data" / "auth_secret.key"

CODE_DIGITS = 6
CODE_MINUTES = 10
CODE_MAX_ATTEMPTS = 5
RESEND_SECONDS = 60
CODES_PER_HOUR = 5
LOCK_FAILURES = 5
LOCK_MINUTES = 15
MIN_PASSWORD, MAX_PASSWORD = 10, 128
WEAK_LABELS = {"very weak", "weak"}
SCRYPT_N, SCRYPT_R, SCRYPT_P, SCRYPT_LEN = 2 ** 14, 8, 1, 32
GENERIC_CODE_MESSAGE = "If an account exists for that e-mail, a code is on its way. It expires in 10 minutes."

_DUMMY_HASH = None                     # used to keep "unknown e-mail" as slow as "wrong password"


class AuthError(ToolboxError):
    """
    A sign-up / sign-in step failed, with a message that can be shown to the user.

    Inputs (constructor):
        message (str): The explanation.
        reason (str):  Short machine-readable reason: "invalid", "locked", "unverified", "expired",
                       "wait", "exists", "weak_password", "suspended", "no_password", "email".

    Output:
        The exception object (attribute .reason).
    """

    def __init__(self, message, reason="invalid"):
        """
        Store the message and the reason.

        Inputs:
            message (str): The explanation.
            reason (str):  The short reason.

        Returns:
            None.
        """
        super().__init__(message)
        self.reason = reason


# ---------------------------------------------------------------------------
# Passwords
# ---------------------------------------------------------------------------
def hash_password(password):
    """
    Hash a password with scrypt and a random salt.

    Inputs:
        password (str): The password.

    Returns:
        str: "scrypt$N$r$p$salt$hash" (base64 parts) - safe to store.

    Raises:
        AuthError: If the password is not text.
    """
    if not isinstance(password, str):
        raise AuthError("The password must be text.", "weak_password")
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=SCRYPT_N, r=SCRYPT_R, p=SCRYPT_P,
                            dklen=SCRYPT_LEN)
    encode = lambda raw: base64.b64encode(raw).decode("ascii")
    return f"scrypt${SCRYPT_N}${SCRYPT_R}${SCRYPT_P}${encode(salt)}${encode(digest)}"


def verify_password(password, stored_hash):
    """
    Check a password against a stored hash (constant-time comparison).

    Inputs:
        password (str):           The password typed.
        stored_hash (str | None): The stored hash.

    Returns:
        bool: True when it matches. A missing or damaged hash gives False.
    """
    if not isinstance(password, str) or not stored_hash:
        return False
    try:
        scheme, n, r, p, salt, digest = str(stored_hash).split("$")
        if scheme != "scrypt":
            return False
        expected = base64.b64decode(digest)
        actual = hashlib.scrypt(password.encode("utf-8"), salt=base64.b64decode(salt), n=int(n), r=int(r),
                                p=int(p), dklen=len(expected))
    except (ValueError, TypeError, MemoryError):
        return False
    return hmac.compare_digest(actual, expected)


def _waste_time(password):
    """
    Spend about as long as a real password check (so unknown e-mails cannot be detected by timing).

    Inputs:
        password (str): The password typed.

    Returns:
        None.
    """
    global _DUMMY_HASH
    if _DUMMY_HASH is None:
        _DUMMY_HASH = hash_password("dummy password for timing")
    verify_password(str(password or ""), _DUMMY_HASH)


def password_problems(password, email=""):
    """
    Check a new password against the rules.

    Inputs:
        password (str): The proposed password.
        email (str):    The account's e-mail (its name part may not be inside the password).

    Returns:
        list[str]: Problems to fix (empty list = the password is acceptable).
    """
    if not isinstance(password, str) or not password:
        return ["Please enter a password."]
    problems = []
    if len(password) < MIN_PASSWORD:
        problems.append(f"Use at least {MIN_PASSWORD} characters (a short sentence works well).")
    if len(password) > MAX_PASSWORD:
        problems.append(f"Use at most {MAX_PASSWORD} characters.")
    if password.strip() != password:
        problems.append("Do not start or end the password with a space.")
    name = str(email or "").split("@")[0].lower()
    if len(name) >= 4 and name in password.lower():
        problems.append("Do not put your e-mail name inside the password.")
    if not problems:
        try:
            rating = password_generator.check_password_strength(password)
            if str(rating.get("strength", "")).lower() in WEAK_LABELS:
                problems.append("This password is too easy to guess. Add more words, numbers or symbols.")
        except ToolboxError:
            problems.append("This password could not be checked; please choose another.")
    return problems


def _require_good_password(password, email):
    """
    Raise when a new password breaks the rules.

    Inputs:
        password (str): The proposed password.
        email (str):    The account's e-mail.

    Returns:
        None.

    Raises:
        AuthError: With all problems in one message (reason "weak_password").
    """
    problems = password_problems(password, email)
    if problems:
        raise AuthError(" ".join(problems), "weak_password")


# ---------------------------------------------------------------------------
# One-time codes
# ---------------------------------------------------------------------------
def _secret_key():
    """
    The key used to hash one-time codes: AUTH_SECRET, or a random key kept in data/auth_secret.key.

    Inputs:
        None.

    Returns:
        bytes: The key.

    Raises:
        AuthError: If no key can be read or created.
    """
    configured = (os.environ.get("AUTH_SECRET") or "").strip()
    if configured:
        return configured.encode("utf-8")
    try:
        if SECRET_FILE.is_file():
            value = SECRET_FILE.read_text(encoding="utf-8").strip()
            if value:
                return value.encode("utf-8")
        SECRET_FILE.parent.mkdir(parents=True, exist_ok=True)
        value = secrets.token_urlsafe(48)
        SECRET_FILE.write_text(value, encoding="utf-8")
        try:
            os.chmod(SECRET_FILE, 0o600)
        except OSError:
            pass
        return value.encode("utf-8")
    except OSError as error:
        raise AuthError(f"The sign-in key could not be created ({error}); set AUTH_SECRET.", "email") from None


def generate_code():
    """
    A random one-time code.

    Inputs:
        None.

    Returns:
        str: CODE_DIGITS random digits (leading zeros kept).
    """
    return str(secrets.randbelow(10 ** CODE_DIGITS)).zfill(CODE_DIGITS)


def _code_hash(user_id, purpose, code):
    """
    The stored form of a code (HMAC-SHA256 tied to the user and purpose).

    Inputs:
        user_id (int): The user.
        purpose (str): The code purpose.
        code (str):    The digits.

    Returns:
        str: Hex digest.
    """
    message = f"{user_id}:{purpose}:{code}".encode("utf-8")
    return hmac.new(_secret_key(), message, hashlib.sha256).hexdigest()


def _clean_code(code):
    """
    Normalise a code the user typed (spaces and dashes removed).

    Inputs:
        code (str): The typed code.

    Returns:
        str: Digits only, or "" when it is not a plausible code.
    """
    value = "".join(ch for ch in str(code or "") if ch not in " -")
    return value if value.isdigit() and len(value) == CODE_DIGITS else ""


def _show_codes():
    """
    Whether codes may be returned to the caller because e-mail is not set up (local testing only).

    Inputs:
        None.

    Returns:
        bool: True when SHOW_CODES_WITHOUT_EMAIL is true AND SMTP is not configured.
    """
    flag = (os.environ.get("SHOW_CODES_WITHOUT_EMAIL") or "").strip().lower() in ("1", "true", "yes", "on")
    return flag and not mailer.is_configured()


def _issue_code(user, purpose):
    """
    Create, store and e-mail a new code (respecting the resend wait and the hourly limit).

    Inputs:
        user (dict):   The user row.
        purpose (str): "verify_email", "login" or "reset_password".

    Returns:
        dict: {"code_sent": True, "delivery": "smtp" | "outbox", "dev_code": str (only when allowed)}

    Raises:
        AuthError: reason "wait" when asked too soon or too often; "email" when sending failed.
    """
    latest = database.latest_code_time(user["id"], purpose)
    if latest is not None:
        waited = (database._now() - latest).total_seconds()
        if waited < RESEND_SECONDS:
            raise AuthError(f"Please wait {int(RESEND_SECONDS - waited) + 1} seconds before asking for another code.",
                            "wait")
    if database.count_recent_codes(user["id"], purpose, minutes=60) >= CODES_PER_HOUR:
        raise AuthError("Too many codes were requested. Please try again in an hour.", "wait")
    code = generate_code()
    row = database.store_code(user["id"], purpose, _code_hash(user["id"], purpose, code), minutes=CODE_MINUTES)
    try:
        sent = mailer.send_code(user["email"], purpose, code, CODE_MINUTES)
    except mailer.MailError as error:
        database.mark_code_used(row["id"])                 # an unsent code should not stay valid
        raise AuthError(f"The code could not be e-mailed: {error}", "email") from None
    result = {"code_sent": True, "delivery": sent["method"]}
    if _show_codes():
        result["dev_code"] = code
    return result


def _check_code(user, purpose, code):
    """
    Check a code the user typed; a correct code is used up, wrong tries are counted.

    Inputs:
        user (dict):   The user row.
        purpose (str): The code purpose.
        code (str):    What the user typed.

    Returns:
        None.

    Raises:
        AuthError: reason "expired" (no valid code) or "invalid" (wrong code).
    """
    active = database.get_active_code(user["id"], purpose)
    if not active:
        raise AuthError("This code has expired or was already used. Please ask for a new one.", "expired")
    if int(active.get("attempts") or 0) >= CODE_MAX_ATTEMPTS:
        database.mark_code_used(active["id"])
        raise AuthError("Too many wrong tries. Please ask for a new code.", "expired")
    typed = _clean_code(code)
    if typed and hmac.compare_digest(_code_hash(user["id"], purpose, typed), active["code_hash"]):
        database.mark_code_used(active["id"])
        return
    database.add_code_attempt(active["id"])
    left = CODE_MAX_ATTEMPTS - int(active.get("attempts") or 0) - 1
    if left <= 0:
        database.mark_code_used(active["id"])
        raise AuthError("That code is not right, and it has now stopped working. Please ask for a new one.",
                        "expired")
    raise AuthError(f"That code is not right. {left} {'try' if left == 1 else 'tries'} left.", "invalid")


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def public_user(user):
    """
    The user fields that are safe to keep in the web session (no password hash).

    Inputs:
        user (dict): The user row.

    Returns:
        dict: id, email, role, is_verified, status, display_name, preferred_role, theme_mode,
              font_size, avatar_settings, created_at, last_login_at, preferred_provider, preferred_model,
              preferred_languages,
              has_password.
    """
    keys = ("id", "email", "role", "is_verified", "status", "display_name", "preferred_role", "theme_mode",
            "font_size", "avatar_settings", "created_at", "last_login_at", "preferred_provider", "preferred_model",
            "preferred_languages")
    data = {key: user.get(key) for key in keys}
    data["is_verified"] = bool(data["is_verified"])
    data["has_password"] = bool(user.get("password_hash"))
    return data


def is_admin(user):
    """
    Whether a user is an admin.

    Inputs:
        user (dict | None): The user.

    Returns:
        bool: True for role "admin".
    """
    return bool(user) and user.get("role") == "admin"


def admin_emails():
    """
    The e-mails that should be admins (ADMIN_EMAILS, comma separated).

    Inputs:
        None.

    Returns:
        set[str]: Lower-case addresses.
    """
    return {part.strip().lower() for part in (os.environ.get("ADMIN_EMAILS") or "").split(",") if part.strip()}


def _promote_if_listed(user):
    """
    Make a user an admin when their e-mail is in ADMIN_EMAILS.

    Inputs:
        user (dict): The user row.

    Returns:
        dict: The (possibly updated) user row.
    """
    if user.get("role") != "admin" and user["email"] in admin_emails():
        user = database.update_user(user["id"], role="admin")
        database.audit(user["id"], "promote_admin", target=f"user:{user['id']}", details={"source": "ADMIN_EMAILS"})
    return user


def _email(email):
    """
    Check and normalise an e-mail typed by the user.

    Inputs:
        email (str): The e-mail.

    Returns:
        str: The normalised address.

    Raises:
        AuthError: If it is not a valid address.
    """
    try:
        return database.normalise_email(email)
    except ToolboxError as error:
        raise AuthError(str(error), "invalid") from None


def _check_not_locked(email):
    """
    Refuse while an e-mail has too many recent failed sign-ins.

    Inputs:
        email (str): The normalised e-mail.

    Returns:
        None.

    Raises:
        AuthError: reason "locked".
    """
    if database.recent_failed_logins(email, minutes=LOCK_MINUTES) >= LOCK_FAILURES:
        raise AuthError(f"Too many failed attempts. Please wait {LOCK_MINUTES} minutes, or reset your password.",
                        "locked")


def _finish_sign_in(user, method, ip=None):
    """
    Final checks and bookkeeping for a successful sign-in.

    Inputs:
        user (dict):       The user row.
        method (str):      "password", "otp", "google", "register" or "reset".
        ip (str | None):   The visitor's IP address.

    Returns:
        dict: public_user(user) after updates.

    Raises:
        AuthError: reason "suspended" for suspended accounts.
    """
    if user.get("status") == "suspended":
        database.record_login(user["email"], method, False, user_id=user["id"], reason="suspended", ip=ip)
        raise AuthError("This account is suspended. Please contact the app's admin.", "suspended")
    user = _promote_if_listed(user)
    database.ensure_quota(user["id"])
    database.record_login(user["email"], method, True, user_id=user["id"], ip=ip)
    return public_user(database.get_user(user["id"]))


# ---------------------------------------------------------------------------
# Sign up and e-mail verification
# ---------------------------------------------------------------------------
def sign_up(email, password, display_name=None, ip=None):
    """
    Create an account and e-mail a code to confirm the address.

    If the e-mail was registered before but never confirmed, the password is replaced and a new
    code is sent (so someone who mistyped can start again).

    Inputs:
        email (str):               The e-mail address.
        password (str):            The chosen password (checked against the rules).
        display_name (str | None): Optional name.
        ip (str | None):           The visitor's IP address.

    Returns:
        dict: {"user": public user, "code_sent": True, "delivery": "smtp" | "outbox",
               "message": str, "dev_code": str (only when allowed)}

    Raises:
        AuthError: reason "invalid" (bad e-mail), "weak_password", "exists" (already confirmed),
                   "wait" or "email".
    """
    email = _email(email)
    _require_good_password(password, email)
    name = (str(display_name).strip()[:120] or None) if display_name else None
    existing = database.get_user_by_email(email)
    if existing and existing.get("is_verified"):
        raise AuthError("An account with this e-mail already exists. Please sign in, or use 'Forgot password'.",
                        "exists")
    if existing:
        user = database.update_user(existing["id"], password_hash=hash_password(password),
                                    display_name=name or existing.get("display_name"))
    else:
        try:
            user = database.create_user(email, password_hash=hash_password(password), display_name=name)
        except ToolboxError as error:
            raise AuthError(str(error), "exists") from None
    database.record_login(email, "register", True, user_id=user["id"], reason="signed up", ip=ip)
    result = _issue_code(user, "verify_email")
    result.update(user=public_user(user), message=f"We sent a {CODE_DIGITS}-digit code to {email}.")
    return result


def resend_verification(email):
    """
    Send a new confirmation code to an account that is not confirmed yet.

    Inputs:
        email (str): The e-mail.

    Returns:
        dict: {"message": str, "code_sent": bool, "delivery"?: str, "dev_code"?: str}

    Raises:
        AuthError: reason "wait" or "email".
    """
    email = _email(email)
    user = database.get_user_by_email(email)
    if not user or user.get("is_verified"):
        return {"message": GENERIC_CODE_MESSAGE, "code_sent": False}
    result = _issue_code(user, "verify_email")
    result["message"] = GENERIC_CODE_MESSAGE
    return result


def verify_email(email, code, ip=None):
    """
    Confirm an e-mail address with the code that was sent, and sign the user in.

    Inputs:
        email (str):     The e-mail.
        code (str):      The code from the e-mail.
        ip (str | None): The visitor's IP address.

    Returns:
        dict: The public user (signed in, verified).

    Raises:
        AuthError: reason "invalid", "expired", "locked" or "suspended".
    """
    email = _email(email)
    _check_not_locked(email)
    user = database.get_user_by_email(email)
    if not user:
        database.record_login(email, "register", False, reason="unknown e-mail", ip=ip)
        raise AuthError("This code has expired or was already used. Please ask for a new one.", "expired")
    if not user.get("is_verified"):
        try:
            _check_code(user, "verify_email", code)
        except AuthError as error:
            database.record_login(email, "register", False, user_id=user["id"], reason=error.reason, ip=ip)
            raise
        user = database.update_user(user["id"], is_verified=True)
    return _finish_sign_in(user, "register", ip)


# ---------------------------------------------------------------------------
# Signing in
# ---------------------------------------------------------------------------
def sign_in_password(email, password, ip=None):
    """
    Sign in with e-mail and password.

    Inputs:
        email (str):     The e-mail.
        password (str):  The password.
        ip (str | None): The visitor's IP address.

    Returns:
        dict: The public user.

    Raises:
        AuthError: reason "invalid" (wrong e-mail or password - the message does not say which),
                   "locked", "unverified", "no_password" or "suspended".
    """
    email = _email(email)
    _check_not_locked(email)
    user = database.get_user_by_email(email)
    if not user:
        _waste_time(password)
        database.record_login(email, "password", False, reason="unknown e-mail", ip=ip)
        raise AuthError("The e-mail or password is not right.", "invalid")
    if not user.get("password_hash"):
        database.record_login(email, "password", False, user_id=user["id"], reason="no password", ip=ip)
        raise AuthError("This account has no password yet. Sign in with an e-mailed code (or Google), then set "
                        "a password under 'My account'.", "no_password")
    if not verify_password(password, user["password_hash"]):
        database.record_login(email, "password", False, user_id=user["id"], reason="wrong password", ip=ip)
        raise AuthError("The e-mail or password is not right.", "invalid")
    if not user.get("is_verified"):
        database.record_login(email, "password", False, user_id=user["id"], reason="not verified", ip=ip)
        raise AuthError("Please confirm your e-mail first: enter the code we sent, or ask for a new one.",
                        "unverified")
    return _finish_sign_in(user, "password", ip)


def request_login_code(email):
    """
    E-mail a one-time sign-in code (the answer is the same whether or not the account exists).

    Inputs:
        email (str): The e-mail.

    Returns:
        dict: {"message": str, "code_sent": bool, "delivery"?: str, "dev_code"?: str}
              (code_sent is False for unknown or suspended accounts; show only "message" to users).

    Raises:
        AuthError: reason "invalid" (not an e-mail address), "wait" or "email".
    """
    email = _email(email)
    user = database.get_user_by_email(email)
    if not user or user.get("status") == "suspended":
        return {"message": GENERIC_CODE_MESSAGE, "code_sent": False}
    result = _issue_code(user, "login")
    result["message"] = GENERIC_CODE_MESSAGE
    return result


def sign_in_code(email, code, ip=None):
    """
    Sign in with a one-time code from the e-mail. Using a code also confirms the e-mail address.

    Inputs:
        email (str):     The e-mail.
        code (str):      The code.
        ip (str | None): The visitor's IP address.

    Returns:
        dict: The public user.

    Raises:
        AuthError: reason "invalid", "expired", "locked" or "suspended".
    """
    email = _email(email)
    _check_not_locked(email)
    user = database.get_user_by_email(email)
    if not user:
        database.record_login(email, "otp", False, reason="unknown e-mail", ip=ip)
        raise AuthError("This code has expired or was already used. Please ask for a new one.", "expired")
    try:
        _check_code(user, "login", code)
    except AuthError as error:
        database.record_login(email, "otp", False, user_id=user["id"], reason=error.reason, ip=ip)
        raise
    if not user.get("is_verified"):
        user = database.update_user(user["id"], is_verified=True)
    return _finish_sign_in(user, "otp", ip)


# ---------------------------------------------------------------------------
# Passwords: forgot, reset, change
# ---------------------------------------------------------------------------
def request_password_reset(email):
    """
    E-mail a password-reset code (the answer is the same whether or not the account exists).

    Inputs:
        email (str): The e-mail.

    Returns:
        dict: {"message": str, "code_sent": bool, "delivery"?: str, "dev_code"?: str}

    Raises:
        AuthError: reason "invalid", "wait" or "email".
    """
    email = _email(email)
    user = database.get_user_by_email(email)
    if not user or user.get("status") == "suspended":
        return {"message": GENERIC_CODE_MESSAGE, "code_sent": False}
    result = _issue_code(user, "reset_password")
    result["message"] = GENERIC_CODE_MESSAGE
    return result


def reset_password(email, code, new_password, ip=None):
    """
    Choose a new password with a reset code, and sign the user in.

    Inputs:
        email (str):        The e-mail.
        code (str):         The reset code from the e-mail.
        new_password (str): The new password (checked against the rules).
        ip (str | None):    The visitor's IP address.

    Returns:
        dict: The public user.

    Raises:
        AuthError: reason "weak_password", "invalid", "expired", "locked" or "suspended".
    """
    email = _email(email)
    _require_good_password(new_password, email)
    _check_not_locked(email)
    user = database.get_user_by_email(email)
    if not user:
        database.record_login(email, "reset", False, reason="unknown e-mail", ip=ip)
        raise AuthError("This code has expired or was already used. Please ask for a new one.", "expired")
    try:
        _check_code(user, "reset_password", code)
    except AuthError as error:
        database.record_login(email, "reset", False, user_id=user["id"], reason=error.reason, ip=ip)
        raise
    user = database.update_user(user["id"], password_hash=hash_password(new_password), is_verified=True)
    database.audit(user["id"], "reset_password", target=f"user:{user['id']}")
    return _finish_sign_in(user, "reset", ip)


def change_password(user_id, current_password, new_password):
    """
    Change (or, for accounts without one, set) a signed-in user's password.

    Inputs:
        user_id (int):                  The signed-in user.
        current_password (str | None):  The current password (ignored when the account has none).
        new_password (str):             The new password (checked against the rules).

    Returns:
        dict: The public user.

    Raises:
        AuthError: reason "invalid" (wrong current password or unknown user) or "weak_password".
    """
    user = database.get_user(user_id)
    if not user:
        raise AuthError("Please sign in again.", "invalid")
    if user.get("password_hash") and not verify_password(current_password, user["password_hash"]):
        raise AuthError("The current password is not right.", "invalid")
    _require_good_password(new_password, user["email"])
    user = database.update_user(user["id"], password_hash=hash_password(new_password))
    database.audit(user["id"], "change_password", target=f"user:{user['id']}")
    return public_user(user)


# ---------------------------------------------------------------------------
# Google sign-in (Streamlit st.login / st.user)
# ---------------------------------------------------------------------------
def google_sign_in(email, name=None, email_verified=True, ip=None):
    """
    Sign in (creating the account on first use) with an e-mail confirmed by Google.

    Inputs:
        email (str):           st.user.email.
        name (str | None):     st.user.name.
        email_verified (bool): st.user.email_verified (unverified Google e-mails are refused).
        ip (str | None):       The visitor's IP address.

    Returns:
        dict: The public user.

    Raises:
        AuthError: reason "unverified" or "suspended".
    """
    email = _email(email)
    if not email_verified:
        database.record_login(email, "google", False, reason="google e-mail not verified", ip=ip)
        raise AuthError("Google has not confirmed this e-mail address, so it cannot be used to sign in.",
                        "unverified")
    user = database.get_user_by_email(email)
    if not user:
        try:
            user = database.create_user(email, is_verified=True,
                                        display_name=(str(name).strip()[:120] if name else None))
        except ToolboxError:                       # created at the same moment elsewhere
            user = database.get_user_by_email(email)
            if not user:
                raise AuthError("The account could not be created. Please try again.", "invalid") from None
    elif not user.get("is_verified"):
        user = database.update_user(user["id"], is_verified=True)
    return _finish_sign_in(user, "google", ip)


def code_lifetime():
    """
    How long codes stay valid (for messages in the app).

    Inputs:
        None.

    Returns:
        timedelta: CODE_MINUTES as a timedelta.
    """
    return timedelta(minutes=CODE_MINUTES)
