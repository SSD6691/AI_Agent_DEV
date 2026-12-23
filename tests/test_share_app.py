"""
tests/test_share_app.py

Tests for sharing the app (share_app.py) and the files for other platforms:
  - the trycloudflare address is found in cloudflared's output
  - start_tunnel waits for the address (stand-in program, no network); a tunnel that prints no
    address gives a clear error; start_app passes APP_URL to the app; stop() ends processes
  - package_project makes a zip WITHOUT .env, secrets, the database, Input_Files, caches - also for
    the real project folder
  - notebooks/run_on_colab.ipynb is a valid notebook whose Python cells compile;
    notebooks/run_on_databricks.py is Databricks notebook source that compiles;
    app.yaml has the command and the secret resources; SHARING.md covers all five ways

How to run (from any folder):  python tests/test_share_app.py
It needs no network and prints "FAILURES: 0" when everything passes.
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

import json
import os
import shutil
import sys
import tempfile
import time
import zipfile
from pathlib import Path

sys.path.insert(0, PROJECT_ROOT)
import share_app

fails = 0
ROOT = Path(PROJECT_ROOT)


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


temp = Path(tempfile.mkdtemp(prefix="assistant5_share_test_"))
try:
    # ---------------- the address in cloudflared's output ----------------
    line = "2026-12-20T10:00:00Z INF |  https://silly-words-1234.trycloudflare.com                        |"
    check("url found", share_app.extract_url(line), "https://silly-words-1234.trycloudflare.com")
    check("no url", share_app.extract_url("INF Starting tunnel"), None)
    check("other sites ignored", share_app.extract_url("see https://example.com"), None)

    # ---------------- tunnel and app with stand-in programs ----------------
    fake_tunnel = [sys.executable, "-c",
                   "import time,sys; print('INF starting', flush=True); time.sleep(0.5); "
                   "print('INF |  https://test-link-42.trycloudflare.com  |', flush=True); time.sleep(30)"]
    started = time.time()
    process, url = share_app.start_tunnel(8501, command=fake_tunnel, timeout=20)
    check("tunnel address", url, "https://test-link-42.trycloudflare.com")
    check("tunnel still running", process.poll(), None)
    share_app.stop(process)
    check("tunnel stopped", process.poll() is not None, True)
    silent = [sys.executable, "-c", "print('ERR could not connect')"]
    try:
        share_app.start_tunnel(8501, command=silent, timeout=5)
        check("silent tunnel refused", "no error", "ShareError")
    except share_app.ShareError as error:
        check("silent tunnel explains", "could not connect" in str(error), True)
    try:
        share_app.start_tunnel(8501, command=[str(temp / "no-such-program.exe")], timeout=5)
        check("missing program refused", "no error", "ShareError")
    except share_app.ShareError as error:
        check("missing program hint", "cloudflared" in str(error), True)
    marker = temp / "app_url.txt"
    fake_app = [sys.executable, "-c", f"import os; open(r'{marker}', 'w').write(os.environ.get('APP_URL', ''))"]
    app_process = share_app.start_app(8599, "https://test-link-42.trycloudflare.com", command=fake_app)
    app_process.wait(timeout=30)
    check("APP_URL passed to the app", marker.read_text(), "https://test-link-42.trycloudflare.com")
    check("nothing listening -> not ready", share_app.wait_until_ready(8597, timeout=2), False)

    # ---------------- a busy port (e.g. another share window) ----------------
    import http.server
    import socketserver
    import threading as _threading

    class Health(http.server.BaseHTTPRequestHandler):
        """
        A stand-in for another app already using the port: answers every health check with 200.

        Inputs (constructor):
            Supplied by http.server.

        Output:
            A request handler.
        """

        def do_GET(self):
            """
            Answer 200 OK.

            Inputs:
                None.

            Returns:
                None.
            """
            self.send_response(200)
            self.end_headers()

        def log_message(self, *args):
            """
            Stay quiet.

            Inputs:
                *args: Ignored.

            Returns:
                None.
            """

    other = socketserver.TCPServer(("127.0.0.1", 0), Health)
    busy = other.server_address[1]
    _threading.Thread(target=other.serve_forever, daemon=True).start()
    try:
        check("busy port detected", share_app.port_is_free(busy), False)
        check("busy port skipped", share_app.free_port(busy) > busy, True)
        dead_app = share_app.start_app(busy, command=[sys.executable, "-c", "raise SystemExit(1)"])
        dead_app.wait(timeout=30)
        started_wait = time.time()
        check("stopped app is never reported live (even if another app answers)",
              share_app.wait_until_ready(busy, timeout=20, process=dead_app), False)
        check("and that is noticed at once", time.time() - started_wait < 3, True)
    finally:
        other.shutdown()
        other.server_close()
    share_app.stop(None)

    # ---------------- the clean zip ----------------
    project = temp / "project"
    for relative, text in {"app.py": "print(1)", "toolbox/tool.py": "x = 1", ".env": "OPENAI_API_KEY=sk-secret",
                           ".streamlit/secrets.toml": "x = 'secret'", ".streamlit/config.toml": "[theme]",
                           "data/assistant5.db": "db", "data/auth_secret.key": "key", "Input_Files/payslip.pdf": "pdf",
                           "Archive/old.py": "old", "toolbox/__pycache__/tool.cpython-312.pyc": "pyc",
                           ".venv/lib/x.py": "venv", ".env.example": "OPENAI_API_KEY=", "notes.log": "log"}.items():
        path = project / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    result = share_app.package_project(temp / "out.zip", root=project)
    names = sorted(zipfile.ZipFile(result["path"]).namelist())
    check("zip contents", names, ["assistant5/.env.example", "assistant5/.streamlit/config.toml",
                                  "assistant5/Input_Files/READ_ME_FIRST.txt", "assistant5/app.py",
                                  "assistant5/toolbox/tool.py"])
    check("zip file count", result["files"], 4)
    real = share_app.package_project(temp / "real.zip")
    real_names = zipfile.ZipFile(real["path"]).namelist()
    check("real zip has the app", {"assistant5/app.py", "assistant5/assistant_5.py", "assistant5/requirements.txt",
                                   "assistant5/share_app.py", "assistant5/notebooks/run_on_colab.ipynb"}
          <= set(real_names), True)
    leaked = [n for n in real_names if n.endswith(("/.env", "secrets.toml", ".db", ".key"))
              or n.startswith("assistant5/data/") or "/.venv/" in n or "/Archive/" in n or "__pycache__" in n
              or (n.startswith("assistant5/Input_Files/") and not n.endswith("READ_ME_FIRST.txt"))]
    check("real zip has no secrets or personal files", leaked, [])
    check("the phrase book is code data and is shared", "assistant5/toolbox/anuvada/data/phrases.json" in real_names, True)

    # ---------------- notebooks and app.yaml ----------------
    notebook = json.loads((ROOT / "notebooks" / "run_on_colab.ipynb").read_text(encoding="utf-8"))
    check("colab notebook format", (notebook["nbformat"], notebook["cells"][0]["cell_type"]), (4, "markdown"))
    for index, cell in enumerate(notebook["cells"]):
        if cell["cell_type"] != "code":
            continue
        source = "".join(cell["source"])
        # Colab turns "!command" / "%magic" lines into Python; a "pass" with the same indentation stands in here
        python = "\n".join((line[:len(line) - len(line.lstrip())] + "pass")
                           if line.lstrip().startswith(("!", "%")) else line for line in source.splitlines())
        try:
            compile(python, f"colab cell {index}", "exec")
        except SyntaxError as error:
            check(f"colab cell {index} compiles", str(error), "ok")
    colab_text = json.dumps(notebook)
    check("colab never prints secret values", "print(value" in colab_text or "print(os.environ[" in colab_text, False)
    databricks = (ROOT / "notebooks" / "run_on_databricks.py").read_text(encoding="utf-8")
    check("databricks source header", databricks.startswith("# Databricks notebook source"), True)
    check("databricks cells", databricks.count("# COMMAND ----------") >= 10, True)
    compile(databricks, "run_on_databricks.py", "exec")
    app_yaml = (ROOT / "app.yaml").read_text(encoding="utf-8")
    check("app.yaml command", 'command: ["streamlit", "run", "app.py"]' in app_yaml, True)
    check("app.yaml secret resources", all(f"valueFrom: {key}" in app_yaml
                                           for key in ("openai-api-key", "database-url", "auth-secret")), True)
    check("app.yaml has no secret values", "sk-" in app_yaml, False)
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    guide = readme.split("## 11. Appendix A: Sharing the app (step by step)", 1)[-1].split("## 12.", 1)[0]
    for topic in ("share_app.py", "Streamlit Community Cloud", "Neon", "Colab", "Databricks Apps", "App passwords"):
        check(f"the sharing guide (README Appendix A) covers {topic}", topic in guide, True)
    for old in ("SHARING.md", "MODELS.md", "LANGUAGES.md"):
        check(f"{old} folded into the README", (ROOT / old).exists(), False)
except Exception as error:                                    # an unexpected crash counts as a failure
    import traceback
    traceback.print_exc()
    fails += 1
    print(f"FAIL unexpected error: {type(error).__name__}: {error}")
finally:
    shutil.rmtree(temp, ignore_errors=True)

print(f"FAILURES: {fails}")
sys.exit(1 if fails else 0)
