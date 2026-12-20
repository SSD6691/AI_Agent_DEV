"""Phase 4 live test: OpenAI (real key from .env) with Ollama fallback.

1. payslip question + follow-up (masking checked)   2. vowel question -> hint -> real /learn -> reuse
3. fallback: OpenAI made unreachable on purpose (dummy key, closed local port) -> Ollama answers.
Learned tools go to a TEMPORARY folder; the real toolbox/learned/ is not touched.

How to run (from any folder):  python tests/live/live_openai.py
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
from toolbox import ai_provider as ap, document_search, tool_learning as tl
from openai import OpenAIError

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from sample_files import use_sample_input_folder   # fictional payslip; never real files
SAMPLE_FOLDER, PAYSLIP = use_sample_input_folder()

folder = Path(tempfile.mkdtemp(prefix="live_learned_"))
tl.LEARNED_FOLDER, tl.REGISTRY_FILE = folder, folder / "registry.json"
started = time.time()
role = "a friendly assistant"


def stamp():
    """
    Seconds since the test started, for the log.

    Inputs:
        None.

    Returns:
        str: e.g. '  12.3s'.
    """
    return f"{time.time() - started:5.1f}s"


chain = a5.create_ai_chain(announce=True)
print("AI:", chain.describe(), "| masking:", a5.STATE["redact"], flush=True)
document_search.refresh_index()

# spy on what is sent, to verify masking
sent = []
real_complete = chain.complete


def spy(messages, **options):
    """
    Record the last user message that is sent, then pass the request on to the real chain.

    Inputs:
        messages (list[dict]) chat messages
        **options (dict) other request options, e.g. response_format

    Returns:
        object: the chain's response.
    """
    sent.append(next((m.get("content") or "" for m in reversed(messages) if m.get("role") == "user"), ""))
    return real_complete(messages, **options)


chain.complete = spy


def ask(history, question):
    """
    Ask one question through assistant_5's real pipeline and print the answer with its timing.

    Inputs:
        history (list[dict]) the conversation so far
        question (str) the question to ask

    Returns:
        str | None: the answer, or None if the AI request failed.
    """
    print(f"\n[{stamp()}] YOU: {question}", flush=True)
    history.append({"role": "user", "content": question})
    t = time.time()
    try:
        reply = a5.get_ai_reply(chain, "x", history, role, question)
    except OpenAIError as error:
        del history[-1]
        a5._report_ai_error(error, "servers", "x")
        return None
    history.append({"role": "assistant", "content": reply})
    print(f"[{stamp()}] AI ({time.time() - t:.1f}s{a5.answered_by()}, tools used: {a5.STATE['last_used_tools']}): {reply}",
          flush=True)
    return reply


# 1. payslip
a5.STATE.update(last_groups=[], files_pointed=False, learn_mode="ask")
history = [{"role": "system", "content": ""}]
ask(history, "What is my net pay in the December 2025 payslip, and how much income tax was deducted?")
payslip_text = next((s for s in sent if "<<<FILE CONTENT" in s), "")
print(f"   masking check: PAN visible={'ABCDE1234F' in payslip_text}  account visible={'111122223333444' in payslip_text}"
      f"  '[hidden PAN]' present={'[hidden PAN]' in payslip_text}  net pay visible={'50000' in payslip_text}", flush=True)
ask(history, "And what percentage of my gross earnings went to deductions?")

# 2. vowels -> hint -> learn -> reuse
a5.STATE.update(last_groups=[], files_pointed=False)
question = "How many vowels are in the word encyclopedia?"
answer = ask([{"role": "system", "content": ""}], question)
print(f"HINT: {a5.learning_hint(question, a5.STATE['last_used_tools']) or '(no hint)'}", flush=True)
if answer is not None:
    print(f"\n[{stamp()}] === /learn (gpt via chain) ===", flush=True)
    try:
        candidate = tl.create_tool(question, answer, a5.make_ask_model(chain, "x"),
                                   progress=lambda s: print(f"[{stamp()}] 🧠 {s}", flush=True))
        print(a5.format_candidate(candidate), flush=True)
        print(f"[{stamp()}] ok={candidate['ok']} attempts={candidate['attempts']}", flush=True)
        if candidate["ok"]:
            print("SAVED (test folder):", tl.save_tool(candidate), flush=True)
            a5.STATE.update(last_groups=[], files_pointed=False)
            ask([{"role": "system", "content": ""}], "How many vowels are in the word mississippi?")
            print("learned tool uses:", tl.get_tool(candidate["spec"]["name"])["uses"], flush=True)
    except Exception as error:
        print(f"[{stamp()}] LEARNING FAILED: {type(error).__name__}: {error}", flush=True)

print("\n" + a5.cmd_usage([]), flush=True)

# 3. fallback: OpenAI unreachable on purpose (dummy key; closed port on this computer)
print(f"\n[{stamp()}] === fallback test ===", flush=True)
broken = ap.load_providers({"OPENAI_API_KEY": "sk-test-dummy-not-a-real-key-123456", "OPENAI_MODEL": "gpt-4.1-mini",
                            "OPENAI_BASE_URL": "http://127.0.0.1:9/v1", "BASE_URL": os.getenv("BASE_URL"),
                            "API_KEY": os.getenv("API_KEY"), "MODEL": os.getenv("MODEL")})
chain = ap.ProviderChain(broken, notify=lambda t: print(f"   [{t}]", flush=True))
a5.STATE["chain"] = chain
a5.STATE.update(last_groups=[], files_pointed=False)
ask([{"role": "system", "content": ""}], "Reply with one short sentence: what is the capital of France?")
print(f"\n[{stamp()}] === finished ===", flush=True)
