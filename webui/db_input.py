"""
webui/db_input.py

The "🗄️ From a database" input of the web app, shared by the Calculator (questions), अनुवाद (requests) and the
Chat (a table as a data file). The reading itself is done by toolbox/db_source.py (read-only, SELECT only, time
limits, at most 1,000 rows, passwords hidden in every message).

What the visitor does:
  1. chooses the database (PostgreSQL, MySQL / MariaDB, SQL Server, Oracle, Snowflake, or an uploaded SQLite file)
     and either pastes a connection link or fills in server, port, database, user and password (Snowflake:
     account, warehouse, schema, role), then presses Connect;
  2. picks a table, the columns, an optional filter (column · comparison · value) and how many rows;
  3. presses "Fetch rows": a preview appears, and the rows become the page's input.

Privacy: the password and the open connection are kept only in this visitor's session (memory) - never in the
database, the logs or the history - and "Disconnect" forgets them at once. Admins may reach databases on the
server's own network; visitors only public addresses (toolbox/db_source.py).

What this file provides:
    database_box(prefix, purpose) -> {"text", "kind": "spreadsheet", "result", "name"} or None
"""

import tempfile
from pathlib import Path

import streamlit as st

from toolbox import ToolboxError, auth, db_source


def _forget(prefix):
    """
    Close and forget this box's connection (the password goes with it).

    Inputs:
        prefix (str): The box's key prefix.

    Returns:
        None.
    """
    ss = st.session_state
    engine = (ss.get(f"{prefix}_db") or {}).get("engine")
    if engine is not None:
        try:
            engine.dispose()
        except Exception:                              # already closed
            pass
    for name in (f"{prefix}_db", f"{prefix}_db_result"):
        ss.pop(name, None)


def _connect_form(prefix):
    """
    The connection form; on success the engine is kept in the session.

    Inputs:
        prefix (str): The box's key prefix.

    Returns:
        None.
    """
    ss = st.session_state
    kinds = list(db_source.KINDS)
    kind = st.selectbox("Database", kinds, key=f"{prefix}_db_kind",
                        format_func=lambda k: db_source.KINDS[k][0])
    sqlite_file, link, fields = None, "", {}
    if kind == "sqlite":
        sqlite_file = st.file_uploader("SQLite file", type=["sqlite", "sqlite3", "db"], key=f"{prefix}_db_file")
    else:
        how = st.segmented_control("Connect with", ["fields", "link"], key=f"{prefix}_db_how", default="fields",
                                   required=True, format_func={"fields": "Fields", "link": "Connection link"}.get)
        if how == "link":
            link = st.text_input("Connection link", key=f"{prefix}_db_link", type="password",
                                 placeholder="postgresql://user:password@host:5432/database")
        else:
            left, right = st.columns([3, 1])
            fields["host"] = left.text_input("Account (e.g. xy12345.eu-west-1)" if kind == "snowflake" else
                                             "Server (host)", key=f"{prefix}_db_host")
            if kind != "snowflake":
                fields["port"] = right.number_input("Port", min_value=1, max_value=65535, step=1,
                                                    value=db_source.KINDS[kind][2], key=f"{prefix}_db_port_{kind}")
            fields["database"] = st.text_input("Service name" if kind == "oracle" else "Database",
                                               key=f"{prefix}_db_name")
            left, right = st.columns(2)
            fields["user"] = left.text_input("User", key=f"{prefix}_db_user", autocomplete="off")
            fields["password"] = right.text_input("Password", type="password", key=f"{prefix}_db_password",
                                                  autocomplete="off")
            if kind == "snowflake":
                cols = st.columns(3)
                fields["options"] = {"warehouse": cols[0].text_input("Warehouse", key=f"{prefix}_db_wh"),
                                     "schema": cols[1].text_input("Schema", key=f"{prefix}_db_schema"),
                                     "role": cols[2].text_input("Role (optional)", key=f"{prefix}_db_role")}
    st.caption("🔒 Read-only: only SELECT is run. The password stays in this browser session's memory and is never "
               "saved; *Disconnect* forgets it.")
    if st.button("Connect", icon=":material/link:", key=f"{prefix}_db_connect", type="primary"):
        try:
            with st.spinner("Connecting…"):
                if kind == "sqlite":
                    if sqlite_file is None:
                        raise ToolboxError("Upload the SQLite file first.")
                    folder = Path(tempfile.mkdtemp(prefix="db_upload_"))
                    path = folder / "upload.sqlite"
                    path.write_bytes(sqlite_file.getvalue())
                    url = db_source.build_url("sqlite", sqlite_path=str(path))
                elif link.strip():
                    kind, url = db_source.parse_link(link)
                else:
                    url = db_source.build_url(kind, **fields)
                engine = db_source.connect(url, user_is_admin=auth.is_admin(ss.get("user") or {}))
                tables = db_source.list_tables(engine)
            ss[f"{prefix}_db"] = {"engine": engine, "tables": tables, "kind": kind,
                                  "label": url.render_as_string(hide_password=True)}
            ss.pop(f"{prefix}_db_result", None)
            ss.pop(f"{prefix}_db_password", None)            # the field is cleared; the engine keeps the login
            st.rerun()
        except ToolboxError as error:
            st.error(str(error), icon=":material/error:")
        except Exception as error:                     # anything unexpected: still no password in the message
            st.error(f"Could not connect: {db_source.safe_message(error, [fields.get('password', '')])}")


def database_box(prefix, purpose="questions"):
    """
    Draw the database input and return the fetched rows.

    Inputs:
        prefix (str):  A unique key prefix for this page ("ask", "anuvada_ask", "chat").
        purpose (str): What one row becomes ("questions", "requests", "a data file") - for the captions.

    Returns:
        dict | None: {"text": one row per line, "kind": "spreadsheet", "result": db_source.fetch_rows() result,
                      "name": "<table>.csv"} once rows were fetched; None before that.
    """
    ss = st.session_state
    if not db_source.enabled():
        st.info("Reading from databases is switched off on this server.")
        return None
    state = ss.get(f"{prefix}_db")
    if not state:
        _connect_form(prefix)
        return None
    top = st.columns([4, 1], vertical_alignment="center")
    top[0].caption(f"🗄️ Connected (read-only): {state['label']}")
    if top[1].button("Disconnect", key=f"{prefix}_db_disconnect", icon=":material/link_off:"):
        _forget(prefix)
        st.rerun()
    if not state["tables"]:
        st.warning("This login cannot see any tables.")
        return None
    table = st.selectbox("Table", state["tables"], key=f"{prefix}_db_table")
    try:
        columns = [c["name"] for c in db_source.list_columns(state["engine"], table)]
    except ToolboxError as error:
        st.error(str(error))
        return None
    chosen = st.multiselect(f"Columns (each row becomes one of the {purpose})", columns, key=f"{prefix}_db_cols_{table}",
                            default=columns[:1])
    with st.expander("Filter and number of rows", icon=":material/filter_alt:"):
        cols = st.columns([2, 2, 3])
        filter_column = cols[0].selectbox("Column", [""] + columns, key=f"{prefix}_db_fcol_{table}",
                                          format_func=lambda c: "(no filter)" if not c else c)
        operator = cols[1].selectbox("Comparison", list(db_source.OPERATORS), key=f"{prefix}_db_fop",
                                     format_func=db_source.OPERATORS.get)
        value = cols[2].text_input("Value", key=f"{prefix}_db_fval")
        limit = st.number_input("Rows (at most 1,000)", min_value=1, max_value=db_source.MAX_ROWS,
                                value=db_source.DEFAULT_ROWS if purpose == "a data file" else 30, step=10,
                                key=f"{prefix}_db_limit")
    if st.button("Fetch rows", icon=":material/table_rows:", key=f"{prefix}_db_fetch", disabled=not chosen):
        try:
            with st.spinner("Reading…"):
                result = db_source.fetch_rows(state["engine"], table, chosen, int(limit),
                                              {"column": filter_column, "operator": operator, "value": value}
                                              if filter_column else None)
            ss[f"{prefix}_db_result"] = dict(result, table=table)
        except ToolboxError as error:
            st.error(str(error), icon=":material/error:")
    result = ss.get(f"{prefix}_db_result")
    if not result:
        return None
    st.caption(f"{len(result['rows'])} row(s) from **{result['table']}**"
               + (" · more rows exist (raise the number or add a filter)" if result["truncated"] else ""))
    with st.expander("Preview", icon=":material/visibility:"):
        st.dataframe([dict(zip(result["columns"], row)) for row in result["rows"][:50]], hide_index=True)
    return {"text": db_source.rows_to_text(result), "kind": "spreadsheet", "result": result,
            "name": f"{result['table']}.csv"}
