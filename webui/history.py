"""
webui/history.py

Saves every answer given on a page of the web app in the database (database.page_results, schema 5) and reads
the history back for My account and Admin.

What happens in this file:
  - record(page, question, answer, ...) saves one answer for the signed-in visitor: who answered it (📏 rules,
    a saved answer, OpenAI, Ollama, IndicTrans2 ...), the latency of the whole answer, the time spent waiting for
    the AI and the input / output / total tokens (taken from an ai_provider.capture_usage() box). It never
    raises - a page keeps working when the database cannot be written.
  - timer() starts a stopwatch for record(started=...).
  - layer_of(usage, default) works out who answered from a capture_usage() box.
  - LAYER_LABELS and PAGE_LABELS are the names shown on screen.
Generated passwords and PINs are never passed here (the Strong password page saves only the kind and strength).
"""

import time

import streamlit as st

from toolbox import database

PAGE_LABELS = {"chat": "💬 Chat", "anuvada": "🪔 अनुवाद", "calculator": "🧮 Calculator",
               "password": "🔐 Strong password", "dice": "🎲 Roll dice", "clock": "🕰️ World clock"}
LAYER_LABELS = {"rules": "📏 Rules (no AI)", "cache": "💾 Saved answer", "saved": "✅ Approved translation",
                "openai": "🤖 OpenAI", "ollama": "🦙 Ollama", "server": "🖥️ AI server", "indictrans": "🔤 IndicTrans2",
                "ai": "🤖 AI", "tool": "🛠️ Tool", "command": "⌨️ Quick command", "error": "⚠️ Failed"}


def timer():
    """
    Start a stopwatch.

    Inputs:
        None.

    Returns:
        float: A perf_counter() reading for record(started=...).
    """
    return time.perf_counter()


def layer_of(usage, default="rules"):
    """
    Who answered, from a capture_usage() box: the last AI provider used, else the default.

    Inputs:
        usage (dict | None): ai_provider.capture_usage() box.
        default (str):       The layer when no AI call was made ("rules", "cache", "indictrans" ...).

    Returns:
        str: A database.LAYERS key.
    """
    if usage and usage.get("calls") and usage.get("providers"):
        name = usage["providers"][-1]
        return name if name in database.LAYERS else "ai"
    return default


def record(page, question, answer, layer="rules", started=None, usage=None, ok=True, item=0, details=None):
    """
    Save one answer for the signed-in visitor (never raises).

    Inputs:
        page (str):              database.PAGES key.
        question (str):          What the visitor asked or typed.
        answer (str):            The answer as shown.
        layer (str):             Who answered when no AI call was made (an AI call in usage wins).
        started (float | None):  timer() reading taken before the work (None = no latency).
        usage (dict | None):     ai_provider.capture_usage() box (tokens, AI time, provider, model).
        ok (bool):               False for a failed answer.
        item (int):              The question's number in a batch (0 = single).
        details (dict | None):   Small extra facts (subject, languages ...).

    Returns:
        int | None: The saved row id, or None (not signed in, or the database failed).
    """
    try:
        user = st.session_state.get("user") or {}
        if not user.get("id"):
            return None
        usage = usage or {}
        latency = int((time.perf_counter() - started) * 1000) if started is not None else None
        return database.record_page_result(
            user["id"], page, str(question or ""), str(answer or ""),
            layer="error" if not ok else layer_of(usage, layer),
            provider=(usage.get("providers") or [None])[-1], model=(usage.get("models") or [None])[-1],
            latency_ms=latency, ai_latency_ms=usage.get("ai_latency_ms", 0) if usage.get("calls") else None,
            input_tokens=usage.get("input_tokens", 0), output_tokens=usage.get("output_tokens", 0),
            total_tokens=usage.get("total_tokens", 0), ok=ok, item=item, details=details)
    except Exception:                                  # the history is a bonus, never an error
        return None


def rows_for_table(rows):
    """
    page_results rows as a table for st.dataframe.

    Inputs:
        rows (list[dict]): database.list_page_results() rows.

    Returns:
        list[dict]: {"time", "page", "question", "answer", "answered by", "latency (s)", "input tokens",
                     "output tokens", "total tokens"}.
    """
    out = []
    for row in rows:
        when = row.get("at")
        shown_by = LAYER_LABELS.get(row.get("layer"), row.get("layer") or "")
        if row.get("model") and row.get("layer") not in ("rules", "command", "tool"):
            shown_by += f" · {row['model']}"
        out.append({"time": when.strftime("%Y-%m-%d %H:%M") if hasattr(when, "strftime") else str(when or ""),
                    "page": PAGE_LABELS.get(row.get("page"), row.get("page")),
                    "question": str(row.get("input_text") or "")[:160],
                    "answer": str(row.get("output_text") or "")[:200],
                    "answered by": shown_by,
                    "latency (s)": round(row["latency_ms"] / 1000, 2) if row.get("latency_ms") is not None else None,
                    "input tokens": row.get("input_tokens", 0), "output tokens": row.get("output_tokens", 0),
                    "total tokens": row.get("total_tokens", 0)})
    return out
