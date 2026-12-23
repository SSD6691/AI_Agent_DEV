"""
tests/test_page_results.py

Tests for saving every answer on every page (database schema 5, page_results) with its latency and tokens
(a throwaway database, a stand-in AI, no network):
  - database.py: record_page_result (pages, layers, unknown page refused, negative numbers refused, an unknown
    layer stored as "ai", long text cut, odd details kept as text), list_page_results (per user, per page,
    newest first), page_results_summary (answers, failures, average latency, tokens per page and layer), the
    table is created again for an older database, SCHEMA_VERSION 5
  - ai_provider.capture_usage: the tokens, calls, AI time, provider and model of every AI call inside the block,
    also from parallel threads; nothing is counted outside a block
  - activity.Recorder: a chat answer is saved with its tokens, AI time and latency (layer = the provider); a
    quick command (layer "command"); a generated secret is never saved (answer and question hidden);
    record_page=False saves nothing; a database failure never raises
  - webui/history.py: layer_of, rows_for_table, record without a signed-in visitor
  - the pages (Streamlit AppTest): a translation on अनुवाद (tokens from the stand-in AI, latency, layer "openai"),
    a translation answered by the rules (0 tokens), the script converter, the Calculator, Roll dice, Strong
    password (the password itself never saved), World clock; My account → Answers; Admin → Overview

How to run (from any folder):  python tests/test_page_results.py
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

import json
import logging
import os
import re
import shutil
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace as NS

DB_FOLDER = tempfile.mkdtemp(prefix="assistant5_page_results_test_")
os.environ["DATABASE_URL"] = f"sqlite:///{(Path(DB_FOLDER) / 'answers.db').as_posix()}"
os.environ["ANUVADA_CACHE"] = "off"                      # every translation really asks the stand-in AI
sys.path.insert(0, PROJECT_ROOT)
os.chdir(PROJECT_ROOT)
logging.getLogger("streamlit").setLevel(logging.ERROR)

from toolbox import ToolboxError, activity, ai_provider as ap, auth, database, parallel
from webui import history

fails = 0
APP_FILE = str(Path(PROJECT_ROOT) / "app.py")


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


def raises(label, function, *args, **kwargs):
    """
    Check that a call raises ToolboxError.

    Inputs:
        label (str):         name of the check
        function (callable): the call
        *args, **kwargs:     its inputs

    Returns:
        str: the message ("" when nothing was raised, counted as a failure).
    """
    try:
        function(*args, **kwargs)
    except ToolboxError as error:
        return str(error)
    check(label + " raises ToolboxError", "no error", "ToolboxError")
    return ""


class StandInClient:
    """
    A stand-in OpenAI client: answers translation requests with JSON and reports 7 input and 3 output tokens.

    Inputs (constructor):
        None.

    Output:
        An object with .chat.completions.create(...).
    """

    def __init__(self):
        """Set up the stand-in. Inputs: None. Returns: None."""
        self.chat = NS(completions=NS(create=self.create))

    def create(self, model=None, messages=None, **options):
        """
        Answer one request.

        Inputs:
            model (str | None):    Ignored.
            messages (list[dict]): The chat messages.
            **options:             Ignored.

        Returns:
            object: A chat-completion-like response with usage.
        """
        system = messages[0]["content"] if messages else ""
        if "identify languages" in system:
            content = json.dumps({"language": "English"})
        elif "into" in system:
            content = json.dumps({"translation": "नमस्ते मित्र", "notes": ""}, ensure_ascii=False)
        else:
            content = "fine"
        return NS(choices=[NS(message=NS(content=content, tool_calls=None))], model="gpt-4.1-mini",
                  usage=NS(prompt_tokens=7, completion_tokens=3, total_tokens=10))


def make_chain():
    """
    A real ProviderChain whose OpenAI provider uses the stand-in client.

    Inputs:
        None.

    Returns:
        ai_provider.ProviderChain: The chain.
    """
    provider = ap.Provider("openai", "https://api.openai.com/v1", "sk-test-not-real-1234567890", "gpt-4.1-mini",
                           client=StandInClient())
    provider.status = {"available": True, "reason": "ready"}
    return ap.ProviderChain([provider], max_session_tokens=50_000)


def ask_once(chain):
    """
    One AI call through the chain (for the capture tests).

    Inputs:
        chain (ProviderChain): The chain.

    Returns:
        str: The answer text.
    """
    response = chain.chat.completions.create(model=None, messages=[{"role": "user", "content": "hi"}])
    return response.choices[0].message.content


def button(at, label):
    """
    The first button in the main area with this label.

    Inputs:
        at (AppTest): the running app
        label (str):  the label

    Returns:
        the button element (or None).
    """
    return next((b for b in at.main.button if b.label == label), None)


try:
    # ---------------- database ----------------
    check("schema version", database.SCHEMA_VERSION, 5)
    user = database.create_user("answers@example.com", is_verified=True)
    other = database.create_user("other@example.com", is_verified=True)
    first = database.record_page_result(user["id"], "calculator", "2+2", "4", latency_ms=12,
                                        details={"subject": "math"})
    database.record_page_result(user["id"], "anuvada", "Hello", "नमस्ते", layer="openai", provider="openai",
                                model="gpt-4.1-mini", input_tokens=30, output_tokens=5, latency_ms=900,
                                ai_latency_ms=800)
    database.record_page_result(user["id"], "anuvada", "Hi", "x", layer="openai", input_tokens=10,
                                output_tokens=5, latency_ms=300, ok=False)
    database.record_page_result(other["id"], "dice", "Roll 2d6", "⚀ ⚅ = 7", layer="strange-layer")
    rows = database.list_page_results(user["id"])
    check("newest first", [r["input_text"] for r in rows], ["Hi", "Hello", "2+2"])
    check("total = input + output", rows[1]["total_tokens"], 35)
    check("details kept", rows[2]["details"], {"subject": "math"})
    check("per page", [r["input_text"] for r in database.list_page_results(user["id"], page="calculator")], ["2+2"])
    check("unknown layer stored as ai", database.list_page_results(other["id"])[0]["layer"], "ai")
    check("everyone's (admin)", len(database.list_page_results()), 4)
    summary = {(r["page"], r["layer"]): r for r in database.page_results_summary(user_id=user["id"])}
    check("summary per page and layer", sorted(summary), [("anuvada", "openai"), ("calculator", "rules")])
    check("summary numbers", (summary[("anuvada", "openai")]["answers"], summary[("anuvada", "openai")]["failed"],
                              summary[("anuvada", "openai")]["avg_latency_ms"],
                              summary[("anuvada", "openai")]["total_tokens"]), (2, 1, 600, 50))
    check("unknown page refused", "Unknown page" in raises("page", database.record_page_result, user["id"],
                                                           "games", "q", "a"), True)
    raises("negative tokens", database.record_page_result, user["id"], "chat", "q", "a", input_tokens=-1)
    long_id = database.record_page_result(user["id"], "chat", "q" * 50_000, "a", details={"when": object()})
    long_row = database.list_page_results(user["id"], page="chat")[0]
    check("long text cut", len(long_row["input_text"]) <= database.MAX_STORED_TEXT, True)
    check("odd details kept as text", isinstance(long_row["details"], dict), True)
    with database.get_engine().begin() as connection:               # an older database without the table
        connection.execute(database.sa.text("DROP TABLE page_results"))
    database.init_db(database.get_engine())
    check("table made again for an older database", database.list_page_results(user["id"]), [])

    # ---------------- capture_usage ----------------
    chain = make_chain()
    ask_once(chain)                                                   # outside a block: nothing to add to
    with ap.capture_usage() as usage:
        ask_once(chain)
    check("one call captured", (usage["calls"], usage["input_tokens"], usage["output_tokens"],
                                usage["total_tokens"], usage["providers"], usage["models"]),
          (1, 7, 3, 10, ["openai"], ["gpt-4.1-mini"]))
    check("AI time counted", usage["ai_latency_ms"] >= 0, True)
    with ap.capture_usage() as threaded:
        parallel.map_threads(lambda _: ask_once(chain), range(3), workers=3)
    check("calls from parallel threads", (threaded["calls"], threaded["total_tokens"]), (3, 30))
    check("closed block stays as it was", usage["calls"], 1)

    # ---------------- Recorder (the chat) ----------------
    recorder = activity.Recorder(user["id"])
    recorder.user_message("What is 2+2?")
    recorder.usage_hook({"provider": "openai", "model": "gpt-4.1-mini", "input_tokens": 40, "output_tokens": 8,
                         "total_tokens": 48, "latency_ms": 650})
    recorder.assistant_message("It is 4.", seconds=1.25)
    chat_row = database.list_page_results(user["id"], page="chat")[0]
    check("chat answer saved", (chat_row["input_text"], chat_row["output_text"], chat_row["layer"],
                                chat_row["input_tokens"], chat_row["output_tokens"], chat_row["total_tokens"],
                                chat_row["latency_ms"], chat_row["ai_latency_ms"],
                                chat_row["conversation_id"] == recorder.conversation_id),
          ("What is 2+2?", "It is 4.", "openai", 40, 8, 48, 1250, 650, True))
    recorder.command("/time Tokyo", "Tokyo 10:00")
    check("quick command saved", database.list_page_results(user["id"], page="chat")[0]["layer"], "command")
    recorder.command("/pin 6", "123456")
    pin_row = database.list_page_results(user["id"], page="chat")[0]
    check("generated PIN never saved", ("123456" in pin_row["output_text"], pin_row["output_text"]),
          (False, "[generated secret hidden]"))
    recorder.user_message("check the strength of hunter2")
    recorder.tool_call("check_password_strength", {"password": "hunter2"}, {"strength": "Weak"})
    recorder.assistant_message("hunter2 is weak", seconds=0.2)
    secret_row = database.list_page_results(user["id"], page="chat")[0]
    check("password question and answer hidden", ("hunter2" in secret_row["input_text"] + secret_row["output_text"],
                                                  secret_row["layer"]), (False, "tool"))
    count = len(database.list_page_results(user["id"], page="chat"))
    recorder.command("[अनुवाद] /translate to hindi Hello", "नमस्ते", False)
    check("record_page=False saves nothing", len(database.list_page_results(user["id"], page="chat")), count)
    broken = activity.Recorder(99_999)                               # no such user: the save fails quietly
    check("a failed save never raises", broken.page_result("chat", "q", "a"), None)

    # ---------------- webui/history.py ----------------
    check("layer of an AI box", history.layer_of({"calls": 2, "providers": ["ollama", "openai"]}), "openai")
    check("layer without AI", (history.layer_of({}, "cache"), history.layer_of(None)), ("cache", "rules"))
    check("unknown provider", history.layer_of({"calls": 1, "providers": ["my-server-x"]}), "ai")
    table = history.rows_for_table(database.list_page_results(user["id"], page="chat", limit=1))
    check("table columns", list(table[0]), ["time", "page", "question", "answer", "answered by", "latency (s)",
                                            "input tokens", "output tokens", "total tokens"])
    check("record without a visitor", history.record("chat", "q", "a"), None)

    # ---------------- the pages ----------------
    from streamlit.testing.v1 import AppTest
    page_user = auth.public_user(database.create_user("pages@example.com", is_verified=True))

    def start(page):
        """
        Open a page signed in as the page test account, with the stand-in AI.

        Inputs:
            page (str): A page file.

        Returns:
            AppTest: The app on that page.
        """
        app = AppTest.from_file(APP_FILE, default_timeout=120)
        app.session_state["_test_chain"] = make_chain()
        app.session_state["user"] = page_user
        app.run()
        app.switch_page(page).run()
        return app

    def latest(page):
        """
        The newest saved answer of the page test account on one page.

        Inputs:
            page (str): A database.PAGES key.

        Returns:
            dict | None: The row.
        """
        found = database.list_page_results(page_user["id"], page=page, limit=1)
        return found[0] if found else None

    at = start("app_pages/translate.py")
    at.text_area(key="anuvada_text").set_value("Good afternoon, my wonderful friend")
    at.multiselect(key="anuvada_to").set_value(["hindi"])
    button(at, "Translate").click().run()
    check("अनुवाद runs", [str(e.value)[:200] for e in at.exception], [])
    row = latest("anuvada")
    check("translation saved with tokens and latency",
          (row["layer"], row["provider"], row["input_tokens"] > 0, row["output_tokens"] > 0,
           row["total_tokens"] == row["input_tokens"] + row["output_tokens"], row["latency_ms"] is not None,
           row["ai_latency_ms"] is not None, "नमस्ते मित्र" in row["output_text"], row["details"]["targets"]),
          ("openai", "openai", True, True, True, True, True, True, ["hindi"]))
    at.text_area(key="anuvada_text").set_value("Thank you")
    at.selectbox(key="anuvada_from").set_value("english")      # no language detection by the AI
    button(at, "Translate").click().run()
    row = latest("anuvada")
    check("rules answer saved with 0 tokens", (row["layer"], row["total_tokens"], row["input_text"]),
          ("rules", 0, "Thank you"))
    at.button(key="anuvada_sample").click().run()
    at.button(key="anuvada_convert_all").click().run()
    row = latest("anuvada")
    check("every script saved", (row["layer"], row["details"]["mode"], row["details"]["scripts"]),
          ("rules", "every script", 43))
    at.selectbox(key="anuvada_script_to").set_value("greek")
    button(at, "Convert the script").click().run()
    check("one script saved", (latest("anuvada")["details"]["target"], latest("anuvada")["layer"]), ("greek", "rules"))

    calc = start("app_pages/calculator.py")
    button(calc, "Calculate").click().run()
    row = latest("calculator")
    check("calculator saved", (row is not None, row and row["layer"], row and row["ok"],
                               row and bool(row["details"].get("calculator"))), (True, "rules", True, True))

    dice_page = start("app_pages/dice.py")
    button(dice_page, "Roll").click().run()
    row = latest("dice")
    check("dice roll saved", (row["input_text"], str(dice_page.session_state["dice_last"]["total"]) in row["output_text"]),
          ("Roll 2d6", True))

    pw = start("app_pages/password.py")
    button(pw, "Generate").click().run()
    made = pw.session_state["pw_results"]["items"][0]["password"]
    row = latest("password")
    stored = json.dumps(database.list_page_results(page_user["id"]), default=str)
    check("password: only kind and strength", (row["output_text"].startswith("[generated password left out]"),
                                               made in stored, row["details"]["kind"]), (True, False, "password"))

    clock = start("app_pages/world_clock.py")
    button(clock, "Convert").click().run()
    row = latest("clock")
    check("time conversion saved", (row is not None, row and "London" in row["output_text"]), (True, True))

    account = start("app_pages/account.py")
    check("account runs", [str(e.value)[:200] for e in account.exception], [])
    answers = next((df for df in account.dataframe if "answered by" in df.value.columns), None)
    check("My account → Answers table", answers is not None and len(answers.value) >= 6, True)
    check("Answers metrics", any(m.label == "Without AI" for m in account.metric), True)
    account.session_state["answers_page"] = "dice"
    account.run()
    answers = next((df for df in account.dataframe if "answered by" in df.value.columns), None)
    check("filter by page", answers is not None and set(answers.value["page"]) == {"🎲 Roll dice"}, True)

    database.update_user(page_user["id"], role="admin")
    admin = start("app_pages/admin.py")
    check("admin runs", [str(e.value)[:200] for e in admin.exception], [])
    check("Admin → answers on every page", any("answers" in df.value.columns and "answered by" in df.value.columns
                                               for df in admin.dataframe), True)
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
    shutil.rmtree(DB_FOLDER, ignore_errors=True)

print(f"FAILURES: {fails}")
sys.exit(1 if fails else 0)
