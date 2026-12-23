"""
tests/test_chat_export.py

Tests for chat downloads (toolbox/chat_export.py, webui/downloads.py, the terminal's /export):
  - chats from the web app, the database and the terminal become the same message shape; answers with a
    generated password, PIN or Wi-Fi QR code are marked secret
  - every format (docx, pdf, xlsx, pptx, html, md, txt, csv, json, png, jpeg) is built and read back with
    its own library: the text is there, formulas are readable text (x²), the secret is left out by default
    and kept with hide_secrets=False, QR codes are inside as pictures
  - PDF and pictures drop emoji; long picture chats become a .zip of pages; the hero look sets the colours
  - unknown formats and empty chats give a clear error; text that looks like a spreadsheet formula is not run
  - HTML: raw HTML in a message is shown as text (no script can run)
  - the terminal's /export saves into Output_Files; the web app refuses /export and offers the download box
  - app.py (Streamlit AppTest): "Download chat" prepares a PDF; My account -> History prepares a download

How to run (from any folder):  python tests/test_chat_export.py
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

import csv
import io
import json
import os
import sys
import zipfile
from pathlib import Path
from types import SimpleNamespace as NS

sys.path.insert(0, PROJECT_ROOT)
os.chdir(PROJECT_ROOT)
from toolbox import ToolboxError, ai_provider as ap, chat_export as ce, role_themes as rt

fails = 0
APP_FILE = str(Path(PROJECT_ROOT) / "app.py")
SECRET = "Hunter2-Secret"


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


def qr_png():
    """
    A small QR code picture.

    Inputs:
        None.

    Returns:
        bytes: PNG data.
    """
    import segno
    buffer = io.BytesIO()
    segno.make("hello").save(buffer, kind="png", scale=5)
    return buffer.getvalue()


def sample_web(long=False):
    """
    A web-app chat with a formula, an emoji, a secret answer with a QR code and HTML in a message.

    Inputs:
        long (bool): Add a very long answer (several picture pages).

    Returns:
        list[dict]: st.session_state.messages-style items.
    """
    items = [
        {"role": "user", "content": "What is the area formula? 🦇 <script>alert(1)</script>"},
        {"role": "assistant", "content": "**Area**:\n\n$$\nx^2 + y^2\n$$\n\n- side one\n- side two", "events": [],
         "time": "10:01"},
        {"role": "user", "content": "make a wifi qr"},
        {"role": "assistant", "content": f"Your Wi-Fi password is {SECRET}", "qr": [qr_png()], "time": "10:02",
         "events": [{"kind": "tool", "text": "", "data": {"name": "password_qr_code"}}]},
        {"role": "user", "content": "/pin 4"},
        {"role": "assistant", "content": "```text\n9137\n```", "events": []},
        {"role": "user", "content": "=1+2 is a sum"},
        {"role": "assistant", "content": "Yes, three.", "events": []},
    ]
    if long:
        items.append({"role": "assistant", "content": "\n".join(f"Line {n} of a long answer" for n in range(140)),
                      "events": []})
    return items


def text_of(fmt, data):
    """
    Read a built file back as text with the format's own library.

    Inputs:
        fmt (str):    The format key.
        data (bytes): The file.

    Returns:
        str: All text found.
    """
    if fmt == "docx":
        import docx
        return "\n".join(p.text for p in docx.Document(io.BytesIO(data)).paragraphs)
    if fmt == "pdf":
        from pypdf import PdfReader
        return "\n".join(page.extract_text() for page in PdfReader(io.BytesIO(data)).pages)
    if fmt == "xlsx":
        import openpyxl
        sheet = openpyxl.load_workbook(io.BytesIO(data)).active
        return "\n".join(str(c.value) for row in sheet.iter_rows() for c in row if c.value is not None)
    if fmt == "pptx":
        from pptx import Presentation
        return "\n".join(shape.text_frame.text for slide in Presentation(io.BytesIO(data)).slides
                         for shape in slide.shapes if shape.has_text_frame)
    return data.decode("utf-8")


def picture_count(fmt, data):
    """
    How many pictures a built file holds.

    Inputs:
        fmt (str):    "docx", "pdf", "xlsx" or "pptx".
        data (bytes): The file.

    Returns:
        int: The number of pictures.
    """
    if fmt == "pdf":
        from pypdf import PdfReader
        return sum(len(page.images) for page in PdfReader(io.BytesIO(data)).pages)
    names = zipfile.ZipFile(io.BytesIO(data)).namelist()
    return len([n for n in names if "/media/" in n])


def fake_chain():
    """
    A provider chain whose AI is a stand-in (so the app never calls a real AI in this test).

    Inputs:
        None.

    Returns:
        ai_provider.ProviderChain: The chain.
    """
    def create(model, messages, **options):
        """
        Always answer "ok".

        Inputs:
            model (str): Ignored.
            messages (list): Ignored.
            **options: Ignored.

        Returns:
            object: A chat completion.
        """
        return NS(choices=[NS(message=NS(content="ok", tool_calls=None))],
                  usage=NS(prompt_tokens=1, completion_tokens=1, total_tokens=2))

    client = NS(chat=NS(completions=NS(create=create)), models=NS(list=lambda: NS(data=[])))
    provider = ap.Provider("openai", "https://api.openai.com/v1", "test-key-not-real", "gpt-4.1-mini", client=client)
    provider.status = {"available": True, "reason": "ready"}
    return ap.ProviderChain([provider])


try:
    # ---------------- normalising ----------------
    messages = ce.from_web(sample_web())
    check("web: 8 messages", len(messages), 8)
    check("web: who", [m["who"] for m in messages],
          ["user", "assistant", "user", "assistant", "command", "assistant", "user", "assistant"])
    check("web: secrets", [m["secret"] for m in messages], [False, False, False, True, False, True, False, False])
    check("web: qr kept", len(messages[3]["qr"]), 1)
    rows = [{"sender": "user", "content": "hi", "created_at": None},
            {"sender": "assistant", "content": "[answer with a generated password or PIN hidden]"}]
    check("database rows", [(m["who"], m["secret"]) for m in ce.from_database(rows)],
          [("user", False), ("assistant", True)])
    history = [{"role": "system", "content": "x"}, {"role": "user", "content": "pin please"},
               {"role": "assistant", "content": None, "tool_calls": [{"id": "1", "type": "function",
                                                                      "function": {"name": "generate_pin"}}]},
               {"role": "tool", "tool_call_id": "1", "content": "{}"},
               {"role": "assistant", "content": "It is 5521"}, {"role": "user", "content": "thanks"},
               {"role": "assistant", "content": "You're welcome"}]
    check("terminal history", [(m["who"], m["secret"]) for m in ce.from_history(history)],
          [("user", False), ("assistant", True), ("user", False), ("assistant", False)])
    check("plain text formula", ce.plain_text("**Area**: $x^2$"), "Area: x²")
    check("no emoji", ce.no_emoji("Hi 🦇 there ⚡️!"), "Hi there !")
    check("hero look from role", ce.look_for_role("Batman (DC superhero)"), "hero_batman")
    check("everyday look from role", ce.look_for_role("a friendly chef"), "chef")

    # ---------------- every format ----------------
    chat = ce.make_chat(messages, "Test chat", "Batman (DC superhero)")
    check("format count", len(ce.FORMATS), 11)
    for fmt in ("docx", "pdf", "xlsx", "pptx", "html", "md", "txt", "csv", "json"):
        data, name, mime = ce.export(chat, fmt)
        check(f"{fmt}: name", name.startswith("assistant5_chat_") and name.endswith("." + ce.FORMATS[fmt][1]), True)
        check(f"{fmt}: mime", mime, ce.FORMATS[fmt][2])
        text = text_of(fmt, data)
        check(f"{fmt}: question text", "area formula" in text, True)
        check(f"{fmt}: secret left out", SECRET in text or "9137" in text, False)
        check(f"{fmt}: note shown", ce.SECRET_TEXT in text, True)
        kept = text_of(fmt, ce.export(chat, fmt, hide_secrets=False)[0])
        check(f"{fmt}: secret kept on request", SECRET in kept and "9137" in kept, True)
        if fmt in ("docx", "pdf", "xlsx", "pptx", "txt", "csv"):
            check(f"{fmt}: formula as text", "x² + y²" in text, True)
        if fmt in ("docx", "pdf", "xlsx", "pptx"):
            check(f"{fmt}: no QR when hidden", picture_count(fmt, data), 0)
            check(f"{fmt}: QR picture when kept", picture_count(fmt, ce.export(chat, fmt, False)[0]) >= 1, True)
    check("pdf: emoji dropped", "🦇" in text_of("pdf", ce.export(chat, "pdf")[0]), False)
    html_page = ce.export(chat, "html")[0].decode()
    check("html: formula kept for KaTeX", "$$" in html_page and "katex" in html_page, True)
    check("html: no script from a message", "<script>alert(1)</script>" in html_page, False)
    check("html: hero colours", rt.get_theme("hero_batman")["bg"] in html_page, True)
    check("html: QR when kept", "data:image/png;base64" in ce.export(chat, "html", False)[0].decode(), True)
    json_data = json.loads(ce.export(chat, "json", False)[0])
    check("json: messages", len(json_data["messages"]), 8)
    check("json: qr base64", len(json_data["messages"][3]["qr_png_base64"]), 1)
    rows_csv = list(csv.reader(io.StringIO(ce.export(chat, "csv")[0].decode("utf-8-sig"))))
    check("csv: header + rows", (rows_csv[0][:4], len(rows_csv)), (["#", "time", "who", "message"], 9))
    import openpyxl
    sheet = openpyxl.load_workbook(io.BytesIO(ce.export(chat, "xlsx")[0])).active
    cells = [c.value for row in sheet.iter_rows() for c in row if isinstance(c.value, str)]
    check("xlsx: formula-looking text not run", any(v.startswith("=") for v in cells), False)
    from PIL import Image
    for fmt, kind in (("png", "PNG"), ("jpeg", "JPEG")):
        data, name, mime = ce.export(chat, fmt)
        picture = Image.open(io.BytesIO(data))
        check(f"{fmt}: one page picture", (picture.format, picture.size, mime), (kind, (1240, 1754), ce.FORMATS[fmt][2]))
        check(f"{fmt}: hero colour", picture.convert("RGB").getpixel((5, 5)),
              tuple(int(rt.get_theme("hero_batman")["hero"][0].lstrip("#")[i:i + 2], 16) for i in (0, 2, 4))
              if fmt == "png" else picture.convert("RGB").getpixel((5, 5)))
    long_chat = ce.make_chat(ce.from_web(sample_web(long=True)), "Long", "a chef")
    data, name, mime = ce.export(long_chat, "png")
    pages = zipfile.ZipFile(io.BytesIO(data)).namelist()
    check("long chat: zip of pages", (name.endswith(".zip"), mime, len(pages) >= 2, pages[0]),
          (True, "application/zip", True, "page_01.png"))
    check("aliases", ce.export(chat, "jpg")[1].endswith(".jpeg") and ce.export(chat, ".markdown")[1].endswith(".md"),
          True)
    for bad, label in (("exe", "unknown format"), (None, "no format")):
        try:
            ce.export(chat, bad)
            check(label, "no error", "ToolboxError")
        except ToolboxError:
            pass
    try:
        ce.export(ce.make_chat([], "Empty"), "pdf")
        check("empty chat", "no error", "ToolboxError")
    except ToolboxError as error:
        check("empty chat message", "empty" in str(error), True)

    # ---------------- terminal ----------------
    import assistant_5 as a5
    saved = a5.export_chat(history, "Thor (Marvel superhero)", "/export docx")
    path = Path(saved.split(" to ", 1)[1].split(" (", 1)[0])
    check("terminal: saved in Output_Files", (path.parent.name, path.suffix, path.is_file()),
          ("Output_Files", ".docx", True))
    check("terminal: PIN left out", "5521" in text_of("docx", path.read_bytes()), False)
    path.unlink()
    saved = a5.export_chat(history, "x", "/export txt --with-secrets")
    path = Path(saved.split(" to ", 1)[1])
    check("terminal: --with-secrets keeps it", "5521" in path.read_text(encoding="utf-8"), True)
    path.unlink()
    for command in ("/export", "/export exe"):
        try:
            a5.export_chat(history, "x", command)
            check(f"terminal: {command} refused", "no error", "error")
        except (a5.CommandError, ToolboxError):
            pass

    # ---------------- web app ----------------
    import shutil
    import tempfile
    from streamlit.testing.v1 import AppTest
    db_folder = tempfile.mkdtemp(prefix="assistant5_export_test_")
    os.environ["DATABASE_URL"] = f"sqlite:///{(Path(db_folder) / 'export.db').as_posix()}"
    from toolbox import auth, database
    user = auth.public_user(database.create_user("export@example.com", is_verified=True))
    at = AppTest.from_file(APP_FILE, default_timeout=90)
    at.session_state["_test_chain"] = fake_chain()
    at.session_state["user"] = user
    at.run()
    check("app runs", [e.value for e in at.exception], [])
    at.session_state["messages"] = sample_web()
    at.run()
    check("web: no format choice (PDF only)", any(s.key == "chat_export_fmt" for s in at.selectbox), False)
    next(b for b in at.button if b.label == "Prepare PDF").click().run()
    ready = at.session_state["chat_export_file"]
    check("web: pdf prepared", (ready["name"].endswith(".pdf"), ready["data"][:4]), (True, b"%PDF"))
    check("web: secret left out", SECRET in text_of("pdf", ready["data"]), False)
    check("web: no errors", [e.value for e in at.exception], [])
    at.chat_input[0].set_value("/export pdf").run()
    last = at.session_state["messages"][-1]
    check("web: /export refused", (last.get("error"), "Download chat" in last["content"]), (True, True))
    conversation = database.create_conversation(user["id"], "Saved chat", "a chef", "chef")
    database.add_message(conversation["id"], "user", "What is 2+2?")
    database.add_message(conversation["id"], "assistant", "It is 4.")
    at.switch_page("app_pages/account.py").run()
    check("account runs", [e.value for e in at.exception], [])
    history_key = next((b.key for b in at.button if str(b.key).startswith("history_") and
                        str(b.key).endswith("_export_go")), None)
    check("history: download box shown", history_key is not None, True)
    if history_key:
        prefix = history_key[:-len("_export_go")]
        next(b for b in at.button if b.key == history_key).click().run()
        ready = at.session_state[f"{prefix}_export_file"]
        check("history: pdf prepared", (ready["name"].endswith(".pdf"), ready["data"][:4],
                                        "It is 4." in text_of("pdf", ready["data"])), (True, b"%PDF", True))
    for cached in list(database._engines.values()):
        cached.dispose()
    database.reset_engines()
    shutil.rmtree(db_folder, ignore_errors=True)
except Exception as error:                                    # an unexpected crash counts as a failure
    import traceback
    traceback.print_exc()
    fails += 1
    print(f"FAIL unexpected error: {type(error).__name__}: {error}")

print(f"FAILURES: {fails}")
sys.exit(1 if fails else 0)
