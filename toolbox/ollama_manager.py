"""
toolbox/ollama_manager.py

Manages the local Ollama server and its models, so users never have to type "ollama pull":
the app checks whether a chosen model is on this computer and downloads it when it is not.

What it does
  - server_status() / ensure_server(): is Ollama running? If not, start it - on Windows by opening the
    Ollama desktop app (ONE server, updates apply cleanly), otherwise "ollama serve" with its messages
    written to data/ollama_server.log; if Ollama is missing, explain how to install it.
  - placement() / cpu_warning() / restart_server(): how much of each loaded model is in GPU memory; a
    clear warning when a GPU exists but a model runs on the CPU (much slower), and a clean restart to fix it.
  - preload(name): load a model in the background so the first question does not wait for it.
  - installed_models() / is_installed(name): the models on this computer (Ollama's /api/tags), with
    their size and capabilities (tools, vision, thinking ...).
  - plan_download(name): BEFORE downloading - the exact size (Ollama registry), free disk space,
    whether it fits this computer's GPU (toolbox/model_catalog.fit), and warnings. Nothing is downloaded.
  - download(name, progress, cancel): downloads through Ollama's own /api/pull (streamed), reporting
    progress: bytes done / total, percent, speed and time left. Ollama keeps partial files, so a
    cancelled or interrupted download continues where it stopped next time.
  - start_download(name) / download_status() / cancel_download(): the same in the background, for the
    web page (which shows the progress while the user keeps chatting). ONE download runs at a time on
    the whole server.
  - ensure_model(name, confirm, progress): "make this model available" for the terminal: plan,
    ask, download.
  - delete_model(name): removes a model (admins only in the web app).

Settings: OLLAMA_URL (default: BASE_URL without /v1, or http://localhost:11434), OLLAMA_EXE (path to
ollama.exe when it is not found automatically).

Problems raise OllamaError (a ToolboxError) with a clear message; nothing here prints.

Example:
  from toolbox import ollama_manager as om
  plan = om.plan_download("qwen3.5:4b")        # size, disk, fit, warnings
  om.download("qwen3.5:4b", progress=lambda s: print(s["percent"]))
"""

import json
import os
import shutil
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

from toolbox import ToolboxError, model_catalog

DEFAULT_URL = "http://localhost:11434"
REGISTRY = "https://registry.ollama.ai/v2/library/"
START_WAIT = 25                 # seconds to wait for "ollama serve" to come up
DISK_MARGIN_GB = 1.0            # keep at least this much disk free after a download
SERVER_LOG = Path(__file__).resolve().parent.parent / "data" / "ollama_server.log"
PRELOAD_KEEP = "30m"            # how long a preloaded model stays in memory
INSTALL_HINT = "Install Ollama from https://ollama.com/download, then try again."

_download_lock = threading.Lock()                    # one download at a time on the whole server
_state_lock = threading.Lock()
_state = {"model": None, "status": "idle", "completed": 0, "total": 0, "percent": 0.0, "speed_mb_s": 0.0,
          "eta_s": None, "message": "", "error": None, "started": None, "finished": None, "running": False}
_cancel_event = threading.Event()
_sizes = {}                                          # model -> download size (GB) from the registry


class OllamaError(ToolboxError):
    """
    A problem with the local Ollama server or a model download, with a clear message.

    Inputs (constructor):
        message (str): The explanation.

    Output:
        The exception object.
    """


# ---------------------------------------------------------------------------
# The server
# ---------------------------------------------------------------------------
def server_url():
    """
    The address of the Ollama server (its own API, without /v1).

    Inputs:
        None (reads OLLAMA_URL, then BASE_URL).

    Returns:
        str: E.g. "http://localhost:11434".
    """
    url = (os.environ.get("OLLAMA_URL") or "").strip()
    if not url:
        base = (os.environ.get("BASE_URL") or "").strip()
        if base and ("11434" in base or "ollama" in base.lower()):
            url = base
    url = (url or DEFAULT_URL).rstrip("/")
    url = url[:-3] if url.endswith("/v1") else url
    # "localhost" makes Windows try IPv6 (::1) first; Ollama listens on IPv4 only, so every request
    # waited about 2 seconds for that to fail. 127.0.0.1 connects at once.
    return url.replace("://localhost:", "://127.0.0.1:")


def _get_json(path, timeout=10):
    """
    GET a JSON document from the Ollama server.

    Inputs:
        path (str):      E.g. "/api/tags".
        timeout (float): Seconds to wait.

    Returns:
        dict: The parsed JSON.

    Raises:
        OllamaError: If the server cannot be reached or the answer is not JSON.
    """
    try:
        with urllib.request.urlopen(server_url() + path, timeout=timeout) as response:
            return json.loads(response.read(5_000_000) or b"{}")
    except (urllib.error.URLError, OSError, ValueError) as error:
        raise OllamaError(f"The Ollama server at {server_url()} cannot be reached ({type(error).__name__}).") \
            from None


def find_program():
    """
    Find the ollama program (OLLAMA_EXE, the PATH, or the usual Windows / macOS install folders).

    Inputs:
        None.

    Returns:
        str | None: Its path, or None when Ollama is not installed.
    """
    configured = (os.environ.get("OLLAMA_EXE") or "").strip()
    if configured and Path(configured).is_file():
        return configured
    found = shutil.which("ollama")
    if found:
        return found
    candidates = [Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "Ollama" / "ollama.exe",
                  Path("/Applications/Ollama.app/Contents/Resources/ollama"), Path("/usr/local/bin/ollama")]
    return next((str(path) for path in candidates if str(path) not in ("", ".") and path.is_file()), None)


def server_status():
    """
    Whether the Ollama server is running, its version and how many models it has.

    Inputs:
        None.

    Returns:
        dict: {"running": bool, "version": str | None, "url": str, "installed": bool (program found),
               "models": int}
    """
    status = {"running": False, "version": None, "url": server_url(), "installed": bool(find_program()),
              "models": 0}
    try:
        status["version"] = _get_json("/api/version", timeout=3).get("version")
        status["running"] = True
        status["models"] = len(_get_json("/api/tags", timeout=5).get("models", []))
    except OllamaError:
        pass
    return status


def find_desktop_app():
    """
    Find the Ollama desktop app (Windows: "ollama app.exe", next to ollama.exe).

    Inputs:
        None.

    Returns:
        str | None: Its path, or None (other systems, or not installed).
    """
    program = find_program()
    if not program or sys.platform != "win32":
        return None
    candidate = Path(program).with_name("ollama app.exe")
    return str(candidate) if candidate.is_file() else None


def _start_server():
    """
    Start Ollama: the desktop app when there is one (it runs the one and only server), otherwise
    "ollama serve" in the background with its messages in data/ollama_server.log.

    Inputs:
        None.

    Returns:
        str: What was started ("desktop app" or "server (log: ...)").

    Raises:
        OllamaError: If Ollama is not installed or cannot be started.
    """
    program = find_program()
    if not program:
        raise OllamaError(f"Ollama is not installed on this computer. {INSTALL_HINT}")
    flags = 0
    if sys.platform == "win32":
        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0) | getattr(subprocess, "DETACHED_PROCESS", 0)
    app = find_desktop_app()
    try:
        if app:
            subprocess.Popen([app], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL,
                             creationflags=flags, close_fds=True)
            return "desktop app"
        SERVER_LOG.parent.mkdir(parents=True, exist_ok=True)
        log = open(SERVER_LOG, "ab")
        subprocess.Popen([program, "serve"], stdout=log, stderr=log, stdin=subprocess.DEVNULL, creationflags=flags,
                         close_fds=True)
        return f"server (log: {SERVER_LOG})"
    except OSError as error:
        raise OllamaError(f"Ollama could not be started ({error}). Start the Ollama app yourself.") from None


def ensure_server(wait=START_WAIT):
    """
    Make sure the Ollama server is running, starting it in the background if needed (see _start_server).

    Inputs:
        wait (float): Seconds to wait for it to start.

    Returns:
        dict: server_status() once it runs.

    Raises:
        OllamaError: If Ollama is not installed or does not start.
    """
    status = server_status()
    if status["running"]:
        return status
    if not find_program():
        raise OllamaError(f"Ollama is not installed on this computer. {INSTALL_HINT}")
    if not server_url().startswith(("http://localhost", "http://127.0.0.1")):
        raise OllamaError(f"The Ollama server at {server_url()} is not answering (it is not on this computer, "
                          "so it cannot be started from here).")
    _start_server()
    deadline = time.time() + wait
    while time.time() < deadline:
        time.sleep(1)
        status = server_status()
        if status["running"]:
            return status
    raise OllamaError(f"Ollama was started but did not answer within {int(wait)} seconds. Open the Ollama app.")


# ---------------------------------------------------------------------------
# Models on this computer
# ---------------------------------------------------------------------------
def normalise(name):
    """
    The full name Ollama uses for a model ("qwen3" -> "qwen3:latest").

    Inputs:
        name (str): The model name.

    Returns:
        str: The name with a tag, lower case.

    Raises:
        OllamaError: If the name is not a valid model name.
    """
    clean = model_catalog.clean_model_name(name).lower()
    if not clean:
        raise OllamaError(f"'{str(name)[:60]}' is not a valid model name.")
    return clean if ":" in clean.split("/")[-1] else clean + ":latest"


def installed_models():
    """
    The models on this computer.

    Inputs:
        None.

    Returns:
        list[dict]: {"name", "size_gb", "modified", "capabilities" (list), "parameters", "family"}, sorted by name.

    Raises:
        OllamaError: If the server cannot be reached.
    """
    models = []
    for item in _get_json("/api/tags").get("models", []):
        details = item.get("details") or {}
        models.append({"name": item.get("name") or item.get("model", ""),
                       "size_gb": round((item.get("size") or 0) / 1e9, 2), "modified": item.get("modified_at"),
                       "capabilities": list(item.get("capabilities") or []),
                       "parameters": details.get("parameter_size"), "family": details.get("family")})
    return sorted(models, key=lambda m: m["name"])


def installed_names():
    """
    The names of the models on this computer (empty when Ollama is not reachable).

    Inputs:
        None.

    Returns:
        list[str]: E.g. ["qwen3:4b"].
    """
    try:
        return [m["name"] for m in installed_models()]
    except OllamaError:
        return []


def is_installed(name, names=None):
    """
    Whether a model is on this computer.

    Inputs:
        name (str):               The model, e.g. "qwen3:4b" or "glm-ocr".
        names (list[str] | None): Installed names (None = ask the server).

    Returns:
        bool: True when it is installed.
    """
    try:
        wanted = normalise(name)
    except OllamaError:
        return False
    have = {n.lower() for n in (installed_names() if names is None else names)}
    return wanted in have or wanted.replace(":latest", "") in have


# ---------------------------------------------------------------------------
# Before downloading
# ---------------------------------------------------------------------------
def registry_size(name, timeout=15):
    """
    The exact download size of a model from the Ollama registry (no download).

    Inputs:
        name (str):      The model, e.g. "qwen3.5:4b".
        timeout (float): Seconds to wait.

    Returns:
        float | None: Gigabytes, or None when the registry cannot tell (offline, unknown model).
    """
    try:
        full = normalise(name)
    except OllamaError:
        return None
    with _state_lock:
        if full in _sizes:                          # sizes of a tag rarely change: ask the registry once
            return _sizes[full]
    path, tag = full.rsplit(":", 1)
    repository = path if "/" in path else "library/" + path
    url = REGISTRY.replace("library/", "") + f"{repository}/manifests/{tag}"
    request = urllib.request.Request(url, headers={"Accept": "application/vnd.docker.distribution.manifest.v2+json"})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            manifest = json.loads(response.read(1_000_000))
        size = round(sum(int(layer.get("size", 0)) for layer in manifest.get("layers", [])) / 1e9, 2)
    except (urllib.error.URLError, OSError, ValueError, TypeError):
        return None
    with _state_lock:
        _sizes[full] = size
    return size


def plan_download(name, hardware=None, size_gb=None):
    """
    Everything to know BEFORE downloading a model (nothing is downloaded).

    Inputs:
        name (str):              The model, e.g. "qwen3.5:4b".
        hardware (dict | None):  model_catalog.detect_hardware() result (None = measure).
        size_gb (float | None):  The size, when already known (None = ask the registry / catalogue).

    Returns:
        dict: {"name", "installed", "size_gb", "disk_free_gb", "enough_disk", "fit", "fit_text", "usable"
               (can run the toolbox), "warnings" (list[str]), "can_download" (bool)}

    Raises:
        OllamaError: If the name is not valid.
    """
    full = normalise(name)
    hardware = hardware or model_catalog.detect_hardware()
    info = model_catalog.ollama_info(full)
    if size_gb is None and info and info["same_size"]:
        size_gb = info["size_gb"]                   # catalogue models: exact size known, no network needed
    if size_gb is None:
        size_gb = registry_size(full)
    installed = is_installed(full)
    free = hardware.get("disk_free_gb")
    enough = None if size_gb is None or free is None else free - size_gb >= DISK_MARGIN_GB
    where = model_catalog.fit(full, hardware, size_gb=size_gb)
    usable = model_catalog.is_chat_model("ollama", full)
    warnings = []
    if enough is False:
        warnings.append(f"Not enough disk space: {size_gb:.1f} GB needed, {free:.1f} GB free.")
    if where == "partly":
        warnings.append("This model is bigger than the GPU, so part of it runs on the CPU - answers will be slower.")
    elif where == "cpu":
        warnings.append("No suitable GPU: the model runs on the CPU only - answers will be slow.")
    elif where == "too_big":
        warnings.append("This computer does not have enough memory to run this model.")
    if info and info["kind"] == "embedding":
        warnings.append("This is not a chat model (it is for search embeddings).")
    elif not usable:
        warnings.append("This model cannot use tools, so the calculator, clock and files will not work with it.")
    if size_gb is None:
        warnings.append("The download size is not known (offline, or not an official Ollama model).")
    return {"name": full, "installed": installed, "size_gb": size_gb, "disk_free_gb": free,
            "enough_disk": enough, "fit": where, "fit_text": model_catalog.FIT_TEXT.get(where, ""),
            "usable": usable, "warnings": warnings,
            "can_download": not installed and enough is not False and where != "too_big"}


# ---------------------------------------------------------------------------
# Downloading
# ---------------------------------------------------------------------------
def _explain(message):
    """
    Turn an Ollama pull error into a clear message.

    Inputs:
        message (str): Ollama's error text.

    Returns:
        str: The explanation.
    """
    text = str(message or "")
    lower = text.lower()
    if "file does not exist" in lower or "not found" in lower or "manifest unknown" in lower:
        return "This model does not exist in the Ollama library (check the name, e.g. qwen3:4b)."
    if "no space" in lower or "disk" in lower and "full" in lower:
        return "The disk is full - free some space and try again."
    if "dial tcp" in lower or "lookup" in lower or "timeout" in lower or "connection" in lower:
        return "The model could not be downloaded: no internet connection to the Ollama library."
    return f"The download failed: {text[:200]}"


def download(name, progress=None, cancel=None, timeout=None):
    """
    Download a model through the Ollama server, reporting progress (blocks until it ends).

    Inputs:
        name (str):                        The model, e.g. "qwen3.5:4b".
        progress (callable | None):        Called with a status dict (see download_status) after each update.
        cancel (threading.Event | None):   Set it to stop the download (Ollama keeps the part already done).
        timeout (float | None):            Seconds without any data before giving up (default 120).

    Returns:
        dict: The final status ({"status": "done" | "cancelled", "model", "total", ...}).

    Raises:
        OllamaError: If the server is not available, the model does not exist, or the download fails.
    """
    full = normalise(name)
    ensure_server()
    body = json.dumps({"model": full, "stream": True}).encode("utf-8")
    request = urllib.request.Request(server_url() + "/api/pull", data=body,
                                     headers={"Content-Type": "application/json"}, method="POST")
    layers, started = {}, time.time()
    status = {"model": full, "status": "starting", "completed": 0, "total": 0, "percent": 0.0, "speed_mb_s": 0.0,
              "eta_s": None, "message": "Connecting to the Ollama library ...", "error": None, "started": started,
              "finished": None, "running": True}

    def report(**changes):
        """
        Update the status and pass it to the progress callback (which must never break the download).

        Inputs:
            **changes: Fields to change.

        Returns:
            None.
        """
        status.update(changes)
        if callable(progress):
            try:
                progress(dict(status))
            except Exception:
                pass

    report()
    try:
        with urllib.request.urlopen(request, timeout=timeout or 120) as response:
            for raw in response:
                if cancel is not None and cancel.is_set():
                    report(status="cancelled", message="Download stopped (it continues where it stopped next "
                                                       "time).", running=False, finished=time.time())
                    return dict(status)
                line = raw.strip()
                if not line:
                    continue
                try:
                    event = json.loads(line)
                except ValueError:
                    continue
                if event.get("error"):
                    raise OllamaError(_explain(event["error"]))
                text = str(event.get("status", ""))
                if event.get("digest") and event.get("total"):
                    layers[event["digest"]] = (int(event.get("completed") or 0), int(event["total"]))
                done = sum(c for c, _ in layers.values())
                total = sum(t for _, t in layers.values())
                elapsed = max(time.time() - started, 0.001)
                speed = done / elapsed
                eta = (total - done) / speed if speed > 0 and total else None
                if text == "success":
                    report(status="done", completed=total or done, total=total, percent=100.0,
                           message=f"{full} is ready.", running=False, finished=time.time(), eta_s=0)
                    return dict(status)
                # Ollama announces the model's files one after another, so the total grows during the
                # download; the percentage is kept from going backwards so the bar never jumps back.
                percent = round(100.0 * done / total, 1) if total else 0.0
                report(status="downloading" if total else "preparing", completed=done, total=total,
                       percent=max(percent, status.get("percent") or 0.0) if percent < 100 else 99.9,
                       speed_mb_s=round(speed / 1e6, 1), eta_s=int(eta) if eta is not None else None,
                       message=text[:120])
    except OllamaError as error:
        report(status="error", error=str(error), message=str(error), running=False, finished=time.time())
        raise
    except urllib.error.HTTPError as error:
        detail = ""
        try:
            detail = json.loads(error.read(100_000) or b"{}").get("error", "")
        except (ValueError, OSError):
            pass
        message = _explain(detail or f"HTTP {error.code}")
        report(status="error", error=message, message=message, running=False, finished=time.time())
        raise OllamaError(message) from None
    except (urllib.error.URLError, OSError) as error:
        message = f"The download stopped: {type(error).__name__} (it continues where it stopped next time)."
        report(status="error", error=message, message=message, running=False, finished=time.time())
        raise OllamaError(message) from None
    if not is_installed(full):
        message = "The download ended without the model being installed - please try again."
        report(status="error", error=message, message=message, running=False, finished=time.time())
        raise OllamaError(message)
    report(status="done", percent=100.0, message=f"{full} is ready.", running=False, finished=time.time())
    return dict(status)


def _remember(snapshot):
    """
    Keep the latest progress of the background download (for download_status).

    Inputs:
        snapshot (dict): A status dict from download().

    Returns:
        None.
    """
    with _state_lock:
        _state.update(snapshot)


def start_download(name, on_done=None):
    """
    Start downloading a model in the background (for the web app). Only one download runs at a time.

    Inputs:
        name (str):                 The model.
        on_done (callable | None):  Called with the final status when it ends (also on errors).

    Returns:
        dict: download_status() right after starting.

    Raises:
        OllamaError: If another download is running, or the name is not valid.
    """
    full = normalise(name)
    if not _download_lock.acquire(blocking=False):
        raise OllamaError(f"Another model is downloading ({download_status().get('model')}). "
                          "Wait for it to finish or stop it first.")
    _cancel_event.clear()
    _remember({"model": full, "status": "starting", "completed": 0, "total": 0, "percent": 0.0, "speed_mb_s": 0.0,
               "eta_s": None, "message": "Starting ...", "error": None, "started": time.time(), "finished": None,
               "running": True})

    def work():
        """
        Run the download and release the one-at-a-time lock afterwards.

        Inputs:
            None.

        Returns:
            None.
        """
        final = None
        try:
            final = download(full, progress=_remember, cancel=_cancel_event)
        except OllamaError as error:
            final = {"model": full, "status": "error", "error": str(error), "message": str(error), "running": False,
                     "finished": time.time()}
            _remember(final)
        except Exception as error:                   # never leave the lock taken
            final = {"model": full, "status": "error", "error": f"{type(error).__name__}: {error}",
                     "message": "The download failed unexpectedly.", "running": False, "finished": time.time()}
            _remember(final)
        finally:
            _download_lock.release()
            if callable(on_done):
                try:
                    on_done(dict(final or download_status()))
                except Exception:
                    pass

    threading.Thread(target=work, name=f"ollama-pull-{full}", daemon=True).start()
    return download_status()


def download_status():
    """
    The progress of the current (or last) background download.

    Inputs:
        None.

    Returns:
        dict: {"model", "status" ("idle" | "starting" | "preparing" | "downloading" | "done" | "cancelled" |
               "error"), "completed", "total" (bytes), "percent", "speed_mb_s", "eta_s", "message", "error",
               "started", "finished", "running" (bool)}
    """
    with _state_lock:
        return dict(_state)


def cancel_download():
    """
    Stop the background download (Ollama keeps what was downloaded, so it can continue later).

    Inputs:
        None.

    Returns:
        bool: True when a download was running.
    """
    running = download_status().get("running", False)
    _cancel_event.set()
    return bool(running)


def ensure_model(name, confirm=None, progress=None, hardware=None):
    """
    Make a model available on this computer: if it is missing, show the plan, ask, then download it.

    Inputs:
        name (str):                     The model.
        confirm (callable | None):      confirm(plan) -> bool; None = download without asking.
        progress (callable | None):     Progress callback (see download).
        hardware (dict | None):         model_catalog.detect_hardware() result (None = measure).

    Returns:
        dict: {"name", "downloaded" (bool), "plan"}

    Raises:
        OllamaError: If the user says no, the model cannot be downloaded here, or the download fails.
    """
    ensure_server()
    plan = plan_download(name, hardware)
    if plan["installed"]:
        return {"name": plan["name"], "downloaded": False, "plan": plan}
    if not plan["can_download"]:
        raise OllamaError(" ".join(plan["warnings"]) or f"{plan['name']} cannot be downloaded here.")
    if callable(confirm) and not confirm(plan):
        raise OllamaError("Download cancelled.")
    with _download_lock:
        download(plan["name"], progress=progress)
    return {"name": plan["name"], "downloaded": True, "plan": plan}


def delete_model(name):
    """
    Remove a model from this computer.

    Inputs:
        name (str): The model.

    Returns:
        bool: True when it was deleted.

    Raises:
        OllamaError: If it is not installed or cannot be deleted.
    """
    full = normalise(name)
    if not is_installed(full):
        raise OllamaError(f"{full} is not installed.")
    request = urllib.request.Request(server_url() + "/api/delete", data=json.dumps({"model": full}).encode("utf-8"),
                                     headers={"Content-Type": "application/json"}, method="DELETE")
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            return response.status == 200
    except (urllib.error.URLError, OSError) as error:
        raise OllamaError(f"{full} could not be deleted ({type(error).__name__}).") from None


# ---------------------------------------------------------------------------
# Speed: GPU placement, restart, preload
# ---------------------------------------------------------------------------
def placement():
    """
    The models loaded right now and how much of each is in GPU memory (Ollama's /api/ps).

    Inputs:
        None.

    Returns:
        list[dict]: {"name", "size_gb", "gpu_gb", "gpu_share" (0-1), "context", "expires"} per loaded model
                    (empty when none is loaded or Ollama is not running).
    """
    try:
        loaded = _get_json("/api/ps", timeout=5).get("models", [])
    except OllamaError:
        return []
    rows = []
    for item in loaded:
        size, vram = int(item.get("size") or 0), int(item.get("size_vram") or 0)
        rows.append({"name": item.get("name"), "size_gb": round(size / 1e9, 2), "gpu_gb": round(vram / 1e9, 2),
                     "gpu_share": round(vram / size, 2) if size else 0.0, "context": item.get("context_length"),
                     "expires": item.get("expires_at")})
    return rows


def cpu_warning(hardware=None):
    """
    A warning when this computer has a GPU but a loaded model runs ENTIRELY on the CPU (many times slower).

    This happens e.g. when Ollama updated itself while an old server kept running; restart_server() fixes it.

    Inputs:
        hardware (dict | None): model_catalog.detect_hardware() result (None = measure).

    Returns:
        str | None: The warning, or None when all is well (or nothing is loaded).
    """
    hardware = hardware or model_catalog.detect_hardware()
    if not hardware.get("vram_gb"):
        return None
    on_cpu = [row["name"] for row in placement() if row["size_gb"] and row["gpu_gb"] == 0]
    if not on_cpu:
        return None
    return (f"{', '.join(on_cpu)} is running on the CPU although this computer has a GPU "
            f"({hardware.get('gpu')}) - answers are many times slower. Restart Ollama to fix it.")


def restart_server(wait=START_WAIT):
    """
    Stop every Ollama process on this computer and start it again cleanly (fixes a model stuck on the CPU).

    Inputs:
        wait (float): Seconds to wait for the new server.

    Returns:
        dict: server_status() of the new server.

    Raises:
        OllamaError: If Ollama is not on this computer or does not come back.
    """
    if not server_url().startswith(("http://localhost", "http://127.0.0.1")):
        raise OllamaError("Only an Ollama server on this computer can be restarted from here.")
    names = ["ollama app.exe", "ollama.exe"] if sys.platform == "win32" else ["ollama"]
    for name in names:
        try:
            if sys.platform == "win32":
                subprocess.run(["taskkill", "/F", "/IM", name], capture_output=True, timeout=30)
            else:
                subprocess.run(["pkill", "-x", name], capture_output=True, timeout=30)
        except (OSError, subprocess.SubprocessError):
            pass
    time.sleep(2)
    return ensure_server(wait=wait)


def preload(name, keep_alive=PRELOAD_KEEP):
    """
    Load a model into memory in the background (an empty request), so the first real question is fast.

    Inputs:
        name (str):        The model.
        keep_alive (str):  How long it stays loaded, e.g. "30m".

    Returns:
        threading.Thread | None: The background thread, or None when the name is invalid.
    """
    try:
        full = normalise(name)
    except OllamaError:
        return None

    def work():
        """
        Send the empty "load" request (errors are ignored: this is only a speed-up).

        Inputs:
            None.

        Returns:
            None.
        """
        body = json.dumps({"model": full, "prompt": "", "keep_alive": keep_alive}).encode("utf-8")
        request = urllib.request.Request(server_url() + "/api/generate", data=body,
                                         headers={"Content-Type": "application/json"}, method="POST")
        try:
            with urllib.request.urlopen(request, timeout=300) as response:
                response.read(100_000)
        except (urllib.error.URLError, OSError, ValueError):
            pass

    thread = threading.Thread(target=work, name=f"ollama-preload-{full}", daemon=True)
    thread.start()
    return thread


def format_progress(status):
    """
    One readable line for a progress status, e.g. "qwen3.5:4b  45.2%  1.5 / 3.3 GB  12.4 MB/s  2 min left".

    Inputs:
        status (dict): A download status.

    Returns:
        str: The line.
    """
    total, done = status.get("total") or 0, status.get("completed") or 0
    parts = [str(status.get("model") or "")]
    if total:
        parts += [f"{status.get('percent', 0):5.1f}%", f"{done / 1e9:.1f} / {total / 1e9:.1f} GB"]
    if status.get("speed_mb_s"):
        parts.append(f"{status['speed_mb_s']:.1f} MB/s")
    eta = status.get("eta_s")
    if eta:
        parts.append(f"{eta // 60} min left" if eta >= 90 else f"{eta} s left")
    if not total:
        parts.append(str(status.get("message") or ""))
    return "  ".join(part for part in parts if part)
