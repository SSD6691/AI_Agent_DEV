"""
tests/test_db_source.py

Tests for reading questions, requests and data from a database (toolbox/db_source.py and webui/db_input.py) - a
real SQLite file, stand-ins for the other servers, no network:
  - addresses: fields and links for PostgreSQL, MySQL, SQL Server, Oracle (service name) and Snowflake (account,
    database/schema, warehouse); postgres:// gets the right driver; SQLite links and unknown databases refused;
    missing fields explained; the password is never shown (rendered addresses, error messages)
  - read-only and time limits: PostgreSQL (default_transaction_read_only, statement_timeout), MySQL (READ ONLY
    session, max_execution_time), Snowflake (statement time-out); the SQLite file is opened read-only (a delete
    is refused)
  - reading: tables, columns, chosen columns, the row limit (never above 1,000), filters (=, >=, contains) with
    values sent as parameters (an injection attempt finds nothing and changes nothing), unknown tables / columns
    refused, rows as text (one per line) and CSV
  - safety: localhost, private and reserved addresses refused for visitors (admins and DB_ALLOW_PRIVATE_HOSTS
    allowed); DB_SOURCES=off
  - the pages (Streamlit AppTest): Calculator → From a database → upload SQLite → Connect → table / column →
    Fetch rows → the questions are solved; the Chat adds a table as a CSV file; Disconnect forgets the connection

How to run (from any folder):  python tests/test_db_source.py
It needs no network and no database server and prints "FAILURES: 0" when everything passes.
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

import logging
import os
import shutil
import sqlite3
import sys
import tempfile
from pathlib import Path

TEMP = tempfile.mkdtemp(prefix="assistant5_db_source_test_")
os.environ["DATABASE_URL"] = f"sqlite:///{(Path(TEMP) / 'app.db').as_posix()}"
os.environ["MAIL_OUTBOX_ONLY"] = "1"
for name in ("DB_SOURCES", "DB_ALLOW_PRIVATE_HOSTS"):
    os.environ.pop(name, None)
sys.path.insert(0, PROJECT_ROOT)
os.chdir(PROJECT_ROOT)
logging.getLogger("streamlit").setLevel(logging.ERROR)

import sqlalchemy as sa

from toolbox import ToolboxError, auth, database, db_source as ds

fails = 0
APP_FILE = str(Path(PROJECT_ROOT) / "app.py")
SECRET = "hunter2-not-real"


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
    Check that a call raises ToolboxError and give its message.

    Inputs:
        label (str): name of the check. function (callable): the call. *args, **kwargs: its inputs.

    Returns:
        str: the message ("" when nothing was raised, counted as a failure).
    """
    try:
        function(*args, **kwargs)
    except ToolboxError as error:
        return str(error)
    check(label + " raises ToolboxError", "no error", "ToolboxError")
    return ""


def make_sqlite(path):
    """
    A small SQLite database of questions.

    Inputs:
        path (Path): Where to write it.

    Returns:
        Path: The file.
    """
    connection = sqlite3.connect(path)
    connection.execute("create table questions (id integer, question text, subject text)")
    connection.executemany("insert into questions values (?, ?, ?)", [
        (1, "Solve 3x + 5 = 20", "math"), (2, "Balance Fe + O2 -> Fe2O3", "chemistry"),
        (3, "Convert 255 to binary", "cs"), (4, "Is 97 prime?", "math")])
    connection.execute("create table notes (body text)")
    connection.commit()
    connection.close()
    return path


try:
    # ---------------- addresses ----------------
    url = ds.build_url("postgresql", "db.example.com", None, "shop", "bob", SECRET)
    check("PostgreSQL address", (url.drivername, url.port, url.database), ("postgresql+psycopg", 5432, "shop"))
    check("password never shown", SECRET in url.render_as_string(hide_password=True), False)
    check("MySQL / SQL Server drivers", (ds.build_url("mysql", "h", None, "d", "u").drivername,
                                         ds.build_url("mssql", "h", 1500, "d", "u").port), ("mysql+pymysql", 1500))
    oracle = ds.build_url("oracle", "h", None, "ORCLPDB", "u", "p")
    check("Oracle service name", (oracle.drivername, dict(oracle.query).get("service_name"), oracle.port),
          ("oracle+oracledb", "ORCLPDB", 1521))
    flake = ds.build_url("snowflake", "xy12345.eu-west-1", None, "SALES", "u", "p",
                         {"warehouse": "WH", "schema": "PUBLIC", "role": ""})
    check("Snowflake account, db/schema, warehouse", (flake.host, flake.database, dict(flake.query)),
          ("xy12345.eu-west-1", "SALES/PUBLIC", {"warehouse": "WH"}))
    check("missing fields", ("server" in raises("host", ds.build_url, "mysql", "", None, "d", "u"),
                             "service name" in raises("svc", ds.build_url, "oracle", "h", None, "", "u")), (True, True))
    kind, linked = ds.parse_link(f"postgres://bob:{SECRET}@db.example.com/shop")
    check("postgres:// link", (kind, linked.drivername, linked.password), ("postgresql", "postgresql+psycopg", SECRET))
    check("mariadb link", ds.parse_link("mariadb://u:p@h/d")[0], "mysql")
    check("SQLite link refused", "upload the file" in raises("sqlite link", ds.parse_link, "sqlite:///C:/x.db"), True)
    check("unknown database refused", "not supported" in raises("unknown", ds.parse_link, "mongodb://u:p@h/d"), True)
    check("nonsense refused", "not a connection link" in raises("nonsense", ds.parse_link, "hello world"), True)
    check("safe messages", ds.safe_message(f"failed for postgresql://u:{SECRET}@h/d password={SECRET}", [SECRET]),
          "failed for postgresql://u:•••@h/d password=•••")

    # ---------------- read-only settings (captured, no server) ----------------
    captured = {}
    real_create = sa.create_engine

    def capture(url_, **kwargs):
        """Record the engine settings and stop (no server). Inputs: url_, **kwargs. Raises: RuntimeError."""
        captured[url_.get_backend_name()] = kwargs
        raise RuntimeError(f"stopped before connecting {SECRET}")

    sa.create_engine = capture
    try:
        for name, address in (("postgresql", ds.build_url("postgresql", "db.example.com", None, "d", "u", SECRET)),
                              ("mysql", ds.build_url("mysql", "db.example.com", None, "d", "u", SECRET)),
                              ("snowflake", ds.build_url("snowflake", "acct", None, "D", "u", SECRET))):
            message = raises(name, ds.connect, address, True)
            check(f"{name}: password not in the error", SECRET in message, False)
    finally:
        sa.create_engine = real_create
    check("PostgreSQL read-only + time limit", ("default_transaction_read_only=on" in
                                                captured["postgresql"]["connect_args"]["options"],
                                                "statement_timeout=30000" in captured["postgresql"]["connect_args"]["options"]),
          (True, True))
    check("MySQL time-outs", (captured["mysql"]["connect_args"]["connect_timeout"],
                              captured["mysql"]["connect_args"]["read_timeout"]), (10, 30))
    check("Snowflake statement time-out",
          captured["snowflake"]["connect_args"]["session_parameters"]["STATEMENT_TIMEOUT_IN_SECONDS"], 30)

    # ---------------- reading a real SQLite file ----------------
    path = make_sqlite(Path(TEMP) / "questions.sqlite")
    engine = ds.connect(ds.build_url("sqlite", sqlite_path=str(path)))
    check("tables", ds.list_tables(engine), ["notes", "questions"])
    check("columns", [c["name"] for c in ds.list_columns(engine, "questions")], ["id", "question", "subject"])
    result = ds.fetch_rows(engine, "questions", ["question"], limit=2)
    check("row limit", (len(result["rows"]), result["truncated"]), (2, True))
    check("never above 1,000", len(ds.fetch_rows(engine, "questions", None, limit=99999)["rows"]), 4)
    check("filter =", ds.fetch_rows(engine, "questions", ["question"], 10,
                                    {"column": "subject", "operator": "=", "value": "cs"})["rows"],
          [["Convert 255 to binary"]])
    check("filter >= on numbers", len(ds.fetch_rows(engine, "questions", ["id"], 10,
                                                    {"column": "id", "operator": ">=", "value": "3"})["rows"]), 2)
    check("filter contains", ds.fetch_rows(engine, "questions", ["id"], 10,
                                           {"column": "question", "operator": "contains", "value": "prime"})["rows"],
          [["4"]])
    attack = ds.fetch_rows(engine, "questions", ["id"], 10,
                           {"column": "subject", "operator": "=", "value": "x'; DROP TABLE questions; --"})
    check("injection attempt finds nothing, changes nothing", (attack["rows"], len(ds.list_tables(engine))),
          ([], 2))
    check("unknown table", "no table" in raises("table", ds.fetch_rows, engine, "secrets", ["x"]), True)
    check("unknown column", "not in the table" in raises("column", ds.fetch_rows, engine, "questions", ["password"]),
          True)
    check("bad filter", "filter" in raises("filter", ds.fetch_rows, engine, "questions", ["id"], 5,
                                           {"column": "id", "operator": "LIKE 1 OR", "value": "1"}), True)
    try:
        with engine.begin() as connection:
            connection.execute(sa.text("DELETE FROM questions"))
        check("read-only file", "delete worked", "refused")
    except Exception:
        check("read-only file", "refused", "refused")
    check("rows as text", ds.rows_to_text(result), "Solve 3x + 5 = 20\nBalance Fe + O2 -> Fe2O3")
    check("rows as CSV", ds.rows_to_csv(result).decode("utf-8").splitlines()[0], "question")
    engine.dispose()

    # ---------------- safety ----------------
    for host in ("localhost", "127.0.0.1", "10.1.2.3", "192.168.1.5", "172.20.0.1", "::1"):
        message = raises(host, ds.connect, ds.build_url("postgresql", host, None, "d", "u", SECRET), False)
        check(f"visitor refused: {host}", "private network" in message, True)
    message = raises("admin localhost", ds.connect, ds.build_url("postgresql", "127.0.0.1", 1, "d", "u", SECRET), True)
    check("admin may try (connection refused, password hidden)", ("Could not connect" in message, SECRET in message),
          (True, False))
    os.environ["DB_ALLOW_PRIVATE_HOSTS"] = "1"
    message = raises("allowed", ds.connect, ds.build_url("postgresql", "127.0.0.1", 1, "d", "u", SECRET), False)
    check("DB_ALLOW_PRIVATE_HOSTS", "private network" in message, False)
    os.environ.pop("DB_ALLOW_PRIVATE_HOSTS")
    os.environ["DB_SOURCES"] = "off"
    check("DB_SOURCES=off", ("switched off" in raises("off", ds.connect, ds.build_url("sqlite", sqlite_path=str(path))),
                             ds.enabled()), (True, False))
    os.environ.pop("DB_SOURCES")

    # ---------------- the pages ----------------
    from streamlit.testing.v1 import AppTest
    user = auth.public_user(database.create_user("db@example.com", is_verified=True))
    app = AppTest.from_file(APP_FILE, default_timeout=180)
    app.session_state["user"] = user
    app.run()
    app.switch_page("app_pages/calculator.py").run()
    app.segmented_control(key="ask_mode").set_value("db").run()
    app.selectbox(key="ask_db_kind").set_value("sqlite").run()
    app.file_uploader(key="ask_db_file").set_value(("questions.sqlite", path.read_bytes(),
                                                    "application/octet-stream")).run()
    app.button(key="ask_db_connect").click().run()
    check("connected", ([str(e.value)[:200] for e in app.exception], app.session_state["ask_db"]["tables"]),
          ([], ["notes", "questions"]))
    app.selectbox(key="ask_db_table").set_value("questions").run()
    app.multiselect(key="ask_db_cols_questions").set_value(["question"]).run()
    app.button(key="ask_db_fetch").click().run()
    check("questions from the table", app.button(key="ask_solve").label, "Solve 4 question(s)")
    app.button(key="ask_solve").click().run()
    answers = app.session_state["ask_answers"]
    check("solved from the database", ([a["operation"] for a in answers][:2], len(answers)),
          (["solve_equation", "balance_equation"], 4))
    app.button(key="ask_db_disconnect").click().run()
    check("disconnect forgets the connection", "ask_db" in app.session_state, False)

    chat = AppTest.from_file(APP_FILE, default_timeout=180)
    chat.session_state["user"] = user
    chat.run()
    chat.selectbox(key="chat_db_kind").set_value("sqlite").run()
    chat.file_uploader(key="chat_db_file").set_value(("questions.sqlite", path.read_bytes(),
                                                      "application/octet-stream")).run()
    chat.button(key="chat_db_connect").click().run()
    chat.selectbox(key="chat_db_table").set_value("questions").run()
    chat.multiselect(key="chat_db_cols_questions").set_value(["id", "question", "subject"]).run()
    chat.button(key="chat_db_fetch").click().run()
    chat.button(key="chat_db_add").click().run()
    saved = [r for r in chat.session_state["last_upload_report"] if r["status"] == "saved"]
    check("Chat: the table added as a CSV file", (len(saved), saved[0]["saved_as"].endswith(".csv") if saved else None),
          (1, True))
    check("no errors", [str(e.value)[:200] for e in chat.exception], [])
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
    shutil.rmtree(TEMP, ignore_errors=True)

print(f"FAILURES: {fails}")
sys.exit(1 if fails else 0)
