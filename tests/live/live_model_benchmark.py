"""
tests/live/live_model_benchmark.py

LIVE benchmark of AI models on the assistant's real work (OpenAI costs a few US cents; local models
need Ollama and run on this computer's GPU).

Every model answers the same 8 tasks through the REAL engine (assistant_5.get_ai_reply: tool choice,
file passages, tool loop), and is scored on:
    correct   - the answer contains the right result
    tool      - the expected tool was used (or none, for the explanation)
    tokens    - input / output tokens (from the provider)
    seconds   - time per answer
    cost      - US dollars (official prices, toolbox/model_catalog.py; local models are free)
Tasks: 17% of 2,340 · time in Tokyo · net pay from a (fictional) payslip · compound interest ·
16-character password · solving x² - 5x + 6 = 0 · explaining photosynthesis · JSON output (tool learning).
Picture models are scored separately: they must read "INVOICE TOTAL 1890" from a picture.

    python tests/live/live_model_benchmark.py openai            the OpenAI candidates
    python tests/live/live_model_benchmark.py ollama            the local candidates (installed ones)
    python tests/live/live_model_benchmark.py pictures          the local picture models
    python tests/live/live_model_benchmark.py openai gpt-6-luna one model only

Results are added to Output_Files/model_benchmark.json (used for the README's Appendix B).
"""


def _find_project_root():
    """
    Find the project folder (the one that contains assistant_5.py), so the script runs from anywhere.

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

import contextlib
import io
import json
import os
import re
import sys
import tempfile
import time
from datetime import datetime
from pathlib import Path

sys.path.insert(0, PROJECT_ROOT)
sys.path.insert(0, str(Path(PROJECT_ROOT) / "tests"))
os.chdir(PROJECT_ROOT)
from dotenv import load_dotenv

load_dotenv(os.path.join(PROJECT_ROOT, ".env"))
with contextlib.redirect_stdout(io.StringIO()):
    import assistant_5 as a5
from sample_files import use_sample_input_folder               # fictional payslip, never real files
from toolbox import ai_provider as ap, document_search, image_reader, model_catalog, ollama_manager

RESULTS_FILE = Path(PROJECT_ROOT) / "Output_Files" / "model_benchmark.json"
OPENAI_CANDIDATES = ["gpt-6-luna", "gpt-4o-mini", "gpt-5.4-nano", "gpt-5.4-mini", "gpt-6.1-terra"]
OLLAMA_CANDIDATES = ["qwen3:4b-instruct", "qwen3.5:4b", "qwen3:4b"]
PICTURE_CANDIDATES = ["qwen3.5:4b", "glm-ocr:latest"]


def has_both_roots(text):
    """
    Whether an answer gives both roots of x² - 5x + 6 = 0.

    Inputs:
        text (str): The answer.

    Returns:
        bool: True when both 2 and 3 appear as numbers.
    """
    return bool(re.search(r"(?<![\d.])2(?![\d])", text) and re.search(r"(?<![\d.])3(?![\d])", text))


TASKS = [
    {"id": "calc", "question": "What is 17% of 2,340?", "tools": {"calculate", "math"},
     "check": lambda t: bool(re.search(r"397[.,]8", t))},
    {"id": "time", "question": "What time is it in Tokyo right now?", "tools": {"get_time", "get_world_times"},
     "check": lambda t: bool(re.search(r"\b\d{1,2}[:.]\d{2}\b", t))},
    {"id": "files", "question": "What is the net pay in my payslip?", "tools": None,
     "check": lambda t: bool(re.search(r"50,?000", t))},
    {"id": "compound", "question": "I invest 5000 at 8% interest per year for 3 years, compounded quarterly. "
                                   "What is the final amount?", "tools": {"calculate", "math", "find_math_operation"},
     "check": lambda t: bool(re.search(r"6,?341\.2", t))},
    {"id": "password", "question": "Make me a 16-character alphanumeric password.", "tools": {"generate_password"},
     "check": lambda t: bool(re.search(r"(?<![A-Za-z0-9])[A-Za-z0-9]{16}(?![A-Za-z0-9])", t))},
    {"id": "quadratic", "question": "Solve x^2 - 5x + 6 = 0.", "tools": {"solve_quadratic", "calculate", "math"},
     "check": has_both_roots},
    {"id": "explain", "question": "Explain photosynthesis in two short sentences.", "tools": set(),
     "check": lambda t: bool(re.search(r"(?i)light", t) and re.search(r"(?i)sugar|glucose|energy", t))},
    {"id": "json", "json": True, "question": 'Return a JSON object with the keys "city" and "country" for Paris.',
     "tools": set(), "check": lambda t: (json.loads(t) or {}).get("country", "").lower() == "france"},
]


def make_chain(provider_name, model):
    """
    A chain with only one provider and model (no fallback, so the model itself is measured).

    Inputs:
        provider_name (str): "openai" or "ollama".
        model (str):         The model.

    Returns:
        ai_provider.ProviderChain: The chain.

    Raises:
        SystemExit: If that provider is not configured.
    """
    if provider_name == "openai":
        found = [p for p in ap.load_providers() if p.name == "openai"]
        if not found:
            raise SystemExit("No OPENAI_API_KEY in .env.")
        provider = found[0]
        provider.model = model
    else:
        provider = ap.Provider("ollama", ollama_manager.server_url() + "/v1", "ollama", model, timeout=300)
    provider.status = {"available": True, "reason": "ready"}
    return ap.ProviderChain([provider], max_session_tokens=0)


def run_task(chain, provider_name, model, task, folder):
    """
    Run one task through the real engine and score it.

    Inputs:
        chain (ProviderChain): The chain.
        provider_name (str):   "openai" or "ollama".
        model (str):           The model.
        task (dict):           A TASKS entry.
        folder (Path):         The sample files folder.

    Returns:
        dict: {"task", "correct", "tool_ok", "tools_used", "input_tokens", "output_tokens", "seconds", "cost",
               "answer" (shortened), "error"}
    """
    events = []
    state = a5.new_state(files_folder=str(folder), index=document_search.DocumentIndex(folder), emit=events.append,
                         chain=chain)
    before = dict(chain.usage()[provider_name])
    started = time.time()
    result = {"task": task["id"], "correct": False, "tool_ok": False, "tools_used": [], "error": None}
    try:
        with a5.use_state(state):
            if task.get("json"):
                response = chain.chat.completions.create(model="x", response_format={"type": "json_object"},
                                                         messages=[{"role": "system", "content": "Reply with JSON."},
                                                                   {"role": "user", "content": task["question"]}])
                answer = response.choices[0].message.content or ""
            else:
                history = [{"role": "system", "content": ""}, {"role": "user", "content": task["question"]}]
                answer = a5.get_ai_reply(chain, "x", history, "a helpful assistant", task["question"])
        used = sorted({(e.get("data") or {}).get("name") for e in events if e.get("kind") == "tool"} - {None})
        passages = any(e.get("kind") == "files" for e in events)
        try:
            result["correct"] = bool(task["check"](answer))
        except (ValueError, TypeError, AttributeError):
            result["correct"] = False
        if task["tools"] is None:                                   # file question: passages or a file tool
            result["tool_ok"] = passages or bool(set(used) & {"search_files", "read_file"})
        elif task["tools"]:
            result["tool_ok"] = bool(set(used) & task["tools"])
        else:
            result["tool_ok"] = True
        result.update(tools_used=used, answer=answer[:160].replace("\n", " "))
    except Exception as error:
        result["error"] = f"{type(error).__name__}: {ap.mask_secrets(str(error))[:160]}"
    after = chain.usage()[provider_name]
    result["input_tokens"] = after["prompt_tokens"] - before["prompt_tokens"]
    result["output_tokens"] = after["completion_tokens"] - before["completion_tokens"]
    result["seconds"] = round(time.time() - started, 1)
    result["cost"] = model_catalog.estimate_cost(model, result["input_tokens"], result["output_tokens"],
                                                 provider_name) or 0.0
    return result


def benchmark(provider_name, model, folder):
    """
    Run all tasks on one model and print a line per task.

    Inputs:
        provider_name (str): "openai" or "ollama".
        model (str):         The model.
        folder (Path):       The sample files folder.

    Returns:
        dict: {"provider", "model", "score", "tool_score", "input_tokens", "output_tokens", "cost", "seconds",
               "seconds_per_task", "tasks": [...]}
    """
    chain = make_chain(provider_name, model)
    print(f"\n=== {provider_name} {model} ===", flush=True)
    rows = []
    for task in TASKS:
        row = run_task(chain, provider_name, model, task, folder)
        rows.append(row)
        mark = "✓" if row["correct"] and row["tool_ok"] else ("½" if row["correct"] else "✗")
        print(f"  {mark} {row['task']:9} {row['seconds']:6.1f}s  {row['input_tokens']:6} in {row['output_tokens']:5} out"
              f"  ${row['cost']:.5f}  tools={','.join(row['tools_used']) or '-'}"
              + (f"  ERROR {row['error']}" if row["error"] else f"  {row.get('answer', '')[:70]!r}"), flush=True)
    summary = {"provider": provider_name, "model": model, "when": datetime.now().isoformat(timespec="seconds"),
               "score": sum(r["correct"] and r["tool_ok"] for r in rows), "correct": sum(r["correct"] for r in rows),
               "tool_score": sum(r["tool_ok"] for r in rows), "tasks_total": len(rows),
               "input_tokens": sum(r["input_tokens"] for r in rows), "output_tokens": sum(r["output_tokens"] for r in rows),
               "cost": round(sum(r["cost"] for r in rows), 5), "seconds": round(sum(r["seconds"] for r in rows), 1),
               "tasks": rows}
    summary["seconds_per_task"] = round(summary["seconds"] / len(rows), 1)
    print(f"  → {summary['score']}/{len(rows)} fully right, {summary['input_tokens']:,} in / "
          f"{summary['output_tokens']:,} out tokens, ${summary['cost']:.4f}, {summary['seconds_per_task']}s per task",
          flush=True)
    return summary


def picture_benchmark(models):
    """
    Ask local picture models to read the total from a picture of an invoice.

    Inputs:
        models (list[str]): The models.

    Returns:
        list[dict]: {"model", "correct", "seconds", "answer", "error"} per model.
    """
    from PIL import Image, ImageDraw, ImageFont
    picture = Path(tempfile.mkdtemp(prefix="assistant5_picture_")) / "invoice.png"
    image = Image.new("RGB", (900, 400), "white")
    draw = ImageDraw.Draw(image)
    try:
        font = ImageFont.load_default(size=56)
    except TypeError:
        font = ImageFont.load_default()
    draw.text((60, 80), "LAKEVIEW BAKERY", fill="black", font=font)
    draw.text((60, 220), "INVOICE TOTAL 1890", fill="black", font=font)
    image.save(picture)
    rows = []
    print("\n=== pictures ===", flush=True)
    for model in models:
        started = time.time()
        row = {"model": model, "correct": False, "answer": "", "error": None}
        try:
            result = image_reader.describe_image(str(picture), question="What is the invoice total written in the "
                                                 "picture? Answer with the number.", model=model,
                                                 base_url=ollama_manager.server_url() + "/v1", use_cache=False)
            row["answer"] = (result.get("answer") or "")[:160]
            row["correct"] = bool(re.search(r"1,?890", row["answer"]))
        except Exception as error:
            row["error"] = f"{type(error).__name__}: {str(error)[:160]}"
        row["seconds"] = round(time.time() - started, 1)
        rows.append(row)
        print(f"  {'✓' if row['correct'] else '✗'} {model:16} {row['seconds']:6.1f}s  "
              f"{row['error'] or repr(row['answer'][:90])}", flush=True)
    return rows


def save(entries, pictures=None):
    """
    Add results to Output_Files/model_benchmark.json (newer runs replace older ones of the same model).

    Inputs:
        entries (list[dict]):        benchmark() results.
        pictures (list | None):      picture_benchmark() results.

    Returns:
        None.
    """
    try:
        data = json.loads(RESULTS_FILE.read_text(encoding="utf-8")) if RESULTS_FILE.is_file() else {}
    except (OSError, ValueError):
        data = {}
    models = {f"{e['provider']}:{e['model']}": e for e in data.get("models", [])}
    for entry in entries:
        models[f"{entry['provider']}:{entry['model']}"] = entry
    data["models"] = list(models.values())
    if pictures is not None:
        data["pictures"] = pictures
    data["hardware"] = model_catalog.detect_hardware()
    data["updated"] = datetime.now().isoformat(timespec="seconds")
    RESULTS_FILE.parent.mkdir(parents=True, exist_ok=True)
    temporary = RESULTS_FILE.with_suffix(".tmp")           # write first, then swap: an interruption never
    temporary.write_text(json.dumps(data, indent=1), encoding="utf-8")       # leaves an empty results file
    os.replace(temporary, RESULTS_FILE)
    print(f"\nSaved to {RESULTS_FILE}", flush=True)


if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "openai"
    chosen = sys.argv[2:]
    folder, _ = use_sample_input_folder()
    if which == "pictures":
        save([], picture_benchmark(chosen or PICTURE_CANDIDATES))
    else:
        candidates = chosen or (OPENAI_CANDIDATES if which == "openai" else
                                [m for m in OLLAMA_CANDIDATES if ollama_manager.is_installed(m)])
        save([benchmark(which, model, Path(folder)) for model in candidates])
