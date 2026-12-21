"""
tests/live/live_ollama_download.py

LIVE test of downloading an Ollama model with toolbox/ollama_manager.py (uses the internet and disk space).

    python tests/live/live_ollama_download.py              downloads glm-ocr (2.7 GB)
    python tests/live/live_ollama_download.py qwen3.5:4b   another model

Steps checked:
  1. the plan (size from the registry, disk space, GPU fit) before anything is downloaded
  2. a background download reports progress (percent, speed, time left)
  3. cancelling stops it part-way
  4. downloading again RESUMES (it does not start from zero) and finishes
  5. the model is then installed and listed with its capabilities
If the model is already installed, only steps 1 and 5 run (delete it first to test the download).
"""


def _find_project_root():
    """
    Find the project folder (the one that contains assistant_5.py), so the test runs from anywhere.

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

import sys
import time

sys.path.insert(0, PROJECT_ROOT)
from toolbox import ollama_manager as om

fails = 0
MODEL = sys.argv[1] if len(sys.argv) > 1 else "glm-ocr"


def check(label, got, expected):
    """
    Compare a result with the expected value; print it and count a failure when they differ.

    Inputs:
        label (str): name of the check
        got (any): the value the code produced
        expected (any): the value it should have produced

    Returns:
        None. Adds 1 to the global failure counter on a mismatch.
    """
    global fails
    if got != expected:
        fails += 1
    print(f"   {'ok  ' if got == expected else 'FAIL'} {label}" + ("" if got == expected else f" -> got {got!r:.160}"),
          flush=True)


print("server:", om.server_status(), flush=True)
plan = om.plan_download(MODEL)
print("plan:", plan, flush=True)
check("plan knows the size", plan["size_gb"] is not None, True)
if not plan["installed"]:
    om.start_download(MODEL)
    try:
        om.start_download(MODEL)
        check("second download refused while one runs", "started", "refused")
    except om.OllamaError:
        check("second download refused while one runs", True, True)
    seen, cancelled_at = [], None
    while True:
        status = om.download_status()
        if status["percent"] and (not seen or status["percent"] - seen[-1] >= 2):
            seen.append(status["percent"])
            print("   ", om.format_progress(status), flush=True)
        if status["percent"] >= 8 and cancelled_at is None:
            om.cancel_download()
            cancelled_at = status["completed"]
        if not status["running"]:
            break
        time.sleep(0.5)
    check("progress reported", len(seen) >= 2, True)
    check("cancel stopped it", om.download_status()["status"], "cancelled")
    check("not installed after cancel", om.is_installed(MODEL), False)
    print("\nDownloading again (should continue, not restart):", flush=True)
    first = {}

    def remember_first(state):
        """
        Remember the first progress report of the resumed download.

        Inputs:
            state (dict): A status.

        Returns:
            None.
        """
        if state.get("total") and not first:
            first.update(state)
        band = int(state.get("percent", 0) // 20)
        if band > first.get("_printed_band", -1):               # print once per 20 % step
            first["_printed_band"] = band
            print("   ", om.format_progress(state), flush=True)

    final = om.download(MODEL, progress=remember_first)
    check("resumed from where it stopped", (first.get("completed") or 0) >= (cancelled_at or 1) * 0.5, True)
    check("download finished", final["status"], "done")
installed = {m["name"]: m for m in om.installed_models()}
name = om.normalise(MODEL)
check("model installed", name in installed or name.replace(":latest", "") in installed, True)
print("installed:", installed.get(name) or installed.get(name.replace(":latest", "")), flush=True)
print(f"\nFAILURES: {fails}", flush=True)
