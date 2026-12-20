"""
toolbox/quotas.py

Token allowances ("quotas") per account and the renewal process.

Every account has a token allowance (default 100,000 tokens, DEFAULT_TOKEN_QUOTA overrides; the
owner and admins can be unlimited). ALL AI usage counts: chat answers, summaries, the welcome
message, tool learning, image questions - everything that goes through the AI provider chain.

How it works
  1. Before every AI call the provider chain runs a guard (make_guard(user_id) is plugged into
     ProviderChain(before_call=...)). When the allowance is used up, the call is stopped with
     QuotaExceeded - a clear message instead of an answer. (Usage is deducted after each call by
     toolbox/activity.Recorder -> database.record_usage, in one transaction.)
     Because the check happens before a call and the cost is only known after it, one answer can
     go slightly over the allowance; the next call is then refused.
  2. The user asks for more tokens: request_renewal(...) stores a request (one pending at a time)
     and e-mails the admins in the background.
  3. An admin approves (add tokens, or start a fresh allowance) or rejects: decide_renewal(...).
     The user is e-mailed the decision in the background. Every decision is in the audit log.
  Admins can also set or grant an allowance directly (set_user_quota, grant_tokens).

Admin rights are always checked against the database (never trusted from the caller).

Main functions (problems raise ToolboxError; QuotaExceeded when tokens are used up):
  status(user_id)                      -> {"quota_tokens", "used_tokens", "remaining", "unlimited",
                                           "exhausted", "percent_used", "level", "pending_request"}
  check(user_id)                       -> status dict, or raises QuotaExceeded
  make_guard(user_id)                  -> function for ProviderChain(before_call=...)
  describe(status)                     -> one line of text for the user
  request_renewal(user_id, tokens, reason="")              -> {"request", "admins_notified"}
  decide_renewal(admin_id, request_id, approve, granted_tokens=None, note="", reset_usage=False)
                                       -> {"request", "user_notified"}
  set_user_quota(admin_id, user_id, quota_tokens, reset_usage=False) -> status dict
  grant_tokens(admin_id, user_id, tokens)                  -> status dict
  pending_requests(), user_requests(user_id)               -> lists of request rows

Example:
  from toolbox import quotas
  chain.before_call = quotas.make_guard(user["id"])
"""

from toolbox import ToolboxError, database, mailer

LOW_SHARE = 0.10                       # "low" when less than 10 % of the allowance is left
MAX_REQUEST = 10_000_000


class QuotaExceeded(ToolboxError):
    """
    The account's token allowance is used up (raised before an AI call, so nothing is spent).

    Inputs (constructor):
        message (str):  Explanation for the user.
        status (dict):  The status() dict at that moment.

    Output:
        The exception object (attribute .status).
    """

    def __init__(self, message, status=None):
        """
        Store the message and the status.

        Inputs:
            message (str): The explanation.
            status (dict | None): The allowance status.

        Returns:
            None.
        """
        super().__init__(message)
        self.status = status or {}


# ---------------------------------------------------------------------------
# Status and the guard
# ---------------------------------------------------------------------------
def status(user_id):
    """
    An account's allowance, usage and whether a renewal request is waiting.

    Inputs:
        user_id (int): The user.

    Returns:
        dict: database.get_quota() fields plus
              "percent_used" (float | None), "level" ("unlimited" | "ok" | "low" | "exhausted"),
              "pending_request" (dict | None).

    Raises:
        ToolboxError: If the database cannot be read.
    """
    info = dict(database.get_quota(user_id))
    if info["unlimited"]:
        info["percent_used"], info["level"] = None, "unlimited"
    else:
        quota = int(info["quota_tokens"])
        info["percent_used"] = round(100.0 * info["used_tokens"] / quota, 1) if quota else 100.0
        if info["exhausted"]:
            info["level"] = "exhausted"
        elif info["remaining"] < quota * LOW_SHARE:
            info["level"] = "low"
        else:
            info["level"] = "ok"
    pending = database.list_renewal_requests(status="pending", user_id=user_id, limit=1)
    info["pending_request"] = pending[0] if pending else None
    return info


def describe(info):
    """
    One line describing an allowance (for the sidebar, the terminal and error messages).

    Inputs:
        info (dict): A status() dict.

    Returns:
        str: E.g. "12,345 of 100,000 tokens used (12.3%) - 87,655 left".
    """
    if info.get("unlimited"):
        return f"{info.get('used_tokens', 0):,} tokens used - no limit on this account"
    text = (f"{info['used_tokens']:,} of {int(info['quota_tokens']):,} tokens used ({info['percent_used']}%) - "
            f"{info['remaining']:,} left")
    if info.get("level") == "exhausted":
        text += " - used up"
    elif info.get("level") == "low":
        text += " - running low"
    return text


def exhausted_message(info):
    """
    The message shown instead of an answer when the allowance is used up.

    Inputs:
        info (dict): A status() dict.

    Returns:
        str: The message (mentions a pending request when there is one).
    """
    base = f"You have used all {int(info.get('quota_tokens') or 0):,} tokens of your allowance."
    if info.get("pending_request"):
        return base + " Your request for more tokens is waiting for an admin - you will get an e-mail."
    return base + " Ask for more under 'My account' -> 'Request more tokens'; an admin will review it."


def check(user_id):
    """
    Allow an AI call only while the account has tokens left.

    Inputs:
        user_id (int): The user.

    Returns:
        dict: The status() dict (when tokens are left or the account is unlimited).

    Raises:
        QuotaExceeded: When the allowance is used up.
        ToolboxError:  If the database cannot be read.
    """
    info = status(user_id)
    if info["level"] == "exhausted":
        raise QuotaExceeded(exhausted_message(info), info)
    return info


def make_guard(user_id):
    """
    A before_call hook for ai_provider.ProviderChain that stops AI calls when tokens run out.

    Inputs:
        user_id (int): The user whose allowance is checked.

    Returns:
        callable: guard(context) -> None; raises QuotaExceeded when the allowance is used up.
    """
    def guard(context=None):
        """
        Check the allowance before one AI call.

        Inputs:
            context (dict | None): The chain's context (purpose, conversation ...); not needed here.

        Returns:
            None.

        Raises:
            QuotaExceeded: When the allowance is used up.
        """
        check(user_id)

    return guard


# ---------------------------------------------------------------------------
# Notifications (sent in the background; failures never break the request)
# ---------------------------------------------------------------------------
def admin_recipients():
    """
    The admins who should hear about new renewal requests (active, confirmed, real e-mail).

    Inputs:
        None.

    Returns:
        list[str]: Admin e-mail addresses.
    """
    found = []
    try:
        for user in database.list_users(limit=1000):
            if (user.get("role") == "admin" and user.get("status") == "active" and user.get("is_verified")
                    and not str(user.get("email", "")).endswith(".local")):
                found.append(user["email"])
    except ToolboxError:
        return []
    return found


def _notify(to, heading, lines):
    """
    E-mail a notification in the background.

    Inputs:
        to (str):          Recipient.
        heading (str):     Subject / heading.
        lines (list[str]): Paragraphs.

    Returns:
        concurrent.futures.Future | None: The background job (None if it could not be started).
    """
    try:
        subject, text, html = mailer.notification_email(heading, lines)
        return mailer.send_in_background(to, subject, text, html)
    except Exception:                       # a notification must never break the request itself
        return None


# ---------------------------------------------------------------------------
# Renewal requests
# ---------------------------------------------------------------------------
def request_renewal(user_id, tokens, reason=""):
    """
    The user asks for more tokens; admins are e-mailed in the background.

    Inputs:
        user_id (int): The user asking.
        tokens (int):  How many tokens (1 - 10,000,000).
        reason (str):  Why (optional, max 1000 characters).

    Returns:
        dict: {"request": the request row, "admins_notified": int, "jobs": list of background futures}

    Raises:
        ToolboxError: If the amount is invalid, a request is already pending, or the user is unknown.
    """
    user = database.get_user(user_id)
    if not user:
        raise ToolboxError("Please sign in again.")
    if isinstance(tokens, bool):
        raise ToolboxError("Please enter a whole number of tokens.")
    try:
        tokens = int(tokens)
    except (TypeError, ValueError):
        raise ToolboxError("Please enter a whole number of tokens.") from None
    if not 1 <= tokens <= MAX_REQUEST:
        raise ToolboxError(f"Please ask for between 1 and {MAX_REQUEST:,} tokens.")
    request = database.create_renewal_request(user_id, tokens, reason=str(reason or "").strip()[:1000])
    database.audit(user_id, "request_renewal", target=f"request:{request['id']}", details={"tokens": tokens})
    info = database.get_quota(user_id)
    jobs = []
    for email in admin_recipients():
        job = _notify(email, "New token renewal request",
                      [f"{user['email']} asked for {tokens:,} more tokens.",
                       f"Reason: {request.get('reason') or '(none given)'}",
                       f"They have used {info['used_tokens']:,} tokens so far.",
                       "Review it in the app under 'Admin' -> 'Renewal requests'."])
        if job is not None:
            jobs.append(job)
    return {"request": request, "admins_notified": len(jobs), "jobs": jobs}


def _require_admin(admin_id):
    """
    Make sure an id belongs to an active admin (checked in the database).

    Inputs:
        admin_id (int): The id claiming to be an admin.

    Returns:
        dict: The admin's user row.

    Raises:
        ToolboxError: If it is not an active admin.
    """
    admin = database.get_user(admin_id) if isinstance(admin_id, int) and not isinstance(admin_id, bool) else None
    if not admin or admin.get("role") != "admin" or admin.get("status") != "active":
        raise ToolboxError("Only an admin can do this.")
    return admin


def decide_renewal(admin_id, request_id, approve, granted_tokens=None, note="", reset_usage=False):
    """
    An admin approves or rejects a renewal request; the user is e-mailed in the background.

    Inputs:
        admin_id (int):               The deciding admin.
        request_id (int):             The request.
        approve (bool):               True = approve, False = reject.
        granted_tokens (int | None):  Tokens to grant (None = the amount requested).
        note (str):                   Message for the user.
        reset_usage (bool):           Approve as a fresh allowance (used tokens back to 0, allowance =
                                      granted tokens) instead of adding to the current allowance.

    Returns:
        dict: {"request": updated row, "user_notified": bool, "job": background future | None}

    Raises:
        ToolboxError: If the caller is not an admin, or the request does not exist / is already decided.
    """
    _require_admin(admin_id)
    if granted_tokens is not None:
        try:
            granted_tokens = int(granted_tokens)
        except (TypeError, ValueError):
            raise ToolboxError("Granted tokens must be a whole number.") from None
        if not 1 <= granted_tokens <= MAX_REQUEST:
            raise ToolboxError(f"Grant between 1 and {MAX_REQUEST:,} tokens.")
    request = database.decide_renewal_request(request_id, bool(approve), admin_id, granted_tokens=granted_tokens,
                                              note=str(note or "").strip()[:1000], reset_usage=bool(reset_usage))
    user = database.get_user(request["user_id"])
    job = None
    if user:
        if approve:
            info = status(user["id"])
            lines = [f"Good news: {int(request['granted_tokens']):,} tokens were added to your allowance.",
                     f"Now: {describe(info)}."]
        else:
            lines = ["Your request for more tokens was not approved this time."]
        if request.get("admin_note"):
            lines.append(f"Note from the admin: {request['admin_note']}")
        job = _notify(user["email"], "Your token request was " + ("approved" if approve else "declined"), lines)
    return {"request": request, "user_notified": job is not None, "job": job}


def set_user_quota(admin_id, user_id, quota_tokens, reset_usage=False):
    """
    An admin sets an account's allowance directly.

    Inputs:
        admin_id (int):            The admin.
        user_id (int):             The account.
        quota_tokens (int | None): New allowance; None = unlimited.
        reset_usage (bool):        Also set used tokens back to 0.

    Returns:
        dict: The new status().

    Raises:
        ToolboxError: If the caller is not an admin or the amount is invalid.
    """
    _require_admin(admin_id)
    if not database.get_user(user_id):
        raise ToolboxError("No such user.")
    database.set_quota(user_id, quota_tokens, admin_id=admin_id, reset_usage=reset_usage)
    return status(user_id)


def grant_tokens(admin_id, user_id, tokens):
    """
    An admin adds tokens to an account's allowance.

    Inputs:
        admin_id (int): The admin.
        user_id (int):  The account.
        tokens (int):   Tokens to add (1 or more).

    Returns:
        dict: The new status().

    Raises:
        ToolboxError: If the caller is not an admin or the amount is invalid.
    """
    _require_admin(admin_id)
    if not database.get_user(user_id):
        raise ToolboxError("No such user.")
    database.grant_tokens(user_id, tokens, admin_id=admin_id)
    return status(user_id)


def pending_requests(limit=200):
    """
    All renewal requests waiting for a decision (with the requester's e-mail), newest first.

    Inputs:
        limit (int): Most rows.

    Returns:
        list[dict]: Request rows.
    """
    return database.list_renewal_requests(status="pending", limit=limit)


def user_requests(user_id, limit=50):
    """
    One user's renewal requests (any status), newest first.

    Inputs:
        user_id (int): The user.
        limit (int):   Most rows.

    Returns:
        list[dict]: Request rows.
    """
    return database.list_renewal_requests(user_id=user_id, limit=limit)
