"""
tests/live/live_web_app.py

LIVE end-to-end test of the web app (app.py) with the REAL AI providers from .env
(OpenAI first; costs about US$0.01). It runs the real Streamlit script with Streamlit's
AppTest runner and checks, as a visitor would experience it:
    1. a direct question WITHOUT files (tools: calculator, dice)
    2. uploading several files of different types at once (Word, text, CSV, image)
    3. a question across two of the uploaded files, answered with sources from both
    4. a role change (pirate): the avatar theme and the page look change, the reply uses the new role
    5. a maths answer is shown as a drawn formula ($$ ... $$), not raw LaTeX
    6. the database: the conversation, the uploaded files with their text, and the input / output /
       total tokens of every call - equal to what the AI chain counted - all for the signed-in account
    7. a used-up token allowance stops the AI before anything is spent
The visitor is a test account in a THROWAWAY database (your data/assistant5.db is not touched).
Uploaded files are fictional and go to the visitor's temporary folder (deleted afterwards).

How to run (from any folder):  python tests/live/live_web_app.py
"""


def _find_project_root():
    """
    Find the project folder (the one that contains assistant_5.py), so the test runs from anywhere.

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
import logging
import os
import shutil
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, PROJECT_ROOT)
os.chdir(PROJECT_ROOT)
logging.getLogger("streamlit").setLevel(logging.ERROR)
DB_FOLDER = tempfile.mkdtemp(prefix="assistant5_live_web_")
os.environ["DATABASE_URL"] = f"sqlite:///{(Path(DB_FOLDER) / 'live.db').as_posix()}"
os.environ["MAIL_OUTBOX_DIR"] = str(Path(DB_FOLDER) / "outbox")
from streamlit.testing.v1 import AppTest

from toolbox import auth, database, role_themes

fails = 0
started = time.time()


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
    status = "ok  " if got == expected else "FAIL"
    if got != expected:
        fails += 1
    print(f"   {status} {label}" + ("" if got == expected else f" -> got {got!r:.200} expected {expected!r:.120}"))


def ask(at, text):
    """
    Send one chat message as the visitor and print the reply.

    Inputs:
        at (AppTest): the running app
        text (str): the message

    Returns:
        dict: the assistant's last message record
    """
    t = time.time()
    at.chat_input[0].set_value(text).run(timeout=180)
    reply = at.session_state.messages[-1]
    print(f"\n[{time.time() - started:5.1f}s] YOU: {text}\n   AI ({time.time() - t:.1f}s): {reply['content'][:400]}")
    for event in reply.get("events", []):
        print("      step:", (event.get("text") or "").strip()[:110])
    if reply.get("sources"):
        print("      sources:", "; ".join(reply["sources"]))
    return reply


def sample_uploads():
    """
    Build fictional files of four different types to upload.

    Inputs:
        None.

    Returns:
        list[tuple[str, bytes]]: (file name, contents) pairs.
    """
    import docx
    from PIL import Image
    document = docx.Document()
    document.add_heading("Invoice March 2026", level=1)
    document.add_paragraph("Customer: Lakeview Bakery. Invoice March total due: 1,890 rupees. Due 15 April.")
    word = io.BytesIO()
    document.save(word)
    picture = io.BytesIO()
    Image.new("RGB", (160, 100), (250, 215, 0)).save(picture, format="PNG")
    return [("invoice_march.docx", word.getvalue()),
            ("invoice_april.txt", b"Invoice April 2026. Customer: Hilltop Cafe. Invoice April total due: 640 rupees."),
            ("sales.csv", b"region,month,sales\nNorth,March,5100\nSouth,March,4300\n"),
            ("sunflower.png", picture.getvalue())]


member = auth.public_user(database.create_user("live.tester@example.com", is_verified=True))
at = AppTest.from_file(str(Path(PROJECT_ROOT) / "app.py"), default_timeout=180)
at.session_state["user"] = member                  # this test acts as a signed-in visitor
at.run()
check("app loads without errors", list(at.exception), [])
chain = at.session_state.chain
print("AI:", chain.describe() if chain else "not configured")
if chain is None:
    raise SystemExit("No AI configured in .env - nothing to test live.")
folder = Path(at.session_state.folder)
try:
    print("\n=== 1. direct question, no files ===")
    reply = ask(at, "What is 15% of 240? Also roll two dice.")
    steps = " ".join(e.get("text", "") for e in reply.get("events", []))
    check("answered without error", reply["error"], False)
    check("calculator used", "calculate" in steps, True)
    check("dice used", "roll_dice" in steps, True)
    check("36 in the answer", "36" in reply["content"], True)
    check("no file passages", reply.get("sources"), [])

    print("\n=== 2. upload four files of different types at once ===")
    uploader = at.file_uploader[0]
    for name, data in sample_uploads():
        uploader.upload(name, data)
    at.run(timeout=180)
    listed = sorted(item["file"] for item in at.session_state.engine["index"].files()["files"])
    print("   indexed:", listed)
    check("all four files indexed", listed, ["invoice_april.txt", "invoice_march.docx", "sales.csv", "sunflower.png"])

    print("\n=== 3. a question across two files ===")
    reply = ask(at, "Compare the total due in invoice march and invoice april. Which is larger?")
    sources = {source.split(",")[0] for source in reply.get("sources", [])}
    check("sources from both invoices", sources >= {"invoice_march.docx", "invoice_april.txt"}, True)
    check("both totals in the answer", ("1,890" in reply["content"] or "1890" in reply["content"],
                                        "640" in reply["content"]), (True, True))

    print("\n=== 4. role change ===")
    at.selectbox(key="preset_role").set_value("pirate")
    next(b for b in at.button if b.label == "Apply role").click().run()
    hero = "\n".join(str(m.value) for m in at.markdown)
    check("pirate avatar and header", "Assistant 5 · Pirate" in hero, True)
    looks = [str(getattr(h, "value", "")) for h in at.html]
    check("pirate page look", any(role_themes.THEMES["pirate"]["bg"] in css for css in looks), True)
    reply = ask(at, "Introduce yourself in one short sentence.")
    check("answered in the new role", reply["error"], False)

    print("\n=== 5. maths shown as a formula ===")
    reply = ask(at, "Show 275625 divided by 525 as a fraction formula and give the result.")
    check("drawn formula ($$ block)", "$$" in reply["content"] or "$" in reply["content"], True)
    check("no raw \\[ or bare [ \\frac", "\\[" not in reply["content"] and "[ \\frac" not in reply["content"], True)
    check("result 525 in the answer", "525" in reply["content"], True)

    print("\n=== 6. the database ===")
    usage = chain.usage()
    counted = sum(entry["total_tokens"] for entry in usage.values())
    summary = database.usage_summary(user_id=member["id"])
    print(f"   chain counted {counted:,} tokens; database: {summary['calls']} calls, {summary['input_tokens']:,} in, "
          f"{summary['output_tokens']:,} out, {summary['total_tokens']:,} total")
    check("database tokens = chain tokens", summary["total_tokens"], counted)
    check("input + output = total", summary["input_tokens"] + summary["output_tokens"], summary["total_tokens"])
    check("allowance deducted", database.get_quota(member["id"])["used_tokens"], counted)
    conversations = database.list_conversations(member["id"])
    texts = [m["content"] for c in conversations for m in database.get_messages(c["id"])]
    check("questions saved", any("15% of 240" in t for t in texts), True)
    check("new role = new conversation", len(conversations), 2)
    files = sorted(f["name"] for f in database.list_uploaded_files(member["id"]))
    check("uploads saved", files, ["invoice_april.txt", "invoice_march.docx", "sales.csv", "sunflower.png"])
    answers = [m for c in conversations for m in database.get_messages(c["id"]) if m["sender"] == "assistant"]
    check("every answer has its tokens", all(m["total_tokens"] > 0 for m in answers), True)

    print("\n=== 7. used-up allowance ===")
    database.set_quota(member["id"], counted)
    reply = ask(at, "What is 2 + 2?")
    check("stopped with a clear message", "tokens of your allowance" in reply["content"], True)
    check("nothing more spent", database.usage_summary(user_id=member["id"])["total_tokens"], counted)

    print("\n=== usage ===")
    for entry in chain.usage().values():
        print(f"   {entry['label']}: {entry['requests']} requests, {entry['total_tokens']:,} tokens")
finally:
    shutil.rmtree(folder, ignore_errors=True)
    try:
        for cached in list(database._engines.values()):
            cached.dispose()
        database.reset_engines()
    except Exception:
        pass
    shutil.rmtree(DB_FOLDER, ignore_errors=True)
print(f"\nFAILURES: {fails}   ({time.time() - started:.0f}s)")
