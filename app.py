"""
app.py

The WEB version of assistant_5.py, built with Streamlit. Visitors chat with the
agent in a browser, give it a role (its animated avatar changes to match), and -
only if they want - upload one or many files of different types to ask about.

Run it:
    streamlit run app.py                              (this computer: http://localhost:8501)
    streamlit run app.py --server.address 0.0.0.0     (other devices on your network)

Pages (st.navigation, top bar):
    - Sign in        (app_pages/sign_in.py)  - for visitors who are not signed in: password, e-mailed
                                               one-time code, create account (e-mail confirmed with a
                                               code), forgot password, optional "Sign in with Google".
    - Chat           (this file, chat_page)   - the assistant itself (described below).
    - अनुवाद          (app_pages/translate.py) - Translate and Script converter (21 Indian languages - Urdu is not
                                               offered there -, English and world languages), in the Vedic look
                                               (dawn / dusk); the name is shown in Devanagari only.
    - Calculator     (app_pages/calculator.py) - every maths, physics, chemistry and computer-science calculator
                                               (primary school -> PhD) with an automatic form; no AI.
    - Strong password (app_pages/password.py) - passwords, passphrases, PINs and a strength check; no AI.
    - Roll dice      (app_pages/dice.py)      - any dice, with the total and the chances.
    - World clock    (app_pages/world_clock.py) - the time in chosen cities and a time-zone converter.
    - My account     (app_pages/account.py)   - token allowance and usage, renewal requests,
                                               profile and look preferences, password, history.
    - Admin          (app_pages/admin.py)     - admins only: usage dashboard, renewal approvals,
                                               user management, audit log, e-mail status.

The left panel (render_sidebar) is drawn by main() on EVERY page for signed-in visitors: persona, files,
"🧠 AI model" (webui/models.py: Automatic / OpenAI / Ollama, prices, sizes, GPU fit, admin downloads),
settings and the account box. "Clear chat" and "Download chat" appear on the Chat page only.

What a signed-in user can do in the chat:
    - Ask direct questions (no files needed): maths, world time, passwords, PINs, QR codes,
      dice, general knowledge, learned tools - exactly like the terminal assistant.
    - Upload files anytime (drag & drop, many at once, any supported type: PDF, Word, Excel,
      CSV, PowerPoint, OpenDocument, RTF, EPUB, e-mail, HTML, text, data, code, images) and
      ask about one file, several, or all of them; the "Ask about" selector narrows the search.
    - Pick a role from a gallery or type their own; the avatar (toolbox/avatar.py) changes
      with the role and shows what the agent is doing (thinking, reading, calculating ...).
    - Use the quick commands (/calc, /math, /time, /pin, /qr, /search ...).

How it works:
    - The agent itself is assistant_5.py (imported, not copied). Every visitor has their OWN
      conversation state (assistant_5.new_state), files folder, document index and AI provider
      chain. A request runs with that state made current (assistant_5.use_state), so several
      visitors are answered at the same time (WEB_PARALLEL_REQUESTS at most).
    - Everything is stored in the database (toolbox/database.py) for the signed-in account:
      conversations, messages with input/output/total tokens, tool calls, uploaded files with
      their text, learned tools. Every AI call is checked against the account's token allowance
      first (toolbox/quotas.py) and deducted afterwards.
    - Engine events (tool steps, file passages, provider switches, QR codes) arrive through
      assistant_5.emit() and are shown live: a status box, the avatar's expression, cards.
    - A visitor's files live in their own temporary folder and are deleted on request or after
      SESSION_TTL_HOURS. The owner's Input_Files folder is never used here.

Safety for public use:
    - Only signed-in accounts can use the assistant (toolbox/auth.py: hashed passwords, e-mailed
      codes, lockouts). Admins (ADMIN_EMAILS, or set on the Admin page) can teach new tools (/learn).
    - Per-account token allowance with renewal requests; per-visitor limits: VISITOR_TOKEN_LIMIT tokens on cloud AI, RATE_LIMIT messages per window,
      MAX_FILES files, MAX_FILE_MB per file, MAX_TOTAL_MB in total.
    - Model answers are shown as Markdown only (never raw HTML); visitor-controlled text (file
      names, role text) is HTML-escaped; API keys and error details are never shown.
    - Privacy masking of identifiers is on whenever a cloud AI is configured.
"""

import hashlib
import html
import io
import os
import re
import shutil
import tempfile
import threading
import time
import uuid
from datetime import datetime
from pathlib import Path

import streamlit as st

import assistant_5 as a5
from toolbox import (APP_NAME, ToolboxError, activity, ai_provider, auth, avatar, chat_export, database, document_reader,
                     db_source, document_search, formatting, hero_themes, parallel, personas, quotas, tool_learning)
from webui import db_input, downloads, models as model_ui, responsive, session

# ---------------------------------------------------------------------------
# Settings
# ---------------------------------------------------------------------------
APP_TITLE = APP_NAME                      # "विद्यावर्धिनी सखा" (toolbox/__init__.py)
UPLOAD_ROOT = Path(tempfile.gettempdir()) / "assistant5_sessions"
MAX_FILES = 10
MAX_FILE_MB = 25
MAX_TOTAL_MB = 100
SESSION_TTL_HOURS = 2
VISITOR_TOKEN_LIMIT = 50_000                 # cloud-AI tokens per visitor session
RATE_LIMIT = (20, 600)                       # at most 20 messages per 600 seconds
USER_AVATAR = "🧑"
ADMIN_ONLY_COMMANDS = ("/learn", "/learned")
ADMIN_SAFE_LEARNED = ("", "list", "info")    # /learned actions visitors may use

PRESET_ROLES = {
    "assistant": "a friendly, helpful AI assistant", "teacher": "a patient teacher who explains step by step",
    "professor": "a wise professor", "pirate": "a cheerful pirate captain", "doctor": "a caring doctor",
    "nurse": "a kind nurse", "chef": "an enthusiastic chef", "scientist": "a curious scientist",
    "detective": "a sharp detective", "wizard": "a wise old wizard", "astronaut": "an adventurous astronaut",
    "lawyer": "a precise lawyer", "artist": "a creative artist", "musician": "a laid-back musician",
    "coach": "an energetic fitness coach", "programmer": "a helpful programmer",
    "accountant": "a careful accountant", "king": "a noble king", "queen": "a gracious queen",
    "ninja": "a calm ninja", "superhero": "a brave superhero", "farmer": "a down-to-earth farmer",
    "writer": "a thoughtful writer", "santa": "a jolly Santa Claus", "student": "a curious student",
}

CSS = """
<style>
.block-container {padding-top: 1.4rem; max-width: 980px;}
.hero {display:flex; align-items:center; gap:1.2rem; padding:1rem 1.4rem; border-radius:22px;
       background:linear-gradient(120deg,#4F46E5 0%,#7C3AED 50%,#DB2777 100%); color:#fff;
       box-shadow:0 12px 30px rgba(99,102,241,.28); margin-bottom:1rem;}
.hero img {width:112px; height:112px; border-radius:50%; background:rgba(255,255,255,.18);
           box-shadow:0 0 0 4px rgba(255,255,255,.35);}
.hero h1 {font-size:1.9rem; margin:0; line-height:1.15; color:#fff;}
.hero .sub {opacity:.92; font-size:.98rem; margin-top:.25rem;}
.hero .pill {display:inline-block; margin-top:.5rem; padding:.18rem .65rem; border-radius:999px;
             background:rgba(255,255,255,.2); font-size:.8rem;}
.chip {display:inline-block; padding:.15rem .6rem; margin:.15rem .25rem .15rem 0; border-radius:999px;
       font-size:.78rem; background:#EEF2FF; color:#3730A3; border:1px solid #C7D2FE;}
.chip.warn {background:#FEF3C7; color:#92400E; border-color:#FCD34D;}
.chip.bad {background:#FEE2E2; color:#991B1B; border-color:#FCA5A5;}
.badge {display:inline-block; padding:.1rem .5rem; border-radius:6px; font-size:.72rem;
        background:#F1F5F9; color:#475569; margin-right:.35rem;}
.welcome {border:1px dashed #C7D2FE; border-radius:18px; padding:1.1rem 1.3rem; background:#FAFAFF;}
.welcome h3 {margin-top:0;}
[data-testid="stSidebar"] .stButton button {width:100%;}
</style>
"""


# ---------------------------------------------------------------------------
# Shared resources (one per server process, kept across reruns)
# ---------------------------------------------------------------------------
@st.cache_resource
def engine_slots():
    """
    Limits how many visitors' requests the engine answers AT THE SAME TIME (WEB_PARALLEL_REQUESTS,
    default 4). Each visitor has their own engine state (assistant_5.use_state), so requests no
    longer wait for each other one by one; the limit only protects the server's memory and CPU.
    Extra requests wait for a free slot.

    Inputs:
        None.

    Returns:
        threading.BoundedSemaphore: The shared limit.
    """
    try:
        size = max(1, int(os.getenv("WEB_PARALLEL_REQUESTS", "4")))
    except ValueError:
        size = 4
    return threading.BoundedSemaphore(size)


def load_secrets():
    """
    Put settings from .streamlit/secrets.toml (if any) into the environment, after .env.

    Secrets win over .env, so a hosted app can keep its keys in Streamlit's secrets store.

    Inputs:
        None.

    Returns:
        dict: {"admin_emails": str} - the comma-separated admin e-mails ("" when not set).
    """
    try:
        from dotenv import load_dotenv
        load_dotenv()
    except Exception:
        pass
    try:
        for key, value in dict(st.secrets).items():
            if isinstance(value, (str, int, float)):
                os.environ[str(key)] = str(value)
    except Exception:                         # no secrets file: fine (local use)
        pass
    return {"admin_emails": os.getenv("ADMIN_EMAILS", "")}


def database_ready():
    """
    Open the database (SQLite file, or Postgres via DATABASE_URL) and report problems.

    Inputs:
        None.

    Returns:
        tuple[bool, str]: (ready?, problem description when not ready).
    """
    try:
        database.get_engine()
        return True, ""
    except ToolboxError as error:
        return False, str(error)


@st.cache_resource
def checked_providers():
    """
    Check the AI providers once per server (OpenAI key/model, Ollama, and Claude / Gemini / Groq / OpenRouter
    when their key is set) and remember the result. The checks run at the same time (threads), so several
    providers do not add up their waiting times.

    Inputs:
        None (reads the environment).

    Returns:
        dict: provider name -> {"model": str, "available": bool, "reason": str, "model_ids": [str]}; empty if
              none configured.
    """
    try:
        providers = ai_provider.load_providers()
    except ToolboxError:
        return {}
    outcomes = parallel.map_threads(ai_provider.check_provider, providers)
    results = {}
    for provider, (state, status) in zip(providers, outcomes):
        if state != "ok":                              # a crashed check counts as "not available"
            status = {"available": False, "reason": f"check failed ({type(status).__name__})"}
        results[provider.name] = {"model": provider.model, "available": status["available"],
                                  "reason": status["reason"], "model_ids": list(getattr(provider, "model_ids", []))}
    return results


# ---------------------------------------------------------------------------
# Visitor session
# ---------------------------------------------------------------------------
def cleanup_old_sessions(now=None):
    """
    Delete visitor folders that have not been used for SESSION_TTL_HOURS.

    Inputs:
        now (float | None): Current time (for tests); None = time.time().

    Returns:
        int: How many folders were deleted.
    """
    now = time.time() if now is None else now
    removed = 0
    try:
        UPLOAD_ROOT.mkdir(parents=True, exist_ok=True)
        for folder in UPLOAD_ROOT.iterdir():
            marker = folder / ".last_seen"
            seen = marker.stat().st_mtime if marker.exists() else folder.stat().st_mtime
            if folder.is_dir() and now - seen > SESSION_TTL_HOURS * 3600:
                shutil.rmtree(folder, ignore_errors=True)
                removed += 1
    except OSError:
        pass
    return removed


def visitor_chain():
    """
    Build this visitor's own AI provider chain (own token count and limit), reusing the server's check.

    Inputs:
        None (reads the environment and checked_providers()).

    Returns:
        ai_provider.ProviderChain | None: The chain, or None when no AI is configured.
    """
    if "_test_chain" in st.session_state:          # used by the automated UI tests
        return st.session_state["_test_chain"]
    checked = checked_providers()
    try:
        providers = ai_provider.load_providers()
    except ToolboxError:
        return None
    for provider in providers:
        info = checked.get(provider.name)
        if info:
            provider.model = info["model"] or provider.model
            provider.status = {"available": info["available"], "reason": info["reason"]}
            provider.model_ids = list(info.get("model_ids") or [])
            if not info["available"]:
                provider.cooldown_until = time.time() + ai_provider.STICKY_SECONDS
    if not providers:
        return None
    try:
        limit = int(os.getenv("VISITOR_TOKEN_LIMIT") or VISITOR_TOKEN_LIMIT)
    except ValueError:
        limit = VISITOR_TOKEN_LIMIT
    return ai_provider.ProviderChain(providers, max_session_tokens=limit,
                                     notify=lambda text: a5.emit("notice", f"   [{text}]", {"text": text}))


def init_session():
    """
    Set up a new visitor (once per browser session): id, files folder, engine state, chat, persona.

    Inputs:
        None (fills st.session_state).

    Returns:
        None.
    """
    ss = st.session_state
    if "sid" in ss:
        return
    ss.sid = uuid.uuid4().hex
    ss.folder = UPLOAD_ROOT / ss.sid
    ss.folder.mkdir(parents=True, exist_ok=True)
    chain = visitor_chain()
    ss.chain = chain
    redact = a5.redaction_for_providers(chain.providers)[0] if chain is not None else True
    ss.engine = a5.new_state(web=True, files_folder=str(ss.folder), index=document_search.DocumentIndex(ss.folder),
                             chain=chain, redact=redact, redact_setting="auto",
                             no_files_hint="upload them with the 📁 Your files panel on the left")
    ss.history = [{"role": "system", "content": ""}]
    ss.messages = []
    ss.role = PRESET_ROLES["assistant"]
    ss.theme_choice = "auto"
    ss.setdefault("pref_look", "role")       # page look: "role" = match the role, "standard" = normal look
    ss.setdefault("pref_font", "medium")     # small | medium | large | x-large
    ss.skin, ss.hair = "medium", "brown"
    ss.avatar_mode, ss.avatar_emoji, ss.avatar_upload = "drawn", "🤖", None
    ss.expression = "idle"
    ss.setdefault("admin", False)            # set from the signed-in account (webui/session.py)
    ss.rate = []
    ss.fingerprints = {}
    ss.uploader_key = 0
    ss.pending = None
    ss.learn_candidate = None
    ss.last_upload_report = []


def touch_session():
    """
    Mark this visitor's folder as in use (so the clean-up does not delete it).

    Inputs:
        None.

    Returns:
        None.
    """
    try:
        (st.session_state.folder / ".last_seen").touch()
    except OSError:
        pass


def current_theme():
    """
    The avatar theme in use: the visitor's choice, or detected from the role text.

    Inputs:
        None.

    Returns:
        str: A theme key.
    """
    return session.current_theme()


def recorder():
    """
    The database recorder of the signed-in account (None when nobody is signed in).

    Inputs:
        None.

    Returns:
        activity.Recorder | None: The recorder.
    """
    engine = st.session_state.get("engine") or {}
    return engine.get("recorder")


def attach_account():
    """
    Connect the signed-in account to this visitor's engine: a database recorder (conversations,
    messages, tokens, tool calls, files) and the token-allowance check before every AI call.

    Inputs:
        None (reads st.session_state.user).

    Returns:
        activity.Recorder | None: The recorder in use.
    """
    ss = st.session_state
    user = ss.get("user")
    if not user or "engine" not in ss:
        return None
    current = ss.engine.get("recorder")
    if current is not None and current.user_id == user["id"]:
        return current
    try:
        new = activity.Recorder(user["id"], channel="web")
    except ToolboxError:
        return None
    new.set_role(ss.role, current_theme())
    ss.engine["recorder"] = new
    if ss.chain is not None:
        ss.chain.on_usage = new.usage_hook
        ss.chain.before_call = quotas.make_guard(user["id"])
    return new


def record(method, *args):
    """
    Write something to the database through the recorder, never breaking the page.

    Inputs:
        method (str): Recorder method name, e.g. "file_uploaded".
        *args:        Its arguments.

    Returns:
        any: The method's result, or None (no recorder, or a database problem).
    """
    current = recorder()
    if current is None:
        return None
    try:
        return getattr(current, method)(*args)
    except Exception:                         # recording must never break the chat
        return None


def avatar_svg(expression=None, size=256):
    """
    The visitor's current avatar as SVG (drawn), for the animated header.

    Inputs:
        expression (str | None): Expression to show; None = the current one.
        size (int):              Size in pixels.

    Returns:
        str: SVG text.
    """
    ss = st.session_state
    try:
        return avatar.make_avatar(theme=current_theme(), expression=expression or ss.expression,
                                  skin=ss.skin, hair=ss.hair, outfit=session.hero_outfit(), size=size)
    except ToolboxError:
        return avatar.make_avatar(size=size)


@st.cache_data(show_spinner=False, max_entries=512)
def _png_cached(theme, expression, skin, hair, outfit=None):
    """
    Cache of still PNG avatars for chat bubbles.

    Inputs:
        theme (str): Theme key.
        expression (str): Expression.
        skin (str): Skin tone.
        hair (str): Hair colour.

    Returns:
        bytes | None: PNG bytes, or None if PNG drawing is unavailable.
    """
    try:
        return avatar.avatar_png(avatar.make_avatar(theme=theme, expression=expression, skin=skin, hair=hair,
                                                    outfit=outfit, animated=False), size=96)
    except ToolboxError:
        return None


def bubble_avatar(expression="idle"):
    """
    The assistant's avatar for chat bubbles: uploaded picture, emoji, or the drawn character as PNG.

    Inputs:
        expression (str): Expression for the drawn character.

    Returns:
        bytes | str: PNG/JPEG bytes or an emoji.
    """
    ss = st.session_state
    if ss.avatar_mode == "upload" and ss.avatar_upload:
        return ss.avatar_upload
    if ss.avatar_mode == "emoji":
        return ss.avatar_emoji or "🤖"
    return _png_cached(current_theme(), expression, ss.skin, ss.hair, session.hero_outfit()) or "🤖"


def hero_html(expression=None):
    """
    The header card: animated avatar, name, role and AI status (visitor text is escaped).

    Inputs:
        expression (str | None): Expression to show; None = the current one.

    Returns:
        str: HTML for st.markdown(..., unsafe_allow_html=True).
    """
    ss = st.session_state
    theme = avatar.THEMES.get(current_theme(), avatar.THEMES["assistant"])
    if ss.avatar_mode == "upload" and ss.avatar_upload:
        import base64
        picture = "data:image/png;base64," + base64.b64encode(ss.avatar_upload).decode("ascii")
        image = f'<img src="{picture}" alt="avatar">'
    elif ss.avatar_mode == "emoji":
        image = (f'<div style="font-size:72px;width:112px;height:112px;display:flex;align-items:center;'
                 f'justify-content:center;border-radius:50%;background:rgba(255,255,255,.18)">'
                 f'{html.escape(ss.avatar_emoji or "🤖")}</div>')
    else:
        image = f'<img src="{avatar.avatar_data_uri(avatar_svg(expression))}" alt="avatar">'
    chain = ss.chain
    active = chain.active() if chain is not None else None
    ai = f"{active.label}" if active else "AI not configured"
    files = len(files_overview()["files"])
    top = hero_themes.header(ss.role, current_theme())      # superheroes: their name, motto and emblem
    emblem = (f'<span class="emblem" style="display:inline-block;vertical-align:middle;margin-right:.4rem">'
              f'{hero_themes.logo_svg(ss.role, current_theme(), size=40)}</span>'
              if ss.get("pref_look", "role") == "role" and top["hero"] else "")
    motto = f'<div class="sub"><i>{html.escape(top["tagline"])}</i></div>' if top["tagline"] else ""
    title = top["title"] if top["hero"] else theme["label"]
    return (f'<div class="hero">{image}<div><h1>{emblem}{APP_TITLE} · {html.escape(title)}</h1>{motto}'
            f'<div class="sub">{html.escape(ss.role[:120])}</div>'
            f'<span class="pill">🤖 {html.escape(ai)}</span> <span class="pill">📁 {files} file(s)</span> '
            f'<span class="pill">🔒 masking {"on" if ss.engine["redact"] else "off"}</span></div></div>')


# ---------------------------------------------------------------------------
# Files
# ---------------------------------------------------------------------------
def allowed_extensions():
    """
    The file extensions visitors may upload (everything the readers support).

    Inputs:
        None.

    Returns:
        list[str]: Extensions without the dot, e.g. ["pdf", "docx", "png", ...].
    """
    try:
        return sorted({ext.lstrip(".") for ext in document_reader.supported_document_types()["all"]})
    except Exception:
        return ["pdf", "docx", "xlsx", "csv", "pptx", "txt", "md", "png", "jpg", "jpeg"]


def safe_filename(name):
    """
    Make an uploaded file name safe: no folders, no odd characters, limited length.

    Inputs:
        name (str): The name the browser sent.

    Returns:
        str: A safe name such as "my_report.pdf" ("file" when nothing usable is left).
    """
    base = Path(str(name).replace("\\", "/")).name
    stem, dot, extension = base.rpartition(".")
    if not dot:
        stem, extension = base, ""
    stem = re.sub(r"[^A-Za-z0-9 _\-()]+", "_", stem).strip(" ._") or "file"
    extension = re.sub(r"[^A-Za-z0-9]+", "", extension).lower()
    return (stem[:80] + ("." + extension if extension else ""))


def save_uploads(uploads, folder, fingerprints):
    """
    Check and save uploaded files into the visitor's folder (limits, types, duplicates, name clashes).

    Inputs:
        uploads (list[tuple[str, bytes]]): (file name, contents) pairs.
        folder (Path):                     The visitor's folder.
        fingerprints (dict):               SHA-256 -> saved file name (changed in place).

    Returns:
        list[dict]: One report per upload: {"name": str, "status": "saved" | "duplicate" | "refused",
                    "saved_as": str (when saved), "reason": str (when not saved)}
    """
    allowed = set(allowed_extensions())
    existing = [p for p in folder.iterdir() if p.is_file() and not p.name.startswith(".")]
    count, total = len(existing), sum(p.stat().st_size for p in existing)
    reports = []
    for name, data in uploads:
        clean = safe_filename(name)
        extension = clean.rsplit(".", 1)[-1].lower() if "." in clean else ""
        report = {"name": clean}
        if extension not in allowed:
            hint = document_reader.UNSUPPORTED_HINTS.get("." + extension, "this type cannot be read")
            reports.append(dict(report, status="refused", reason=hint))
            continue
        if len(data) > MAX_FILE_MB * 1024 * 1024:
            reports.append(dict(report, status="refused", reason=f"larger than {MAX_FILE_MB} MB"))
            continue
        if not data:
            reports.append(dict(report, status="refused", reason="the file is empty"))
            continue
        digest = hashlib.sha256(data).hexdigest()
        if digest in fingerprints and (folder / fingerprints[digest]).exists():
            reports.append(dict(report, status="duplicate", reason=f"same content as {fingerprints[digest]}"))
            continue
        if count >= MAX_FILES:
            reports.append(dict(report, status="refused", reason=f"at most {MAX_FILES} files"))
            continue
        if total + len(data) > MAX_TOTAL_MB * 1024 * 1024:
            reports.append(dict(report, status="refused", reason=f"more than {MAX_TOTAL_MB} MB in total"))
            continue
        target, number = folder / clean, 2
        while target.exists():
            stem, _, ext = clean.rpartition(".")
            target = folder / (f"{stem}_{number}.{ext}" if ext and stem else f"{clean}_{number}")
            number += 1
        try:
            target.write_bytes(data)
        except OSError as error:
            reports.append(dict(report, status="refused", reason=f"could not be saved ({error})"))
            continue
        fingerprints[digest] = target.name
        count, total = count + 1, total + len(data)
        reports.append(dict(report, status="saved", saved_as=target.name))
    return reports


def files_overview():
    """
    The visitor's files as the index sees them (refreshed automatically).

    Inputs:
        None.

    Returns:
        dict: {"files": list[dict], "errors": dict, "skipped": dict} from DocumentIndex.files().
    """
    try:
        return st.session_state.engine["index"].files()
    except Exception:
        return {"files": [], "errors": {}, "skipped": {}}


def delete_files(names=None):
    """
    Delete some or all of the visitor's files and update the index.

    Inputs:
        names (list[str] | None): File names to delete; None = all files.

    Returns:
        int: How many files were deleted.
    """
    ss = st.session_state
    removed = 0
    for path in list(ss.folder.iterdir()):
        if path.is_file() and not path.name.startswith(".") and (names is None or path.name in names):
            try:
                path.unlink()
                removed += 1
            except OSError:
                pass
    user = ss.get("user")
    if user:
        for name in (names or []):
            try:
                database.mark_file_deleted(user["id"], name)
            except ToolboxError:
                pass
    ss.fingerprints = {k: v for k, v in ss.fingerprints.items() if (ss.folder / v).exists()}
    if ss.engine.get("file_filter") and not (ss.folder / ss.engine["file_filter"]).exists():
        ss.engine["file_filter"] = None
    try:
        ss.engine["index"].refresh()
    except ToolboxError:
        pass
    return removed


# ---------------------------------------------------------------------------
# QR pictures from the terminal drawing
# ---------------------------------------------------------------------------
def qr_art_to_png(art, scale=8):
    """
    Turn the QR code's terminal drawing (half-block characters, made for a dark terminal) into a PNG.

    Inputs:
        art (str):   The drawing from password_qr_code()["terminal"].
        scale (int): Pixels per QR module.

    Returns:
        bytes | None: PNG bytes, or None if the text is not a QR drawing.
    """
    lines = [line for line in art.split("\n") if line and set(line) <= set("█▀▄ ")]
    if not lines:
        return None
    try:
        from PIL import Image
        width = max(len(line) for line in lines)
        image = Image.new("L", (width * scale, len(lines) * 2 * scale), 255)
        pixels = image.load()
        for row, line in enumerate(lines):
            for column, char in enumerate(line.ljust(width)):
                top, bottom = {"█": (1, 1), "▀": (1, 0), "▄": (0, 1), " ": (0, 0)}[char]
                for half, drawn in ((0, top), (1, bottom)):
                    if not drawn:                         # drawn = light on a dark terminal; blank = dark module
                        for y in range(scale):
                            for x in range(scale):
                                pixels[column * scale + x, (row * 2 + half) * scale + y] = 0
        buffer = io.BytesIO()
        image.save(buffer, format="PNG")
        return buffer.getvalue()
    except Exception:
        return None


def split_qr_output(text):
    """
    Separate a command's QR drawing from its other text lines.

    Inputs:
        text (str): Command output (e.g. from /qr or /wifi).

    Returns:
        tuple[bytes | None, str]: (QR PNG or None, the remaining text)
    """
    art = "\n".join(line for line in text.split("\n") if line and set(line) <= set("█▀▄ "))
    rest = "\n".join(line for line in text.split("\n") if not (line and set(line) <= set("█▀▄ ")))
    return (qr_art_to_png(art) if art else None), rest.strip()


# ---------------------------------------------------------------------------
# Running the engine for this visitor
# ---------------------------------------------------------------------------
def run_engine(function, *args, on_event=None):
    """
    Run an assistant_5 function with THIS visitor's state made current (other visitors run at the same time).

    Inputs:
        function (callable):         The engine function, e.g. assistant_5.get_ai_reply.
        *args:                       Its arguments.
        on_event (callable | None):  Receives each emitted event dict.

    Returns:
        any: The function's result.

    Raises:
        Exception: Whatever the function raises (the state is restored first).
    """
    ss = st.session_state
    with engine_slots(), a5.use_state(ss.engine):
        ss.engine["emit"] = on_event
        try:
            return function(*args)
        finally:
            ss.engine["emit"] = None


def within_rate_limit():
    """
    Check (and record) the visitor's message rate.

    Inputs:
        None.

    Returns:
        bool: True if another message is allowed now.
    """
    limit, window = RATE_LIMIT
    now = time.time()
    st.session_state.rate = [t for t in st.session_state.rate if now - t < window]
    if len(st.session_state.rate) >= limit:
        return False
    st.session_state.rate.append(now)
    return True


def command_allowed(text):
    """
    Decide whether a visitor may run a slash command (some are admin-only on the web).

    Inputs:
        text (str): The command, e.g. "/learned delete bmi".

    Returns:
        tuple[bool, str]: (allowed?, reason when not)
    """
    words = text.strip().split()
    word = words[0].lower() if words else ""
    if "--save" in words:
        return False, "Saving files on the server is turned off in the web app - use the download button instead."
    if word == "/learned" and (words[1].lower() if len(words) > 1 else "") not in ADMIN_SAFE_LEARNED \
            and not st.session_state.admin:
        return False, "Managing learned tools needs an admin account."
    if word == "/model":
        return False, "Choose the AI model in the sidebar (🧠 AI model)."
    if word == "/export":
        return False, "Use ⬇️ Download chat in the sidebar to download the chat."
    if word == "/roadmap" and len(words) > 1 and words[1].lower() == "links" and not st.session_state.admin:
        return False, "Checking every roadmap link takes about a minute - it needs an admin account."
    if word == "/train" and len(words) > 1 and not st.session_state.admin:
        return False, "Training and importing models on the server needs an admin account."
    if word == "/engines" and len(words) > 1 and not st.session_state.admin:
        return False, "Downloading translation models on the server needs an admin account (Admin → Translation engines)."
    if word == "/books" and len(words) > 1 and words[1].lower() in ("download", "add") and not st.session_state.admin:
        return False, "Downloading texts on the server needs an admin account (Admin → Literature)."
    if word == "/learn" and not st.session_state.admin:
        return False, "Teaching the assistant new tools needs an admin account."
    return True, ""


def describe_event(event):
    """
    Turn an engine event into a short line for the status box and the steps list.

    Inputs:
        event (dict): {"kind", "text", "data"} from assistant_5.emit().

    Returns:
        str: A readable line (Markdown-safe text).
    """
    text = (event.get("text") or "").strip()
    text = re.sub(r"^\[(.*)\]$", r"\1", text)
    return text or event.get("kind", "")


def process_message(question):
    """
    Answer one visitor message (a question or a command) and store it in the chat history.

    Inputs:
        question (str): What the visitor typed (or a quick-action text).

    Returns:
        None. Appends to st.session_state.messages and re-renders.
    """
    ss = st.session_state
    question = question.strip()[:4000]
    if not question:
        return
    ss.messages.append({"role": "user", "content": question})
    with st.chat_message("user", avatar=USER_AVATAR):
        st.markdown(question)
    if not within_rate_limit():
        add_reply("⏳ You are sending messages very quickly. Please wait a few minutes and try again.", error=True)
        return
    if question.startswith("/"):
        handle_command_message(question)
        return
    if ss.chain is None:
        add_reply("The AI is not configured on this server yet (no OPENAI_API_KEY or Ollama settings). "
                  "Quick commands like /calc, /time and /pin still work.", error=True)
        return
    events, started = [], time.time()
    with st.chat_message("assistant", avatar=bubble_avatar("thinking")):
        status = st.status("Thinking…", expanded=False)

        def on_event(event):
            """
            Show one engine event live: status label, step line and the avatar's expression.

            Inputs:
                event (dict): {"kind", "text", "data"} from assistant_5.emit().

            Returns:
                None.
            """
            events.append(event)
            name = (event.get("data") or {}).get("name")
            ss.expression = avatar.expression_for(event.get("kind"), name)
            label = {"calculating": "Calculating…", "reading": "Reading your files…", "learning": "Using a learned tool…"}
            status.update(label=label.get(ss.expression, "Working…"))
            if event.get("kind") != "qr":
                status.write(describe_event(event))
            try:
                HERO.markdown(hero_html(ss.expression), unsafe_allow_html=True)
            except Exception:
                pass

        try:
            conversation = ss.history if ss.engine["memory"] else [{"role": "system", "content": ""}]
            start_length = len(conversation)
            conversation.append({"role": "user", "content": question})
            try:
                reply = run_engine(a5.get_ai_reply, ss.chain, "x", conversation, ss.role, question, on_event=on_event)
            except Exception:
                del conversation[start_length:]
                raise
            if ss.engine["memory"]:
                conversation.append({"role": "assistant", "content": reply})
                ss.history = run_engine(a5.compact_history, conversation)
            used = ss.engine.get("last_used_tools")
            ss.engine["last_question"], ss.engine["last_answer"] = question, reply
            status.update(label=f"Done in {time.time() - started:.1f}s", state="complete")
            ss.expression = "happy"
            hint = run_engine(a5.learning_hint, question, used) if ss.admin else ""
            add_reply(format_ai_reply(reply) or "(no answer)", events=events, seconds=time.time() - started,
                      learn_hint=bool(hint))
        except Exception as error:                # never show stack traces or keys to visitors
            ss.expression = "error"
            status.update(label="Something went wrong", state="error")
            add_reply(friendly_error(error), events=events, error=True)


def friendly_error(error):
    """
    Turn an exception into a short, safe message for visitors (no keys, no stack traces).

    Inputs:
        error (Exception): The error.

    Returns:
        str: The message.
    """
    name = type(error).__name__
    if "Timeout" in name:
        return "⏳ The AI took too long to answer. Please try again or ask a shorter question."
    if "Connection" in name:
        return "🔌 The AI service cannot be reached right now. Please try again in a moment."
    if isinstance(error, ToolboxError):
        return f"⚠️ {ai_provider.mask_secrets(str(error))[:400]}"
    return "⚠️ Sorry, something went wrong while answering. Please try again."


def handle_command_message(text):
    """
    Run a slash command for the visitor (quick commands, /summary, /ask, /learn) and show the result.

    Inputs:
        text (str): The command.

    Returns:
        None. Adds a reply to the chat.
    """
    ss = st.session_state
    allowed, reason = command_allowed(text)
    if not allowed:
        add_reply(f"🔒 {reason}", error=True)
        return
    word = text.split(" ", 1)[0].lower()
    try:
        if word == "/learn":
            start_learning(text.partition(" ")[2].strip() or None)
            return
        if word in ("/translate", "/tr"):           # no AI: the rules may still answer (known verses, phrases)
            add_reply(run_engine(a5.translate_command, ss.chain, text, True))
            return
        if word == "/rishi":
            if ss.chain is None:
                raise a5.CommandError("The AI is not configured on this server.")
            add_reply(format_ai_reply(run_engine(a5.rishi_command, ss.chain, text)))
            return
        if word == "/ask-book":
            if ss.chain is None:
                raise a5.CommandError("The AI is not configured on this server.")
            add_reply(format_ai_reply(run_engine(a5.ask_book_command, ss.chain, text)))
            return
        if word in ("/summary", "/ask"):
            if ss.chain is None:
                raise a5.CommandError("The AI is not configured on this server.")
            remembered, reply = run_engine(a5.run_ai_command, ss.chain, "x", ss.role, text)
            add_reply(format_ai_reply(reply))
            return
        output = run_engine(a5.handle_command, text)
        qr_png, rest = split_qr_output(output)
        add_reply(f"```text\n{rest}\n```" if rest else "", qr=[qr_png] if qr_png else [])
    except (a5.CommandError, ToolboxError) as error:
        add_reply(f"⚠️ {ai_provider.mask_secrets(str(error))}", error=True)
    except Exception as error:
        add_reply(friendly_error(error), error=True)


def format_ai_reply(text):
    """
    Make the maths in an AI answer display properly (formulas drawn by Streamlit, prices escaped).

    Only AI answers go through this; quick-command output (passwords, tables) is shown unchanged.

    Inputs:
        text (str): The AI's answer.

    Returns:
        str: Markdown for st.markdown (see toolbox/formatting.for_streamlit).
    """
    return formatting.for_streamlit(text or "")


def add_reply(content, events=None, seconds=None, error=False, qr=None, learn_hint=False):
    """
    Store an assistant reply in the chat history and show it.

    Inputs:
        content (str):          The reply (Markdown).
        events (list | None):   Engine events (tool steps, passages, QR codes).
        seconds (float | None): How long it took.
        error (bool):           Show as an error.
        qr (list | None):       QR PNG images to show.
        learn_hint (bool):      Offer the admin a "learn a tool" button.

    Returns:
        None.
    """
    ss = st.session_state
    events = events or []
    qr = list(qr or [])
    for event in events:
        if event.get("kind") == "qr":
            png = qr_art_to_png((event.get("data") or {}).get("terminal", ""))
            if png:
                qr.append(png)
    sources = []
    for event in events:
        if event.get("kind") == "files":
            sources.extend((event.get("data") or {}).get("sources", []))
    chain = ss.chain
    via = ""
    if chain is not None and getattr(chain, "last_provider", None) is not None and \
            chain.last_provider is not chain.providers[0]:
        via = chain.last_provider.label
    message = {"role": "assistant", "content": content, "events": events, "sources": sources, "seconds": seconds,
               "error": error, "qr": qr, "via": via, "expression": "error" if error else "happy",
               "learn_hint": learn_hint, "time": datetime.now().strftime("%H:%M")}
    ss.messages.append(message)
    st.rerun()


# ---------------------------------------------------------------------------
# Learning new tools (admin only)
# ---------------------------------------------------------------------------
def start_learning(description=None):
    """
    Let the AI design, write and test a tool for the last question (or a description); shows the approval card.

    Inputs:
        description (str | None): What the tool should do; None = learn from the last question and answer.

    Returns:
        None. Stores the candidate in st.session_state.learn_candidate.
    """
    ss = st.session_state
    question = description or ss.engine.get("last_question")
    answer = "" if description else ss.engine.get("last_answer", "")
    if not question:
        add_reply("Ask a question first, or describe the tool: `/learn convert miles to kilometres`", error=True)
        return
    if ss.chain is None:
        add_reply("Learning needs an AI model, and none is configured.", error=True)
        return
    with st.status("🧠 Learning a new tool…", expanded=True) as status:
        current = recorder()
        if current is not None:                  # token usage of learning is recorded as "tool_learning"
            a5.set_chain_context(ss.chain, current.chain_context("tool_learning"))
        try:
            candidate = run_engine(tool_learning.create_tool, question, answer, a5.make_ask_model(ss.chain, "x"),
                                   2, status.write)
            ss.learn_candidate = candidate
            status.update(label="Tool ready for your review", state="complete")
        except Exception as error:
            status.update(label="Learning failed", state="error")
            add_reply(friendly_error(error), error=True)
            return
        finally:
            if current is not None:
                a5.set_chain_context(ss.chain, current.chain_context("chat"))
    st.rerun()


def render_learning_card():
    """
    Show the pending learned-tool candidate: design, tests, safety, code, disagreements, Save/Discard.

    Inputs:
        None (reads st.session_state.learn_candidate).

    Returns:
        None.
    """
    ss = st.session_state
    candidate = ss.learn_candidate
    if not candidate or not ss.admin:
        return
    spec, report = candidate["spec"], candidate["report"]
    with st.container(border=True):
        st.markdown(f"#### 🧠 New tool: `{spec['name']}`")
        st.write(spec["description"])
        st.markdown("**Inputs:** " + ", ".join(f"`{k}` ({v['type']}) – {v['description']}"
                                               for k, v in spec["parameters"]["properties"].items()))
        rows = []
        for detail in report["details"]:
            rows.append({"": "✓" if detail["passed"] else "✗", "inputs": str(detail["inputs"]),
                         "expected": str(detail["expected"]),
                         "got": str(detail.get("error") or detail.get("actual"))})
        st.dataframe(rows, hide_index=True, width="stretch",
                     alt="Test results of the new tool: each example's inputs, expected value and the code's answer")
        st.markdown(f"Tests **{report['passed']}/{report['total']}** · Safety "
                    + ("**OK**" if report["safe"] else "**problems:** " + "; ".join(report["problems"][:5])))
        for correction in candidate.get("corrections") or []:
            st.warning(f"Expected value corrected after review: {correction['inputs']} → "
                       f"{correction['new_expected']} (not {correction['old_expected']})")
        with st.expander("Show the code"):
            st.code(candidate["code"], language="python")
        cases = tool_learning.disagreements(candidate) if not candidate["ok"] else []
        if cases and report["passed"] >= 1:
            st.info("The code and some examples disagree – you decide which is right:")
            choices = {}
            for case in cases:
                choices[case["index"]] = st.segmented_control(
                    f"{case['inputs']}: code says **{case['actual']}**, example says **{case['expected']}**",
                    ["the code", "the example"], key=f"case_{case['index']}")
            if st.button("Apply my decisions"):
                trust = [index for index, choice in choices.items() if choice == "the code"]
                if trust:
                    tool_learning.accept_code_results(candidate, trust)
                st.rerun()
        left, right = st.columns(2)
        if left.button("Save this tool", icon=":material/save:", disabled=not candidate["ok"], type="primary"):
            try:
                existing = {tool["name"] for tool in tool_learning.list_tools()}
                saved = tool_learning.save_tool(candidate, replace=spec["name"] in existing)
                run_engine(a5.record_learned_tool, saved["name"])
                ss.learn_candidate = None
                add_reply(f"🧠 Saved **{saved['name']}** ({saved['tests']} tests passed). Similar questions will use it.")
            except ToolboxError as error:
                st.error(str(error))
        if right.button("Discard", icon=":material/delete:"):
            ss.learn_candidate = None
            st.rerun()


# ---------------------------------------------------------------------------
# Page parts
# ---------------------------------------------------------------------------
def qr_pdf(png):
    """
    A QR code picture as a one-page PDF (the web app's downloads are always PDF).

    Inputs:
        png (bytes): The QR code as PNG.

    Returns:
        bytes: The PDF (the PNG itself if the picture could not be converted, so the button still works).
    """
    try:
        import io as _io
        from PIL import Image
        picture = Image.open(_io.BytesIO(png)).convert("RGB")
        page = Image.new("RGB", (picture.width + 80, picture.height + 80), "white")
        page.paste(picture, (40, 40))
        out = _io.BytesIO()
        page.save(out, format="PDF", resolution=150)
        return out.getvalue()
    except Exception:                                   # a broken picture must not break the page
        return png


def files_panel():
    """
    The "📁 Your files" part of the left panel (Chat page only): upload any number of files (every type the
    document reader supports), add a database table as a CSV file (read-only, webui/db_input.py), see them,
    delete one or all.

    Inputs:
        None (reads and updates the session).

    Returns:
        None.
    """
    ss = st.session_state
    st.markdown("### 📁 Your files <span style='font-size:.75rem;color:#64748B'>(optional)</span>",
                unsafe_allow_html=True)
    uploads = st.file_uploader(f"Drop files here – up to {MAX_FILES}, {MAX_FILE_MB} MB each",
                               type=allowed_extensions(), accept_multiple_files=True,
                               key=f"uploader_{ss.uploader_key}")
    if uploads:
        with st.spinner("Reading your files…"):
            ss.last_upload_report = save_uploads([(u.name, u.getvalue()) for u in uploads], ss.folder,
                                                 ss.fingerprints)
            try:
                ss.engine["index"].refresh()
            except ToolboxError:
                pass
            for report in ss.last_upload_report:       # database: the file and its text
                if report["status"] == "saved":
                    document = ss.engine["index"].document(report["saved_as"])
                    if document:
                        record("file_uploaded", document)
        ss.uploader_key += 1
        st.rerun()
    for report in ss.last_upload_report:
        if report["status"] == "duplicate":
            st.caption(f"↺ {report['name']}: {report['reason']}")
        elif report["status"] == "refused":
            st.caption(f"✗ {report['name']}: {report['reason']}")
    overview = files_overview()
    for item in overview["files"]:
        details = ", ".join(f"{item[k] if not isinstance(item[k], list) else len(item[k])} {k}"
                            for k in ("pages", "sheets", "slides") if k in item)
        left, right = st.columns([5, 1])
        left.markdown(f'<span class="chip">✓ {html.escape(item["file"])} · {html.escape(details or item["kind"])}'
                      '</span>', unsafe_allow_html=True)
        if right.button("", icon=":material/delete:", key=f"del_{item['file']}", help=f"Remove {item['file']}"):
            delete_files([item["file"]])
            st.rerun()
    for name, message in overview["errors"].items():
        st.markdown(f'<span class="chip bad">⚠ {html.escape(name)}</span>', unsafe_allow_html=True)
        st.caption(html.escape(message[:160]))
    with st.expander("🗄️ Add a table from a database", expanded=False):
        found = db_input.database_box("chat", "a data file")
        if found and st.button("Add it to my files", icon=":material/upload_file:", key="chat_db_add"):
            ss.last_upload_report = save_uploads([(found["name"], db_source.rows_to_csv(found["result"]))],
                                                 ss.folder, ss.fingerprints)
            try:
                ss.engine["index"].refresh()
            except ToolboxError:
                pass
            st.rerun()
    if overview["files"] and st.button("Delete all my files", icon=":material/delete_sweep:"):
        delete_files()
        ss.last_upload_report = []
        st.rerun()


def render_sidebar(secrets, chat=True):
    """
    Draw the left panel: persona and avatar, AI model, settings, AI status, usage and - on the Chat page only -
    the files panel (uploads) and the session actions. main() calls it on every page. Uploading is only offered
    on the Chat page (the अनुवाद and Calculator pages have their own upload box; the tool pages have none).

    Inputs:
        secrets (dict): From load_secrets().
        chat (bool):    True on the Chat page: also show the files panel, "Clear chat" and "Download chat (PDF)".

    Returns:
        None.
    """
    ss = st.session_state
    with st.sidebar:
        st.markdown("### 🎭 Persona")
        groups = {"everyday": "Everyday", "DC": "DC heroes", "Marvel": "Marvel heroes"}
        st.segmented_control("Role type", list(groups), format_func=groups.get, key="role_group", required=True,
                             default="everyday")
        group = ss.get("role_group") or "everyday"
        if group == "everyday":
            everyday = dict(PRESET_ROLES)
            everyday.update({key: data[2] for key, data in personas.EXTRA_ROLES.items()})
            labels = {key: f"{avatar.THEMES[key]['emoji']} {avatar.THEMES[key]['label']}" for key in PRESET_ROLES}
            labels.update({key: f"{data[1]} {data[0]}" for key, data in personas.EXTRA_ROLES.items()})
            preset = st.selectbox("Choose a role", list(everyday), format_func=labels.get, key="preset_role")
            chosen = everyday[preset]
        else:
            heroes = {h["key"]: h for h in personas.heroes(group)}
            pick = st.selectbox("Choose a hero", list(heroes), key=f"preset_hero_{group}",
                                format_func=lambda k: f"{heroes[k]['emoji']} {heroes[k]['name']}")
            chosen = personas.role_text(pick)
            st.caption(f"*{heroes[pick]['tagline']}* – the whole page takes on {heroes[pick]['name']}'s colours, "
                       "fonts and emblem.")
        custom = st.text_input("…or describe your own role", placeholder="e.g. a strict maths teacher", max_chars=200)
        if st.button("Apply role", type="primary"):
            ss.role = (personas.resolve_role(custom.strip()) if custom.strip() else chosen)[:200]
            ss.expression = "happy"
            current = recorder()
            if current is not None:               # a new role starts a new saved conversation
                current.set_role(ss.role, avatar.detect_theme(ss.role))
                current.conversation_id = None
            ss.messages.append({"role": "assistant", "content": f"Hello! From now on I am **{ss.role}**. "
                                "Ask me anything – files are optional.", "events": [], "sources": [], "qr": [],
                                "expression": "happy", "error": False, "via": "", "seconds": None, "learn_hint": False,
                                "time": datetime.now().strftime("%H:%M")})
            st.rerun()
        with st.expander("🎨 Avatar style"):
            themes = ["auto"] + list(avatar.THEMES)
            ss.theme_choice = st.selectbox("Look", themes, index=themes.index(ss.theme_choice),
                                           format_func=lambda k: "Automatic (from the role)" if k == "auto"
                                           else f"{avatar.THEMES[k]['emoji']} {avatar.THEMES[k]['label']}")
            ss.skin = st.selectbox("Skin tone", list(avatar.SKIN_TONES), index=list(avatar.SKIN_TONES).index(ss.skin))
            ss.hair = st.selectbox("Hair colour", list(avatar.HAIR_COLOURS),
                                   index=list(avatar.HAIR_COLOURS).index(ss.hair))
            modes = {"drawn": "Drawn character", "emoji": "Emoji", "upload": "My own picture"}
            ss.avatar_mode = st.radio("Avatar type", list(modes), format_func=modes.get,
                                      index=list(modes).index(ss.avatar_mode), horizontal=False)
            if ss.avatar_mode == "emoji":
                ss.avatar_emoji = st.text_input("Emoji", value=ss.avatar_emoji, max_chars=4) or "🤖"
            elif ss.avatar_mode == "upload" and not chat:      # uploads only on the Chat page
                st.caption("Upload your own picture on the Chat page.")
            elif ss.avatar_mode == "upload":
                picture = st.file_uploader("Picture (PNG/JPG, max 2 MB)", type=["png", "jpg", "jpeg"], key="avatar_pic")
                if picture is not None and picture.size <= 2 * 1024 * 1024:
                    ss.avatar_upload = picture.getvalue()

        if chat:                                  # the files panel belongs to the Chat page only
            files_panel()

        model_ui.model_picker()                   # 🧠 AI model: Automatic / OpenAI / Ollama + model + downloads


        st.markdown("### ⚙️ Settings")
        if "look_mode" not in ss:                 # the widgets start from the saved preferences
            ss.look_mode = ss.get("pref_look", "role")
        if "font_size" not in ss:
            ss.font_size = ss.get("pref_font", "medium")
        st.segmented_control("Page look", list(session.LOOKS), format_func=session.LOOKS.get, key="look_mode",
                             required=True,
                             help="Match my role: the colours, fonts and background follow the assistant's role "
                                  "(a chef gets warm oranges, an astronaut a dark starry page ...).")
        st.select_slider("Text size", list(session.SIZES), format_func=session.SIZES.get, key="font_size")
        session.sync_preferences()
        ss.engine["memory"] = st.toggle("Remember the conversation", value=ss.engine["memory"])
        ss.engine["redact"] = st.toggle("Hide ID numbers from the AI (privacy)", value=ss.engine["redact"])
        chain = ss.chain
        if chain is not None:
            st.caption("🤖 " + chain.describe())
            for name, entry in chain.usage().items():
                if entry.get("limit"):
                    used = entry["total_tokens"]
                    st.progress(min(used / entry["limit"], 1.0), text=f"{entry['label']}: {used:,} / {entry['limit']:,} tokens")
        else:
            st.caption("🤖 No AI configured – quick commands still work.")

        if not chat:                              # the chat's own actions belong on the Chat page
            return
        st.markdown("### 🧹 Session")
        if st.button("Clear chat"):
            ss.messages, ss.history = [], [{"role": "system", "content": ""}]
            ss.engine["last_groups"], ss.expression = [], "idle"
            current = recorder()
            if current is not None:               # the next message starts a new saved conversation
                current.conversation_id = None
            st.rerun()
        with st.expander("⬇️ Download chat (PDF)", expanded=False):
            chat = chat_export.make_chat(chat_export.from_web(ss.messages), f"{APP_TITLE} chat", ss.role,
                                         session.current_look())
            downloads.download_box(chat, "chat")


def transcript_markdown():
    """
    The conversation as a Markdown document for download.

    Inputs:
        None.

    Returns:
        str: The transcript.
    """
    ss = st.session_state
    lines = [f"# {APP_TITLE} conversation", f"Role: {ss.role}", f"Saved: {datetime.now():%Y-%m-%d %H:%M}", ""]
    for message in ss.messages:
        who = "You" if message["role"] == "user" else "Assistant"
        lines += [f"**{who}:**", message.get("content", ""), ""]
        if message.get("sources"):
            lines += ["Sources: " + "; ".join(message["sources"]), ""]
    return "\n".join(lines)


def render_messages():
    """
    Show the chat history: bubbles with avatars, tool steps, sources, QR images, badges, learn button.

    Inputs:
        None.

    Returns:
        None.
    """
    ss = st.session_state
    for number, message in enumerate(ss.messages):
        if message["role"] == "user":
            with st.chat_message("user", avatar=USER_AVATAR):
                st.markdown(message["content"])
            continue
        with st.chat_message("assistant", avatar=bubble_avatar(message.get("expression", "idle"))):
            if message.get("error"):
                st.error(message["content"])
            elif message.get("content"):
                st.markdown(message["content"])
            for png in message.get("qr") or []:
                st.image(png, width=220, caption="Scan with a phone camera",
                         alt="QR code for the requested text, ready to scan with a phone camera")
                st.download_button("Download QR code (PDF)", data=lambda picture=png: qr_pdf(picture),
                                   file_name="qr_code.pdf", mime="application/pdf",
                                   icon=":material/picture_as_pdf:", key=f"qr_{number}_{id(png)}")
            badges = []
            if message.get("seconds"):
                badges.append(f"⏱ {message['seconds']:.1f}s")
            if message.get("via"):
                badges.append(f"via {message['via']}")
            if message.get("time"):
                badges.append(message["time"])
            chips = "".join(f'<span class="chip">📄 {html.escape(source)}</span>' for source in message.get("sources", []))
            if chips or badges:
                st.markdown(chips + "".join(f'<span class="badge">{html.escape(b)}</span>' for b in badges),
                            unsafe_allow_html=True)
            steps = [e for e in message.get("events", []) if e.get("kind") != "qr"]
            if steps:
                with st.expander(f"🔧 How I worked it out ({len(steps)} step{'s' if len(steps) != 1 else ''})"):
                    for event in steps:
                        st.markdown(f"- `{describe_event(event)}`")
            if message.get("learn_hint") and ss.admin and number == len(ss.messages) - 1:
                if st.button("Learn a tool for questions like this", icon=":material/lightbulb:", key=f"learn_{number}"):
                    start_learning()


def render_welcome():
    """
    Show the welcome card when the chat is empty (both ways of using the assistant).

    Inputs:
        None.

    Returns:
        None.
    """
    st.markdown(
        '<div class="welcome"><h3>👋 Ask me anything – files are optional</h3>'
        "<b>Just ask:</b> “What is 17% of 2,340?” · “Time in Tokyo?” · “Make me a 6-digit PIN” · "
        "“Explain photosynthesis simply”<br><br>"
        "<b>Or add files</b> (📁 on the left – PDF, Word, Excel, PowerPoint, images, e-mail …, many at once) and ask: "
        "“Summarise my files” · “Compare the totals in both invoices” · “What does the receipt say?”</div>",
        unsafe_allow_html=True)


def render_quick_actions():
    """
    Show the quick-action buttons for files (only when files exist) and the "Ask about" selector. The password,
    dice and world-clock buttons are gone: those have their own pages (typed requests still work in the chat).

    Inputs:
        None.

    Returns:
        None. A clicked action is stored in st.session_state.pending.
    """
    ss = st.session_state
    files = [item["file"] for item in files_overview()["files"]]
    if not files:                                       # nothing to act on yet
        return
    actions = [("Summarise my files", ":material/summarize:", "Summarise my files"),
               ("List my files", ":material/folder_open:", "List my files")]
    row = st.container(horizontal=True)
    for label, icon, text in actions:
        if row.button(label, icon=icon, key=f"qa_{label}"):
            ss.pending = text
            st.rerun()
    if files:
        options = ["All files"] + files
        current = ss.engine.get("file_filter") or "All files"
        choice = st.selectbox("Ask about", options, index=options.index(current) if current in options else 0)
        ss.engine["file_filter"] = None if choice == "All files" else choice


def apply_page_look():
    """
    Add the page look for the current role (colours, fonts, background) and the chosen text size.

    Streamlit's own theme cannot change while the app runs, so the look is a small style block
    (toolbox/role_themes.py; every look is checked for readable contrast). It is added on every run,
    so a new role or a new setting shows at once.

    Inputs:
        None (reads the role/look choice, "Page look" and "Text size" from the session).

    Returns:
        str: The theme key in use.
    """
    return session.apply_look()


def chat_page():
    """
    The Chat page: header, messages, quick actions, chat input (the left panel is drawn by main()).

    Inputs:
        None.

    Returns:
        None.
    """
    global HERO
    apply_page_look()
    HERO = st.empty()
    HERO.markdown(hero_html(), unsafe_allow_html=True)
    if not st.session_state.messages:
        render_welcome()
    render_messages()
    render_learning_card()
    render_quick_actions()
    question = st.chat_input("Ask anything, or type / for commands – files are optional")
    if st.session_state.pending:
        question, st.session_state.pending = st.session_state.pending, None
    if question:
        process_message(question)


def sync_google_sign_in():
    """
    Turn a completed "Sign in with Google" (st.user) into an account session.

    Inputs:
        None.

    Returns:
        None.
    """
    ss = st.session_state
    if ss.get("user") or not session.google_signed_in():
        return
    try:
        email_verified = st.user.get("email_verified", True)
        user = auth.google_sign_in(st.user.get("email"), name=st.user.get("name"),
                                   email_verified=bool(email_verified), ip=session.client_ip())
        session.set_user(user)
    except ToolboxError as error:
        ss.google_error = str(error)


def build_pages():
    """
    The pages this visitor may open: Sign in (signed out), or Chat, अनुवाद (translation), Calculator, Strong password,
    Roll dice, World clock, My account and -
    for admins - Admin.

    Inputs:
        None.

    Returns:
        list[st.Page]: The pages for st.navigation.
    """
    if not st.session_state.get("user"):
        return [st.Page("app_pages/sign_in.py", title="Sign in", icon=":material/login:", default=True,
                        help="Sign in with your e-mail and password or an e-mailed code, create an account, "
                             "or reset a forgotten password.")]
    pages = [st.Page(chat_page, title="Chat", icon=":material/chat:", default=True,
                     help="Talk to the assistant: questions, maths, time, passwords, QR codes and your own files."),
             st.Page("app_pages/translate.py", title="अनुवाद", icon="🪔",
                     help="Translate between 21 Indian languages, English, Russian, Chinese, Japanese, French and "
                          "more, and change scripts. In the Vedic look."),
             st.Page("app_pages/calculator.py", title="Calculator", icon=":material/calculate:",
                     help="Every maths, physics, chemistry and computer-science calculator, primary school to PhD, "
                          "with a ready-filled form. Worked out by the toolbox: no AI, no tokens."),
             st.Page("app_pages/password.py", title="Strong password", icon=":material/password:",
                     help="Make passwords, passphrases and PINs with the secure random generator, or check how "
                          "strong a password is. Nothing is sent to an AI; passwords themselves are never saved."),
             st.Page("app_pages/dice.py", title="Roll dice", icon=":material/casino:",
                     help="Roll any number of dice with any number of sides; see the total and the chances."),
             st.Page("app_pages/world_clock.py", title="World clock", icon=":material/schedule:",
                     help="The time now in the cities you choose, and a converter between time zones."),
             st.Page("app_pages/account.py", title="My account", icon=":material/account_circle:",
                     help="Your token allowance and usage, requests for more tokens, profile, look, password "
                          "and earlier conversations.")]
    if st.session_state.get("admin"):
        pages.append(st.Page("app_pages/admin.py", title="Admin", icon=":material/admin_panel_settings:",
                             help="Admins only: usage dashboard, token renewal requests, accounts and the audit log."))
    return pages


def main():
    """
    Start the web app: settings, database, visitor session, sign-in state, navigation, then the page.

    Inputs:
        None.

    Returns:
        None.
    """
    try:                                                  # load the 1,070 calculators in the background, once
        from toolbox import warmup
        warmup.start_once()
    except Exception:                                     # a warm-up is a bonus, never a reason to fail
        pass
    previous = st.session_state                           # the tab icon follows the role (🦇 for Batman ...)
    try:
        icon = hero_themes.tab_icon(previous.get("role", ""), session.current_theme()) if "role" in previous else "🤖"
    except Exception:
        icon = "🤖"
    st.set_page_config(page_title=f"{APP_TITLE} – AI chat assistant", page_icon=icon, layout="centered")
    st.markdown(CSS, unsafe_allow_html=True)
    load_secrets()
    cleanup_old_sessions()
    ready, problem = database_ready()
    if not ready:
        st.error(f"The app's database cannot be opened, so nobody can sign in right now. ({problem})")
        st.stop()
    init_session()
    touch_session()
    sync_google_sign_in()
    if session.refresh_user():
        attach_account()
        model_ui.apply_starting_choice()          # the account's saved AI model (or the admin's defaults)
    page = st.navigation(build_pages(), position="top")
    responsive.apply()                            # phones and tablets: a comfortable layout (webui/responsive.py)
    if st.session_state.get("user"):
        try:                                      # the same left panel on every page
            render_sidebar(load_secrets(), chat=page.title == "Chat")
        except Exception as error:                # a broken panel must not hide the page itself
            st.sidebar.error(f"The left panel could not be shown: {type(error).__name__}: {str(error)[:200]}")
        session.account_box()
    page.run()


HERO = None

if __name__ == "__main__":
    main()
