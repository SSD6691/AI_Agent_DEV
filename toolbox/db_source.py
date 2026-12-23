"""
toolbox/db_source.py

Reads data from a database table, so questions (Calculator), requests (अनुवाद) or a data file (Chat) can come
from PostgreSQL, MySQL / MariaDB, SQL Server, Oracle, Snowflake or an uploaded SQLite file - not only from typing,
pasting or uploading.

What happens in this file:
  - build_url(kind, host, port, database, user, password, options) / parse_link(text) make a SQLAlchemy address
    from separate fields or one connection link (postgres://user:pass@host/db, mysql://..., oracle://...,
    snowflake://user:pass@account/db/schema?warehouse=...). Passwords are escaped and never shown again.
  - connect(url, user_is_admin) opens a READ-ONLY connection with time limits:
        PostgreSQL  default_transaction_read_only=on, statement_timeout 30 s, connect_timeout 10 s
        MySQL       SET SESSION TRANSACTION READ ONLY, max_execution_time 30 s, connect_timeout 10 s
        SQL Server  login and query time-outs (read-only by only ever running SELECT)
        Oracle      tcp_connect_timeout 10 s (SELECT only)
        Snowflake   login time-out, STATEMENT_TIMEOUT_IN_SECONDS 30
        SQLite      only a file the visitor uploaded, opened with mode=ro (a server path is never accepted)
  - The visitor never writes SQL: list_tables(), list_columns() and fetch_rows(table, columns, limit, filter) build
    a SELECT with SQLAlchemy (names checked against the database's own list, values sent as parameters), so
    nothing can be changed or deleted. At most MAX_ROWS rows; long cells are cut.
  - Safety for hosted servers: hosts on this computer or its private network (localhost, 10.x, 192.168.x,
    172.16-31.x, ::1 ...) are refused for visitors (admins may use them; DB_ALLOW_PRIVATE_HOSTS=1 allows everyone);
    DB_SOURCES=off switches the feature off.
  - rows_to_text(rows, columns) turns the rows into one line per row (for questions / requests) and rows_to_csv()
    into a CSV file (for the Chat's files). Every error message has the password removed.

What this file provides:
    KINDS, MAX_ROWS, enabled(), build_url(), parse_link(), connect(), list_tables(), list_columns(), fetch_rows(),
    rows_to_text(), rows_to_csv(), safe_message()
"""

import csv
import io
import ipaddress
import os
import re
import socket

from toolbox.errors import ToolboxError

MAX_ROWS = 1000
DEFAULT_ROWS = 200
MAX_CELL = 2000                                  # characters kept per cell
QUERY_SECONDS = 30
CONNECT_SECONDS = 10
# kind -> (label, SQLAlchemy driver, default port, the package that provides the driver)
KINDS = {
    "postgresql": ("PostgreSQL", "postgresql+psycopg", 5432, "psycopg[binary]"),
    "mysql": ("MySQL / MariaDB", "mysql+pymysql", 3306, "PyMySQL"),
    "mssql": ("SQL Server", "mssql+pymssql", 1433, "pymssql"),
    "oracle": ("Oracle", "oracle+oracledb", 1521, "oracledb"),
    "snowflake": ("Snowflake", "snowflake", None, "snowflake-sqlalchemy"),
    "sqlite": ("SQLite (upload the file)", "sqlite", None, "(built in)"),
}
LINK_SCHEMES = {"postgres": "postgresql", "postgresql": "postgresql", "mysql": "mysql", "mariadb": "mysql",
                "mssql": "mssql", "sqlserver": "mssql", "oracle": "oracle", "snowflake": "snowflake"}
OPERATORS = {"=": "equals", "!=": "is not", ">": "greater than", ">=": "at least", "<": "less than",
             "<=": "at most", "contains": "contains", "starts with": "starts with"}


def enabled():
    """
    Whether reading from databases is switched on (DB_SOURCES=off switches it off).

    Inputs:
        None.

    Returns:
        bool: True when it is on.
    """
    return str(os.environ.get("DB_SOURCES", "on")).strip().lower() not in ("off", "0", "no", "false")


def safe_message(error, secrets=()):
    """
    An error message with passwords removed (also anything that looks like "user:password@").

    Inputs:
        error (Exception | str): The error.
        secrets (iterable):      Values to hide (the password).

    Returns:
        str: The message (at most 300 characters).
    """
    text = str(error)
    for secret in secrets:
        if secret:
            text = text.replace(str(secret), "•••")
    text = re.sub(r"(://[^:/@\s]+):[^@\s]+@", r"\1:•••@", text)
    text = re.sub(r"(?i)(password|pwd)\s*=\s*[^\s;&]+", r"\1=•••", text)
    return text[:300]


def build_url(kind, host="", port=None, database="", user="", password="", options=None, sqlite_path=None):
    """
    A SQLAlchemy address from separate fields.

    Inputs:
        kind (str):               A KINDS key.
        host (str):               Server name or address (Snowflake: the account, e.g. "xy12345.eu-west-1").
        port (int | None):        Port (None = the usual one).
        database (str):           Database name (Oracle: the service name; Snowflake: "database" or "database/schema").
        user (str), password (str): The login.
        options (dict | None):    Extra settings (Snowflake: warehouse, role, schema; SQL Server: tds_version ...).
        sqlite_path (str | None): The uploaded SQLite file (SQLite only).

    Returns:
        sqlalchemy.engine.URL: The address (it holds the password; never print it).

    Raises:
        ToolboxError: For an unknown kind or missing fields.
    """
    import sqlalchemy as sa
    if kind not in KINDS:
        raise ToolboxError(f"Choose one of: {', '.join(k for k in KINDS)}.")
    options = {k: str(v) for k, v in (options or {}).items() if str(v or "").strip()}
    if kind == "sqlite":
        if not sqlite_path:
            raise ToolboxError("Upload the SQLite file first.")
        from pathlib import Path
        return sa.engine.URL.create("sqlite", database=f"file:{Path(sqlite_path).resolve().as_posix()}",
                                    query={"mode": "ro", "uri": "true"})      # read-only file
    if not str(host or "").strip():
        raise ToolboxError("Fill in the server (host)" + (" - for Snowflake, the account" if kind == "snowflake" else "")
                           + ".")
    if not str(user or "").strip():
        raise ToolboxError("Fill in the user name.")
    driver = KINDS[kind][1]
    host = str(host).strip()
    if kind == "oracle":
        query = dict(options, service_name=str(database or options.get("service_name") or "").strip())
        if not query["service_name"]:
            raise ToolboxError("Fill in the Oracle service name (under Database).")
        return sa.engine.URL.create(driver, username=user.strip(), password=password or None, host=host,
                                    port=int(port or KINDS[kind][2]), query=query)
    if kind == "snowflake":
        path = str(database or "").strip().strip("/")
        if options.get("schema") and "/" not in path:
            path = f"{path}/{options.pop('schema')}"
        return sa.engine.URL.create(driver, username=user.strip(), password=password or None, host=host,
                                    database=path or None, query=options)
    return sa.engine.URL.create(driver, username=user.strip(), password=password or None, host=host,
                                port=int(port or KINDS[kind][2]), database=str(database or "").strip() or None,
                                query=options)


def parse_link(text):
    """
    A connection link as a SQLAlchemy address, with the right driver (postgres:// -> postgresql+psycopg ...).

    Inputs:
        text (str): E.g. "postgresql://user:pass@db.example.com:5432/shop" or "mysql://..." or
                    "snowflake://user:pass@account/db/schema?warehouse=wh".

    Returns:
        tuple[str, sqlalchemy.engine.URL]: (the kind, the address).

    Raises:
        ToolboxError: For an unreadable link, a SQLite link (upload the file instead) or an unknown database.
    """
    import sqlalchemy as sa
    link = str(text or "").strip()
    try:
        url = sa.engine.make_url(link)
    except Exception:                                  # sqlalchemy raises ArgumentError for nonsense
        raise ToolboxError("That is not a connection link (e.g. postgresql://user:password@host:5432/database).") \
            from None
    scheme = url.drivername.split("+")[0].lower()
    if scheme == "sqlite":
        raise ToolboxError("For SQLite, choose SQLite and upload the file (a path on the server is not accepted).")
    kind = LINK_SCHEMES.get(scheme)
    if not kind:
        raise ToolboxError(f"'{scheme}' databases are not supported. Use PostgreSQL, MySQL, SQL Server, Oracle or "
                           "Snowflake.")
    return kind, url.set(drivername=KINDS[kind][1])


def _private_host(host):
    """
    Whether a host is this computer or on its private network.

    Inputs:
        host (str): The host name or address.

    Returns:
        bool: True for localhost, loopback, private, link-local or reserved addresses (also after a DNS lookup).
    """
    name = str(host or "").strip().strip("[]").lower()
    if not name or name in ("localhost", "localhost.localdomain") or name.endswith(".local"):
        return True
    try:
        addresses = [ipaddress.ip_address(name)]
    except ValueError:
        try:
            addresses = [ipaddress.ip_address(info[4][0]) for info in socket.getaddrinfo(name, None)[:8]]
        except (OSError, ValueError, UnicodeError):
            return False                               # not resolvable here: the connection will report it
    return any(a.is_private or a.is_loopback or a.is_link_local or a.is_reserved or a.is_unspecified
               for a in addresses)


def connect(url, user_is_admin=False):
    """
    Open a read-only connection with time limits and check that it works.

    Inputs:
        url (sqlalchemy.engine.URL): From build_url() or parse_link().
        user_is_admin (bool):        Admins may reach hosts on the server's own network.

    Returns:
        sqlalchemy.engine.Engine: The engine (keep it in the visitor's session only).

    Raises:
        ToolboxError: Feature off, a private host for a visitor, a missing driver, or a connection problem
                      (password removed from the message).
    """
    import sqlalchemy as sa
    if not enabled():
        raise ToolboxError("Reading from databases is switched off on this server (DB_SOURCES=off).")
    backend = url.get_backend_name()
    kind = next((k for k, v in KINDS.items() if v[1].split("+")[0] == backend), None)
    if kind is None:
        raise ToolboxError(f"'{backend}' databases are not supported.")
    allow_private = user_is_admin or str(os.environ.get("DB_ALLOW_PRIVATE_HOSTS", "")).strip().lower() in (
        "1", "true", "yes", "on")
    if kind not in ("sqlite", "snowflake") and not allow_private and _private_host(url.host):
        raise ToolboxError("For safety, databases on this server's own computer or private network can only be "
                           "used by admins. Use the database's public address.")
    connect_args, events = {}, []
    if kind == "postgresql":
        connect_args = {"connect_timeout": CONNECT_SECONDS,
                        "options": f"-c default_transaction_read_only=on -c statement_timeout={QUERY_SECONDS * 1000}"}
    elif kind == "mysql":
        connect_args = {"connect_timeout": CONNECT_SECONDS, "read_timeout": QUERY_SECONDS}
        events = ["SET SESSION TRANSACTION READ ONLY", f"SET SESSION max_execution_time = {QUERY_SECONDS * 1000}"]
    elif kind == "mssql":
        connect_args = {"login_timeout": CONNECT_SECONDS, "timeout": QUERY_SECONDS}
    elif kind == "oracle":
        connect_args = {"tcp_connect_timeout": CONNECT_SECONDS}
    elif kind == "snowflake":
        connect_args = {"login_timeout": CONNECT_SECONDS, "network_timeout": QUERY_SECONDS,
                        "session_parameters": {"STATEMENT_TIMEOUT_IN_SECONDS": QUERY_SECONDS}}
    secrets = [url.password] if url.password else []
    try:
        engine = sa.create_engine(url, connect_args=connect_args, pool_pre_ping=True, pool_size=1, max_overflow=0) \
            if kind != "sqlite" else sa.create_engine(url)
    except ModuleNotFoundError as error:
        raise ToolboxError(f"The {KINDS[kind][0]} driver is not installed on this server "
                           f"(pip install {KINDS[kind][3]}).") from None
    except Exception as error:                         # an odd address
        raise ToolboxError(f"Could not use that address: {safe_message(error, secrets)}") from None
    if events:
        @sa.event.listens_for(engine, "connect")
        def _read_only(dbapi_connection, _record):
            """Make every new MySQL connection read-only with a time limit (runs on connect)."""
            cursor = dbapi_connection.cursor()
            for statement in events:
                cursor.execute(statement)
            cursor.close()
    try:
        with engine.connect() as connection:
            connection.execute(sa.text("SELECT 1" if kind != "oracle" else "SELECT 1 FROM DUAL"))
    except Exception as error:                         # wrong password, unreachable host, missing database ...
        engine.dispose()
        raise ToolboxError(f"Could not connect to {KINDS[kind][0]}: {safe_message(error, secrets)}") from None
    return engine


def list_tables(engine, schema=None):
    """
    The tables and views the login can see.

    Inputs:
        engine (Engine):       From connect().
        schema (str | None):   A schema (None = the default one).

    Returns:
        list[str]: Table and view names, sorted.

    Raises:
        ToolboxError: When the database cannot be read.
    """
    import sqlalchemy as sa
    try:
        inspector = sa.inspect(engine)
        names = set(inspector.get_table_names(schema=schema))
        try:
            names |= set(inspector.get_view_names(schema=schema))
        except Exception:                              # some databases do not list views for this login
            pass
        return sorted(names)
    except Exception as error:
        raise ToolboxError(f"Could not list the tables: {safe_message(error, [engine.url.password])}") from None


def list_columns(engine, table, schema=None):
    """
    The columns of one table.

    Inputs:
        engine (Engine): From connect().
        table (str):     A name from list_tables().
        schema (str | None): The schema.

    Returns:
        list[dict]: {"name", "type"}.

    Raises:
        ToolboxError: For an unknown table or a reading problem.
    """
    import sqlalchemy as sa
    if table not in list_tables(engine, schema):
        raise ToolboxError(f"There is no table called '{table}'.")
    try:
        return [{"name": c["name"], "type": str(c["type"])} for c in sa.inspect(engine).get_columns(table, schema=schema)]
    except Exception as error:
        raise ToolboxError(f"Could not read the columns: {safe_message(error, [engine.url.password])}") from None


def fetch_rows(engine, table, columns=None, limit=DEFAULT_ROWS, filter_=None, schema=None):
    """
    Read rows from a table with a SELECT built here (no SQL from the visitor).

    Inputs:
        engine (Engine):          From connect().
        table (str):              A name from list_tables().
        columns (list | None):    Columns to read (None = all); each must be one of the table's columns.
        limit (int):              Most rows (1 to MAX_ROWS).
        filter_ (dict | None):    {"column", "operator" (an OPERATORS key), "value"} or None.
        schema (str | None):      The schema.

    Returns:
        dict: {"columns": [names], "rows": [[values]] (cells cut to MAX_CELL characters), "truncated": bool}.

    Raises:
        ToolboxError: For unknown names, a bad filter or a reading problem.
    """
    import sqlalchemy as sa
    known = [c["name"] for c in list_columns(engine, table, schema)]
    wanted = [c for c in (columns or known) if c in known]
    if columns and len(wanted) != len(columns):
        raise ToolboxError("Some chosen columns are not in the table.")
    limit = max(1, min(int(limit or DEFAULT_ROWS), MAX_ROWS))
    table_object = sa.table(table, *[sa.column(name) for name in known], schema=schema)
    query = sa.select(*[table_object.c[name] for name in wanted])
    if filter_ and str(filter_.get("value", "")).strip() != "":
        name, operator, value = filter_.get("column"), filter_.get("operator"), str(filter_["value"])
        if name not in known or operator not in OPERATORS:
            raise ToolboxError("The filter needs one of the table's columns and a listed comparison.")
        column = table_object.c[name]
        number = None
        try:
            number = float(value) if re.fullmatch(r"-?\d+(\.\d+)?", value.strip()) else None
        except ValueError:
            number = None
        compare = number if number is not None and operator in (">", ">=", "<", "<=") else value
        clause = {"=": column == compare, "!=": column != compare, ">": column > compare, ">=": column >= compare,
                  "<": column < compare, "<=": column <= compare,
                  "contains": sa.cast(column, sa.String).contains(value),
                  "starts with": sa.cast(column, sa.String).startswith(value)}[operator]
        query = query.where(clause)
    query = query.limit(limit + 1)
    try:
        with engine.connect() as connection:
            result = connection.execute(query)
            rows = [list(row) for row in result.fetchmany(limit + 1)]
    except Exception as error:
        raise ToolboxError(f"Could not read the rows: {safe_message(error, [engine.url.password])}") from None
    truncated = len(rows) > limit
    cleaned = [["" if value is None else str(value)[:MAX_CELL] for value in row] for row in rows[:limit]]
    return {"columns": wanted, "rows": cleaned, "truncated": truncated}


def rows_to_text(result, separator=" | "):
    """
    Rows as text, one row per line (for questions or requests); columns joined with the separator.

    Inputs:
        result (dict):    From fetch_rows().
        separator (str):  Between columns.

    Returns:
        str: The text ("" when there are no rows).
    """
    lines = []
    for row in result.get("rows", []):
        cells = [cell.replace("\n", " ").strip() for cell in row]
        line = separator.join(cell for cell in cells if cell)
        if line:
            lines.append(line)
    return "\n".join(lines)


def rows_to_csv(result):
    """
    Rows as a CSV file (with a header), for the Chat's files.

    Inputs:
        result (dict): From fetch_rows().

    Returns:
        bytes: UTF-8 CSV.
    """
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(result.get("columns", []))
    writer.writerows(result.get("rows", []))
    return buffer.getvalue().encode("utf-8")
