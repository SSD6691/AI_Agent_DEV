"""
toolbox/database.py

The assistant's DATABASE: one place where everything is recorded - user accounts,
login codes, logins, token quotas and every AI call's token usage (input, output,
total), renewal requests, conversations, messages, tool calls, uploaded files,
generated items (metadata only), learned tools and an audit log.

Designed to be called by other scripts (assistant_5.py, app.py, toolbox/auth.py):
functions RETURN plain dicts / lists / numbers and never print.

Which database:
    - SQLite (built into Python): the file data/assistant5.db in the project folder,
      used automatically - nothing to install or configure.
    - PostgreSQL (or any SQLAlchemy URL): set DATABASE_URL, e.g.
          postgresql+psycopg://user:password@host:5432/dbname
      Needed when the app is hosted (Streamlit Cloud, Colab, Databricks), where local
      files disappear on restart. The code is the same for both (SQLAlchemy Core).

Tables (see TABLES below for every column):
    users, auth_codes, login_events, token_quotas, token_usage, renewal_requests,
    conversations, messages, tool_calls, uploaded_files, generated_items,
    learned_tools, audit_log, app_settings (admin choices such as the default AI model), translations (who
    translated what, between which languages, with which engine), literature_queries ("Ask the Rishi about
    this work"), translation_cache (AI and IndicTrans2 answers kept, so the same text always gives the same
    translation), translation_memory (translations a visitor approved on the अनुवाद page), page_results (every
    answer on every page - Chat, अनुवाद, Calculator, Strong password, Roll dice, World clock - with who answered
    it, the latency and the input / output / total tokens), schema_version

Rules:
    - Every write runs in a transaction. Token usage and the quota deduction are ONE
      transaction, so two parallel requests can never overspend a quota.
    - Passwords and login codes are stored only as hashes (made by toolbox/auth.py).
    - Generated passwords/PINs/passcodes/QR contents are NEVER stored - only their
      kind, length and strength (generated_items).
    - Times are stored in UTC.
    - A quota of None means "unlimited" (used for the local owner account).

What this file provides (all functions take an optional `engine`; default = get_engine()):
    get_engine(url), init_db(engine), reset_engines()
    users:          create_user, get_user, get_user_by_email, update_user, list_users, count_users
    login codes:    store_code, get_active_code, mark_code_used, add_code_attempt, count_recent_codes
    logins:         record_login, recent_failed_logins
    quotas:         ensure_quota, get_quota, set_quota, grant_tokens, quota_remaining
    usage:          record_usage (also deducts the quota), usage_summary, usage_by_day,
                    usage_by_model, usage_by_user, estimate_cost
    renewals:       create_renewal_request, list_renewal_requests, decide_renewal_request
    conversations:  create_conversation, list_conversations, get_conversation, add_message,
                    get_messages, add_tool_call, get_tool_calls
    files:          add_uploaded_file, mark_file_deleted, list_uploaded_files
    generated:      add_generated_item, list_generated_items
    learned tools:  upsert_learned_tool, list_learned_tools
    audit:          audit, list_audit
    page answers:   record_page_result, list_page_results, page_results_summary
    helpers:        normalise_email, owner_account

All functions raise ToolboxError with a clear message on invalid input or database errors.
"""

import json
import os
import re
import threading
from datetime import datetime, timedelta, timezone
from pathlib import Path

from .errors import ToolboxError

try:
    import sqlalchemy as sa
    from sqlalchemy.exc import IntegrityError, SQLAlchemyError
    SQLALCHEMY_AVAILABLE = True
except ImportError:                       # pragma: no cover - a project requirement
    SQLALCHEMY_AVAILABLE = False

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_SQLITE_PATH = PROJECT_ROOT / "data" / "assistant5.db"
SCHEMA_VERSION = 5                        # 2: preferred AI model per account + app_settings
                                          # 3: translations, literature_queries, users.preferred_languages
                                          # 4: translation_cache, translation_memory (rules-first translation)
                                          # 5: page_results (every answer on every page: layer, latency, tokens)
DEFAULT_QUOTA = 100_000                   # tokens for a new account (DEFAULT_TOKEN_QUOTA overrides)
MAX_TEXT = 200_000                        # longest text stored in one column (messages, extracted text)
EMAIL_PATTERN = re.compile(r"^[A-Za-z0-9._%+\-']+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$")

# Estimated prices in US dollars per 1 million tokens (input, output). Update when prices change.
MODEL_PRICES = {
    "gpt-4.1-mini": (0.40, 1.60), "gpt-4o-mini": (0.15, 0.60), "gpt-4.1-nano": (0.10, 0.40),
    "gpt-5-mini": (0.25, 2.00), "gpt-5-nano": (0.05, 0.40), "gpt-4.1": (2.00, 8.00), "gpt-4o": (2.50, 10.00),
}

_engines = {}
_engines_lock = threading.Lock()


def _now():
    """
    The current time in UTC (timezone-aware).

    Inputs:
        None.

    Returns:
        datetime: Now, in UTC.
    """
    return datetime.now(timezone.utc)


# ---------------------------------------------------------------------------
# Schema
# ---------------------------------------------------------------------------
if SQLALCHEMY_AVAILABLE:
    metadata = sa.MetaData()
    TS = sa.DateTime(timezone=True)

    app_settings = sa.Table(
        "app_settings", metadata,
        sa.Column("key", sa.String(60), primary_key=True),
        sa.Column("value", sa.JSON),
        sa.Column("updated_by", sa.Integer),
        sa.Column("updated_at", TS, nullable=False))

    schema_version = sa.Table(
        "schema_version", metadata,
        sa.Column("version", sa.Integer, primary_key=True),
        sa.Column("applied_at", TS, nullable=False))

    users = sa.Table(
        "users", metadata,
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("email", sa.String(254), nullable=False, unique=True, index=True),
        sa.Column("password_hash", sa.String(300)),
        sa.Column("is_verified", sa.Boolean, nullable=False, default=False),
        sa.Column("role", sa.String(16), nullable=False, default="user"),          # user | admin
        sa.Column("status", sa.String(16), nullable=False, default="active"),      # active | suspended
        sa.Column("display_name", sa.String(120)),
        sa.Column("preferred_role", sa.String(200)),
        sa.Column("theme_mode", sa.String(16), default="role"),                    # role | standard
        sa.Column("font_size", sa.String(8), default="medium"),
        sa.Column("avatar_settings", sa.JSON),
        sa.Column("preferred_provider", sa.String(16)),                         # auto | openai | ollama
        sa.Column("preferred_model", sa.String(80)),
        sa.Column("preferred_languages", sa.JSON),                              # last अनुवाद target languages
        sa.Column("created_at", TS, nullable=False),
        sa.Column("last_login_at", TS))

    auth_codes = sa.Table(
        "auth_codes", metadata,
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("user_id", sa.Integer, sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("purpose", sa.String(24), nullable=False),     # verify_email | login | reset_password
        sa.Column("code_hash", sa.String(200), nullable=False),
        sa.Column("expires_at", TS, nullable=False),
        sa.Column("attempts", sa.Integer, nullable=False, default=0),
        sa.Column("used_at", TS),
        sa.Column("created_at", TS, nullable=False))

    login_events = sa.Table(
        "login_events", metadata,
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("user_id", sa.Integer, sa.ForeignKey("users.id", ondelete="SET NULL"), index=True),
        sa.Column("email", sa.String(254), index=True),
        sa.Column("method", sa.String(16), nullable=False),      # password | otp | google | register | reset
        sa.Column("success", sa.Boolean, nullable=False),
        sa.Column("reason", sa.String(200)),
        sa.Column("ip", sa.String(64)),
        sa.Column("at", TS, nullable=False))

    token_quotas = sa.Table(
        "token_quotas", metadata,
        sa.Column("user_id", sa.Integer, sa.ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("quota_tokens", sa.BigInteger),                # None = unlimited
        sa.Column("used_tokens", sa.BigInteger, nullable=False, default=0),
        sa.Column("period_start", TS, nullable=False),
        sa.Column("updated_by", sa.Integer),
        sa.Column("updated_at", TS, nullable=False))

    conversations = sa.Table(
        "conversations", metadata,
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("user_id", sa.Integer, sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("title", sa.String(200)),
        sa.Column("role_text", sa.String(200)),
        sa.Column("theme", sa.String(40)),
        sa.Column("channel", sa.String(16), default="web"),      # web | terminal
        sa.Column("created_at", TS, nullable=False),
        sa.Column("updated_at", TS, nullable=False))

    messages = sa.Table(
        "messages", metadata,
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("conversation_id", sa.Integer, sa.ForeignKey("conversations.id", ondelete="CASCADE"),
                  nullable=False, index=True),
        sa.Column("sender", sa.String(16), nullable=False),      # user | assistant | command
        sa.Column("content", sa.Text, nullable=False),
        sa.Column("provider", sa.String(40)),
        sa.Column("model", sa.String(80)),
        sa.Column("input_tokens", sa.Integer, default=0),
        sa.Column("output_tokens", sa.Integer, default=0),
        sa.Column("total_tokens", sa.Integer, default=0),
        sa.Column("seconds", sa.Float),
        sa.Column("error", sa.Boolean, default=False),
        sa.Column("at", TS, nullable=False))

    token_usage = sa.Table(
        "token_usage", metadata,
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("user_id", sa.Integer, sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("conversation_id", sa.Integer, sa.ForeignKey("conversations.id", ondelete="SET NULL")),
        sa.Column("message_id", sa.Integer, sa.ForeignKey("messages.id", ondelete="SET NULL")),
        sa.Column("provider", sa.String(40), nullable=False),
        sa.Column("model", sa.String(80), nullable=False),
        sa.Column("purpose", sa.String(24), nullable=False),     # chat | tool_learning | summary | welcome | ...
        sa.Column("input_tokens", sa.Integer, nullable=False),
        sa.Column("output_tokens", sa.Integer, nullable=False),
        sa.Column("total_tokens", sa.Integer, nullable=False),
        sa.Column("cost_estimate", sa.Float),
        sa.Column("latency_ms", sa.Integer),
        sa.Column("at", TS, nullable=False, index=True))

    renewal_requests = sa.Table(
        "renewal_requests", metadata,
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("user_id", sa.Integer, sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("requested_tokens", sa.BigInteger, nullable=False),
        sa.Column("reason", sa.String(1000)),
        sa.Column("status", sa.String(16), nullable=False, default="pending"),     # pending | approved | rejected
        sa.Column("decided_by", sa.Integer),
        sa.Column("decided_at", TS),
        sa.Column("admin_note", sa.String(1000)),
        sa.Column("granted_tokens", sa.BigInteger),
        sa.Column("created_at", TS, nullable=False))

    tool_calls = sa.Table(
        "tool_calls", metadata,
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("message_id", sa.Integer, sa.ForeignKey("messages.id", ondelete="CASCADE"), index=True),
        sa.Column("conversation_id", sa.Integer, sa.ForeignKey("conversations.id", ondelete="CASCADE"), index=True),
        sa.Column("tool_name", sa.String(80), nullable=False),
        sa.Column("arguments", sa.JSON),
        sa.Column("result_summary", sa.String(1000)),
        sa.Column("ok", sa.Boolean, nullable=False),
        sa.Column("duration_ms", sa.Integer),
        sa.Column("at", TS, nullable=False))

    uploaded_files = sa.Table(
        "uploaded_files", metadata,
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("user_id", sa.Integer, sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("name", sa.String(260), nullable=False),
        sa.Column("kind", sa.String(24)),
        sa.Column("size_bytes", sa.BigInteger),
        sa.Column("sha256", sa.String(64), index=True),
        sa.Column("pages", sa.Integer),
        sa.Column("sheets", sa.Integer),
        sa.Column("slides", sa.Integer),
        sa.Column("status", sa.String(16), nullable=False, default="active"),      # active | deleted | error
        sa.Column("extracted_text", sa.Text),
        sa.Column("uploaded_at", TS, nullable=False),
        sa.Column("deleted_at", TS))

    generated_items = sa.Table(
        "generated_items", metadata,
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("user_id", sa.Integer, sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("conversation_id", sa.Integer, sa.ForeignKey("conversations.id", ondelete="SET NULL")),
        sa.Column("kind", sa.String(40), nullable=False),        # password | pin | passcode | passphrase | qr ...
        sa.Column("length", sa.Integer),
        sa.Column("strength", sa.String(24)),
        sa.Column("entropy_bits", sa.Float),
        sa.Column("details", sa.JSON),                           # never the secret itself
        sa.Column("at", TS, nullable=False))

    learned_tools = sa.Table(
        "learned_tools", metadata,
        sa.Column("name", sa.String(60), primary_key=True),
        sa.Column("description", sa.String(400)),
        sa.Column("file_sha256", sa.String(64)),
        sa.Column("created_by", sa.Integer),
        sa.Column("approved_by", sa.Integer),
        sa.Column("enabled", sa.Boolean, nullable=False, default=True),
        sa.Column("uses", sa.Integer, nullable=False, default=0),
        sa.Column("created_at", TS, nullable=False),
        sa.Column("updated_at", TS, nullable=False))

    audit_log = sa.Table(
        "audit_log", metadata,
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("actor_id", sa.Integer),
        sa.Column("action", sa.String(60), nullable=False),
        sa.Column("target", sa.String(260)),
        sa.Column("details", sa.JSON),
        sa.Column("at", TS, nullable=False, index=True))

    translations = sa.Table(
        "translations", metadata,
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("user_id", sa.Integer, sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("channel", sa.String(16), nullable=False),     # web | terminal | chat
        sa.Column("source", sa.String(40)),                      # detected / chosen language key
        sa.Column("targets", sa.JSON, nullable=False),           # ["tamil", "french"]
        sa.Column("engines", sa.JSON),                           # ["OpenAI gpt-6-luna", "IndicTrans2 (offline)"]
        sa.Column("characters", sa.Integer, nullable=False),
        sa.Column("tokens", sa.Integer, nullable=False, default=0),
        sa.Column("seconds", sa.Float),
        sa.Column("ok", sa.Boolean, nullable=False),
        sa.Column("source_text", sa.Text),                       # stored like chat messages
        sa.Column("result_text", sa.Text),
        sa.Column("at", TS, nullable=False, index=True))

    literature_queries = sa.Table(
        "literature_queries", metadata,
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("user_id", sa.Integer, sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("work_id", sa.String(80), nullable=False, index=True),
        sa.Column("question", sa.String(2000), nullable=False),
        sa.Column("answer", sa.Text),
        sa.Column("citations", sa.JSON),
        sa.Column("provider", sa.String(120)),
        sa.Column("at", TS, nullable=False, index=True))

    translation_cache = sa.Table(
        "translation_cache", metadata,
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("cache_key", sa.String(64), nullable=False, unique=True),   # sha256 of the request
        sa.Column("source", sa.String(40)),
        sa.Column("target", sa.String(60)),
        sa.Column("engine", sa.String(120)),                                  # who answered first
        sa.Column("translation", sa.Text, nullable=False),
        sa.Column("notes", sa.Text),
        sa.Column("hits", sa.Integer, nullable=False, default=0),
        sa.Column("at", TS, nullable=False, index=True))

    translation_memory = sa.Table(
        "translation_memory", metadata,
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("user_id", sa.Integer, sa.ForeignKey("users.id", ondelete="SET NULL")),
        sa.Column("source", sa.String(40), nullable=False),
        sa.Column("target", sa.String(40), nullable=False),
        sa.Column("match_key", sa.String(64), nullable=False),               # sha256 of normalise.match_key()
        sa.Column("source_text", sa.Text, nullable=False),
        sa.Column("target_text", sa.Text, nullable=False),
        sa.Column("at", TS, nullable=False),
        sa.UniqueConstraint("source", "target", "match_key", name="translation_memory_pair"))

    page_results = sa.Table(
        "page_results", metadata,
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("user_id", sa.Integer, sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("page", sa.String(16), nullable=False, index=True),    # chat | anuvada | calculator | password ...
        sa.Column("conversation_id", sa.Integer, sa.ForeignKey("conversations.id", ondelete="SET NULL")),
        sa.Column("item", sa.Integer, nullable=False, default=0),         # question number in a batch (1, 2 ...)
        sa.Column("input_text", sa.Text, nullable=False),
        sa.Column("output_text", sa.Text, nullable=False),
        sa.Column("details", sa.JSON),                                    # subject, languages, calculator ...
        sa.Column("layer", sa.String(16), nullable=False),                # rules | cache | openai | ollama | ...
        sa.Column("provider", sa.String(40)),
        sa.Column("model", sa.String(80)),
        sa.Column("latency_ms", sa.Integer),                              # the whole answer
        sa.Column("ai_latency_ms", sa.Integer),                           # time spent waiting for the AI
        sa.Column("input_tokens", sa.Integer, nullable=False, default=0),
        sa.Column("output_tokens", sa.Integer, nullable=False, default=0),
        sa.Column("total_tokens", sa.Integer, nullable=False, default=0),
        sa.Column("ok", sa.Boolean, nullable=False, default=True),
        sa.Column("at", TS, nullable=False, index=True))

    TABLES = {table.name: table for table in metadata.sorted_tables}


# ---------------------------------------------------------------------------
# Engine
# ---------------------------------------------------------------------------
def _database_url(url=None):
    """
    Choose the database URL: the argument, then DATABASE_URL, then the local SQLite file.

    Inputs:
        url (str | None): A SQLAlchemy URL.

    Returns:
        str: The URL to use.
    """
    if url:
        return url
    env = (os.environ.get("DATABASE_URL") or "").strip()
    if env:
        # Heroku/Neon style "postgres://" -> SQLAlchemy's psycopg driver name
        if env.startswith("postgres://"):
            env = "postgresql+psycopg://" + env[len("postgres://"):]
        elif env.startswith("postgresql://"):
            env = "postgresql+psycopg://" + env[len("postgresql://"):]
        return env
    DEFAULT_SQLITE_PATH.parent.mkdir(parents=True, exist_ok=True)
    return f"sqlite:///{DEFAULT_SQLITE_PATH.as_posix()}"


def get_engine(url=None):
    """
    Get (and create on first use) the database engine, with all tables created.

    SQLite gets foreign keys switched on and WAL mode (readers do not block writers).

    Inputs:
        url (str | None): SQLAlchemy URL; None = DATABASE_URL or data/assistant5.db.

    Returns:
        sqlalchemy.engine.Engine: The engine (one per URL, shared and thread-safe).

    Raises:
        ToolboxError: If SQLAlchemy is missing or the database cannot be opened.
    """
    if not SQLALCHEMY_AVAILABLE:
        raise ToolboxError("The database needs SQLAlchemy: pip install SQLAlchemy")
    target = _database_url(url)
    with _engines_lock:
        if target in _engines:
            return _engines[target]
        try:
            if target.startswith("sqlite"):
                engine = sa.create_engine(target, connect_args={"check_same_thread": False, "timeout": 30})

                @sa.event.listens_for(engine, "connect")
                def _sqlite_pragmas(connection, _record):
                    """
                    Switch on foreign keys and WAL journaling for every SQLite connection.

                    Inputs:
                        connection: The raw DB-API connection.
                        _record:    SQLAlchemy's connection record (unused).

                    Returns:
                        None.
                    """
                    cursor = connection.cursor()
                    cursor.execute("PRAGMA foreign_keys=ON")
                    cursor.execute("PRAGMA journal_mode=WAL")
                    cursor.close()
            else:
                engine = sa.create_engine(target, pool_pre_ping=True)
            init_db(engine)
        except SQLAlchemyError as error:
            raise ToolboxError(f"The database could not be opened: {type(error).__name__}: "
                               f"{_safe_error(error)}") from None
        _engines[target] = engine
        return engine


def reset_engines():
    """
    Forget all cached engines (used by tests that switch databases).

    Inputs:
        None.

    Returns:
        None.
    """
    with _engines_lock:
        for engine in _engines.values():
            try:
                engine.dispose()
            except Exception:
                pass
        _engines.clear()


def _safe_error(error):
    """
    Shorten a database error message and remove any password from connection URLs in it.

    Inputs:
        error (Exception): The error.

    Returns:
        str: A safe, short message.
    """
    text = str(getattr(error, "orig", None) or error)
    text = re.sub(r"(://[^:/@\s]+:)[^@\s]+@", r"\1***@", text)
    return text.split("\n")[0][:300]


def init_db(engine):
    """
    Create any missing tables and record the schema version.

    Inputs:
        engine (sqlalchemy.engine.Engine): The engine.

    Returns:
        int: The schema version.

    Raises:
        ToolboxError: If the tables cannot be created.
    """
    try:
        metadata.create_all(engine)
        _upgrade(engine)
        with engine.begin() as connection:
            row = connection.execute(sa.select(schema_version.c.version)
                                     .order_by(schema_version.c.version.desc())).first()
            if row is None or row[0] < SCHEMA_VERSION:
                connection.execute(schema_version.insert().values(version=SCHEMA_VERSION, applied_at=_now()))
        return SCHEMA_VERSION
    except SQLAlchemyError as error:
        raise ToolboxError(f"The database tables could not be created: {_safe_error(error)}") from None


# Columns added after the first version (table, column, SQL type) - older databases get them automatically
_ADDED_COLUMNS = [("users", "preferred_provider", "VARCHAR(16)"), ("users", "preferred_model", "VARCHAR(80)"),
                  ("users", "preferred_languages", "JSON")]


def _upgrade(engine):
    """
    Bring an older database up to date: add columns that newer versions of this file define.

    Tables are created by create_all(); only columns added to EXISTING tables need this.
    Existing data is never changed.

    Inputs:
        engine (sqlalchemy.engine.Engine): The engine.

    Returns:
        list[str]: The columns that were added, e.g. ["users.preferred_model"].

    Raises:
        SQLAlchemyError: If a column cannot be added (handled by init_db).
    """
    added = []
    inspector = sa.inspect(engine)
    for table, column, sql_type in _ADDED_COLUMNS:
        existing = {c["name"] for c in inspector.get_columns(table)}
        if column not in existing:
            with engine.begin() as connection:
                connection.execute(sa.text(f"ALTER TABLE {table} ADD COLUMN {column} {sql_type}"))
            added.append(f"{table}.{column}")
    return added


def _run(engine, work):
    """
    Run database work in one transaction, turning database errors into ToolboxError.

    Inputs:
        engine (Engine | None): The engine (None = get_engine()).
        work (callable):        work(connection) -> result.

    Returns:
        any: The work's result.

    Raises:
        ToolboxError: On any database error.
    """
    engine = engine or get_engine()
    try:
        with engine.begin() as connection:
            return work(connection)
    except ToolboxError:
        raise
    except IntegrityError as error:
        raise ToolboxError(f"The database refused the change (duplicate or missing link): "
                           f"{_safe_error(error)}") from None
    except SQLAlchemyError as error:
        raise ToolboxError(f"Database error: {type(error).__name__}: {_safe_error(error)}") from None


def _row(row):
    """
    Turn a result row into a plain dict (or None).

    Inputs:
        row (sqlalchemy Row | None): The row.

    Returns:
        dict | None: Column name -> value.
    """
    return dict(row._mapping) if row is not None else None


def _rows(result):
    """
    Turn result rows into a list of plain dicts.

    Inputs:
        result (iterable of Row): The rows.

    Returns:
        list[dict]: The rows as dicts.
    """
    return [dict(row._mapping) for row in result]


def _text(value, limit=MAX_TEXT):
    """
    Make a value safe for a text column (string, length-limited, no NUL characters).

    Inputs:
        value (any):  The value.
        limit (int):  Longest length kept.

    Returns:
        str | None: The text, or None for None.
    """
    if value is None:
        return None
    return str(value).replace("\x00", "")[:limit]


def _int(value, name, minimum=0):
    """
    Check a whole-number argument.

    Inputs:
        value (int):   The value.
        name (str):    Its name for the error message.
        minimum (int): Smallest allowed value.

    Returns:
        int: The value.

    Raises:
        ToolboxError: If it is not a whole number >= minimum.
    """
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise ToolboxError(f"'{name}' must be a whole number of at least {minimum}, got {value!r}.")
    return value


# ---------------------------------------------------------------------------
# Users
# ---------------------------------------------------------------------------
def normalise_email(email):
    """
    Clean and check an email address (trimmed, lower-case).

    Inputs:
        email (str): The address as typed.

    Returns:
        str: The normalised address.

    Raises:
        ToolboxError: If it does not look like an email address.
    """
    if not isinstance(email, str):
        raise ToolboxError("Please enter an email address.")
    cleaned = email.strip().lower()
    if len(cleaned) > 254 or not EMAIL_PATTERN.match(cleaned):
        raise ToolboxError("Please enter a valid email address.")
    return cleaned


def create_user(email, password_hash=None, role="user", is_verified=False, display_name=None, quota=None,
                engine=None):
    """
    Create a user account (and its token quota).

    Inputs:
        email (str):                The email address (must be new).
        password_hash (str | None): Hash from toolbox/auth.py (never the password itself).
        role (str):                 "user" or "admin".
        is_verified (bool):         Whether the email is already verified.
        display_name (str | None):  Optional name.
        quota (int | None | str):   Token quota; None = DEFAULT_TOKEN_QUOTA / DEFAULT_QUOTA;
                                    "unlimited" = no limit.
        engine (Engine | None):     Database engine.

    Returns:
        dict: The new user row.

    Raises:
        ToolboxError: If the email is invalid or already registered, or the role is unknown.
    """
    email = normalise_email(email)
    if role not in ("user", "admin"):
        raise ToolboxError("role must be 'user' or 'admin'.")
    limit = None if quota == "unlimited" else (default_quota() if quota is None else _int(quota, "quota"))

    def work(connection):
        """
        Insert the user and quota rows.

        Inputs:
            connection: The open transaction.

        Returns:
            dict: The new user row.
        """
        if connection.execute(sa.select(users.c.id).where(users.c.email == email)).first():
            raise ToolboxError("An account with this email already exists.")
        now = _now()
        user_id = connection.execute(users.insert().values(
            email=email, password_hash=password_hash, is_verified=bool(is_verified), role=role, status="active",
            display_name=_text(display_name, 120), theme_mode="role", font_size="medium", created_at=now)
        ).inserted_primary_key[0]
        connection.execute(token_quotas.insert().values(user_id=user_id, quota_tokens=limit, used_tokens=0,
                                                        period_start=now, updated_at=now))
        return _row(connection.execute(sa.select(users).where(users.c.id == user_id)).first())

    return _run(engine, work)


def default_quota():
    """
    The token quota for new accounts: DEFAULT_TOKEN_QUOTA from the environment, else DEFAULT_QUOTA.

    Inputs:
        None.

    Returns:
        int: Tokens.
    """
    try:
        value = int(os.environ.get("DEFAULT_TOKEN_QUOTA") or DEFAULT_QUOTA)
        return value if value >= 0 else DEFAULT_QUOTA
    except ValueError:
        return DEFAULT_QUOTA


def get_user(user_id, engine=None):
    """
    Get a user by id.

    Inputs:
        user_id (int):          The user id.
        engine (Engine | None): Database engine.

    Returns:
        dict | None: The user row, or None.
    """
    return _run(engine, lambda c: _row(c.execute(sa.select(users).where(users.c.id == user_id)).first()))


def get_user_by_email(email, engine=None):
    """
    Get a user by email address.

    Inputs:
        email (str):            The address (any case).
        engine (Engine | None): Database engine.

    Returns:
        dict | None: The user row, or None (also for an invalid address).
    """
    try:
        email = normalise_email(email)
    except ToolboxError:
        return None
    return _run(engine, lambda c: _row(c.execute(sa.select(users).where(users.c.email == email)).first()))


_USER_FIELDS = {"password_hash", "is_verified", "role", "status", "display_name", "preferred_role", "theme_mode",
                "font_size", "avatar_settings", "last_login_at", "preferred_provider", "preferred_model",
                "preferred_languages"}


def update_user(user_id, **fields):
    """
    Change fields of a user account.

    Inputs:
        user_id (int): The user id.
        **fields:      Any of: password_hash, is_verified, role, status, display_name, preferred_role,
                       theme_mode, font_size, avatar_settings, last_login_at; and engine=.

    Returns:
        dict: The updated user row.

    Raises:
        ToolboxError: If a field is unknown, a value is invalid, or the user does not exist.
    """
    engine = fields.pop("engine", None)
    unknown = set(fields) - _USER_FIELDS
    if unknown:
        raise ToolboxError(f"Unknown user fields: {', '.join(sorted(unknown))}")
    if "role" in fields and fields["role"] not in ("user", "admin"):
        raise ToolboxError("role must be 'user' or 'admin'.")
    if "status" in fields and fields["status"] not in ("active", "suspended"):
        raise ToolboxError("status must be 'active' or 'suspended'.")
    if "theme_mode" in fields and fields["theme_mode"] not in ("role", "standard"):
        raise ToolboxError("theme_mode must be 'role' or 'standard'.")

    def work(connection):
        """
        Apply the update and return the row.

        Inputs:
            connection: The open transaction.

        Returns:
            dict: The updated row.
        """
        result = connection.execute(users.update().where(users.c.id == user_id).values(**fields))
        if result.rowcount == 0:
            raise ToolboxError("No such user.")
        return _row(connection.execute(sa.select(users).where(users.c.id == user_id)).first())

    return _run(engine, work)


def list_users(search=None, limit=100, offset=0, engine=None):
    """
    List users with their quota, newest first.

    Inputs:
        search (str | None):    Part of an email address to filter by.
        limit (int):            Most rows (1-1000).
        offset (int):           Rows to skip.
        engine (Engine | None): Database engine.

    Returns:
        list[dict]: User rows plus quota_tokens and used_tokens.
    """
    limit = max(1, min(_int(limit, "limit", 1), 1000))
    query = (sa.select(users, token_quotas.c.quota_tokens, token_quotas.c.used_tokens)
             .select_from(users.outerjoin(token_quotas, token_quotas.c.user_id == users.c.id))
             .order_by(users.c.id.desc()).limit(limit).offset(_int(offset, "offset")))
    if search:
        query = query.where(users.c.email.contains(str(search).strip().lower()))
    return _run(engine, lambda c: _rows(c.execute(query)))


def count_users(engine=None):
    """
    Count user accounts.

    Inputs:
        engine (Engine | None): Database engine.

    Returns:
        int: Number of users.
    """
    return _run(engine, lambda c: c.execute(sa.select(sa.func.count()).select_from(users)).scalar_one())


def owner_account(engine=None):
    """
    The local owner's account, used by the terminal assistant (created on first use, unlimited quota, admin).

    The email comes from OWNER_EMAIL (default "owner@assistant5.local").

    Inputs:
        engine (Engine | None): Database engine.

    Returns:
        dict: The owner's user row.

    Raises:
        ToolboxError: If the account cannot be found or created.
    """
    email = (os.environ.get("OWNER_EMAIL") or "owner@assistant5.local").strip().lower()
    if not EMAIL_PATTERN.match(email):
        email = "owner@assistant5.local"
    user = get_user_by_email(email, engine=engine)
    if user:
        return user
    try:
        return create_user(email, role="admin", is_verified=True, display_name="Owner", quota="unlimited",
                           engine=engine)
    except ToolboxError:                      # created at the same moment by another thread
        user = get_user_by_email(email, engine=engine)
        if user:
            return user
        raise


# ---------------------------------------------------------------------------
# Login codes and login events
# ---------------------------------------------------------------------------
CODE_PURPOSES = ("verify_email", "login", "reset_password")


def store_code(user_id, purpose, code_hash, minutes=10, engine=None):
    """
    Store a new one-time code (as a hash); older unused codes for the same purpose stop working.

    Inputs:
        user_id (int):          The user id.
        purpose (str):          "verify_email", "login" or "reset_password".
        code_hash (str):        Hash of the code (from toolbox/auth.py).
        minutes (int):          Minutes until it expires (1-60).
        engine (Engine | None): Database engine.

    Returns:
        dict: The code row (without the hash).

    Raises:
        ToolboxError: If the purpose or minutes are invalid.
    """
    if purpose not in CODE_PURPOSES:
        raise ToolboxError(f"Unknown code purpose {purpose!r}.")
    minutes = max(1, min(_int(minutes, "minutes", 1), 60))

    def work(connection):
        """
        Retire older codes and insert the new one.

        Inputs:
            connection: The open transaction.

        Returns:
            dict: The new row (hash removed).
        """
        now = _now()
        connection.execute(auth_codes.update().where(
            (auth_codes.c.user_id == user_id) & (auth_codes.c.purpose == purpose) & auth_codes.c.used_at.is_(None))
            .values(used_at=now))
        code_id = connection.execute(auth_codes.insert().values(
            user_id=user_id, purpose=purpose, code_hash=code_hash, expires_at=now + timedelta(minutes=minutes),
            attempts=0, created_at=now)).inserted_primary_key[0]
        row = _row(connection.execute(sa.select(auth_codes).where(auth_codes.c.id == code_id)).first())
        row.pop("code_hash", None)
        return row

    return _run(engine, work)


def get_active_code(user_id, purpose, engine=None):
    """
    The newest unused, unexpired code for a user and purpose.

    Inputs:
        user_id (int):          The user id.
        purpose (str):          The code purpose.
        engine (Engine | None): Database engine.

    Returns:
        dict | None: The code row (including code_hash), or None.
    """
    def work(connection):
        """
        Find the code.

        Inputs:
            connection: The open transaction.

        Returns:
            dict | None: The row.
        """
        row = _row(connection.execute(
            sa.select(auth_codes).where((auth_codes.c.user_id == user_id) & (auth_codes.c.purpose == purpose)
                                        & auth_codes.c.used_at.is_(None))
            .order_by(auth_codes.c.id.desc())).first())
        if row and _aware(row["expires_at"]) <= _now():
            return None
        return row

    return _run(engine, work)


def _aware(value):
    """
    Make a datetime timezone-aware (SQLite returns naive values, stored as UTC).

    Inputs:
        value (datetime): The time.

    Returns:
        datetime: The same time with UTC attached when it had no timezone.
    """
    return value.replace(tzinfo=timezone.utc) if value is not None and value.tzinfo is None else value


def mark_code_used(code_id, engine=None):
    """
    Mark a code as used (it cannot be used again).

    Inputs:
        code_id (int):          The code id.
        engine (Engine | None): Database engine.

    Returns:
        None.
    """
    _run(engine, lambda c: c.execute(auth_codes.update().where(auth_codes.c.id == code_id).values(used_at=_now())))


def add_code_attempt(code_id, engine=None):
    """
    Count one wrong attempt for a code.

    Inputs:
        code_id (int):          The code id.
        engine (Engine | None): Database engine.

    Returns:
        int: Attempts so far.
    """
    def work(connection):
        """
        Increase and read the attempt counter.

        Inputs:
            connection: The open transaction.

        Returns:
            int: The new count.
        """
        connection.execute(auth_codes.update().where(auth_codes.c.id == code_id)
                           .values(attempts=auth_codes.c.attempts + 1))
        return connection.execute(sa.select(auth_codes.c.attempts).where(auth_codes.c.id == code_id)).scalar_one()

    return _run(engine, work)


def count_recent_codes(user_id, purpose=None, minutes=60, engine=None):
    """
    How many codes were created for a user recently (for rate limiting).

    Inputs:
        user_id (int):          The user id.
        purpose (str | None):   Only this purpose; None = all.
        minutes (int):          Look-back window.
        engine (Engine | None): Database engine.

    Returns:
        int: Number of codes created in the window.
    """
    since = _now() - timedelta(minutes=minutes)
    query = sa.select(sa.func.count()).select_from(auth_codes).where(
        (auth_codes.c.user_id == user_id) & (auth_codes.c.created_at >= since))
    if purpose:
        query = query.where(auth_codes.c.purpose == purpose)
    return _run(engine, lambda c: c.execute(query).scalar_one())


def latest_code_time(user_id, purpose, engine=None):
    """
    When the most recent code for a user and purpose was created (for the resend cooldown).

    Inputs:
        user_id (int):          The user id.
        purpose (str):          The code purpose.
        engine (Engine | None): Database engine.

    Returns:
        datetime | None: The time (UTC), or None.
    """
    value = _run(engine, lambda c: c.execute(
        sa.select(auth_codes.c.created_at).where((auth_codes.c.user_id == user_id) & (auth_codes.c.purpose == purpose))
        .order_by(auth_codes.c.id.desc())).scalar())
    return _aware(value)


def record_login(email, method, success, user_id=None, reason=None, ip=None, engine=None):
    """
    Record a login attempt (successful or not).

    Inputs:
        email (str):            The email used (stored as typed, trimmed and lower-cased).
        method (str):           "password", "otp", "google", "register" or "reset".
        success (bool):         Whether it succeeded.
        user_id (int | None):   The user, when known.
        reason (str | None):    Why it failed (or extra detail).
        ip (str | None):        The visitor's IP address, when available.
        engine (Engine | None): Database engine.

    Returns:
        None.
    """
    clean = str(email or "").strip().lower()[:254]
    now = _now()

    def work(connection):
        """
        Insert the event and update the last-login time on success.

        Inputs:
            connection: The open transaction.

        Returns:
            None.
        """
        connection.execute(login_events.insert().values(user_id=user_id, email=clean, method=method,
                                                        success=bool(success), reason=_text(reason, 200),
                                                        ip=_text(ip, 64), at=now))
        if success and user_id:
            connection.execute(users.update().where(users.c.id == user_id).values(last_login_at=now))

    _run(engine, work)


def recent_failed_logins(email, minutes=15, engine=None):
    """
    Count failed login attempts for an email recently (for lockouts).

    Inputs:
        email (str):            The email.
        minutes (int):          Look-back window.
        engine (Engine | None): Database engine.

    Returns:
        int: Number of failures in the window.
    """
    clean = str(email or "").strip().lower()
    since = _now() - timedelta(minutes=minutes)
    return _run(engine, lambda c: c.execute(
        sa.select(sa.func.count()).select_from(login_events)
        .where((login_events.c.email == clean) & (login_events.c.success.is_(False))
               & (login_events.c.at >= since))).scalar_one())


# ---------------------------------------------------------------------------
# Quotas and token usage
# ---------------------------------------------------------------------------
def ensure_quota(user_id, engine=None):
    """
    Make sure a user has a quota row (created with the default quota when missing).

    Inputs:
        user_id (int):          The user id.
        engine (Engine | None): Database engine.

    Returns:
        dict: The quota row.
    """
    def work(connection):
        """
        Find or create the quota row.

        Inputs:
            connection: The open transaction.

        Returns:
            dict: The row.
        """
        row = _row(connection.execute(sa.select(token_quotas).where(token_quotas.c.user_id == user_id)).first())
        if row:
            return row
        now = _now()
        connection.execute(token_quotas.insert().values(user_id=user_id, quota_tokens=default_quota(), used_tokens=0,
                                                        period_start=now, updated_at=now))
        return _row(connection.execute(sa.select(token_quotas).where(token_quotas.c.user_id == user_id)).first())

    return _run(engine, work)


def get_quota(user_id, engine=None):
    """
    A user's quota and usage.

    Inputs:
        user_id (int):          The user id.
        engine (Engine | None): Database engine.

    Returns:
        dict: {"quota_tokens": int | None (None = unlimited), "used_tokens": int,
               "remaining": int | None, "unlimited": bool, "exhausted": bool}
    """
    row = ensure_quota(user_id, engine=engine)
    quota, used = row["quota_tokens"], int(row["used_tokens"] or 0)
    remaining = None if quota is None else max(int(quota) - used, 0)
    return {"quota_tokens": quota, "used_tokens": used, "remaining": remaining, "unlimited": quota is None,
            "exhausted": quota is not None and used >= int(quota)}


def quota_remaining(user_id, engine=None):
    """
    Tokens a user may still use (None = unlimited).

    Inputs:
        user_id (int):          The user id.
        engine (Engine | None): Database engine.

    Returns:
        int | None: Remaining tokens, or None for unlimited.
    """
    return get_quota(user_id, engine=engine)["remaining"]


def set_quota(user_id, quota_tokens, admin_id=None, reset_usage=False, engine=None):
    """
    Set a user's quota (an admin action, written to the audit log).

    Inputs:
        user_id (int):             The user id.
        quota_tokens (int | None): New quota; None = unlimited.
        admin_id (int | None):     The admin making the change.
        reset_usage (bool):        Also set used tokens back to 0 (a new period).
        engine (Engine | None):    Database engine.

    Returns:
        dict: The new quota (see get_quota).
    """
    if quota_tokens is not None:
        _int(quota_tokens, "quota_tokens")
    ensure_quota(user_id, engine=engine)

    def work(connection):
        """
        Update the quota row and write the audit entry.

        Inputs:
            connection: The open transaction.

        Returns:
            None.
        """
        values = {"quota_tokens": quota_tokens, "updated_by": admin_id, "updated_at": _now()}
        if reset_usage:
            values.update(used_tokens=0, period_start=_now())
        connection.execute(token_quotas.update().where(token_quotas.c.user_id == user_id).values(**values))
        connection.execute(audit_log.insert().values(actor_id=admin_id, action="set_quota", target=f"user:{user_id}",
                                                     details={"quota_tokens": quota_tokens, "reset_usage": reset_usage},
                                                     at=_now()))

    _run(engine, work)
    return get_quota(user_id, engine=engine)


def grant_tokens(user_id, tokens, admin_id=None, engine=None):
    """
    Add tokens to a user's quota (unlimited quotas stay unlimited).

    Inputs:
        user_id (int):          The user id.
        tokens (int):           Tokens to add (> 0).
        admin_id (int | None):  The admin granting them.
        engine (Engine | None): Database engine.

    Returns:
        dict: The new quota (see get_quota).
    """
    _int(tokens, "tokens", 1)
    ensure_quota(user_id, engine=engine)

    def work(connection):
        """
        Raise the quota and write the audit entry.

        Inputs:
            connection: The open transaction.

        Returns:
            None.
        """
        connection.execute(token_quotas.update().where(
            (token_quotas.c.user_id == user_id) & token_quotas.c.quota_tokens.isnot(None))
            .values(quota_tokens=token_quotas.c.quota_tokens + tokens, updated_by=admin_id, updated_at=_now()))
        connection.execute(audit_log.insert().values(actor_id=admin_id, action="grant_tokens", target=f"user:{user_id}",
                                                     details={"tokens": tokens}, at=_now()))

    _run(engine, work)
    return get_quota(user_id, engine=engine)


def estimate_cost(model, input_tokens, output_tokens, provider="openai"):
    """
    Estimate the cost of one AI call in US dollars (local models cost nothing).

    Inputs:
        model (str):         Model name.
        input_tokens (int):  Prompt tokens.
        output_tokens (int): Completion tokens.
        provider (str):      "openai", "ollama", ...

    Returns:
        float | None: Dollars, 0.0 for local models, or None when the price is unknown.
    """
    if provider in ("ollama", "local"):
        return 0.0
    try:                                       # official prices of all catalogue models (toolbox/model_catalog.py)
        from toolbox import model_catalog
        known = model_catalog.estimate_cost(model, input_tokens, output_tokens, provider)
        if known is not None:
            return known
    except Exception:
        pass
    prices = MODEL_PRICES.get(model) or next((p for name, p in MODEL_PRICES.items() if str(model).startswith(name)),
                                             None)
    if not prices:
        return None
    return round(input_tokens / 1e6 * prices[0] + output_tokens / 1e6 * prices[1], 8)


def record_usage(user_id, provider, model, input_tokens, output_tokens, total_tokens=None, purpose="chat",
                 conversation_id=None, message_id=None, latency_ms=None, engine=None):
    """
    Record one AI call's token usage AND deduct it from the user's quota, in one transaction.

    Inputs:
        user_id (int):                 The user id.
        provider (str):                "openai", "ollama", ...
        model (str):                   Model name.
        input_tokens (int):            Prompt (input) tokens.
        output_tokens (int):           Completion (output) tokens.
        total_tokens (int | None):     Total; None = input + output.
        purpose (str):                 "chat", "tool_learning", "summary", "welcome", ...
        conversation_id (int | None):  The conversation, when known.
        message_id (int | None):       The message, when known.
        latency_ms (int | None):       How long the call took.
        engine (Engine | None):        Database engine.

    Returns:
        dict: {"usage_id": int, "total_tokens": int, "cost_estimate": float | None,
               "remaining": int | None (after deduction; None = unlimited)}

    Raises:
        ToolboxError: If the token counts are invalid.
    """
    input_tokens, output_tokens = _int(int(input_tokens or 0), "input_tokens"), _int(int(output_tokens or 0),
                                                                                     "output_tokens")
    total = _int(int(total_tokens if total_tokens is not None else input_tokens + output_tokens), "total_tokens")
    cost = estimate_cost(model, input_tokens, output_tokens, provider)
    ensure_quota(user_id, engine=engine)

    def work(connection):
        """
        Insert the usage row and deduct the quota atomically.

        Inputs:
            connection: The open transaction.

        Returns:
            dict: The result.
        """
        usage_id = connection.execute(token_usage.insert().values(
            user_id=user_id, conversation_id=conversation_id, message_id=message_id, provider=_text(provider, 40),
            model=_text(model, 80), purpose=_text(purpose, 24), input_tokens=input_tokens, output_tokens=output_tokens,
            total_tokens=total, cost_estimate=cost, latency_ms=latency_ms, at=_now())).inserted_primary_key[0]
        connection.execute(token_quotas.update().where(token_quotas.c.user_id == user_id)
                           .values(used_tokens=token_quotas.c.used_tokens + total, updated_at=_now()))
        quota = _row(connection.execute(sa.select(token_quotas).where(token_quotas.c.user_id == user_id)).first())
        remaining = None if quota["quota_tokens"] is None else max(int(quota["quota_tokens"]) -
                                                                  int(quota["used_tokens"]), 0)
        return {"usage_id": usage_id, "total_tokens": total, "cost_estimate": cost, "remaining": remaining}

    return _run(engine, work)


def _usage_filter(query, user_id=None, since=None):
    """
    Apply the optional user and time filters to a usage query.

    Inputs:
        query:                 A SQLAlchemy select on token_usage.
        user_id (int | None):  Only this user.
        since (datetime | None): Only calls at or after this time.

    Returns:
        The filtered query.
    """
    if user_id is not None:
        query = query.where(token_usage.c.user_id == user_id)
    if since is not None:
        query = query.where(token_usage.c.at >= since)
    return query


def usage_summary(user_id=None, since=None, engine=None):
    """
    Totals of token usage (for one user or everyone).

    Inputs:
        user_id (int | None):   Only this user; None = all users.
        since (datetime | None): Only from this time on.
        engine (Engine | None): Database engine.

    Returns:
        dict: {"calls", "input_tokens", "output_tokens", "total_tokens", "cost_estimate"}
    """
    query = _usage_filter(sa.select(
        sa.func.count(token_usage.c.id), sa.func.coalesce(sa.func.sum(token_usage.c.input_tokens), 0),
        sa.func.coalesce(sa.func.sum(token_usage.c.output_tokens), 0),
        sa.func.coalesce(sa.func.sum(token_usage.c.total_tokens), 0),
        sa.func.coalesce(sa.func.sum(token_usage.c.cost_estimate), 0.0)), user_id, since)
    row = _run(engine, lambda c: c.execute(query).first())
    return {"calls": int(row[0]), "input_tokens": int(row[1]), "output_tokens": int(row[2]),
            "total_tokens": int(row[3]), "cost_estimate": round(float(row[4]), 6)}


def usage_by_day(user_id=None, days=30, engine=None):
    """
    Token usage per day (input, output, total) for charts.

    Inputs:
        user_id (int | None):   Only this user; None = all users.
        days (int):             How many days back.
        engine (Engine | None): Database engine.

    Returns:
        list[dict]: [{"day": "YYYY-MM-DD", "input_tokens", "output_tokens", "total_tokens", "calls"}], oldest first.
    """
    since = _now() - timedelta(days=_int(days, "days", 1))
    query = _usage_filter(sa.select(token_usage.c.at, token_usage.c.input_tokens, token_usage.c.output_tokens,
                                    token_usage.c.total_tokens), user_id, since)
    rows = _run(engine, lambda c: c.execute(query).all())
    by_day = {}
    for at, tokens_in, tokens_out, total in rows:
        day = _aware(at).date().isoformat()
        entry = by_day.setdefault(day, {"day": day, "input_tokens": 0, "output_tokens": 0, "total_tokens": 0,
                                        "calls": 0})
        entry["input_tokens"] += tokens_in
        entry["output_tokens"] += tokens_out
        entry["total_tokens"] += total
        entry["calls"] += 1
    return [by_day[day] for day in sorted(by_day)]


def usage_by_model(user_id=None, since=None, engine=None):
    """
    Token usage per provider and model.

    Inputs:
        user_id (int | None):   Only this user; None = all users.
        since (datetime | None): Only from this time on.
        engine (Engine | None): Database engine.

    Returns:
        list[dict]: [{"provider", "model", "calls", "input_tokens", "output_tokens", "total_tokens",
                      "cost_estimate"}], biggest first.
    """
    query = _usage_filter(sa.select(
        token_usage.c.provider, token_usage.c.model, sa.func.count(token_usage.c.id).label("calls"),
        sa.func.sum(token_usage.c.input_tokens).label("input_tokens"),
        sa.func.sum(token_usage.c.output_tokens).label("output_tokens"),
        sa.func.sum(token_usage.c.total_tokens).label("total_tokens"),
        sa.func.coalesce(sa.func.sum(token_usage.c.cost_estimate), 0.0).label("cost_estimate"))
        .group_by(token_usage.c.provider, token_usage.c.model), user_id, since)
    rows = _run(engine, lambda c: _rows(c.execute(query)))
    return sorted(rows, key=lambda row: -int(row["total_tokens"] or 0))


def usage_by_user(since=None, limit=50, engine=None):
    """
    Token usage per user (for admins), biggest first, with each user's quota.

    Inputs:
        since (datetime | None): Only from this time on.
        limit (int):            Most users.
        engine (Engine | None): Database engine.

    Returns:
        list[dict]: [{"user_id", "email", "calls", "input_tokens", "output_tokens", "total_tokens",
                      "cost_estimate", "quota_tokens", "used_tokens"}]
    """
    query = _usage_filter(sa.select(
        token_usage.c.user_id, users.c.email, sa.func.count(token_usage.c.id).label("calls"),
        sa.func.sum(token_usage.c.input_tokens).label("input_tokens"),
        sa.func.sum(token_usage.c.output_tokens).label("output_tokens"),
        sa.func.sum(token_usage.c.total_tokens).label("total_tokens"),
        sa.func.coalesce(sa.func.sum(token_usage.c.cost_estimate), 0.0).label("cost_estimate"),
        token_quotas.c.quota_tokens, token_quotas.c.used_tokens)
        .select_from(token_usage.join(users, users.c.id == token_usage.c.user_id)
                     .outerjoin(token_quotas, token_quotas.c.user_id == token_usage.c.user_id))
        .group_by(token_usage.c.user_id, users.c.email, token_quotas.c.quota_tokens, token_quotas.c.used_tokens),
        None, since).order_by(sa.desc("total_tokens")).limit(_int(limit, "limit", 1))
    return _run(engine, lambda c: _rows(c.execute(query)))


# ---------------------------------------------------------------------------
# Renewal requests
# ---------------------------------------------------------------------------
def create_renewal_request(user_id, requested_tokens, reason="", engine=None):
    """
    A user asks for more tokens (one pending request at a time).

    Inputs:
        user_id (int):          The user id.
        requested_tokens (int): How many tokens (1 - 10,000,000).
        reason (str):           Why (optional, max 1000 characters).
        engine (Engine | None): Database engine.

    Returns:
        dict: The request row.

    Raises:
        ToolboxError: If the amount is invalid or a request is already pending.
    """
    requested_tokens = _int(requested_tokens, "requested_tokens", 1)
    if requested_tokens > 10_000_000:
        raise ToolboxError("Please request at most 10,000,000 tokens at a time.")

    def work(connection):
        """
        Insert the request unless one is pending.

        Inputs:
            connection: The open transaction.

        Returns:
            dict: The new row.
        """
        pending = connection.execute(sa.select(renewal_requests.c.id).where(
            (renewal_requests.c.user_id == user_id) & (renewal_requests.c.status == "pending"))).first()
        if pending:
            raise ToolboxError("You already have a pending request. An admin will review it soon.")
        request_id = connection.execute(renewal_requests.insert().values(
            user_id=user_id, requested_tokens=requested_tokens, reason=_text(reason, 1000), status="pending",
            created_at=_now())).inserted_primary_key[0]
        return _row(connection.execute(sa.select(renewal_requests).where(renewal_requests.c.id == request_id)).first())

    return _run(engine, work)


def list_renewal_requests(status=None, user_id=None, limit=200, engine=None):
    """
    List renewal requests with the requester's email, newest first.

    Inputs:
        status (str | None):    "pending", "approved", "rejected" or None for all.
        user_id (int | None):   Only this user's requests.
        limit (int):            Most rows.
        engine (Engine | None): Database engine.

    Returns:
        list[dict]: Request rows plus "email".
    """
    query = (sa.select(renewal_requests, users.c.email)
             .select_from(renewal_requests.join(users, users.c.id == renewal_requests.c.user_id))
             .order_by(renewal_requests.c.id.desc()).limit(_int(limit, "limit", 1)))
    if status:
        query = query.where(renewal_requests.c.status == status)
    if user_id is not None:
        query = query.where(renewal_requests.c.user_id == user_id)
    return _run(engine, lambda c: _rows(c.execute(query)))


def decide_renewal_request(request_id, approve, admin_id, granted_tokens=None, note="", reset_usage=False,
                           engine=None):
    """
    An admin approves (granting tokens) or rejects a pending renewal request.

    Inputs:
        request_id (int):             The request id.
        approve (bool):               True = approve, False = reject.
        admin_id (int):               The deciding admin.
        granted_tokens (int | None):  Tokens to grant when approving (None = the amount requested).
        note (str):                   Message for the user.
        reset_usage (bool):           When approving, also reset used tokens to 0 instead of adding.
        engine (Engine | None):       Database engine.

    Returns:
        dict: The updated request row.

    Raises:
        ToolboxError: If the request does not exist or is not pending.
    """
    def work(connection):
        """
        Update the request, adjust the quota and write the audit entry.

        Inputs:
            connection: The open transaction.

        Returns:
            dict: The updated row.
        """
        request = _row(connection.execute(sa.select(renewal_requests).where(renewal_requests.c.id == request_id)
                                          .with_for_update()).first())
        if not request:
            raise ToolboxError("No such request.")
        if request["status"] != "pending":
            raise ToolboxError(f"This request was already {request['status']}.")
        granted = None
        if approve:
            granted = _int(granted_tokens if granted_tokens is not None else int(request["requested_tokens"]),
                           "granted_tokens", 1)
            quota = _row(connection.execute(sa.select(token_quotas).where(
                token_quotas.c.user_id == request["user_id"])).first())
            if quota is None:
                now = _now()
                connection.execute(token_quotas.insert().values(user_id=request["user_id"], quota_tokens=granted,
                                                                used_tokens=0, period_start=now, updated_at=now))
            elif quota["quota_tokens"] is not None:
                values = {"updated_by": admin_id, "updated_at": _now()}
                if reset_usage:
                    values.update(quota_tokens=granted, used_tokens=0, period_start=_now())
                else:
                    values.update(quota_tokens=int(quota["quota_tokens"]) + granted)
                connection.execute(token_quotas.update().where(token_quotas.c.user_id == request["user_id"])
                                   .values(**values))
        connection.execute(renewal_requests.update().where(renewal_requests.c.id == request_id).values(
            status="approved" if approve else "rejected", decided_by=admin_id, decided_at=_now(),
            admin_note=_text(note, 1000), granted_tokens=granted))
        connection.execute(audit_log.insert().values(
            actor_id=admin_id, action="approve_renewal" if approve else "reject_renewal",
            target=f"request:{request_id}", details={"user_id": request["user_id"], "granted_tokens": granted,
                                                     "reset_usage": reset_usage}, at=_now()))
        return _row(connection.execute(sa.select(renewal_requests).where(renewal_requests.c.id == request_id)).first())

    return _run(engine, work)


# ---------------------------------------------------------------------------
# Conversations, messages, tool calls
# ---------------------------------------------------------------------------
def create_conversation(user_id, title=None, role_text=None, theme=None, channel="web", engine=None):
    """
    Start a conversation.

    Inputs:
        user_id (int):           The user id.
        title (str | None):      A title (e.g. the first question, shortened).
        role_text (str | None):  The assistant's role.
        theme (str | None):      The avatar/role theme key.
        channel (str):           "web" or "terminal".
        engine (Engine | None):  Database engine.

    Returns:
        dict: The conversation row.
    """
    def work(connection):
        """
        Insert the conversation.

        Inputs:
            connection: The open transaction.

        Returns:
            dict: The row.
        """
        now = _now()
        conversation_id = connection.execute(conversations.insert().values(
            user_id=user_id, title=_text(title, 200), role_text=_text(role_text, 200), theme=_text(theme, 40),
            channel=channel if channel in ("web", "terminal") else "web", created_at=now, updated_at=now)
        ).inserted_primary_key[0]
        return _row(connection.execute(sa.select(conversations).where(conversations.c.id == conversation_id)).first())

    return _run(engine, work)


def get_conversation(conversation_id, user_id=None, engine=None):
    """
    Get one conversation (optionally only if it belongs to a user).

    Inputs:
        conversation_id (int):  The conversation id.
        user_id (int | None):   Require this owner.
        engine (Engine | None): Database engine.

    Returns:
        dict | None: The row, or None.
    """
    query = sa.select(conversations).where(conversations.c.id == conversation_id)
    if user_id is not None:
        query = query.where(conversations.c.user_id == user_id)
    return _run(engine, lambda c: _row(c.execute(query).first()))


def list_conversations(user_id, limit=50, engine=None):
    """
    A user's conversations with message counts and token totals, most recent first.

    Inputs:
        user_id (int):          The user id.
        limit (int):            Most rows.
        engine (Engine | None): Database engine.

    Returns:
        list[dict]: Conversation rows plus "messages" and "total_tokens".
    """
    query = (sa.select(conversations, sa.func.count(messages.c.id).label("messages"),
                       sa.func.coalesce(sa.func.sum(messages.c.total_tokens), 0).label("total_tokens"))
             .select_from(conversations.outerjoin(messages, messages.c.conversation_id == conversations.c.id))
             .where(conversations.c.user_id == user_id).group_by(conversations.c.id)
             .order_by(conversations.c.updated_at.desc()).limit(_int(limit, "limit", 1)))
    return _run(engine, lambda c: _rows(c.execute(query)))


def add_message(conversation_id, sender, content, provider=None, model=None, input_tokens=0, output_tokens=0,
                total_tokens=None, seconds=None, error=False, engine=None):
    """
    Store one message of a conversation (and touch the conversation's updated time).

    Inputs:
        conversation_id (int): The conversation id.
        sender (str):          "user", "assistant" or "command".
        content (str):         The text.
        provider, model (str | None): Who answered (assistant messages).
        input_tokens, output_tokens (int): Tokens used for this answer (summed over its AI calls).
        total_tokens (int | None):         Total; None = input + output.
        seconds (float | None):  How long the answer took.
        error (bool):            Whether it was an error message.
        engine (Engine | None):  Database engine.

    Returns:
        dict: The message row.

    Raises:
        ToolboxError: If the sender is invalid.
    """
    if sender not in ("user", "assistant", "command"):
        raise ToolboxError("sender must be 'user', 'assistant' or 'command'.")
    total = total_tokens if total_tokens is not None else int(input_tokens or 0) + int(output_tokens or 0)

    def work(connection):
        """
        Insert the message and update the conversation time.

        Inputs:
            connection: The open transaction.

        Returns:
            dict: The row.
        """
        now = _now()
        message_id = connection.execute(messages.insert().values(
            conversation_id=conversation_id, sender=sender, content=_text(content) or "", provider=_text(provider, 40),
            model=_text(model, 80), input_tokens=int(input_tokens or 0), output_tokens=int(output_tokens or 0),
            total_tokens=int(total), seconds=seconds, error=bool(error), at=now)).inserted_primary_key[0]
        connection.execute(conversations.update().where(conversations.c.id == conversation_id).values(updated_at=now))
        return _row(connection.execute(sa.select(messages).where(messages.c.id == message_id)).first())

    return _run(engine, work)


def get_messages(conversation_id, engine=None):
    """
    All messages of a conversation, oldest first.

    Inputs:
        conversation_id (int):  The conversation id.
        engine (Engine | None): Database engine.

    Returns:
        list[dict]: Message rows.
    """
    return _run(engine, lambda c: _rows(c.execute(sa.select(messages).where(messages.c.conversation_id ==
                                                                              conversation_id).order_by(messages.c.id))))


def add_tool_call(tool_name, arguments, result_summary, ok, conversation_id=None, message_id=None, duration_ms=None,
                  engine=None):
    """
    Store one tool call (arguments must already have secrets removed).

    Inputs:
        tool_name (str):           The tool.
        arguments (dict):          Its inputs (JSON-friendly).
        result_summary (str):      A short description of the result.
        ok (bool):                 Whether it succeeded.
        conversation_id (int | None), message_id (int | None): Where it happened.
        duration_ms (int | None):  How long it took.
        engine (Engine | None):    Database engine.

    Returns:
        dict: The tool-call row.
    """
    def work(connection):
        """
        Insert the tool call.

        Inputs:
            connection: The open transaction.

        Returns:
            dict: The row.
        """
        call_id = connection.execute(tool_calls.insert().values(
            tool_name=_text(tool_name, 80), arguments=arguments if isinstance(arguments, dict) else {},
            result_summary=_text(result_summary, 1000), ok=bool(ok), conversation_id=conversation_id,
            message_id=message_id, duration_ms=duration_ms, at=_now())).inserted_primary_key[0]
        return _row(connection.execute(sa.select(tool_calls).where(tool_calls.c.id == call_id)).first())

    return _run(engine, work)


def get_tool_calls(conversation_id, engine=None):
    """
    All tool calls of a conversation, oldest first.

    Inputs:
        conversation_id (int):  The conversation id.
        engine (Engine | None): Database engine.

    Returns:
        list[dict]: Tool-call rows.
    """
    return _run(engine, lambda c: _rows(c.execute(sa.select(tool_calls).where(
        tool_calls.c.conversation_id == conversation_id).order_by(tool_calls.c.id))))


def attach_message(conversation_id, message_id, since_id_tool=0, engine=None):
    """
    Link a conversation's recent tool calls and usage rows (made before the answer was stored) to that answer.

    Inputs:
        conversation_id (int):  The conversation id.
        message_id (int):       The assistant message id.
        since_id_tool (int):    Only tool calls with an id above this.
        engine (Engine | None): Database engine.

    Returns:
        dict: {"tool_calls": int, "usage_rows": int} rows linked.
    """
    def work(connection):
        """
        Update the unlinked rows.

        Inputs:
            connection: The open transaction.

        Returns:
            dict: Counts.
        """
        calls = connection.execute(tool_calls.update().where(
            (tool_calls.c.conversation_id == conversation_id) & tool_calls.c.message_id.is_(None)
            & (tool_calls.c.id > since_id_tool)).values(message_id=message_id)).rowcount
        usage = connection.execute(token_usage.update().where(
            (token_usage.c.conversation_id == conversation_id) & token_usage.c.message_id.is_(None))
            .values(message_id=message_id)).rowcount
        return {"tool_calls": calls, "usage_rows": usage}

    return _run(engine, work)


# ---------------------------------------------------------------------------
# Uploaded files, generated items, learned tools, audit
# ---------------------------------------------------------------------------
def add_uploaded_file(user_id, name, kind=None, size_bytes=None, sha256=None, pages=None, sheets=None, slides=None,
                      extracted_text=None, status="active", engine=None):
    """
    Record an uploaded file (metadata and its extracted text).

    Inputs:
        user_id (int):                 The owner.
        name (str):                    File name.
        kind (str | None):             "pdf", "word", "image", ...
        size_bytes (int | None):       Size.
        sha256 (str | None):           Content fingerprint.
        pages, sheets, slides (int | None): Structure counts when known.
        extracted_text (str | None):   The text read from it (shortened to MAX_TEXT).
        status (str):                  "active" or "error".
        engine (Engine | None):        Database engine.

    Returns:
        dict: The file row (without the extracted text).
    """
    def work(connection):
        """
        Insert the file row.

        Inputs:
            connection: The open transaction.

        Returns:
            dict: The row without extracted_text.
        """
        file_id = connection.execute(uploaded_files.insert().values(
            user_id=user_id, name=_text(name, 260), kind=_text(kind, 24), size_bytes=size_bytes, sha256=_text(sha256, 64),
            pages=pages, sheets=sheets, slides=slides, extracted_text=_text(extracted_text),
            status=status if status in ("active", "error") else "active", uploaded_at=_now())).inserted_primary_key[0]
        row = _row(connection.execute(sa.select(uploaded_files).where(uploaded_files.c.id == file_id)).first())
        row.pop("extracted_text", None)
        return row

    return _run(engine, work)


def mark_file_deleted(user_id, name, engine=None):
    """
    Mark a user's active file(s) with this name as deleted.

    Inputs:
        user_id (int):          The owner.
        name (str):             File name.
        engine (Engine | None): Database engine.

    Returns:
        int: Rows updated.
    """
    return _run(engine, lambda c: c.execute(uploaded_files.update().where(
        (uploaded_files.c.user_id == user_id) & (uploaded_files.c.name == name)
        & (uploaded_files.c.status == "active")).values(status="deleted", deleted_at=_now())).rowcount)


def list_uploaded_files(user_id, include_deleted=False, engine=None):
    """
    A user's uploaded files (without extracted text), newest first.

    Inputs:
        user_id (int):           The owner.
        include_deleted (bool):  Also list deleted files.
        engine (Engine | None):  Database engine.

    Returns:
        list[dict]: File rows.
    """
    columns = [column for column in uploaded_files.c if column.name != "extracted_text"]
    query = sa.select(*columns).where(uploaded_files.c.user_id == user_id).order_by(uploaded_files.c.id.desc())
    if not include_deleted:
        query = query.where(uploaded_files.c.status != "deleted")
    return _run(engine, lambda c: _rows(c.execute(query)))


def add_generated_item(user_id, kind, length=None, strength=None, entropy_bits=None, details=None,
                       conversation_id=None, engine=None):
    """
    Record that something was generated (a password, PIN, passcode, QR code ...) - NEVER the value itself.

    Inputs:
        user_id (int):                 The user.
        kind (str):                    What was generated, e.g. "password", "pin", "qr".
        length (int | None):           Its length.
        strength (str | None):         Its strength label.
        entropy_bits (float | None):   Its entropy.
        details (dict | None):         Other NON-secret facts (charset, count, group size ...).
        conversation_id (int | None):  The conversation.
        engine (Engine | None):        Database engine.

    Returns:
        dict: The row.
    """
    safe_details = {key: value for key, value in (details or {}).items()
                    if key not in ("password", "passwords", "pin", "pins", "passcode", "passcodes", "passphrase",
                                   "text", "terminal", "value", "secret")}

    def work(connection):
        """
        Insert the row.

        Inputs:
            connection: The open transaction.

        Returns:
            dict: The row.
        """
        item_id = connection.execute(generated_items.insert().values(
            user_id=user_id, conversation_id=conversation_id, kind=_text(kind, 40), length=length,
            strength=_text(strength, 24), entropy_bits=entropy_bits, details=safe_details, at=_now())
        ).inserted_primary_key[0]
        return _row(connection.execute(sa.select(generated_items).where(generated_items.c.id == item_id)).first())

    return _run(engine, work)


def list_generated_items(user_id, limit=100, engine=None):
    """
    A user's generated items (metadata only), newest first.

    Inputs:
        user_id (int):          The user.
        limit (int):            Most rows.
        engine (Engine | None): Database engine.

    Returns:
        list[dict]: Rows.
    """
    return _run(engine, lambda c: _rows(c.execute(sa.select(generated_items).where(
        generated_items.c.user_id == user_id).order_by(generated_items.c.id.desc()).limit(_int(limit, "limit", 1)))))


def upsert_learned_tool(name, description=None, file_sha256=None, created_by=None, approved_by=None, enabled=True,
                        uses=None, engine=None):
    """
    Create or update the database copy of a learned tool's registry entry.

    Inputs:
        name (str):                 Tool name.
        description (str | None):   What it does.
        file_sha256 (str | None):   Fingerprint of its file.
        created_by, approved_by (int | None): Users involved.
        enabled (bool):             Whether it is enabled.
        uses (int | None):          Use count (None = keep).
        engine (Engine | None):     Database engine.

    Returns:
        dict: The row.
    """
    def work(connection):
        """
        Insert or update the row.

        Inputs:
            connection: The open transaction.

        Returns:
            dict: The row.
        """
        now = _now()
        existing = connection.execute(sa.select(learned_tools.c.name).where(learned_tools.c.name == name)).first()
        values = {"description": _text(description, 400), "file_sha256": _text(file_sha256, 64), "enabled": bool(enabled),
                  "updated_at": now}
        if uses is not None:
            values["uses"] = int(uses)
        if existing:
            if approved_by is not None:
                values["approved_by"] = approved_by
            connection.execute(learned_tools.update().where(learned_tools.c.name == name).values(**values))
        else:
            connection.execute(learned_tools.insert().values(name=_text(name, 60), created_by=created_by,
                                                             approved_by=approved_by, uses=int(uses or 0),
                                                             created_at=now, **{k: v for k, v in values.items()
                                                                                if k != "uses"}))
        return _row(connection.execute(sa.select(learned_tools).where(learned_tools.c.name == name)).first())

    return _run(engine, work)


def list_learned_tools(engine=None):
    """
    The learned tools recorded in the database.

    Inputs:
        engine (Engine | None): Database engine.

    Returns:
        list[dict]: Rows, by name.
    """
    return _run(engine, lambda c: _rows(c.execute(sa.select(learned_tools).order_by(learned_tools.c.name))))


# ---------------------------------------------------------------------------
# App settings (admin choices kept in the database, e.g. the default AI model)
# ---------------------------------------------------------------------------
def get_setting(key, default=None, engine=None):
    """
    Read one app setting.

    Inputs:
        key (str):              The setting name, e.g. "default_openai_model".
        default (any):          Value when it is not set.
        engine (Engine | None): Database engine.

    Returns:
        any: The stored value (JSON data) or the default.
    """
    row = _run(engine, lambda c: c.execute(sa.select(app_settings.c.value).where(app_settings.c.key == key)).first())
    return default if row is None or row[0] is None else row[0]


def all_settings(engine=None):
    """
    All app settings.

    Inputs:
        engine (Engine | None): Database engine.

    Returns:
        dict: key -> value.
    """
    return _run(engine, lambda c: {row[0]: row[1] for row in c.execute(sa.select(app_settings.c.key,
                                                                                   app_settings.c.value))})


def set_setting(key, value, admin_id=None, engine=None):
    """
    Store one app setting (an admin action, written to the audit log). None removes it.

    Inputs:
        key (str):               The setting name (letters, digits and _ only, max 60).
        value (any):             JSON-friendly value, or None to remove the setting.
        admin_id (int | None):   Who changed it.
        engine (Engine | None):  Database engine.

    Returns:
        any: The stored value (None when removed).

    Raises:
        ToolboxError: If the key is invalid or the value cannot be stored as JSON.
    """
    if not isinstance(key, str) or not re.fullmatch(r"[a-z0-9_]{1,60}", key):
        raise ToolboxError("Setting names use lower-case letters, digits and _ only.")
    try:
        json.dumps(value)
    except (TypeError, ValueError):
        raise ToolboxError(f"The setting '{key}' must be simple data (text, numbers, lists).") from None

    def work(connection):
        """
        Replace the setting and write the audit entry.

        Inputs:
            connection: The open transaction.

        Returns:
            any: The stored value.
        """
        connection.execute(app_settings.delete().where(app_settings.c.key == key))
        if value is not None:
            connection.execute(app_settings.insert().values(key=key, value=value, updated_by=admin_id, updated_at=_now()))
        connection.execute(audit_log.insert().values(actor_id=admin_id, action="change_setting", target=key,
                                                     details={"value": value}, at=_now()))
        return value

    return _run(engine, work)


def audit(actor_id, action, target=None, details=None, engine=None):
    """
    Write an audit-log entry (admin actions, account changes).

    Inputs:
        actor_id (int | None):  Who did it.
        action (str):           What, e.g. "suspend_user".
        target (str | None):    On what, e.g. "user:12".
        details (dict | None):  Extra JSON-friendly facts.
        engine (Engine | None): Database engine.

    Returns:
        None.
    """
    _run(engine, lambda c: c.execute(audit_log.insert().values(actor_id=actor_id, action=_text(action, 60),
                                                               target=_text(target, 260), details=details or {},
                                                               at=_now())))


def list_audit(limit=200, engine=None):
    """
    The most recent audit-log entries, with the actor's email.

    Inputs:
        limit (int):            Most rows.
        engine (Engine | None): Database engine.

    Returns:
        list[dict]: Rows plus "actor_email".
    """
    query = (sa.select(audit_log, users.c.email.label("actor_email"))
             .select_from(audit_log.outerjoin(users, users.c.id == audit_log.c.actor_id))
             .order_by(audit_log.c.id.desc()).limit(_int(limit, "limit", 1)))
    return _run(engine, lambda c: _rows(c.execute(query)))


# ---------------------------------------------------------------------------
# Languages (schema 3): translations and literature questions
# ---------------------------------------------------------------------------
MAX_STORED_TEXT = 20000


def record_translation(user_id, channel, source, targets, engines, characters, tokens=0, seconds=None, ok=True,
                       source_text=None, result_text=None, engine=None):
    """
    Record one translation (who, which languages, which engine, how big; the texts are stored like chat messages).

    Inputs:
        user_id (int):          The user.
        channel (str):          "web", "terminal" or "chat".
        source (str | None):    The source language key.
        targets (list[str]):    Target language keys / names.
        engines (list[str]):    Engine labels used.
        characters (int):       Length of the source text.
        tokens (int):           Tokens used.
        seconds (float | None): Time taken.
        ok (bool):              Whether every part was translated.
        source_text (str | None): The original text.
        result_text (str | None): The translations, formatted.
        engine (Engine | None): Database engine.

    Returns:
        int: The new row's id.
    """
    values = {"user_id": _int(user_id, "user_id", 1), "channel": _text(channel, 16) or "web",
              "source": _text(source, 40) or None, "targets": [str(t)[:40] for t in (targets or [])][:40],
              "engines": [str(e)[:120] for e in (engines or [])][:10], "characters": _int(characters, "characters"),
              "tokens": _int(tokens or 0, "tokens"), "seconds": float(seconds) if seconds is not None else None,
              "ok": bool(ok), "source_text": _text(source_text, MAX_STORED_TEXT) if source_text else None,
              "result_text": _text(result_text, MAX_STORED_TEXT) if result_text else None, "at": _now()}
    return _run(engine, lambda c: c.execute(translations.insert().values(**values)).inserted_primary_key[0])


def list_translations(user_id=None, limit=50, engine=None):
    """
    Recent translations (newest first).

    Inputs:
        user_id (int | None):   Only this user's (None = everyone's, for admins).
        limit (int):            Most rows.
        engine (Engine | None): Database engine.

    Returns:
        list[dict]: Rows plus "email".
    """
    query = (sa.select(translations, users.c.email).select_from(translations.join(users, users.c.id == translations.c.user_id))
             .order_by(translations.c.id.desc()).limit(_int(limit, "limit", 1)))
    if user_id is not None:
        query = query.where(translations.c.user_id == user_id)
    return _run(engine, lambda c: _rows(c.execute(query)))


def translation_stats(since=None, engine=None):
    """
    Translations by language pair and engine (for the admin page).

    Inputs:
        since (datetime | None): Only translations after this time.
        engine (Engine | None):  Database engine.

    Returns:
        list[dict]: {"source", "target", "engine", "count", "characters", "tokens"}, most used first.
    """
    query = sa.select(translations.c.source, translations.c.targets, translations.c.engines,
                      translations.c.characters, translations.c.tokens)
    if since is not None:
        query = query.where(translations.c.at >= since)
    rows = _run(engine, lambda c: _rows(c.execute(query)))
    totals = {}
    for row in rows:
        targets = row["targets"] or []
        engine_name = ", ".join(row["engines"] or []) or "?"
        for target in targets:
            key = (row["source"] or "?", target, engine_name)
            entry = totals.setdefault(key, {"source": key[0], "target": key[1], "engine": key[2], "count": 0,
                                            "characters": 0, "tokens": 0})
            entry["count"] += 1
            entry["characters"] += row["characters"] or 0
            entry["tokens"] += (row["tokens"] or 0) // max(1, len(targets))
    return sorted(totals.values(), key=lambda e: (-e["count"], e["source"], e["target"]))


def record_literature_query(user_id, work_id, question, answer=None, citations=None, provider=None, engine=None):
    """
    Record one "Ask the Rishi about this work" question.

    Inputs:
        user_id (int):            The user.
        work_id (str):            The catalogue work id.
        question (str):           The question.
        answer (str | None):      The answer.
        citations (list | None):  The passages cited.
        provider (str | None):    The AI that answered.
        engine (Engine | None):   Database engine.

    Returns:
        int: The new row's id.
    """
    values = {"user_id": _int(user_id, "user_id", 1), "work_id": _text(str(work_id or "").strip(), 80),
              "question": _text(str(question or "").strip(), 2000), "answer": _text(answer, MAX_STORED_TEXT) if answer else None,
              "citations": [str(c)[:200] for c in (citations or [])][:20], "provider": _text(provider, 120) or None,
              "at": _now()}
    if not values["work_id"] or not values["question"]:
        raise ToolboxError("A literature question needs a work and a question.")
    return _run(engine, lambda c: c.execute(literature_queries.insert().values(**values)).inserted_primary_key[0])


def list_literature_queries(limit=50, engine=None):
    """
    Recent literature questions (newest first), with the asker's email.

    Inputs:
        limit (int):            Most rows.
        engine (Engine | None): Database engine.

    Returns:
        list[dict]: Rows plus "email".
    """
    query = (sa.select(literature_queries, users.c.email)
             .select_from(literature_queries.join(users, users.c.id == literature_queries.c.user_id))
             .order_by(literature_queries.c.id.desc()).limit(_int(limit, "limit", 1)))
    return _run(engine, lambda c: _rows(c.execute(query)))


# ---------------------------------------------------------------------------
# Rules-first translation: the answer cache and approved translations (schema 4)
# ---------------------------------------------------------------------------
def _digest(text):
    """
    A short fixed-length key for a long text.

    Inputs:
        text (str): Any text.

    Returns:
        str: The SHA-256 hex digest.
    """
    import hashlib
    return hashlib.sha256(str(text or "").encode("utf-8")).hexdigest()


def get_cached_translation(cache_key, engine=None):
    """
    A translation answered before for exactly the same request (and count the hit).

    Inputs:
        cache_key (str):        The request's key (see toolbox/anuvada/cache.py).
        engine (Engine | None): Database engine.

    Returns:
        dict | None: {"translation", "notes", "engine", "at"} or None.
    """
    key = _text(cache_key, 64)

    def work(connection):
        """Read and count. Inputs: connection. Returns: dict | None."""
        row = connection.execute(sa.select(translation_cache).where(translation_cache.c.cache_key == key)).first()
        if row is None:
            return None
        connection.execute(translation_cache.update().where(translation_cache.c.id == row.id)
                           .values(hits=(row.hits or 0) + 1))
        return {"translation": row.translation, "notes": row.notes or "", "engine": row.engine or "", "at": row.at}
    return _run(engine, work)


def put_cached_translation(cache_key, source, target, engine_label, translation, notes="", engine=None):
    """
    Keep an answer so the same request gives the same translation next time (the first answer wins).

    Inputs:
        cache_key (str):          The request's key.
        source (str | None):      Source language key.
        target (str | None):      Target language key or name.
        engine_label (str):       Who answered (e.g. "OpenAI gpt-6-luna").
        translation (str):        The translation.
        notes (str):              The AI's notes.
        engine (Engine | None):   Database engine.

    Returns:
        bool: True when stored, False when an answer was already kept.
    """
    values = {"cache_key": _text(cache_key, 64), "source": _text(source, 40) or None, "target": _text(target, 60) or None,
              "engine": _text(engine_label, 120) or None, "translation": _text(translation, MAX_STORED_TEXT),
              "notes": _text(notes, 2000) or None, "hits": 0, "at": _now()}

    def work(connection):
        """Insert unless present. Inputs: connection. Returns: bool."""
        exists = connection.execute(sa.select(translation_cache.c.id)
                                    .where(translation_cache.c.cache_key == values["cache_key"])).first()
        if exists:
            return False
        connection.execute(translation_cache.insert().values(**values))
        return True
    try:
        return _run(engine, work)
    except ToolboxError:                                # two threads stored the same answer at once: fine
        return False


def clear_translation_cache(engine=None):
    """
    Forget every kept answer (Admin, or after changing the AI model on purpose).

    Inputs:
        engine (Engine | None): Database engine.

    Returns:
        int: How many answers were removed.
    """
    return _run(engine, lambda c: c.execute(translation_cache.delete()).rowcount or 0)


def translation_cache_stats(engine=None):
    """
    How many answers are kept and how often they were used again.

    Inputs:
        engine (Engine | None): Database engine.

    Returns:
        dict: {"answers": int, "hits": int}.
    """
    def work(connection):
        """Count. Inputs: connection. Returns: dict."""
        row = connection.execute(sa.select(sa.func.count(translation_cache.c.id),
                                           sa.func.coalesce(sa.func.sum(translation_cache.c.hits), 0))).first()
        return {"answers": int(row[0] or 0), "hits": int(row[1] or 0)}
    return _run(engine, work)


def save_translation_memory(user_id, source, target, match_key, source_text, target_text, engine=None):
    """
    Store (or replace) an approved translation for a text and language pair.

    Inputs:
        user_id (int | None):   Who approved it.
        source (str):           Source language key.
        target (str):           Target language key.
        match_key (str):        normalise.match_key() of the source text.
        source_text (str):      The original text.
        target_text (str):      The approved translation.
        engine (Engine | None): Database engine.

    Returns:
        dict: {"id", "source", "target"}.

    Raises:
        ToolboxError: For empty texts or a missing language.
    """
    if not str(source_text or "").strip() or not str(target_text or "").strip() or not match_key:
        raise ToolboxError("An approved translation needs the original text and its translation.")
    if not source or not target:
        raise ToolboxError("An approved translation needs both languages.")
    values = {"user_id": int(user_id) if user_id else None, "source": _text(source, 40), "target": _text(target, 40),
              "match_key": _digest(match_key), "source_text": _text(source_text, MAX_STORED_TEXT),
              "target_text": _text(target_text, MAX_STORED_TEXT), "at": _now()}

    def work(connection):
        """Replace any earlier approval of the same text and pair. Inputs: connection. Returns: dict."""
        connection.execute(translation_memory.delete().where(
            (translation_memory.c.source == values["source"]) & (translation_memory.c.target == values["target"])
            & (translation_memory.c.match_key == values["match_key"])))
        new_id = connection.execute(translation_memory.insert().values(**values)).inserted_primary_key[0]
        return {"id": new_id, "source": values["source"], "target": values["target"]}
    return _run(engine, work)


def find_translation_memory(source, target, match_key, engine=None):
    """
    The approved translation of a text for a language pair.

    Inputs:
        source (str):           Source language key.
        target (str):           Target language key.
        match_key (str):        normalise.match_key() of the text.
        engine (Engine | None): Database engine.

    Returns:
        dict | None: The row, or None.
    """
    query = sa.select(translation_memory).where(
        (translation_memory.c.source == str(source)) & (translation_memory.c.target == str(target))
        & (translation_memory.c.match_key == _digest(match_key)))
    return _run(engine, lambda c: _row(c.execute(query).first()))


def list_translation_memory(limit=100, engine=None):
    """
    Approved translations, newest first.

    Inputs:
        limit (int):            Most rows.
        engine (Engine | None): Database engine.

    Returns:
        list[dict]: Rows.
    """
    query = sa.select(translation_memory).order_by(translation_memory.c.id.desc()).limit(_int(limit, "limit", 1))
    return _run(engine, lambda c: _rows(c.execute(query)))



# ---------------------------------------------------------------------------
# Every answer on every page (schema 5)
# ---------------------------------------------------------------------------
PAGES = ("chat", "anuvada", "calculator", "password", "dice", "clock")
LAYERS = ("rules", "cache", "saved", "openai", "ollama", "server", "indictrans", "ai", "tool", "command", "error")


def record_page_result(user_id, page, input_text, output_text, layer="rules", provider=None, model=None,
                       latency_ms=None, ai_latency_ms=None, input_tokens=0, output_tokens=0, total_tokens=None,
                       ok=True, conversation_id=None, item=0, details=None, engine=None):
    """
    Record one answer given on a page of the web app (or in the terminal chat).

    Inputs:
        user_id (int):                The user.
        page (str):                   One of PAGES ("chat", "anuvada", "calculator", "password", "dice", "clock").
        input_text (str):             What the visitor asked or typed (a generated secret is never passed here).
        output_text (str):            The answer as shown (cut to MAX_STORED_TEXT).
        layer (str):                  Who answered, one of LAYERS (unknown names are stored as "ai").
        provider (str | None):        The AI provider ("openai", "ollama") when an AI answered.
        model (str | None):           The model.
        latency_ms (int | None):      How long the whole answer took.
        ai_latency_ms (int | None):   How long the AI calls took (0 or None for rules).
        input_tokens (int):           Prompt tokens.
        output_tokens (int):          Completion tokens.
        total_tokens (int | None):    Total (None = input + output).
        ok (bool):                    False for an answer that failed.
        conversation_id (int | None): The chat conversation, when there is one.
        item (int):                   The question's number in a batch (0 = a single question).
        details (dict | None):        Small extra facts (subject, languages, calculator name ...).
        engine (Engine | None):       Database engine.

    Returns:
        int: The new row's id.

    Raises:
        ToolboxError: For an unknown page, a missing user or negative numbers.
    """
    if page not in PAGES:
        raise ToolboxError(f"Unknown page '{page}'. Use one of: {', '.join(PAGES)}.")
    input_tokens = _int(int(input_tokens or 0), "input_tokens")
    output_tokens = _int(int(output_tokens or 0), "output_tokens")
    total = _int(int(total_tokens if total_tokens is not None else input_tokens + output_tokens), "total_tokens")
    try:
        extra = json.loads(json.dumps(details, default=str)) if details else None
    except (TypeError, ValueError):                    # odd details are kept as text
        extra = {"details": str(details)[:2000]}
    values = {"user_id": _int(user_id, "user_id", 1), "page": page,
              "conversation_id": conversation_id, "item": _int(int(item or 0), "item"),
              "input_text": _text(input_text, MAX_STORED_TEXT) or "", "output_text": _text(output_text, MAX_STORED_TEXT) or "",
              "details": extra, "layer": layer if layer in LAYERS else "ai", "provider": _text(provider, 40) or None,
              "model": _text(model, 80) or None,
              "latency_ms": _int(int(latency_ms), "latency_ms") if latency_ms is not None else None,
              "ai_latency_ms": _int(int(ai_latency_ms), "ai_latency_ms") if ai_latency_ms is not None else None,
              "input_tokens": input_tokens, "output_tokens": output_tokens, "total_tokens": total, "ok": bool(ok),
              "at": _now()}
    return _run(engine, lambda c: c.execute(page_results.insert().values(**values)).inserted_primary_key[0])


def list_page_results(user_id=None, page=None, limit=100, engine=None):
    """
    Recent answers, newest first.

    Inputs:
        user_id (int | None):   Only this user's (None = everyone's, for admins).
        page (str | None):      Only this page (None = all pages).
        limit (int):            Most rows.
        engine (Engine | None): Database engine.

    Returns:
        list[dict]: Rows (every column of page_results).
    """
    query = sa.select(page_results)
    if user_id is not None:
        query = query.where(page_results.c.user_id == _int(user_id, "user_id", 1))
    if page:
        query = query.where(page_results.c.page == str(page))
    query = query.order_by(page_results.c.id.desc()).limit(_int(limit, "limit", 1))
    return _run(engine, lambda c: _rows(c.execute(query)))


def page_results_summary(user_id=None, since=None, engine=None):
    """
    Answers per page and per layer: how many, how fast, how many tokens.

    Inputs:
        user_id (int | None):        Only this user's (None = everyone's).
        since (datetime | None):     Only answers from this time on.
        engine (Engine | None):      Database engine.

    Returns:
        list[dict]: {"page", "layer", "answers", "failed", "avg_latency_ms", "input_tokens", "output_tokens",
                     "total_tokens"}, sorted by page then layer.
    """
    query = sa.select(page_results.c.page, page_results.c.layer, sa.func.count().label("answers"),
                      sa.func.sum(sa.case((page_results.c.ok.is_(False), 1), else_=0)).label("failed"),
                      sa.func.avg(page_results.c.latency_ms).label("avg_latency_ms"),
                      sa.func.sum(page_results.c.input_tokens).label("input_tokens"),
                      sa.func.sum(page_results.c.output_tokens).label("output_tokens"),
                      sa.func.sum(page_results.c.total_tokens).label("total_tokens"))
    if user_id is not None:
        query = query.where(page_results.c.user_id == _int(user_id, "user_id", 1))
    if since is not None:
        query = query.where(page_results.c.at >= since)
    query = query.group_by(page_results.c.page, page_results.c.layer).order_by(page_results.c.page,
                                                                                page_results.c.layer)

    def work(connection):
        """
        Run the summary and tidy the numbers.

        Inputs:
            connection: The open transaction.

        Returns:
            list[dict]: The rows.
        """
        out = []
        for row in connection.execute(query):
            data = dict(row._mapping)
            average = data["avg_latency_ms"]
            data["avg_latency_ms"] = int(round(float(average))) if average is not None else None
            for key in ("answers", "failed", "input_tokens", "output_tokens", "total_tokens"):
                data[key] = int(data[key] or 0)
            out.append(data)
        return out

    return _run(engine, work)
