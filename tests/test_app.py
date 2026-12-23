"""
tests/test_app.py

Tests for the Streamlit web app (app.py), using Streamlit's own AppTest runner and a provider
chain built from fake AI clients (no network, no costs):
    - the page, welcome card and header; questions WITHOUT files; tool steps
    - role changes switch the avatar; quick commands; QR codes become images
    - files: many types at once, duplicates, refused types, limits, safe names, deleting;
      questions about the files with sources; the "Ask about" filter; quick actions adapt
    - two visitors are isolated; admin-only commands; the rate limit
    - accounts: the sign-in page for visitors who are not signed in, signing in with a password,
      chats and token usage saved in the database for the account, an exhausted allowance stops
      the AI with a clear message (signed-in users are created in a throwaway database)

How to run (from any folder):  python tests/test_app.py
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

import io
import json
import logging
import os
import shutil
import sys
import tempfile
import time
from pathlib import Path
from types import SimpleNamespace as NS

sys.path.insert(0, PROJECT_ROOT)
os.chdir(PROJECT_ROOT)
logging.getLogger("streamlit").setLevel(logging.ERROR)
DB_FOLDER = tempfile.mkdtemp(prefix="assistant5_app_test_")
os.environ["DATABASE_URL"] = f"sqlite:///{(Path(DB_FOLDER) / 'app.db').as_posix()}"
os.environ["MAIL_OUTBOX_DIR"] = str(Path(DB_FOLDER) / "outbox")
os.environ["MAIL_OUTBOX_ONLY"] = "1"                  # never send real e-mail, whatever .env says
for name in ("SMTP_USER", "SMTP_PASSWORD", "ADMIN_EMAILS", "SHOW_CODES_WITHOUT_EMAIL"):
    os.environ.pop(name, None)
from streamlit.testing.v1 import AppTest

import app
from toolbox import ai_provider as ap, auth, database

fails = 0
USERS = {"count": 0}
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
        print("FAIL", label, "-> got", repr(got)[:300], "expected", repr(expected)[:200])


class FakeClient:
    """
    A stand-in for an AI client: plays back scripted replies and records every request.

    Inputs (constructor):
        script (list) scripted replies in order: text, (text, [(tool, args)]) for tool calls

    Output:
        An object used in place of the real one in the tests.
    """

    def __init__(self, script):
        """
        Store the script and set up the attributes the code under test expects.

        Inputs:
            script (list) scripted replies in order

        Returns:
            None.
        """
        self.script, self.requests = list(script), []
        self.chat = NS(completions=NS(create=self.create))

    def create(self, model=None, messages=None, **options):
        """
        Return the next scripted reply as a chat response, recording the request.

        Inputs:
            model (str) model name
            messages (list[dict]) chat messages
            **options (dict) other request options, e.g. tools

        Returns:
            object: shaped like an OpenAI chat completion.
        """
        self.requests.append({"messages": json.loads(json.dumps(messages)),
                              "tools": [t["function"]["name"] for t in options.get("tools") or []]})
        step = self.script.pop(0) if self.script else "OK."
        calls = None
        if isinstance(step, tuple):
            calls = [NS(id=f"c{i}", function=NS(name=n, arguments=json.dumps(a))) for i, (n, a) in enumerate(step[1])]
            step = step[0]
        return NS(choices=[NS(message=NS(content=step, tool_calls=calls))],
                  usage=NS(prompt_tokens=40, completion_tokens=10, total_tokens=50))


def fake_chain(script):
    """
    Build a real ProviderChain whose OpenAI provider uses a FakeClient.

    Inputs:
        script (list): scripted AI replies

    Returns:
        tuple: (chain, fake client)
    """
    client = FakeClient(script)
    provider = ap.Provider("openai", "https://api.openai.com/v1", "sk-test-not-real-1234567890", "gpt-4.1-mini",
                           client=client)
    provider.status = {"available": True, "reason": "ready"}
    return ap.ProviderChain([provider], max_session_tokens=50_000), client


def new_user(**fields):
    """
    Create a confirmed account in the test database.

    Inputs:
        **fields: Extra create_user settings (password_hash, role, quota ...).

    Returns:
        dict: The public user (as the app keeps it in the session).
    """
    USERS["count"] += 1
    row = database.create_user(f"tester{USERS['count']}@example.com", is_verified=True, **fields)
    return auth.public_user(row)


def start(script=(), signed_in=True, user=None):
    """
    Start the app in AppTest with a fake AI, signed in as a new test account (unless signed_in=False).

    Inputs:
        script (list): scripted AI replies
        signed_in (bool): start signed in (True) or on the sign-in page (False)
        user (dict | None): the account to use (None = a new one)

    Returns:
        tuple: (AppTest object after the first run, fake client)
    """
    chain, client = fake_chain(list(script))
    at = AppTest.from_file(APP_FILE, default_timeout=60)
    at.session_state["_test_chain"] = chain
    if signed_in:
        at.session_state["user"] = user or new_user()
    at.run()
    return at, client


def page_text(at):
    """
    All Markdown/caption/error/code text currently on the page, joined.

    Inputs:
        at (AppTest): the running app

    Returns:
        str: the text
    """
    parts = []
    for kind in ("markdown", "caption", "error", "warning", "info", "success", "code"):
        try:
            parts += [element.value for element in getattr(at, kind)]
        except Exception:
            pass
    return "\n".join(str(p) for p in parts)


def ask(at, text):
    """
    Type a message into the chat box and run the app.

    Inputs:
        at (AppTest): the running app
        text (str): the message

    Returns:
        AppTest: the app after the run
    """
    at.chat_input[0].set_value(text).run()
    return at


temp_root = Path(tempfile.mkdtemp())
try:
    # ---------------- helpers (no browser) ----------------
    check("safe names", [app.safe_filename(n) for n in ["../../etc/passwd", "my report (v2).PDF", "C:\\x\\a b.docx",
                                                         "<script>.png", "...", "noext"]],
          ["passwd", "my report (v2).pdf", "a b.docx", "script.png", "file", "noext"])
    folder = temp_root / "uploads"
    folder.mkdir()
    prints = {}
    reports = app.save_uploads([("a.txt", b"hello"), ("b.csv", b"x,y\n1,2"), ("a.txt", b"hello"),
                                ("a.txt", b"different"), ("virus.exe", b"MZ"), ("archive.zip", b"PK"),
                                ("empty.md", b""), ("big.txt", b"x" * (app.MAX_FILE_MB * 1024 * 1024 + 1))],
                               folder, prints)
    check("upload statuses", [(r["name"], r["status"]) for r in reports],
          [("a.txt", "saved"), ("b.csv", "saved"), ("a.txt", "duplicate"), ("a.txt", "saved"),
           ("virus.exe", "refused"), ("archive.zip", "refused"), ("empty.md", "refused"), ("big.txt", "refused")])
    check("name clash renamed", reports[3]["saved_as"], "a_2.txt")
    check("zip hint", "unzip" in reports[5]["reason"].lower(), True)
    check("saved files", sorted(p.name for p in folder.iterdir()), ["a.txt", "a_2.txt", "b.csv"])
    many = [(f"f{i}.txt", f"file {i}".encode()) for i in range(20)]
    check("file count limit", sum(r["status"] == "saved" for r in app.save_uploads(many, folder, prints)),
          app.MAX_FILES - 3)
    from toolbox import password_generator
    art = password_generator.password_qr_code("Secret-123")["terminal"]
    png = app.qr_art_to_png(art)
    import zxingcpp
    from PIL import Image
    check("qr art to png decodes", zxingcpp.read_barcodes(Image.open(io.BytesIO(png)))[0].text, "Secret-123")
    check("qr split", app.split_qr_output(art + "\n🔳 QR code (text)")[1], "🔳 QR code (text)")
    old = temp_root / "old_session"
    old.mkdir()
    app.UPLOAD_ROOT, saved_root = temp_root, app.UPLOAD_ROOT
    os.utime(old, (time.time() - 5 * 3600, time.time() - 5 * 3600))
    check("old sessions cleaned", (app.cleanup_old_sessions() >= 1, old.exists()), (True, False))
    app.UPLOAD_ROOT = saved_root

    # ---------------- page without files; a direct question ----------------
    at, client = start([("", [("calculate", {"expression": "0.15 * 240"})]), "15% of 240 is **36**."])
    check("no exception", list(at.exception), [])
    text = page_text(at)
    check("hero and welcome", ("विद्यावर्धिनी सखा · AI assistant" in text, "files are optional" in text), (True, True))
    check("old name gone", "Assistant 5" in text, False)
    check("no quick actions without files (password, dice, clock have their own pages)",
          [b.label for b in at.button if b.key and b.key.startswith("qa_")], [])
    check("files panel on the Chat page", any(u.key and str(u.key).startswith("uploader_")
                                               for u in at.get("file_uploader")), True)
    ask(at, "What is 15% of 240?")
    check("no exception after question", list(at.exception), [])
    messages = at.session_state.messages
    check("answer stored", (messages[-1]["content"], messages[-1]["error"]), ("15% of 240 is **36**.", False))
    check("tool step recorded", any("calculate" in e["text"] for e in messages[-1]["events"]), True)
    check("no file tools without files", any(t in client.requests[0]["tools"] for t in ("search_files", "read_file")),
          False)
    check("steps expander", any("How I worked it out" in e.label for e in at.expander), True)

    # ---------------- role change switches the avatar ----------------
    at.selectbox(key="preset_role").set_value("pirate")
    next(b for b in at.button if b.label == "Apply role").click().run()
    check("role applied", ("cheerful pirate captain" in at.session_state.role, "विद्यावर्धिनी सखा · Pirate" in page_text(at)),
          (True, True))
    check("pirate avatar drawn", "Pirate avatar" in app.avatar.make_avatar(role=at.session_state.role), True)

    # ---------------- quick commands and QR ----------------
    ask(at, "/pin 6")
    check("pin command", "PIN" in at.session_state.messages[-1]["content"], True)
    ask(at, "/qr hello there")
    check("qr image", len(at.session_state.messages[-1]["qr"]), 1)
    ask(at, "/qr hello --save")
    check("server save refused", "download button" in at.session_state.messages[-1]["content"], True)
    ask(at, "/learned delete something")
    check("admin-only command", "admin account" in at.session_state.messages[-1]["content"], True)
    ask(at, "/read report")
    check("file command without files", "don't have any files" in at.session_state.messages[-1]["content"], True)

    # ---------------- files: upload many types, ask about them ----------------
    at, client = start(["The March total is 1,890 and April is 640."])
    visitor_folder = Path(at.session_state.folder)
    import docx
    document = docx.Document()
    document.add_paragraph("Invoice March total due: 1,890 rupees.")
    buffer = io.BytesIO()
    document.save(buffer)
    image = io.BytesIO()
    Image.new("RGB", (80, 60), (250, 215, 0)).save(image, format="PNG")
    uploads = [("invoice_march.docx", buffer.getvalue()), ("invoice_april.txt", b"Invoice April total due: 640 rupees."),
               ("people.csv", b"name,city\nRavi,Pune\n"), ("sun.png", image.getvalue())]
    reports = app.save_uploads(uploads, visitor_folder, at.session_state.fingerprints)
    check("mixed upload saved", [r["status"] for r in reports], ["saved"] * 4)
    at.session_state.engine["index"].refresh()      # the app does this right after an upload
    at.run()
    check("files listed", sorted(item["file"] for item in at.session_state.engine["index"].files()["files"]),
          ["invoice_april.txt", "invoice_march.docx", "people.csv", "sun.png"])
    check("quick actions with files", [b.label for b in at.button if b.key and b.key.startswith("qa_")][:2],
          ["Summarise my files", "List my files"])
    check("ask-about selector", [s.label for s in at.selectbox].count("Ask about"), 1)
    ask(at, "Compare the total due in invoice march and invoice april")
    last = at.session_state.messages[-1]
    check("cross-file sources", {s.split(",")[0] for s in last["sources"]} >= {"invoice_march.docx", "invoice_april.txt"},
          True)
    check("source chips shown", "📄 invoice_" in page_text(at), True)
    next(s for s in at.selectbox if s.label == "Ask about").set_value("invoice_april.txt").run()
    check("filter set", at.session_state.engine["file_filter"], "invoice_april.txt")
    next(b for b in at.button if b.key == "del_invoice_april.txt").click().run()
    check("file deleted", ("invoice_april.txt" in [f["file"] for f in at.session_state.engine["index"].files()["files"]],
                           at.session_state.engine["file_filter"]), (False, None))

    # ---------------- two visitors are isolated ----------------
    other, _ = start(["I see no invoices."])
    check("visitor B has no files", other.session_state.engine["index"].files()["files"], [])
    check("different folders", Path(other.session_state.folder) != visitor_folder, True)

    # ---------------- accounts: sign-in page, saved chats, token allowance ----------------
    password = "orange kettle 42 river"
    member = new_user(password_hash=auth.hash_password(password))
    gated, _ = start(["Hello from the assistant."], signed_in=False)
    check("sign-in page for visitors", ("Sign in" in [t.label for t in gated.tabs], len(gated.chat_input)), (True, 0))
    gated.text_input(key="signin_email").set_value(member["email"])
    next(t for t in gated.text_input if t.label == "Password").set_value("wrong password here")
    next(b for b in gated.button if b.label == "Sign in").click().run()
    check("wrong password", "not right" in page_text(gated), True)
    gated.text_input(key="signin_email").set_value(member["email"])
    next(t for t in gated.text_input if t.label == "Password").set_value(password)
    next(b for b in gated.button if b.label == "Sign in").click().run()
    check("signed in -> chat", (gated.session_state.user["email"], len(gated.chat_input)), (member["email"], 1))
    ask(gated, "Say hello")
    conversations = database.list_conversations(member["id"])
    check("chat saved for the account", len(conversations), 1)
    saved = [m["content"] for m in database.get_messages(conversations[0]["id"])]
    check("messages saved", saved, ["Say hello", "Hello from the assistant."])
    check("tokens saved", database.usage_summary(user_id=member["id"])["total_tokens"], 50)
    check("tokens deducted", database.get_quota(member["id"])["used_tokens"], 50)
    database.set_quota(member["id"], 50)                   # allowance now used up
    ask(gated, "Another question")
    check("used-up allowance stops the AI", "tokens of your allowance" in gated.session_state.messages[-1]["content"],
          True)
    check("nothing spent after the stop", database.get_quota(member["id"])["used_tokens"], 50)

    # ---------------- rate limit ----------------
    limited, _ = start(["never used"])
    limited.session_state.rate = [time.time()] * app.RATE_LIMIT[0]
    ask(limited, "hello")
    check("rate limit", "very quickly" in limited.session_state.messages[-1]["content"], True)
finally:
    shutil.rmtree(temp_root, ignore_errors=True)
    try:
        for cached in list(database._engines.values()):
            cached.dispose()
        database.reset_engines()
    except Exception:
        pass
    shutil.rmtree(DB_FOLDER, ignore_errors=True)
print("FAILURES:", fails)
