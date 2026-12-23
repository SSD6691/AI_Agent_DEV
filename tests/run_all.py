"""
tests/run_all.py

Runs every offline test suite in this folder (tests/test_*.py) and prints a
summary. Each suite runs in its own Python process, so one crashing suite
cannot affect the others. The suites need no network and no AI model (fake
clients stand in for OpenAI and Ollama); each prints "FAILURES: <n>".

The live tests in tests/live/ are NOT run here: they use the real AI
providers (OpenAI costs money, Ollama is slow). Run them one by one when wanted.

How to run (from any folder):
    python tests/run_all.py              all suites
    python tests/run_all.py chain tool   only suites whose names contain these words

Exit code: 0 when every suite passed, 1 otherwise (useful for automation).
"""

import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

TESTS_FOLDER = Path(__file__).resolve().parent
SUITE_TIMEOUT = 900          # seconds per suite (the sandbox and image tests take a while)


def find_suites(filters):
    """
    Find the test suites to run.

    Inputs:
        filters (list[str]): Words; a suite runs if its file name contains any of them (empty = all).

    Returns:
        list[Path]: The suite files, sorted by name.
    """
    suites = sorted(TESTS_FOLDER.glob("test_*.py"))
    if filters:
        suites = [suite for suite in suites if any(word.lower() in suite.name.lower() for word in filters)]
    return suites


def run_suite(path):
    """
    Run one suite in a separate Python process and read its result.

    Inputs:
        path (Path): The suite file.

    Returns:
        dict: {"name": str, "status": "passed" | "failed" | "crashed" | "timeout",
               "failures": int | None, "seconds": float, "details": str (failure lines or error tail)}
    """
    started = time.time()
    # each suite gets its own throwaway database, so tests never write to data/assistant5.db
    database_folder = tempfile.mkdtemp(prefix="assistant5_suite_db_")
    environment = dict(os.environ)
    environment["DATABASE_URL"] = "sqlite:///" + (Path(database_folder) / "suite.db").as_posix()
    environment["MAIL_OUTBOX_ONLY"] = "1"                 # never send real e-mail from a test, whatever .env says
    try:
        completed = subprocess.run([sys.executable, "-u", str(path)], capture_output=True, text=True,
                                   encoding="utf-8", errors="replace", timeout=SUITE_TIMEOUT,
                                   cwd=str(TESTS_FOLDER.parent), env=environment)
    except subprocess.TimeoutExpired:
        return {"name": path.name, "status": "timeout", "failures": None,
                "seconds": round(time.time() - started, 1), "details": f"stopped after {SUITE_TIMEOUT} s"}
    except OSError as error:
        return {"name": path.name, "status": "crashed", "failures": None, "seconds": 0.0,
                "details": f"could not start: {error}"}
    finally:
        shutil.rmtree(database_folder, ignore_errors=True)
    output = completed.stdout + completed.stderr
    match = re.search(r"FAILURES:\s*(\d+)", output)
    seconds = round(time.time() - started, 1)
    if not match:                                      # no summary line: the process itself stopped
        tail = "\n".join(output.strip().splitlines()[-8:])
        code = completed.returncode
        hint = f"exit code {code}" + (f" (0x{code & 0xFFFFFFFF:08X} - a crash inside Python or a library)"
                                      if code < 0 or code > 255 else "")
        return {"name": path.name, "status": "crashed", "failures": None, "seconds": seconds,
                "details": (tail + "\n" if tail else "") + hint}
    failures = int(match.group(1))
    details = "\n".join(line for line in output.splitlines() if line.startswith("FAIL "))
    return {"name": path.name, "status": "passed" if failures == 0 else "failed", "failures": failures,
            "seconds": seconds, "details": details}


def main(argv=None):
    """
    Run the chosen suites and print a summary table (plus the details of any problem).

    Inputs:
        argv (list[str] | None): Filter words; None = the command line.

    Returns:
        int: 0 if every suite passed, 1 otherwise.
    """
    try:
        sys.stdout.reconfigure(errors="replace")
    except (AttributeError, ValueError):
        pass
    filters = sys.argv[1:] if argv is None else argv
    suites = find_suites(filters)
    if not suites:
        print("No test suites match", filters)
        return 1
    print(f"Running {len(suites)} test suite(s)...\n")
    results = []
    for suite in suites:
        print(f"  {suite.name:28} ...", end="", flush=True)
        result = run_suite(suite)
        results.append(result)
        mark = {"passed": "✓ passed", "failed": f"✗ {result['failures']} failure(s)",
                "crashed": "✗ crashed", "timeout": "✗ timeout"}[result["status"]]
        print(f"\r  {suite.name:28} {mark:18} {result['seconds']:7.1f} s")
    problems = [result for result in results if result["status"] != "passed"]
    for result in problems:
        print(f"\n--- {result['name']} ({result['status']}) ---\n{result['details']}")
    total = sum(result["seconds"] for result in results)
    print(f"\n{len(results) - len(problems)} of {len(results)} suites passed in {total:.0f} s.")
    return 0 if not problems else 1


if __name__ == "__main__":
    sys.exit(main())
