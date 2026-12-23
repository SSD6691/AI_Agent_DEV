"""
tests/test_scripts_and_schema3.py

Tests for Phase 8 of the languages work:
  - every script in downloads (toolbox/text_render.py, toolbox/chat_export.py): which texts need shaping, the
    fonts chosen per script (Naskh for Urdu in documents), the main PDF font per line, right-to-left lines,
    resvg pictures of single lines (regular and bold), PDFs that embed the Indian and Arabic fonts only when
    needed and whose Hindi text can be copied out again, pictures that draw shaped lines with resvg, no crash
    for Chinese / Japanese without their fonts
  - /languages fonts
  - database schema 3 (toolbox/database.py): an older database is upgraded (users.preferred_languages added,
    new tables created), translations (recorded, listed, statistics by language pair and engine), literature
    questions (recorded, checked, listed), preferred languages saved and returned by auth.public_user
  - the engine helpers that record translations and literature questions for the signed-in user
  - the Anuvāda page starting with the visitor's saved languages and remembering new ones; Admin → Languages

Everything runs offline with a temporary database.

How to run (from any folder):  python tests/test_scripts_and_schema3.py
It prints "FAILURES: 0" when everything passes.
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
import os
import shutil
import sqlite3
import sys
import tempfile
import warnings
from pathlib import Path
from types import SimpleNamespace as NS

TEMP = tempfile.mkdtemp(prefix="assistant5_schema3_test_")
DB_FILE = Path(TEMP) / "schema3.db"
os.environ["DATABASE_URL"] = f"sqlite:///{DB_FILE.as_posix()}"
os.environ["AI_WELCOME"] = "off"
sys.path.insert(0, PROJECT_ROOT)
os.chdir(PROJECT_ROOT)
warnings.simplefilter("ignore")
import assistant_5 as a5
from toolbox import ToolboxError, auth, chat_export as ce, database, text_render as tr

fails = 0
APP_FILE = str(Path(PROJECT_ROOT) / "app.py")
LINES = ["हिन्दी: सुप्रभात, आप कैसे हैं? क्षमा करें।", "தமிழ்: காலை வணக்கம்", "اردو: صبح بخیر، آپ کیسے ہیں؟",
         "ᱥᱟᱱᱛᱟᱲᱤ: ᱡᱚᱦᱟᱨ! (Santali)"]


def check(label, got, expected):
    """
    Compare a result with the expected value; print and count a failure when they differ.

    Inputs:
        label (str):       What is checked.
        got (object):      The actual value.
        expected (object): The expected value.

    Returns:
        None.
    """
    global fails
    if got == expected:
        print(f"ok   {label}")
    else:
        fails += 1
        print(f"FAIL {label}: got {got!r}, expected {expected!r}")


def raises(label, function, *args, errors=(ToolboxError,), **kwargs):
    """
    Check that a call raises one of the given errors.

    Inputs:
        label (str):         What is checked.
        function (callable): The call.
        *args, **kwargs:     Its inputs.
        errors (tuple):      The accepted error types.

    Returns:
        None.
    """
    try:
        function(*args, **kwargs)
    except errors:
        check(label, "raised", "raised")
        return
    except Exception as error:                      # the wrong error type is a failure too
        check(label, type(error).__name__, "/".join(e.__name__ for e in errors))
        return
    check(label, "no error", "/".join(e.__name__ for e in errors))


def chat_with(text):
    """
    A one-message chat for exports.

    Inputs:
        text (str): The assistant's message.

    Returns:
        dict: A chat.
    """
    return ce.make_chat([{"who": "assistant", "text": text, "time": "", "qr": [], "secret": False}], "Scripts", "Rishi",
                        "rishi")


try:
    # ---------------- text_render ----------------
    check("needs shaping", [tr.needs_shaping(t) for t in ("Hello", "Привет", "नमस्ते", "سلام", "日本", "x²")],
          [False, False, True, True, True, False])
    check("scripts in texts", tr.scripts_in(["Hello नमस्ते", "سلام"]), {"devanagari", "perso_arabic"})
    families = [f[0] for f in tr.font_files_for({"devanagari", "perso_arabic", "tamil"})]
    check("fonts per script (Naskh for Urdu in documents)", families,
          ["NotoSansDevanagari", "NotoNaskhArabic", "NotoSansTamil"])
    scripts = {"devanagari": "NotoSansDevanagari", "perso_arabic": "NotoNaskhArabic"}
    check("main PDF font per line", [tr.pdf_family(line, scripts) for line in ("Hello", LINES[0], LINES[2], LINES[1])],
          ["DejaVu", "NotoSansDevanagari", "NotoNaskhArabic", "DejaVu"])
    check("right to left", [tr.is_rtl_line(LINES[2]), tr.is_rtl_line(LINES[0])], [True, False])
    regular, bold = tr.shaped_line(LINES[0], 26), tr.shaped_line(LINES[0], 26, bold=True)
    check("shaped line pictures", (regular is not None, regular.mode, regular.height, bold.width >= regular.width),
          (True, "RGBA", 57, True))
    check("measure", 100 < tr.measure(LINES[0], 26) < 1000, True)

    # ---------------- downloads ----------------
    hindi_pdf = ce.export(chat_with("\n".join(LINES)), "pdf")[0]
    latin_pdf = ce.export(chat_with("Hello there"), "pdf")[0]
    check("PDF embeds the script fonts", (b"NotoSansDevanagari" in hindi_pdf, b"NotoNaskhArabic" in hindi_pdf,
                                          b"NotoSansOlChiki" in hindi_pdf), (True, True, True))
    check("Latin PDF has no extra fonts", b"NotoSans" in latin_pdf, False)
    try:
        import pypdfium2 as pdfium
        text = pdfium.PdfDocument(hindi_pdf)[0].get_textpage().get_text_range()
        check("Hindi can be copied out of the PDF", ("सुप्रभात" in text, "தமிழ்" in text), (True, True))
    except ImportError:
        print("   (pypdfium2 not installed: PDF text check skipped - pip install -r requirements-dev.txt)")
    calls = []
    real = tr.shaped_line
    tr.shaped_line = lambda *args, **kwargs: (calls.append(args[0]), real(*args, **kwargs))[1]
    try:
        pictures = ce.export(chat_with("\n".join(LINES + ["plain English line"])), "png")[0]
    finally:
        tr.shaped_line = real
    check("pictures draw shaped lines with resvg", (len(calls), "plain English line" in calls), (4, False))
    from PIL import Image
    check("picture is a page", Image.open(io.BytesIO(pictures)).size, (1240, 1754))
    for fmt in ("pdf", "png", "jpeg"):
        check(f"no crash for Japanese without its font ({fmt})", len(ce.export(chat_with("日本語: おはよう"), fmt)[0]) > 1000,
              True)
    check("/languages fonts", "font" in a5.handle_command("/languages fonts").lower(), True)

    # ---------------- schema 3: upgrading an older database ----------------
    old = Path(TEMP) / "old.db"
    with sqlite3.connect(old) as connection:
        connection.execute("CREATE TABLE users (id INTEGER PRIMARY KEY, email VARCHAR(254) NOT NULL UNIQUE, "
                           "password_hash VARCHAR(300), is_verified BOOLEAN NOT NULL, role VARCHAR(16) NOT NULL, "
                           "status VARCHAR(16) NOT NULL, display_name VARCHAR(120), preferred_role VARCHAR(200), "
                           "theme_mode VARCHAR(16), font_size VARCHAR(8), avatar_settings JSON, "
                           "preferred_provider VARCHAR(16), preferred_model VARCHAR(80), created_at DATETIME NOT NULL, "
                           "last_login_at DATETIME)")
        connection.execute("INSERT INTO users (email, is_verified, role, status, created_at) VALUES "
                           "('old@example.com', 1, 'user', 'active', '2026-01-01 00:00:00')")
    old_engine = database.get_engine(f"sqlite:///{old.as_posix()}")
    check("schema version", database.init_db(old_engine), database.SCHEMA_VERSION)
    with sqlite3.connect(old) as connection:
        columns = [row[1] for row in connection.execute("PRAGMA table_info(users)")]
        tables = {row[0] for row in connection.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    check("old database upgraded", ("preferred_languages" in columns, {"translations", "literature_queries"} <= tables),
          (True, True))
    check("old user kept", database.get_user_by_email("old@example.com", engine=old_engine)["email"], "old@example.com")
    old_engine.dispose()

    # ---------------- schema 3: records ----------------
    user = database.create_user("reader3@example.com", is_verified=True)
    first = database.record_translation(user["id"], "web", "english", ["tamil", "hindi"], ["OpenAI gpt-6-luna"], 20,
                                        tokens=100, seconds=1.5, ok=True, source_text="Good morning",
                                        result_text="வணக்கம் / सुप्रभात")
    database.record_translation(user["id"], "terminal", "english", ["tamil"], ["IndicTrans2 (offline)"], 10)
    rows = database.list_translations(user["id"])
    check("translations listed", ([r["id"] for r in rows][-1], rows[0]["targets"], rows[-1]["source_text"]),
          (first, ["tamil"], "Good morning"))
    stats = database.translation_stats()
    check("statistics by pair and engine", sorted((r["target"], r["engine"], r["count"], r["tokens"]) for r in stats),
          [("hindi", "OpenAI gpt-6-luna", 1, 50), ("tamil", "IndicTrans2 (offline)", 1, 0),
           ("tamil", "OpenAI gpt-6-luna", 1, 50)])
    raises("translation needs a user", database.record_translation, 0, "web", "english", ["tamil"], [], 5)
    database.record_literature_query(user["id"], "bhagavad_gita", "What is karma yoga?", "Acting without attachment [1].",
                                     ["Bhagavad Gita (Arnold) · Chapter III · ¶1"], "OpenAI gpt-6-luna")
    raises("literature question needs a question", database.record_literature_query, user["id"], "gita", " ")
    questions = database.list_literature_queries()
    check("literature questions listed", (questions[0]["work_id"], questions[0]["email"], len(questions[0]["citations"])),
          ("bhagavad_gita", "reader3@example.com", 1))
    database.update_user(user["id"], preferred_languages=["tamil", "french"])
    check("preferred languages", auth.public_user(database.get_user(user["id"]))["preferred_languages"],
          ["tamil", "french"])

    # ---------------- the engine records for the signed-in user ----------------
    a5.STATE["recorder"] = NS(user_id=user["id"], command=lambda *args: None)
    result = {"source": {"language": "english"}, "tokens": 7, "seconds": 0.4,
              "results": [{"target": "hindi", "engines": ["OpenAI x"], "ok": True, "label": "Hindi", "text": "नमस्ते",
                           "romanised": "", "notes": [], "warning": "", "errors": [], "back_translation": "",
                           "gloss": [], "quality": None, "name": "Hindi", "native": "हिन्दी", "script": "devanagari",
                           "approximate": False, "lost": [], "tokens": 7}]}
    row_id = a5.save_translation(result, "Hello", "chat")
    check("engine records a translation", database.list_translations(user["id"], 1)[0]["id"], row_id)
    a5.save_literature_query({"work": {"id": "godaan"}, "answer": "Hori ...", "citations": [], "provider": "x"},
                             "Who is Hori?")
    check("engine records a literature question", database.list_literature_queries(1)[0]["work_id"], "godaan")
    a5.STATE["recorder"] = None
    check("nothing recorded without a user", a5.save_translation(result, "Hello", "chat"), None)

    # ---------------- web ----------------
    from streamlit.testing.v1 import AppTest
    page = AppTest.from_file(APP_FILE, default_timeout=120)
    page.session_state["user"] = auth.public_user(database.get_user(user["id"]))
    page.run()
    page.switch_page("app_pages/translate.py").run()
    check("page starts with the saved languages", page.session_state["anuvada_to"], ["tamil", "french"])
    check("page has no errors", [e.value for e in page.exception], [])
    admin_app = AppTest.from_file(APP_FILE, default_timeout=120)
    admin_app.session_state["user"] = auth.public_user(database.create_user("admin3@example.com", role="admin",
                                                                            is_verified=True))
    admin_app.run()
    admin_app.switch_page("app_pages/admin.py").run()
    check("admin languages tab", any(t.label == "Languages" for t in admin_app.tabs), True)
    table = next((df for df in admin_app.dataframe if "engine" in df.value.columns and "to" in df.value.columns), None)
    check("admin translation table", table is not None and len(table.value) >= 3, True)
    check("admin page has no errors", [e.value for e in admin_app.exception], [])
    for cached in list(database._engines.values()):
        cached.dispose()
    database.reset_engines()
except Exception as error:                            # an unexpected crash counts as a failure
    import traceback
    traceback.print_exc()
    fails += 1
    print(f"FAIL unexpected error: {type(error).__name__}: {error}")
finally:
    try:
        for cached in list(database._engines.values()):
            cached.dispose()
    except Exception:
        pass
    shutil.rmtree(TEMP, ignore_errors=True)

print(f"FAILURES: {fails}")
sys.exit(1 if fails else 0)
