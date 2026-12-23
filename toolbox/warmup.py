"""
toolbox/warmup.py

Gets slow, one-time work done in the background when the web app starts, so the first visitor does not wait for
it: the registry of all 1,070 calculators (maths, physics, chemistry, computer science), which the Calculator page
and its question solver need.

What happens in this file:
  - start_once() starts one background thread per process (later calls do nothing) that loads the registry.
    Problems are kept in STATUS, never raised: the pages load the same things themselves when they need them.
  - WARMUP=off in the environment switches it off.

What this file provides:
    start_once() -> bool (True when a warm-up thread was started)
    STATUS       -> {"started": bool, "done": bool, "seconds": float | None, "error": str | None}
"""

import os
import threading
import time

STATUS = {"started": False, "done": False, "seconds": None, "error": None}
_LOCK = threading.Lock()


def _work():
    """
    Load the calculator registry (in the background thread).

    Inputs:
        None.

    Returns:
        None (the outcome is written to STATUS).
    """
    started = time.perf_counter()
    try:
        from toolbox import calculator_forms
        calculator_forms.load_subjects()
    except Exception as error:                         # the pages load it themselves if this failed
        STATUS["error"] = f"{type(error).__name__}: {str(error)[:200]}"
    STATUS["seconds"] = round(time.perf_counter() - started, 2)
    STATUS["done"] = True


def start_once():
    """
    Start the background warm-up once per process.

    Inputs:
        None.

    Returns:
        bool: True when a thread was started now (False: already started, or WARMUP=off).
    """
    if str(os.environ.get("WARMUP", "on")).strip().lower() in ("off", "0", "no", "false"):
        return False
    with _LOCK:
        if STATUS["started"]:
            return False
        STATUS["started"] = True
    threading.Thread(target=_work, name="assistant5-warmup", daemon=True).start()
    return True
