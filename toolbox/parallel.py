"""
toolbox/parallel.py

Small helpers for running independent pieces of work at the same time - used where it clearly
helps, and nowhere else.

Where the project runs things in parallel (and why)
  - Reading several uploaded/changed files (document_search.DocumentIndex.refresh): big PDF and
    Office files are parsed in separate PROCESSES (parsing is CPU work, which threads cannot
    speed up in Python); small batches and images use threads (starting processes costs ~1 s).
  - OCR of several scanned pages / pictures (document_reader): THREADS - Tesseract runs as its own
    program, so threads really overlap. image_reader limits how many run at once.
  - Several tool calls the AI asks for in one round (assistant_5.get_ai_reply): THREADS; their
    screen events are replayed in order afterwards.
  - Health checks of the AI providers at start-up (ai_provider.ProviderChain.check_all): THREADS.
  - Notification e-mails (mailer.send_in_background): a background THREAD pool.
  - Several web visitors at once (app.py): each visitor's request runs in its own Streamlit thread
    with its own engine state (assistant_5.use_state) - no more one-visitor-at-a-time lock.
Where it is deliberately NOT used: quota deductions (one database transaction), the rounds of
one answer (each round needs the previous one), tool-learning steps (each step checks the
previous one), and small, fast operations (the overhead would be larger than the gain).

Settings (environment variables):
  PARALLEL_WORKERS  most threads/processes for one job (default: min(4, CPU count)); 1 = off.

Main functions:
  worker_count(items=None)                     -> int
  map_threads(function, items, workers=None)   -> list of results, in the same order as items
  map_processes(function, items, workers=None) -> list of results (falls back to threads if
                                                  processes cannot be used)
  Each result is ("ok", value) or ("error", exception) - one failure never stops the others.

Example:
  from toolbox import parallel
  results = parallel.map_threads(len, ["a", "bb"])     # [("ok", 1), ("ok", 2)]
"""

import contextvars
import os
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from concurrent.futures.process import BrokenProcessPool

DEFAULT_MAX_WORKERS = 4


def worker_count(items=None):
    """
    How many workers to use for one job.

    Inputs:
        items (int | None): Number of pieces of work (None = not limited by it).

    Returns:
        int: 1 or more (PARALLEL_WORKERS, default min(4, CPU count), never more than items).
    """
    try:
        configured = int((os.environ.get("PARALLEL_WORKERS") or "").strip() or 0)
    except ValueError:
        configured = 0
    workers = configured if configured > 0 else min(DEFAULT_MAX_WORKERS, os.cpu_count() or 1)
    if items is not None:
        workers = min(workers, max(int(items), 1))
    return max(workers, 1)


def _call(function, item):
    """
    Run one piece of work and capture its outcome.

    Inputs:
        function (callable): The work.
        item (any):          Its input.

    Returns:
        tuple: ("ok", value) or ("error", exception).
    """
    try:
        return ("ok", function(item))
    except Exception as error:              # one failure must not stop the other pieces
        return ("error", error)


def map_threads(function, items, workers=None):
    """
    Run function(item) for every item in threads; results come back in the same order.

    Each thread runs in a copy of the caller's context, so context variables (such as the web
    visitor's engine state in assistant_5) are visible inside the work.

    Inputs:
        function (callable): The work, called with one item.
        items (iterable):    The inputs.
        workers (int | None): Most threads (None = worker_count()).

    Returns:
        list[tuple]: ("ok", value) or ("error", exception) per item.
    """
    items = list(items)
    if not items:
        return []
    count = workers or worker_count(len(items))
    if count <= 1 or len(items) == 1:
        return [_call(function, item) for item in items]
    with ThreadPoolExecutor(max_workers=count, thread_name_prefix="assistant5-worker") as pool:
        futures = [pool.submit(contextvars.copy_context().run, _call, function, item) for item in items]
        return [future.result() for future in futures]


def map_processes(function, items, workers=None):
    """
    Run function(item) for every item in separate processes (for CPU-heavy work); same order.

    The function and items must be picklable (a top-level function and plain data). If processes
    cannot be used here (restricted host, broken pool), the work is done with threads instead.

    Inputs:
        function (callable):  A top-level (module-level) function, called with one item.
        items (iterable):     The inputs.
        workers (int | None): Most processes (None = worker_count()).

    Returns:
        list[tuple]: ("ok", value) or ("error", exception) per item.
    """
    items = list(items)
    if not items:
        return []
    count = workers or worker_count(len(items))
    if count <= 1 or len(items) == 1:
        return [_call(function, item) for item in items]
    try:
        with ProcessPoolExecutor(max_workers=count) as pool:
            futures = [pool.submit(_call, function, item) for item in items]
            return [future.result() for future in futures]
    except (BrokenProcessPool, Exception):
        # Errors inside the work are already captured by _call, so anything here comes from the process
        # machinery (processes not allowed on this host, something not picklable ...): use threads instead.
        return map_threads(function, items, workers=count)


def worker_info(item=None):
    """
    Which process handled a piece of work (a top-level function, used to check that map_processes
    really uses separate processes).

    Inputs:
        item (any): Passed through unchanged.

    Returns:
        tuple: (process id, item)
    """
    return os.getpid(), item
