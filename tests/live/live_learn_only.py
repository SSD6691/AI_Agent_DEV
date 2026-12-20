"""Live test of learning only: vowel question -> hint -> real model designs/writes a tool -> reuse.

Every raw model reply is logged. Learned tools go to a TEMPORARY folder (real toolbox untouched).

How to run (from any folder):  python tests/live/live_learn_only.py
This is a LIVE test: it uses the real AI providers from .env (OpenAI costs a few cents at most;
Ollama can take minutes). Learned tools go to a temporary folder, never to toolbox/learned/.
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

import os
import sys
import tempfile
import time
from pathlib import Path

ROOT = PROJECT_ROOT
sys.path.insert(0, ROOT)
os.chdir(ROOT)
import assistant_5 as a5
from toolbox import document_search, tool_learning as tl
from openai import OpenAIError

folder = Path(tempfile.mkdtemp(prefix="live_learned_"))
tl.LEARNED_FOLDER, tl.REGISTRY_FILE = folder, folder / "registry.json"
base_url, api_key, model = a5.load_config()
client = a5.create_client(base_url, api_key)
document_search.refresh_index()
role = "a friendly assistant"
started = time.time()


def stamp():
    """
    Seconds since the test started, for the log.

    Inputs:
        None.

    Returns:
        str: e.g. '  12.3s'.
    """
    return f"{time.time() - started:5.0f}s"


def ask(question):
    """
    Ask one question through assistant_5's real pipeline and print the answer with its timing.

    Inputs:
        question (str) the question to ask

    Returns:
        str | None: the answer, or None if the AI request failed.
    """
    history = [{"role": "system", "content": ""}, {"role": "user", "content": question}]
    print(f"\n[{stamp()}] YOU: {question}", flush=True)
    try:
        reply = a5.get_ai_reply(client, model, history, role, question)
    except OpenAIError as error:
        a5._report_ai_error(error, base_url, model)
        return None
    print(f"[{stamp()}] AI (tools used: {a5.STATE['last_used_tools']}): {reply}", flush=True)
    return reply


real_ask = a5.make_ask_model(client, model)


def logged_ask(messages, json_mode=False):
    """
    Call the real model and print its raw reply (for diagnosis).

    Inputs:
        messages (list[dict]) chat messages
        json_mode (bool) whether JSON mode was requested

    Returns:
        str: the reply.
    """
    t = time.time()
    reply = real_ask(messages, json_mode=json_mode)
    print(f"   --- raw reply ({time.time() - t:.0f}s, json_mode={json_mode}) ---\n   "
          + (reply or "(empty)")[:900].replace("\n", "\n   ") + "\n   ---", flush=True)
    return reply


a5.STATE.update(last_groups=[], files_pointed=False, learn_mode="ask")
question = "How many vowels are in the word encyclopedia?"
answer = ask(question)
print(f"HINT: {a5.learning_hint(question, a5.STATE['last_used_tools']) or '(no hint)'}", flush=True)
if answer is not None:
    print(f"\n[{stamp()}] === /learn ===", flush=True)
    try:
        candidate = tl.create_tool(question, answer, logged_ask, progress=lambda s: print(f"[{stamp()}] 🧠 {s}", flush=True))
        print(a5.format_candidate(candidate), flush=True)
        print(f"[{stamp()}] ok={candidate['ok']} attempts={candidate['attempts']}", flush=True)
        if candidate["ok"]:
            print("SAVED (test folder):", tl.save_tool(candidate), flush=True)
            a5.STATE.update(last_groups=[], files_pointed=False)
            ask("How many vowels are in the word mississippi?")
            print("learned tool uses:", tl.get_tool(candidate["spec"]["name"])["uses"], flush=True)
    except Exception as error:
        print(f"[{stamp()}] LEARNING FAILED: {type(error).__name__}: {error}", flush=True)
print(f"\n[{stamp()}] === finished ===", flush=True)
