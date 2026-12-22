"""
tests/test_model_picker.py

Tests for choosing AI models in the web app:
  - toolbox/model_policy.py: settings (database first, then .env), saving (admins only, names checked),
    who may use which model (premium models, allowed list, local models must be downloaded), the
    starting choice, applying a choice to a chain, the picture model, the OpenAI model list cache
  - the database upgrade: an OLD database (schema 1, without the new columns) is upgraded without
    losing data
  - the web app (Streamlit AppTest, fake AI, fake Ollama server, throwaway database):
      a user sees no expensive models; picking a model switches their chain and is saved on the account;
      the next session starts with it; Ollama shows only downloaded models to users;
      an admin downloads a local model from the sidebar (live progress) and is switched to it;
      the Admin page "Models" tab saves default / allowed models and the picture model

How to run (from any folder):  python tests/test_model_picker.py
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

import http.server
import json
import logging
import os
import shutil
import socketserver
import sqlite3
import sys
import tempfile
import threading
import time
from pathlib import Path
from types import SimpleNamespace as NS

sys.path.insert(0, PROJECT_ROOT)
os.chdir(PROJECT_ROOT)
logging.getLogger("streamlit").setLevel(logging.ERROR)
TEMP = Path(tempfile.mkdtemp(prefix="assistant5_picker_test_"))
os.environ["DATABASE_URL"] = f"sqlite:///{(TEMP / 'picker.db').as_posix()}"
for name in ("DEFAULT_OPENAI_MODEL", "OPENAI_MODEL", "DEFAULT_OLLAMA_MODEL", "PICTURE_MODEL", "VISION_MODEL",
             "ALLOW_PREMIUM_MODELS", "ADMIN_EMAILS", "MODEL"):
    os.environ.pop(name, None)

from streamlit.testing.v1 import AppTest

from toolbox import ToolboxError, ai_provider as ap, auth, database, model_catalog, model_policy as mp
from toolbox import ollama_manager as om

fails = 0
APP_FILE = str(Path(PROJECT_ROOT) / "app.py")
SMALL = {"gpu": "GTX 1650", "vram_gb": 4.0, "ram_gb": 15.8, "disk_free_gb": 57.9, "models_folder": "x"}
INSTALLED = {"qwen3:4b": ["completion", "tools", "thinking"]}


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


def refused(label, function, contains=""):
    """
    Check that a call raises ToolboxError with some text in the message.

    Inputs:
        label (str): name of the check
        function (callable): called with no arguments
        contains (str): text the message must contain

    Returns:
        None.
    """
    global fails
    try:
        function()
    except ToolboxError as error:
        if contains.lower() not in str(error).lower():
            fails += 1
            print(f"FAIL {label}: {error!r} does not contain {contains!r}")
        return
    fails += 1
    print(f"FAIL {label}: no error raised")


class FakeOllama(http.server.BaseHTTPRequestHandler):
    """
    A tiny Ollama stand-in: /api/version, /api/tags and a quick /api/pull.

    Inputs (constructor):
        Supplied by http.server.

    Output:
        A request handler.
    """

    def _send(self, data):
        """
        Send JSON.

        Inputs:
            data (dict): The answer.

        Returns:
            None.
        """
        body = json.dumps(data).encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        """
        Version and installed models.

        Inputs:
            None.

        Returns:
            None.
        """
        if self.path == "/api/version":
            self._send({"version": "test"})
        else:
            self._send({"models": [{"name": n, "size": 2_500_000_000, "capabilities": c,
                                    "details": {"family": n.split(":")[0]}} for n, c in INSTALLED.items()]})

    def do_POST(self):
        """
        A quick download.

        Inputs:
            None.

        Returns:
            None.
        """
        name = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0))).get("model")
        self.send_response(200)
        self.end_headers()
        for done in (1, 2, 3):
            self.wfile.write((json.dumps({"status": "pulling", "digest": "sha256:a", "total": 3,
                                          "completed": done}) + "\n").encode())
            self.wfile.flush()
            time.sleep(0.05)
        INSTALLED[name] = ["completion", "tools", "vision"]
        self.wfile.write(b'{"status": "success"}\n')

    def log_message(self, *args):
        """
        Stay quiet.

        Inputs:
            *args: Ignored.

        Returns:
            None.
        """


class Server(socketserver.ThreadingMixIn, socketserver.TCPServer):
    """
    A threaded test server.

    Inputs (constructor):
        address, handler: As for socketserver.TCPServer.

    Output:
        The server.
    """
    daemon_threads = True


def fake_chain():
    """
    A chain with a fake OpenAI and a fake Ollama provider (both always answer "ok").

    Inputs:
        None.

    Returns:
        ai_provider.ProviderChain: The chain.
    """
    def create(**kwargs):
        """
        Answer "ok".

        Inputs:
            **kwargs: The request.

        Returns:
            object: A chat completion.
        """
        return NS(choices=[NS(message=NS(content="ok", tool_calls=None))],
                  usage=NS(prompt_tokens=1, completion_tokens=1, total_tokens=2))

    client = NS(chat=NS(completions=NS(create=create)), models=NS(list=lambda: NS(data=[])))
    cloud = ap.Provider("openai", "https://api.openai.com/v1", "test-key-not-real", "gpt-6-luna", client=client)
    local = ap.Provider("ollama", "http://localhost:11434/v1", "ollama", "qwen3:4b", client=client)
    for provider in (cloud, local):
        provider.status = {"available": True, "reason": "ready"}
    return ap.ProviderChain([cloud, local])


def open_app(user):
    """
    Open the app signed in as a user, with the fake chain.

    Inputs:
        user (dict): The public user.

    Returns:
        AppTest: The app after its first run.
    """
    at = AppTest.from_file(APP_FILE, default_timeout=60)
    at.session_state["_test_chain"] = fake_chain()
    at.session_state["user"] = user
    at.run()
    return at


server = Server(("127.0.0.1", 0), FakeOllama)
threading.Thread(target=server.serve_forever, daemon=True).start()
os.environ["OLLAMA_URL"] = f"http://127.0.0.1:{server.server_address[1]}"
real = (om.registry_size, model_catalog.detect_hardware)
om.registry_size = lambda name, timeout=15: 3.32
model_catalog.detect_hardware = lambda refresh=False: dict(SMALL)

try:
    # ---------------- database upgrade from schema 1 ----------------
    old_path = TEMP / "old.db"
    connection = sqlite3.connect(old_path)
    connection.execute("CREATE TABLE users (id INTEGER PRIMARY KEY, email VARCHAR(254) NOT NULL UNIQUE, "
                       "password_hash VARCHAR(300), is_verified BOOLEAN NOT NULL, role VARCHAR(16) NOT NULL, "
                       "status VARCHAR(16) NOT NULL, display_name VARCHAR(120), preferred_role VARCHAR(200), "
                       "theme_mode VARCHAR(16), font_size VARCHAR(8), avatar_settings JSON, created_at DATETIME "
                       "NOT NULL, last_login_at DATETIME)")
    connection.execute("CREATE TABLE schema_version (version INTEGER PRIMARY KEY, applied_at DATETIME NOT NULL)")
    connection.execute("INSERT INTO schema_version VALUES (1, '2026-12-20')")
    connection.execute("INSERT INTO users (email, is_verified, role, status, created_at) VALUES "
                       "('old@example.com', 1, 'user', 'active', '2026-12-20')")
    connection.commit()
    connection.close()
    old_engine = database.get_engine(f"sqlite:///{old_path.as_posix()}")
    old_user = database.get_user_by_email("old@example.com", engine=old_engine)
    check("old data kept after upgrade", old_user["email"], "old@example.com")
    check("new columns added", ("preferred_model" in old_user, old_user.get("preferred_model")), (True, None))
    database.update_user(old_user["id"], engine=old_engine, preferred_provider="openai", preferred_model="gpt-4o-mini")
    check("new columns usable", database.get_user(old_user["id"], engine=old_engine)["preferred_model"], "gpt-4o-mini")
    check("current schema version recorded", sqlite3.connect(old_path).execute("select max(version) from schema_version")
          .fetchone()[0], database.SCHEMA_VERSION)
    old_engine.dispose()

    # ---------------- model_policy: settings ----------------
    admin = auth.public_user(database.create_user("boss@example.com", role="admin", is_verified=True))
    user = auth.public_user(database.create_user("user@example.com", is_verified=True))
    check("no settings yet", mp.settings(), {"default_openai_model": None, "default_ollama_model": None,
                                             "picture_model": None, "allowed_openai_models": [], "allow_premium": False})
    os.environ.update(DEFAULT_OPENAI_MODEL="gpt-4o-mini", MODEL="qwen3:4b", ALLOW_PREMIUM_MODELS="yes")
    check(".env fallbacks", (mp.settings()["default_openai_model"], mp.settings()["default_ollama_model"],
                             mp.settings()["allow_premium"]), ("gpt-4o-mini", "qwen3:4b", True))
    for name in ("DEFAULT_OPENAI_MODEL", "MODEL", "ALLOW_PREMIUM_MODELS"):
        os.environ.pop(name)
    refused("only admins save settings", lambda: mp.save_settings(user["id"], allow_premium=True), "only an admin")
    refused("invalid model name", lambda: mp.save_settings(admin["id"], default_openai_model="bad; name"), "not a valid")
    refused("unknown setting", lambda: mp.save_settings(admin["id"], colour="red"), "unknown")
    saved = mp.save_settings(admin["id"], default_openai_model="gpt-4o-mini", picture_model="qwen3.5:4b",
                             allowed_openai_models=["gpt-6-luna", "gpt-4o-mini"])
    check("settings saved", (saved["default_openai_model"], saved["picture_model"], saved["allowed_openai_models"]),
          ("gpt-4o-mini", "qwen3.5:4b", ["gpt-4o-mini", "gpt-6-luna"]))
    check("audit has the change", "change_setting" in {r["action"] for r in database.list_audit()}, True)
    check("picture model applied", (mp.apply_picture_model(), os.environ.get("VISION_MODEL")),
          ("qwen3.5:4b", "qwen3.5:4b"))

    # ---------------- model_policy: who may use what ----------------
    policy = mp.settings()
    check("allowed list", (mp.may_use(user, "openai", "gpt-6-luna", policy)[0],
                           mp.may_use(user, "openai", "gpt-5.4-nano", policy)[0]), (True, False))
    open_policy = dict(policy, allowed_openai_models=[])
    check("premium refused for users", mp.may_use(user, "openai", "gpt-6.3-astra", open_policy)[0], False)
    check("budget allowed for users", mp.may_use(user, "openai", "gpt-5.4-nano", open_policy)[0], True)
    check("premium when allowed", mp.may_use(user, "openai", "gpt-6.3-astra", dict(open_policy, allow_premium=True))[0],
          True)
    check("admins may use anything", mp.may_use(admin, "openai", "gpt-5.4-pro", policy)[0], True)
    check("terminal owner may use anything", mp.may_use(None, "openai", "gpt-5.4-pro", policy)[0], True)
    check("users: local model must be downloaded", mp.may_use(user, "ollama", "qwen3.5:4b", policy, ["qwen3:4b"])[0],
          False)
    check("users: downloaded local model", mp.may_use(user, "ollama", "qwen3:4b", policy, ["qwen3:4b"])[0], True)
    check("no-tools model refused", mp.may_use(admin, "ollama", "gemma3:4b", policy)[0], False)
    check("embedding model refused", mp.may_use(admin, "ollama", "bge-m3", policy)[0], False)

    # ---------------- model_policy: starting choice and applying ----------------
    check("no saved choice -> auto", mp.starting_choice(user, policy), ("auto", None))
    check("saved allowed choice kept", mp.starting_choice(dict(user, preferred_provider="openai",
                                                               preferred_model="gpt-6-luna"), policy),
          ("openai", "gpt-6-luna"))
    check("saved choice no longer allowed -> auto", mp.starting_choice(dict(user, preferred_provider="openai",
                                                                            preferred_model="gpt-5.4-nano"), policy),
          ("auto", None))
    chain = fake_chain()
    check("apply OpenAI choice", (mp.apply_choice(chain, user, "openai", "gpt-6-luna", policy), chain.forced),
          ("OpenAI gpt-6-luna", "openai"))
    refused("apply refused choice", lambda: mp.apply_choice(chain, user, "openai", "gpt-5.4", policy), "not allowed")
    check("refused choice changes nothing", chain.model_of("openai"), "gpt-6-luna")
    mp.apply_choice(chain, user, "auto", None, policy)
    check("auto uses the admin default", (chain.forced, chain.model_of("openai")), (None, "gpt-4o-mini"))
    refused("local model not downloaded", lambda: mp.apply_choice(chain, user, "ollama", "qwen3.5:4b", policy,
                                                                  ["qwen3:4b"]), "not downloaded")
    one = ap.ProviderChain([chain.providers[0]])
    refused("provider not set up", lambda: mp.apply_choice(one, user, "ollama", "qwen3:4b", policy), "not set up")
    calls = []
    lister = NS(base_url="https://test.example/v1", client=lambda: NS(models=NS(
        list=lambda: calls.append(1) or NS(data=[NS(id="gpt-6-luna"), NS(id="gpt-4o-mini")]))))
    check("OpenAI ids listed", mp.openai_model_ids(lister), {"gpt-6-luna", "gpt-4o-mini"})
    mp.openai_model_ids(lister)
    check("OpenAI ids remembered", len(calls), 1)
    broken = NS(base_url="https://broken.example/v1", client=lambda: (_ for _ in ()).throw(RuntimeError("offline")))
    check("listing failure -> None", mp.openai_model_ids(broken), None)

    # ---------------- the web app: a user ----------------
    os.environ["MODEL"] = "qwen3:4b"           # the local default the fake Ollama has (not the real .env value)
    mp.save_settings(admin["id"], allowed_openai_models=[], default_openai_model=None, picture_model=None)
    at = open_app(user)
    check("app runs", [e.value for e in at.exception], [])
    check("picker providers", at.segmented_control(key="pick_provider").options, ["Automatic", "OpenAI", "Ollama"])
    at.segmented_control(key="pick_provider").set_value("openai").run()
    options = at.selectbox(key="pick_openai_model").options
    check("user sees cheap models", any(o.startswith("gpt-6-luna") for o in options), True)
    check("user sees no expensive models", any(o.startswith(("gpt-5.4 ", "gpt-6.3-astra", "gpt-5.4-pro"))
                                                for o in options), False)
    at.selectbox(key="pick_openai_model").set_value("gpt-4o-mini").run()
    chain = at.session_state["_test_chain"]
    check("chain switched", (chain.model_of("openai"), chain.forced), ("gpt-4o-mini", "openai"))
    saved_user = database.get_user(user["id"])
    check("choice saved on the account", (saved_user["preferred_provider"], saved_user["preferred_model"]),
          ("openai", "gpt-4o-mini"))
    at.segmented_control(key="pick_provider").set_value("ollama").run()
    check("users see only downloaded local models", at.selectbox(key="pick_ollama_model").options,
          [o for o in at.selectbox(key="pick_ollama_model").options if "installed" in o])
    check("local model applied", (chain.model_of("ollama"), chain.forced), ("qwen3:4b", "ollama"))
    again = open_app(auth.public_user(database.get_user(user["id"])))
    check("next session starts with the saved model",
          (again.session_state["_test_chain"].forced, again.session_state["_test_chain"].model_of("ollama")),
          ("ollama", "qwen3:4b"))
    check("no errors", [e.value for e in again.exception], [])

    # ---------------- the web app: an admin downloads a local model ----------------
    boss = open_app(admin)
    boss.segmented_control(key="pick_provider").set_value("ollama").run()
    check("admin sees models to download", any("download" in o for o in boss.selectbox(key="pick_ollama_model").options),
          True)
    boss.selectbox(key="pick_ollama_model").set_value("qwen3.5:4b").run()
    check("download card shown", boss.session_state["pick_download"], "qwen3.5:4b")
    boss.button(key="start_download").click().run()
    for _ in range(100):
        if not om.download_status()["running"]:
            break
        time.sleep(0.05)
    check("download finished", om.download_status()["status"], "done")
    boss.run()
    boss.run()
    boss_chain = boss.session_state["_test_chain"]
    check("admin switched to the downloaded model", (boss_chain.model_of("ollama"), boss_chain.forced),
          ("qwen3.5:4b", "ollama"))
    check("picker shows it", boss.session_state["pick_ollama_model"], "qwen3.5:4b")
    check("no errors after download", [e.value for e in boss.exception], [])

    # ---------------- the Admin page: Models tab ----------------
    boss.switch_page("app_pages/admin.py").run()
    check("admin page with Models tab", ("Models" in [t.label for t in boss.tabs], [e.value for e in boss.exception]),
          (True, []))
    check("installed models listed", any(b.key == "delete_qwen3.5:4b" for b in boss.button), True)
    boss.checkbox[[c.label for c in boss.checkbox].index("Let users pick expensive models too")].check()
    boss.button[[b.label for b in boss.button].index("Save model settings")].click().run()
    check("admin saved: premium allowed", mp.settings()["allow_premium"], True)
except Exception as error:                                    # an unexpected crash counts as a failure
    import traceback
    traceback.print_exc()
    fails += 1
    print(f"FAIL unexpected error: {type(error).__name__}: {error}")
finally:
    om.registry_size, model_catalog.detect_hardware = real
    server.shutdown()
    try:
        for cached in list(database._engines.values()):
            cached.dispose()
        database.reset_engines()
    except Exception:
        pass
    shutil.rmtree(TEMP, ignore_errors=True)

print(f"FAILURES: {fails}")
sys.exit(1 if fails else 0)
