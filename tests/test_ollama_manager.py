"""
tests/test_ollama_manager.py

Tests for toolbox/ollama_manager.py against a FAKE Ollama server (a small local web server that answers
like Ollama: /api/version, /api/tags, /api/pull streaming, /api/delete) - no internet, nothing downloaded:
  - server address (OLLAMA_URL, BASE_URL with /v1), status, installed models with capabilities
  - model names (qwen3 -> qwen3:latest, invalid names refused), is_installed
  - the plan before downloading: installed, disk space, GPU fit, embedding / no-tools warnings
  - downloading with progress (percent, speed, time left), errors explained (unknown model, offline)
  - background download: one at a time, cancel, the lock is released, on_done is called
  - ensure_model (ask first; no download when installed), delete_model, progress text
  - Ollama not installed / not on this computer: clear messages

How to run (from any folder):  python tests/test_ollama_manager.py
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

import http.server
import json
import os
import socketserver
import sys
import threading
import time

sys.path.insert(0, PROJECT_ROOT)
from toolbox import ollama_manager as om

fails = 0
SMALL = {"gpu": "GTX 1650", "vram_gb": 4.0, "ram_gb": 15.8, "disk_free_gb": 57.9, "models_folder": "x"}
INSTALLED = {"qwen3:4b": {"size": 2_497_293_931, "capabilities": ["completion", "tools", "thinking"]}}
LOADED = {}                       # models in memory (/api/ps): name -> {"size", "size_vram", "context_length"}
PRELOADED = []                    # (model, keep_alive) of every preload request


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


def raises(label, function, contains=""):
    """
    Check that a call raises OllamaError (with some text in the message).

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
    except om.OllamaError as error:
        if contains.lower() not in str(error).lower():
            fails += 1
            print(f"FAIL {label}: {error!r} does not contain {contains!r}")
        return
    except Exception as error:
        fails += 1
        print(f"FAIL {label}: raised {type(error).__name__}: {error}")
        return
    fails += 1
    print(f"FAIL {label}: no error raised")


class FakeOllama(http.server.BaseHTTPRequestHandler):
    """
    Answers like an Ollama server. Special model names: "missing:1b" (does not exist), "offline:1b"
    (no internet), "slow:1b" (a long download for the cancel test).

    Inputs (constructor):
        Supplied by http.server.

    Output:
        A request handler.
    """

    def _json(self, data, code=200):
        """
        Send a JSON answer.

        Inputs:
            data (dict): The answer.
            code (int): HTTP status.

        Returns:
            None.
        """
        body = json.dumps(data).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _body(self):
        """
        Read the request's JSON body.

        Inputs:
            None.

        Returns:
            dict: The body.
        """
        length = int(self.headers.get("Content-Length") or 0)
        return json.loads(self.rfile.read(length) or b"{}")

    def do_GET(self):
        """
        /api/version and /api/tags.

        Inputs:
            None.

        Returns:
            None.
        """
        if self.path == "/api/version":
            self._json({"version": "0.0-test"})
        elif self.path == "/api/tags":
            self._json({"models": [{"name": name, "model": name, "size": data["size"], "modified_at": "2026-12-21",
                                    "details": {"family": name.split(":")[0], "parameter_size": "4B"},
                                    "capabilities": data["capabilities"]} for name, data in INSTALLED.items()]})
        elif self.path == "/api/ps":
            self._json({"models": [dict(model, name=name) for name, model in LOADED.items()]})
        else:
            self._json({"error": "not found"}, 404)

    def do_POST(self):
        """
        /api/pull: stream progress lines like Ollama.

        Inputs:
            None.

        Returns:
            None.
        """
        body = self._body()
        name = body.get("model", "")
        if self.path == "/api/generate":                  # preload: an empty request loads the model
            PRELOADED.append((name, body.get("keep_alive")))
            LOADED[name] = {"size": 3_600_000_000, "size_vram": 2_390_000_000, "context_length": 8192}
            self._json({"done": True})
            return
        self.send_response(200)
        self.send_header("Content-Type", "application/x-ndjson")
        self.end_headers()

        def line(data):
            """
            Send one progress line.

            Inputs:
                data (dict): The line.

            Returns:
                None.
            """
            self.wfile.write((json.dumps(data) + "\n").encode())
            self.wfile.flush()

        try:
            line({"status": "pulling manifest"})
            if name.startswith("missing"):
                line({"error": "pull model manifest: file does not exist"})
                return
            if name.startswith("offline"):
                line({"error": "pull model manifest: dial tcp: lookup registry.ollama.ai: no such host"})
                return
            steps = 60 if name.startswith("slow") else 4
            for layer, total in (("sha256:aaa", 3_000_000), ("sha256:bbb", 1_000_000)):
                for step in range(1, steps + 1):
                    line({"status": f"pulling {layer[7:10]}", "digest": layer, "total": total,
                          "completed": total * step // steps})
                    time.sleep(0.05 if steps > 4 else 0.01)
            line({"status": "verifying sha256 digest"})
            line({"status": "writing manifest"})
            INSTALLED[name] = {"size": 4_000_000, "capabilities": ["completion", "tools"]}
            line({"status": "success"})
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            pass                                            # the client stopped reading (cancel)

    def do_DELETE(self):
        """
        /api/delete: remove a model.

        Inputs:
            None.

        Returns:
            None.
        """
        name = self._body().get("model", "")
        if INSTALLED.pop(name, None) is None:
            self._json({"error": f"model '{name}' not found"}, 404)
        else:
            self._json({})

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
    A threaded test server (one thread per request).

    Inputs (constructor):
        address, handler: As for socketserver.TCPServer.

    Output:
        The server.
    """
    daemon_threads = True
    allow_reuse_address = True


server = Server(("127.0.0.1", 0), FakeOllama)
threading.Thread(target=server.serve_forever, daemon=True).start()
os.environ["OLLAMA_URL"] = f"http://127.0.0.1:{server.server_address[1]}"
real_registry_size = om.registry_size
om.registry_size = lambda name, timeout=15: {"qwen3.5:4b": 3.32}.get(om.normalise(name))   # no internet in tests

try:
    # ---------------- server and models ----------------
    status = om.server_status()
    check("server running", (status["running"], status["version"], status["models"]), (True, "0.0-test", 1))
    check("ensure_server when running", om.ensure_server()["running"], True)
    models = om.installed_models()
    check("installed models", [(m["name"], m["size_gb"], m["capabilities"]) for m in models],
          [("qwen3:4b", 2.5, ["completion", "tools", "thinking"])])
    check("names", om.installed_names(), ["qwen3:4b"])
    check("normalise", (om.normalise("Qwen3:4B"), om.normalise("glm-ocr"), om.normalise("me/custom")),
          ("qwen3:4b", "glm-ocr:latest", "me/custom:latest"))
    raises("invalid name", lambda: om.normalise("bad name; rm"), "not a valid model name")
    check("is_installed", (om.is_installed("qwen3:4b"), om.is_installed("qwen3.5:4b"), om.is_installed("x y")),
          (True, False, False))

    # ---------------- the plan ----------------
    plan = om.plan_download("qwen3.5:4b", SMALL)
    check("plan size and fit", (plan["size_gb"], plan["fit"], plan["can_download"], plan["installed"]),
          (3.32, "partly", True, False))
    check("plan warns about the GPU", any("CPU" in w for w in plan["warnings"]), True)
    check("installed: nothing to download", om.plan_download("qwen3:4b", SMALL)["can_download"], False)
    full_disk = dict(SMALL, disk_free_gb=2.0)
    plan = om.plan_download("qwen3.5:4b", full_disk)
    check("not enough disk", (plan["enough_disk"], plan["can_download"],
                              any("disk space" in w for w in plan["warnings"])), (False, False, True))
    check("too big refused", om.plan_download("gpt-oss:20b", SMALL)["can_download"], False)
    check("embedding warning", any("not a chat model" in w for w in om.plan_download("bge-m3", SMALL)["warnings"]),
          True)
    check("no-tools warning", any("cannot use tools" in w for w in om.plan_download("gemma3:4b", SMALL)["warnings"]),
          True)
    check("unknown size warned", any("not known" in w for w in om.plan_download("custom:9b", SMALL, )["warnings"]),
          True)

    # ---------------- downloading ----------------
    seen = []
    final = om.download("tiny:1b", progress=seen.append)
    check("download done", final["status"], "done")
    check("installed afterwards", om.is_installed("tiny:1b"), True)
    percents = [s["percent"] for s in seen if s["total"]]
    check("progress goes up", percents == sorted(percents) and percents[-1] == 100.0, True)
    check("progress has totals", max(s["total"] for s in seen), 4_000_000)
    check("progress text", om.format_progress({"model": "m", "total": 2e9, "completed": 1e9, "percent": 50.0,
                                               "speed_mb_s": 10.0, "eta_s": 100}),
          "m   50.0%  1.0 / 2.0 GB  10.0 MB/s  1 min left")
    raises("unknown model explained", lambda: om.download("missing:1b"), "does not exist in the Ollama library")
    raises("offline explained", lambda: om.download("offline:1b"), "no internet")

    # ---------------- background download, one at a time, cancel ----------------
    finished = []
    om.start_download("slow:1b", on_done=finished.append)
    raises("one download at a time", lambda: om.start_download("other:1b"), "Another model is downloading")
    for _ in range(100):
        if om.download_status()["percent"] > 5:
            break
        time.sleep(0.05)
    check("background progress", om.download_status()["running"], True)
    check("cancel", om.cancel_download(), True)
    for _ in range(100):
        if not om.download_status()["running"]:
            break
        time.sleep(0.05)
    check("cancelled", om.download_status()["status"], "cancelled")
    for _ in range(50):
        if finished:
            break
        time.sleep(0.05)
    check("on_done called", finished[0]["status"] if finished else None, "cancelled")
    check("not installed after cancel", om.is_installed("slow:1b"), False)
    om.start_download("tiny2:1b")                     # the lock was released
    for _ in range(200):
        if not om.download_status()["running"]:
            break
        time.sleep(0.05)
    check("next download works", (om.download_status()["status"], om.is_installed("tiny2:1b")), ("done", True))
    om.start_download("missing:1b")
    for _ in range(100):
        if not om.download_status()["running"]:
            break
        time.sleep(0.05)
    check("background error kept", (om.download_status()["status"], "does not exist" in om.download_status()["error"]),
          ("error", True))

    # ---------------- ensure_model, delete ----------------
    raises("ensure_model: user says no", lambda: om.ensure_model("new:1b", confirm=lambda plan: False,
                                                                 hardware=SMALL), "cancelled")
    asked = []
    result = om.ensure_model("new:1b", confirm=lambda plan: asked.append(plan["name"]) or True, hardware=SMALL)
    check("ensure_model downloads after asking", (result["downloaded"], asked), (True, ["new:1b"]))
    check("ensure_model: already installed", om.ensure_model("new:1b", hardware=SMALL)["downloaded"], False)
    raises("ensure_model: too big", lambda: om.ensure_model("gpt-oss:20b", hardware=SMALL), "memory")
    check("delete", om.delete_model("new:1b"), True)
    check("deleted", om.is_installed("new:1b"), False)
    raises("delete missing", lambda: om.delete_model("new:1b"), "not installed")

    # ---------------- speed: GPU placement, CPU warning, preload ----------------
    check("nothing loaded", (om.placement(), om.cpu_warning(SMALL)), ([], None))
    om.preload("qwen3:4b-instruct").join(timeout=10)
    check("preload request", PRELOADED[-1], ("qwen3:4b-instruct", "30m"))
    check("placement on the GPU", om.placement()[0]["gpu_share"], 0.66)
    check("no warning when on the GPU", om.cpu_warning(SMALL), None)
    LOADED["qwen3:4b"] = {"size": 3_186_108_660, "size_vram": 0, "context_length": 4096}
    warning = om.cpu_warning(SMALL)
    check("warning when stuck on the CPU", "qwen3:4b is running on the CPU" in (warning or ""), True)
    check("no warning without a GPU", om.cpu_warning(dict(SMALL, vram_gb=None)), None)
    check("preload of an invalid name", om.preload("bad name;"), None)
    check("desktop app path", om.find_desktop_app() is None or om.find_desktop_app().endswith("ollama app.exe"), True)

    # ---------------- addresses and a missing Ollama ----------------
    saved_url = os.environ.pop("OLLAMA_URL")
    os.environ["BASE_URL"] = "http://localhost:11434/v1"
    check("BASE_URL, localhost -> 127.0.0.1 (no slow IPv6)", om.server_url(), "http://127.0.0.1:11434")
    os.environ.pop("BASE_URL")
    check("default address", om.server_url(), "http://127.0.0.1:11434")
    os.environ["OLLAMA_URL"] = "http://127.0.0.1:9"                  # nothing listens here
    real_find = om.find_program
    om.find_program = lambda: None
    check("status when not running", (om.server_status()["running"], om.server_status()["installed"]), (False, False))
    raises("not installed explained", lambda: om.ensure_server(wait=1), "not installed")
    om.find_program = lambda: "ollama"
    os.environ["OLLAMA_URL"] = "http://10.0.0.99:11434"
    raises("remote server cannot be started", lambda: om.ensure_server(wait=1), "not on this computer")
    om.find_program = real_find
    os.environ["OLLAMA_URL"] = saved_url
except Exception as error:                                    # an unexpected crash counts as a failure
    import traceback
    traceback.print_exc()
    fails += 1
    print(f"FAIL unexpected error: {type(error).__name__}: {error}")
finally:
    om.registry_size = real_registry_size
    server.shutdown()

print(f"FAILURES: {fails}")
sys.exit(1 if fails else 0)
