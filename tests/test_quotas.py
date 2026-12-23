"""
tests/test_quotas.py

Tests for token allowances and renewal requests (toolbox/quotas.py) and their use in assistant_5.py.

Runs on a throwaway SQLite database and a temporary e-mail outbox (no real e-mail, no network).
Checked here:
  - status levels: ok, low (< 10 % left), exhausted, unlimited; describe() and the messages
  - the guard on a ProviderChain: calls run while tokens are left, are STOPPED (nothing spent)
    when the allowance is used up, and run again after a renewal
  - renewal requests: validation, one pending at a time, admins e-mailed in the background
  - admin decisions: approve (add), approve as a fresh allowance, reject, custom amount,
    user e-mailed; only active admins may decide; no double decisions
  - admin tools: set an allowance (also unlimited), grant tokens
  - assistant_5: the terminal guard, a clear message (not a crash) when tokens run out, /tokens

How to run (from any folder):  python tests/test_quotas.py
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

import contextlib
import io
import os
import shutil
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace as NS

TEMP_FOLDER = tempfile.mkdtemp(prefix="assistant5_quota_test_")
os.environ["DATABASE_URL"] = f"sqlite:///{(Path(TEMP_FOLDER) / 'quota.db').as_posix()}"
os.environ["MAIL_OUTBOX_DIR"] = str(Path(TEMP_FOLDER) / "outbox")
os.environ["MAIL_OUTBOX_ONLY"] = "1"                  # never send real e-mail, whatever .env says
for name in ("SMTP_USER", "SMTP_PASSWORD", "DEFAULT_TOKEN_QUOTA", "OWNER_EMAIL", "ADMIN_EMAILS", "APP_URL"):
    os.environ.pop(name, None)

sys.path.insert(0, PROJECT_ROOT)
from toolbox import activity, ai_provider as ap, database as db, mailer, quotas, ToolboxError

fails = 0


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


def raises(label, function, kind=ToolboxError, contains=""):
    """
    Check that calling a function raises a given error type (optionally with some text in the message).

    Inputs:
        label (str): name of the check
        function (callable): called with no arguments
        kind (type): the expected exception class
        contains (str): text the message must contain

    Returns:
        Exception | None: The error raised (None when the check failed).
    """
    global fails
    try:
        function()
    except kind as error:
        if contains and contains.lower() not in str(error).lower():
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


def fake_provider(replies):
    """
    An OpenAI-like provider that plays back replies; each call costs 400 input + 100 output tokens.

    Inputs:
        replies (list[str]): The reply texts.

    Returns:
        ai_provider.Provider: The provider (counts calls in .calls_made).
    """
    script = list(replies)
    counter = {"calls": 0}

    def create(model, messages, **options):
        """
        Return the next scripted reply.

        Inputs:
            model (str): Model name.
            messages (list[dict]): Chat messages.
            **options: Ignored.

        Returns:
            object: Shaped like an OpenAI chat completion.
        """
        counter["calls"] += 1
        return NS(choices=[NS(message=NS(content=script.pop(0), tool_calls=None))],
                  usage=NS(prompt_tokens=400, completion_tokens=100, total_tokens=500))

    client = NS(chat=NS(completions=NS(create=create)), models=NS(list=lambda: NS(data=[NS(id="gpt-4.1-mini")])))
    provider = ap.Provider("openai", "https://api.openai.com/v1", "test-key-not-real", "gpt-4.1-mini", client=client)
    provider.calls_made = counter
    return provider


def ask(chain, text="hi"):
    """
    Send one message through a chain.

    Inputs:
        chain (ProviderChain): The chain.
        text (str): The message.

    Returns:
        str: The reply text.
    """
    return chain.chat.completions.create(model="x", messages=[{"role": "user", "content": text}]) \
        .choices[0].message.content


def outbox_to(email):
    """
    The subjects of outbox e-mails sent to one address.

    Inputs:
        email (str): The recipient.

    Returns:
        list[str]: Subjects, newest first.
    """
    return [m["subject"] for m in mailer.read_outbox(100) if m["to"] == email]


try:
    admin = db.create_user("admin@example.com", role="admin", is_verified=True, quota="unlimited")
    user = db.create_user("user@example.com", is_verified=True, quota=2000)
    plain = db.create_user("plain@example.com", is_verified=True)

    # ---------------- status levels ----------------
    info = quotas.status(user["id"])
    check("fresh level ok", info["level"], "ok")
    check("fresh percent", info["percent_used"], 0.0)
    check("no pending", info["pending_request"], None)
    check("describe ok", quotas.describe(info), "0 of 2,000 tokens used (0.0%) - 2,000 left")
    check("default quota for new account", quotas.status(plain["id"])["quota_tokens"], db.DEFAULT_QUOTA)
    check("admin unlimited", quotas.status(admin["id"])["level"], "unlimited")
    check("describe unlimited", "no limit" in quotas.describe(quotas.status(admin["id"])), True)

    # ---------------- the guard on a provider chain ----------------
    recorder = activity.Recorder(user["id"])
    provider = fake_provider([f"answer {i}" for i in range(10)])
    chain = ap.ProviderChain([provider], on_usage=recorder.usage_hook, before_call=quotas.make_guard(user["id"]))
    recorder.user_message("question")
    chain.context = recorder.chain_context("chat")
    check("first answer", ask(chain), "answer 0")
    check("first answer", ask(chain), "answer 1")
    check("first answer", ask(chain), "answer 2")
    info = quotas.status(user["id"])
    check("1500 used", info["used_tokens"], 1500)
    check("level still ok", info["level"], "ok")
    check("fourth answer allowed", ask(chain), "answer 3")      # 2000 used: exactly at the limit afterwards
    info = quotas.status(user["id"])
    check("exhausted at limit", info["level"], "exhausted")
    calls_before = provider.calls_made["calls"]
    error = raises("guard stops the call", lambda: ask(chain), quotas.QuotaExceeded, contains="2,000 tokens")
    check("nothing sent to the AI", provider.calls_made["calls"], calls_before)
    check("nothing more spent", quotas.status(user["id"])["used_tokens"], 2000)
    check("message points to renewal", "Request more tokens" in str(error), True)
    check("error carries status", error.status.get("level") if error else None, "exhausted")
    raises("check() raises too", lambda: quotas.check(user["id"]), quotas.QuotaExceeded)
    check("unlimited never stopped", quotas.check(admin["id"])["level"], "unlimited")

    # ---------------- renewal requests ----------------
    raises("zero tokens", lambda: quotas.request_renewal(user["id"], 0), contains="between")
    raises("too many tokens", lambda: quotas.request_renewal(user["id"], 10**8), contains="between")
    raises("not a number", lambda: quotas.request_renewal(user["id"], "lots"), contains="whole number")
    raises("bool refused", lambda: quotas.request_renewal(user["id"], True), contains="whole number")
    raises("unknown user", lambda: quotas.request_renewal(99999, 100), contains="sign in")
    made = quotas.request_renewal(user["id"], 5000, reason="Finishing my report")
    for job in made["jobs"]:
        job.result(timeout=10)
    check("request pending", made["request"]["status"], "pending")
    check("one admin notified", made["admins_notified"], 1)
    check("admin e-mailed", outbox_to("admin@example.com"), ["New token renewal request"])
    admin_mail = [m for m in mailer.read_outbox(100) if m["to"] == "admin@example.com"][0]["text"]
    check("admin mail names user and amount", "user@example.com" in admin_mail and "5,000" in admin_mail, True)
    raises("second pending refused", lambda: quotas.request_renewal(user["id"], 100), contains="pending")
    info = quotas.status(user["id"])
    check("status shows pending", info["pending_request"]["requested_tokens"], 5000)
    check("message mentions waiting", "waiting for an admin" in quotas.exhausted_message(info), True)
    check("pending list", [r["email"] for r in quotas.pending_requests()], ["user@example.com"])

    # ---------------- admin decisions ----------------
    raises("non-admin cannot decide", lambda: quotas.decide_renewal(user["id"], made["request"]["id"], True),
           contains="Only an admin")
    raises("bad admin id", lambda: quotas.decide_renewal("1", made["request"]["id"], True), contains="Only an admin")
    raises("bad grant", lambda: quotas.decide_renewal(admin["id"], made["request"]["id"], True, granted_tokens=0),
           contains="Grant between")
    decided = quotas.decide_renewal(admin["id"], made["request"]["id"], True, note="Good luck with the report")
    decided["job"].result(timeout=10)
    check("approved", decided["request"]["status"], "approved")
    check("user notified", decided["user_notified"], True)
    check("user e-mailed", outbox_to("user@example.com")[0], "Your token request was approved")
    user_mail = [m for m in mailer.read_outbox(100) if m["to"] == "user@example.com"][0]["text"]
    check("user mail has note", "Good luck with the report" in user_mail, True)
    info = quotas.status(user["id"])
    check("allowance added", info["quota_tokens"], 7000)
    check("usage kept", info["used_tokens"], 2000)
    check("usable again", info["level"], "ok")
    check("chain works again", ask(chain), "answer 4")
    raises("no double decision", lambda: quotas.decide_renewal(admin["id"], made["request"]["id"], False),
           contains="already")

    second = quotas.request_renewal(user["id"], 1000)
    rejected = quotas.decide_renewal(admin["id"], second["request"]["id"], False, note="Not this month")
    rejected["job"].result(timeout=10)
    check("rejected", rejected["request"]["status"], "rejected")
    check("reject e-mail", outbox_to("user@example.com")[0], "Your token request was declined")
    check("reject keeps allowance", quotas.status(user["id"])["quota_tokens"], 7000)

    third = quotas.request_renewal(user["id"], 1000)
    fresh = quotas.decide_renewal(admin["id"], third["request"]["id"], True, granted_tokens=20000, reset_usage=True)
    fresh["job"].result(timeout=10)
    info = quotas.status(user["id"])
    check("fresh allowance", (info["quota_tokens"], info["used_tokens"]), (20000, 0))
    check("custom amount recorded", fresh["request"]["granted_tokens"], 20000)
    check("user history", [r["status"] for r in quotas.user_requests(user["id"])], ["approved", "rejected", "approved"])

    db.update_user(admin["id"], status="suspended")
    fourth = quotas.request_renewal(user["id"], 10)
    check("suspended admin not e-mailed", fourth["admins_notified"], 0)
    raises("suspended admin cannot decide", lambda: quotas.decide_renewal(admin["id"], fourth["request"]["id"], True),
           contains="Only an admin")
    db.update_user(admin["id"], status="active")
    quotas.decide_renewal(admin["id"], fourth["request"]["id"], False)

    # ---------------- direct admin tools ----------------
    raises("non-admin cannot set", lambda: quotas.set_user_quota(user["id"], plain["id"], 5))
    check("set allowance", quotas.set_user_quota(admin["id"], plain["id"], 500)["quota_tokens"], 500)
    check("grant tokens", quotas.grant_tokens(admin["id"], plain["id"], 250)["quota_tokens"], 750)
    check("set unlimited", quotas.set_user_quota(admin["id"], plain["id"], None)["level"], "unlimited")
    raises("unknown user", lambda: quotas.grant_tokens(admin["id"], 99999, 10), contains="No such user")
    db.set_quota(plain["id"], 1000)
    db.record_usage(plain["id"], "openai", "gpt-4.1-mini", 850, 100)
    check("low level", quotas.status(plain["id"])["level"], "low")
    check("describe low", quotas.describe(quotas.status(plain["id"])).endswith("running low"), True)
    actions = {row["action"] for row in db.list_audit()}
    check("audit trail", {"request_renewal", "approve_renewal", "reject_renewal"} <= actions, True)

    # ---------------- assistant_5 (terminal) ----------------
    import assistant_5 as a5
    saved_state = dict(a5.STATE)
    try:
        a5.STATE["recorder"] = activity.Recorder(user["id"], channel="terminal")
        report = a5.handle_command("/tokens")
        check("/tokens shows allowance", "of 20,000 tokens used" in report, True)
        check("/tokens shows model", "gpt-4.1-mini" in report, True)

        class Chain:
            """
            A chain stand-in for start_terminal_recording (on_usage / before_call attributes).

            Inputs (constructor):
                None.

            Output:
                An object with on_usage and before_call set to None.
            """
            on_usage = None
            before_call = None

        terminal_chain = Chain()
        a5.start_terminal_recording(terminal_chain)
        check("terminal guard installed", callable(terminal_chain.before_call), True)
        terminal_chain.before_call({})                     # the owner is unlimited: no error

        def out_of_tokens(**kwargs):
            """
            A client call that fails like an exhausted allowance.

            Inputs:
                **kwargs: The request.

            Returns:
                None.

            Raises:
                QuotaExceeded: Always.
            """
            raise quotas.QuotaExceeded("You have used all 2,000 tokens of your allowance.")

        client = NS(chat=NS(completions=NS(create=out_of_tokens)))
        a5.STATE["recorder"] = None
        printed = io.StringIO()
        with contextlib.redirect_stdout(printed):
            code = a5.answer_once(client, "gpt-4.1-mini", "https://api.openai.com/v1", "a helpful assistant",
                                  "What is the capital of France?")
        check("answer_once returns 1", code, 1)
        check("clear message printed", "used all 2,000 tokens" in printed.getvalue(), True)
    finally:
        a5.STATE.clear()
        a5.STATE.update(saved_state)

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
