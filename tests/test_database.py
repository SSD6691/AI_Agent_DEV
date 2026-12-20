"""
tests/test_database.py

Tests for the database layer (toolbox/database.py), the activity recorder (toolbox/activity.py),
the token-usage hooks on ai_provider.ProviderChain, and the recording wired into assistant_5.py.

Everything runs on a throwaway SQLite file in a temporary folder (DATABASE_URL is pointed at it),
so the real data/assistant5.db is never touched. Checked here:
  - users: creation, email normalising, duplicate emails, invalid emails, updates, owner account
  - one-time codes: newest code wins, older codes retire, expiry, attempts
  - token quotas: atomic usage + deduction (also from 20 threads at once), unlimited accounts
  - renewal requests: one pending at a time, approve (add or reset), reject, no double decisions
  - conversations, messages, tool calls, generated items (secrets never stored), learned tools, audit
  - Recorder: secret scrubbing, per-answer token totals, usage rows linked to the answer
  - ProviderChain hooks: on_usage gets the context, before_call can stop a call, hook errors never break answers
  - assistant_5: quick commands are recorded, secret command outputs are hidden, terminal owner recording

How to run (from any folder):  python tests/test_database.py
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
import shutil
import sys
import tempfile
import threading
from datetime import timedelta
from pathlib import Path
from types import SimpleNamespace as NS

TEMP_FOLDER = tempfile.mkdtemp(prefix="assistant5_db_test_")
TEST_URL = f"sqlite:///{(Path(TEMP_FOLDER) / 'test.db').as_posix()}"
os.environ["DATABASE_URL"] = TEST_URL          # every get_engine() call in this run uses the temporary file
os.environ.pop("OWNER_EMAIL", None)
os.environ.pop("DEFAULT_TOKEN_QUOTA", None)

sys.path.insert(0, PROJECT_ROOT)
import sqlalchemy as sa
from toolbox import activity, ai_provider as ap, database as db, ToolboxError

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


def raises(label, function, contains=""):
    """
    Check that calling a function raises ToolboxError (optionally with some text in the message).

    Inputs:
        label (str): name of the check
        function (callable): called with no arguments
        contains (str): text the error message must contain ("" = any message)

    Returns:
        None. Adds 1 to the global failure counter when no matching error is raised.
    """
    global fails
    try:
        function()
    except ToolboxError as error:
        if contains and contains.lower() not in str(error).lower():
            fails += 1
            print(f"FAIL {label}: error {error!r} does not contain {contains!r}")
        return
    except Exception as error:
        fails += 1
        print(f"FAIL {label}: raised {type(error).__name__} instead of ToolboxError: {error}")
        return
    fails += 1
    print(f"FAIL {label}: no error raised")


def fake_provider(name, replies, model="gpt-4.1-mini"):
    """
    An ai_provider.Provider whose client plays back replies (each costs 100 input + 20 output tokens).

    Inputs:
        name (str): "openai" or "ollama".
        replies (list): Reply texts, or exceptions to raise.
        model (str): Model name.

    Returns:
        ai_provider.Provider: The provider.
    """
    script = list(replies)

    def create(model, messages, **options):
        """
        Return the next scripted reply shaped like an OpenAI chat completion.

        Inputs:
            model (str): Model name.
            messages (list[dict]): Chat messages.
            **options: Ignored request options.

        Returns:
            object: With .choices[0].message.content and .usage.
        """
        step = script.pop(0)
        if isinstance(step, Exception):
            raise step
        return NS(choices=[NS(message=NS(content=step, tool_calls=None))],
                  usage=NS(prompt_tokens=100, completion_tokens=20, total_tokens=120))

    client = NS(chat=NS(completions=NS(create=create)), models=NS(list=lambda: NS(data=[NS(id=model)])))
    url = "https://api.openai.com/v1" if name == "openai" else "http://localhost:11434/v1"
    return ap.Provider(name, url, "test-key-not-real" if name == "openai" else "ollama", model, client=client)


try:
    # ---------------- engine ----------------
    db.reset_engines()
    engine = db.get_engine()
    check("engine uses the test file", str(engine.url).endswith("test.db"), True)
    check("same engine is reused", db.get_engine() is engine, True)
    tables = set(sa.inspect(engine).get_table_names())
    for name in ("users", "auth_codes", "login_events", "token_quotas", "conversations", "messages", "token_usage",
                 "renewal_requests", "tool_calls", "uploaded_files", "generated_items", "learned_tools", "audit_log"):
        check(f"table {name} exists", name in tables, True)
    check("postgres url normalised", db._database_url("x") == "x", True)
    old = os.environ["DATABASE_URL"]
    os.environ["DATABASE_URL"] = "postgres://u:pw@host/db"
    check("postgres:// -> psycopg", db._database_url(), "postgresql+psycopg://u:pw@host/db")
    os.environ["DATABASE_URL"] = old
    check("password masked in errors", "pw" not in db._safe_error(Exception("postgresql://u:pw@host/db")), True)

    # ---------------- users ----------------
    alice = db.create_user("  Alice@Example.COM ", password_hash="hash-a", display_name="Alice")
    check("email normalised", alice["email"], "alice@example.com")
    check("new user not verified", bool(alice["is_verified"]), False)
    check("default role", alice["role"], "user")
    raises("duplicate email", lambda: db.create_user("alice@example.com"), contains="already")
    raises("invalid email", lambda: db.create_user("not-an-email"))
    raises("invalid role", lambda: db.create_user("bob@example.com", role="boss"))
    check("find by email (any case)", db.get_user_by_email("ALICE@example.com")["id"], alice["id"])
    check("unknown email", db.get_user_by_email("nobody@example.com"), None)
    db.update_user(alice["id"], is_verified=True, preferred_role="chef")
    alice = db.get_user(alice["id"])
    check("update verified", bool(alice["is_verified"]), True)
    check("update preferred role", alice["preferred_role"], "chef")
    raises("unknown field refused", lambda: db.update_user(alice["id"], email="x@example.com"))
    owner = db.owner_account()
    check("owner email", owner["email"], "owner@assistant5.local")
    check("owner is admin", owner["role"], "admin")
    check("owner reused", db.owner_account()["id"], owner["id"])
    check("owner unlimited", db.get_quota(owner["id"])["unlimited"], True)
    check("user count", db.count_users(), 2)
    check("search users", [u["email"] for u in db.list_users(search="alice")], ["alice@example.com"])

    # ---------------- one-time codes ----------------
    first = db.store_code(alice["id"], "login", "code-hash-1", minutes=10)
    check("code hash not returned", "code_hash" in first, False)
    second = db.store_code(alice["id"], "login", "code-hash-2", minutes=10)
    active = db.get_active_code(alice["id"], "login")
    check("newest code is active", active["id"], second["id"])
    check("active code has hash", active["code_hash"], "code-hash-2")
    db.add_code_attempt(second["id"])
    check("attempt counted", db.get_active_code(alice["id"], "login")["attempts"], 1)
    check("codes counted", db.count_recent_codes(alice["id"], "login"), 2)
    with engine.begin() as connection:                       # make the code expire
        connection.execute(db.auth_codes.update().where(db.auth_codes.c.id == second["id"])
                           .values(expires_at=db._now() - timedelta(minutes=1)))
    check("expired code ignored", db.get_active_code(alice["id"], "login"), None)
    third = db.store_code(alice["id"], "reset_password", "code-hash-3")
    db.mark_code_used(third["id"])
    check("used code ignored", db.get_active_code(alice["id"], "reset_password"), None)
    raises("unknown purpose", lambda: db.store_code(alice["id"], "hack", "x"))
    db.record_login("alice@example.com", "password", False, reason="wrong password")
    db.record_login("alice@example.com", "password", True, user_id=alice["id"])
    check("failed logins counted", db.recent_failed_logins("alice@example.com"), 1)

    # ---------------- quotas and usage ----------------
    quota = db.get_quota(alice["id"])
    check("default quota", quota["quota_tokens"], db.DEFAULT_QUOTA)
    check("nothing used", quota["used_tokens"], 0)
    result = db.record_usage(alice["id"], "openai", "gpt-4.1-mini", 1000, 200, purpose="chat", latency_ms=500)
    check("total = input + output", result["total_tokens"], 1200)
    check("remaining after use", result["remaining"], db.DEFAULT_QUOTA - 1200)
    check("cost estimated", result["cost_estimate"] is not None and result["cost_estimate"] > 0, True)
    check("ollama is free", db.estimate_cost("llama3", 1000, 1000, "ollama"), 0.0)
    raises("negative tokens refused", lambda: db.record_usage(alice["id"], "openai", "m", -5, 0))

    def spend():
        """
        Record 100 tokens of usage for Alice (run from many threads at once).

        Inputs:
            None.

        Returns:
            None.
        """
        db.record_usage(alice["id"], "openai", "gpt-4.1-mini", 80, 20, purpose="parallel")

    workers = [threading.Thread(target=spend) for _ in range(20)]
    for worker in workers:
        worker.start()
    for worker in workers:
        worker.join()
    check("parallel usage deducted exactly", db.get_quota(alice["id"])["used_tokens"], 1200 + 20 * 100)
    summary = db.usage_summary(user_id=alice["id"])
    check("summary input", summary["input_tokens"], 1000 + 20 * 80)
    check("summary output", summary["output_tokens"], 200 + 20 * 20)
    check("summary total", summary["total_tokens"], 3200)
    check("summary calls", summary["calls"], 21)
    check("usage by model", [row["model"] for row in db.usage_by_model(user_id=alice["id"])], ["gpt-4.1-mini"])
    check("usage by day has today", sum(row["total_tokens"] for row in db.usage_by_day(alice["id"])), 3200)
    check("usage by user", db.usage_by_user()[0]["email"], "alice@example.com")

    db.set_quota(alice["id"], 3500, admin_id=owner["id"])
    db.record_usage(alice["id"], "openai", "gpt-4.1-mini", 250, 50)
    quota = db.get_quota(alice["id"])
    check("quota exhausted", quota["exhausted"], True)
    check("remaining never negative", quota["remaining"], 0)
    db.record_usage(owner["id"], "openai", "gpt-4.1-mini", 10**6, 10**6)
    check("unlimited never exhausted", db.get_quota(owner["id"])["exhausted"], False)
    check("unlimited remaining is None", db.quota_remaining(owner["id"]), None)

    # ---------------- renewal requests ----------------
    request = db.create_renewal_request(alice["id"], 5000, reason="Need more for my project")
    check("request pending", request["status"], "pending")
    raises("second pending refused", lambda: db.create_renewal_request(alice["id"], 100), contains="pending")
    raises("zero tokens refused", lambda: db.create_renewal_request(owner["id"], 0))
    raises("huge request refused", lambda: db.create_renewal_request(owner["id"], 10**9))
    check("pending list", [r["email"] for r in db.list_renewal_requests(status="pending")], ["alice@example.com"])
    decided = db.decide_renewal_request(request["id"], True, owner["id"], note="Enjoy")
    check("approved", decided["status"], "approved")
    check("granted = requested", decided["granted_tokens"], 5000)
    check("quota increased", db.get_quota(alice["id"])["quota_tokens"], 3500 + 5000)
    check("no longer exhausted", db.get_quota(alice["id"])["exhausted"], False)
    raises("cannot decide twice", lambda: db.decide_renewal_request(request["id"], False, owner["id"]),
           contains="already")
    request = db.create_renewal_request(alice["id"], 1000)
    check("rejected", db.decide_renewal_request(request["id"], False, owner["id"], note="No")["status"], "rejected")
    check("reject keeps quota", db.get_quota(alice["id"])["quota_tokens"], 8500)
    request = db.create_renewal_request(alice["id"], 2000)
    db.decide_renewal_request(request["id"], True, owner["id"], granted_tokens=50_000, reset_usage=True)
    quota = db.get_quota(alice["id"])
    check("reset: new quota", quota["quota_tokens"], 50_000)
    check("reset: usage cleared", quota["used_tokens"], 0)
    raises("unknown request", lambda: db.decide_renewal_request(99999, True, owner["id"]))
    actions = [row["action"] for row in db.list_audit()]
    check("audit has approvals", actions.count("approve_renewal"), 2)
    check("audit has rejection", actions.count("reject_renewal"), 1)

    # ---------------- generated items never store secrets ----------------
    item = db.add_generated_item(alice["id"], "password", length=16, strength="strong",
                                 details={"password": "S3cret!", "charset": "all", "count": 1})
    check("secret key dropped", "password" in (item["details"] or {}), False)
    check("safe detail kept", item["details"]["charset"], "all")

    # ---------------- Recorder ----------------
    check("scrub secret args", activity.scrub_arguments("check_password_strength", {"password": "x", "n": 1}),
          {"password": "[hidden]", "n": 1})
    check("normal args kept", activity.scrub_arguments("calculate", {"expression": "2+2"}), {"expression": "2+2"})
    summary_text = activity.summarise_result("generate_password", {"password": "Zx9!Zx9!", "length": 8})
    check("secret result hidden", "Zx9!" in summary_text, False)
    check("secret result marked", summary_text.startswith("[secret hidden]"), True)
    raises("recorder needs int id", lambda: activity.Recorder("1"))

    recorder = activity.Recorder(alice["id"], channel="web")
    recorder.start_conversation(role_text="a friendly chef", theme="chef", title="Pasta")
    recorder.user_message("How long do I boil pasta?")
    recorder.usage_hook({"provider": "openai", "model": "gpt-4.1-mini", "input_tokens": 300, "output_tokens": 40,
                         "total_tokens": 340, "purpose": "chat"})
    recorder.tool_call("calculate", {"expression": "8+2"}, {"result": 10}, duration_ms=3)
    recorder.tool_call("generate_password", {"length": 12}, {"password": "Ab1!Ab1!Ab1!", "length": 12,
                                                             "strength": "strong"})
    recorder.usage_hook({"provider": "openai", "model": "gpt-4.1-mini", "input_tokens": 400, "output_tokens": 60,
                         "total_tokens": 460, "purpose": "chat"})
    answer_id = recorder.assistant_message("About 8-10 minutes.", seconds=1.5)
    messages = db.get_messages(recorder.conversation_id)
    check("two messages", [m["sender"] for m in messages], ["user", "assistant"])
    answer = messages[-1]
    check("answer input tokens", answer["input_tokens"], 700)
    check("answer output tokens", answer["output_tokens"], 100)
    check("answer total tokens", answer["total_tokens"], 800)
    check("answer model", answer["model"], "gpt-4.1-mini")
    check("turn reset", recorder.turn["total_tokens"], 0)
    calls = db.get_tool_calls(recorder.conversation_id)
    check("tool calls stored", [c["tool_name"] for c in calls], ["calculate", "generate_password"])
    check("tool calls linked to answer", {c["message_id"] for c in calls}, {answer_id})
    check("password never stored", any("Ab1!" in str(c) for c in calls), False)
    with engine.connect() as connection:
        linked = connection.execute(sa.select(sa.func.count()).select_from(db.token_usage).where(
            db.token_usage.c.message_id == answer_id)).scalar()
    check("usage rows linked to answer", linked, 2)
    kinds = [g["kind"] for g in db.list_generated_items(alice["id"])]
    check("generated password recorded (metadata)", "password" in kinds, True)
    check("generated items never hold the value", any("Ab1!" in str(g) for g in db.list_generated_items(alice["id"])),
          False)
    recorder.command("/pin 6", "Your PIN: 482913")
    recorder.command("/time London", "London: 10:00")
    stored = [m["content"] for m in db.get_messages(recorder.conversation_id)]
    check("secret command output hidden", "Your PIN: 482913" in stored, False)
    check("hidden marker stored", "[generated secret hidden]" in stored, True)
    check("normal command output kept", "London: 10:00" in stored, True)
    check("chain context", recorder.chain_context("summary"),
          {"purpose": "summary", "user_id": alice["id"], "conversation_id": recorder.conversation_id})
    file_id = recorder.file_uploaded({"relative_path": "notes.txt", "kind": "text", "file_bytes": 12,
                                      "fingerprint": "abc", "metadata": {},
                                      "sections": [{"location": "line 1", "text": "hello world"}]})
    files = db.list_uploaded_files(alice["id"])
    check("file stored", [f["name"] for f in files], ["notes.txt"])
    check("listing leaves out the text", "extracted_text" in files[0], False)
    with engine.connect() as connection:
        text = connection.execute(sa.select(db.uploaded_files.c.extracted_text).where(
            db.uploaded_files.c.id == file_id)).scalar()
    check("file text stored", "hello world" in (text or ""), True)
    check("file id returned", files[0]["id"], file_id)
    db.mark_file_deleted(alice["id"], "notes.txt")
    check("deleted file hidden", db.list_uploaded_files(alice["id"]), [])
    check("conversation listed", db.list_conversations(alice["id"])[0]["id"], recorder.conversation_id)
    check("other user cannot read it", db.get_conversation(recorder.conversation_id, user_id=owner["id"]), None)

    db.upsert_learned_tool("tip_calc", description="Tip calculator", file_sha256="f00", created_by=owner["id"])
    db.upsert_learned_tool("tip_calc", description="Tip calculator v2", uses=3)
    tools = db.list_learned_tools()
    check("learned tool upserted once", [t["name"] for t in tools], ["tip_calc"])
    check("learned tool updated", tools[0]["description"], "Tip calculator v2")

    # ---------------- ProviderChain hooks ----------------
    events, contexts = [], []
    chain = ap.ProviderChain([fake_provider("openai", ["hello", "again"])], on_usage=events.append,
                             before_call=contexts.append)
    chain.context = {"purpose": "welcome", "user_id": alice["id"], "conversation_id": 7}
    reply = chain.chat.completions.create(model="x", messages=[{"role": "user", "content": "hi"}])
    check("reply returned", reply.choices[0].message.content, "hello")
    check("before_call got context", contexts[-1]["purpose"], "welcome")
    check("on_usage provider", events[-1]["provider"], "openai")
    check("on_usage tokens", (events[-1]["input_tokens"], events[-1]["output_tokens"], events[-1]["total_tokens"]),
          (100, 20, 120))
    check("on_usage has context", (events[-1]["purpose"], events[-1]["conversation_id"]), ("welcome", 7))
    check("latency measured", isinstance(events[-1]["latency_ms"], int), True)

    def no_tokens_left(context):
        """
        A before_call hook that refuses every call (like an exhausted quota).

        Inputs:
            context (dict): The chain context.

        Returns:
            None.

        Raises:
            ToolboxError: Always.
        """
        raise ToolboxError("Your token quota is used up.")

    chain.before_call = no_tokens_left
    raises("before_call stops the call",
           lambda: chain.chat.completions.create(model="x", messages=[{"role": "user", "content": "hi"}]),
           contains="quota")

    notes = []

    def broken_hook(event):
        """
        An on_usage hook that always fails (the answer must still arrive).

        Inputs:
            event (dict): The usage event.

        Returns:
            None.

        Raises:
            RuntimeError: Always.
        """
        raise RuntimeError("database down")

    chain = ap.ProviderChain([fake_provider("openai", ["one", "two"])], on_usage=broken_hook, notify=notes.append)
    check("answer despite broken hook",
          chain.chat.completions.create(model="x", messages=[{"role": "user", "content": "a"}])
          .choices[0].message.content, "one")
    chain.chat.completions.create(model="x", messages=[{"role": "user", "content": "b"}])
    check("broken hook warned once", sum("could not be recorded" in n for n in notes), 1)

    bob = db.create_user("bob@example.com", is_verified=True)
    bob_recorder = activity.Recorder(bob["id"])
    chain = ap.ProviderChain([fake_provider("openai", ["fine"])], on_usage=bob_recorder.usage_hook)
    bob_recorder.user_message("hi")
    chain.context = bob_recorder.chain_context("chat")
    chain.chat.completions.create(model="x", messages=[{"role": "user", "content": "hi"}])
    check("chain -> recorder -> quota", db.get_quota(bob["id"])["used_tokens"], 120)

    # ---------------- assistant_5 recording ----------------
    import assistant_5 as a5
    saved_state = dict(a5.STATE)
    try:
        a5.STATE["recorder"] = activity.Recorder(bob["id"], channel="terminal")
        a5.handle_command("/pin 6")
        a5.handle_command("/calc 6*7")
        stored = db.get_messages(a5.STATE["recorder"].conversation_id)
        contents = [m["content"] for m in stored]
        check("command recorded", "/pin 6" in contents and "/calc 6*7" in contents, True)
        check("terminal PIN hidden", "[generated secret hidden]" in contents, True)
        check("calc output recorded", any("42" in c for c in contents if c not in ("/calc 6*7",)), True)
        check("pin metadata recorded", "pin" in [g["kind"] for g in db.list_generated_items(bob["id"])], True)

        class FakeChain:
            """
            A minimal chain stand-in with an on_usage attribute (for start_terminal_recording).

            Inputs (constructor):
                None.

            Output:
                An object with on_usage = None.
            """
            on_usage = None

        fake_chain = FakeChain()
        terminal = a5.start_terminal_recording(fake_chain)
        check("terminal records as owner", terminal.user_id, owner["id"])
        check("terminal channel", terminal.channel, "terminal")
        check("chain hook connected", fake_chain.on_usage == terminal.usage_hook, True)
        context_holder = NS(context={"purpose": "chat"})
        a5.set_chain_context(context_holder, {"purpose": "summary"})
        check("set_chain_context updates", context_holder.context["purpose"], "summary")
        a5.set_chain_context(NS(), {"purpose": "summary"})          # no context attribute: ignored
        a5.STATE["db_warned"] = False
        a5.record_safely(lambda: (_ for _ in ()).throw(RuntimeError("boom")))
        check("record_safely swallows errors", a5.STATE["db_warned"], True)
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
