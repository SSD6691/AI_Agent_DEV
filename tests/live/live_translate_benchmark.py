"""
tests/live/live_translate_benchmark.py

LIVE translation benchmark: how well each engine translates English into each of the 22 Indian languages.
It costs a few US cents with OpenAI (about 90 short requests) and takes 20-40 minutes for a local model.

For every language and engine:
    1. the benchmark sentences (toolbox/languages/report.SENTENCES) are translated from English into the
       language through the real translator (toolbox/translator.py), with only that engine;
    2. the result is translated back into English by one fixed judge (the OpenAI model), so every engine is
       judged the same way;
    3. chrF compares the back-translation with the original English (0-100) and gives a badge (good / fair /
       weak); the share of letters in the language's own script is recorded too, and the language detector
       checks that the answer is really in that language (a small model may answer Bodo in Hindi, which
       back-translates well) - an answer in another language is marked weak.

Engines: "openai" (the app's OpenAI model), "ollama" (the app's local model) and "indictrans" (IndicTrans2,
only when its models are downloaded). OpenAI jobs run 6 at a time in threads; the local model and IndicTrans2
run one job at a time (one GPU / one model).

    python tests/live/live_translate_benchmark.py                 every engine that is available
    python tests/live/live_translate_benchmark.py openai          one engine
    python tests/live/live_translate_benchmark.py ollama tamil,hindi   one engine, some languages
    python tests/live/live_translate_benchmark.py --model rishi-indic  a trained local model against the base
                                                                       model (kept only if better)

Results are merged into toolbox/languages/benchmark.json (used for the quality badges) and the README's
Appendix C (the language report) is written again.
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

import os
import sys
import time
from datetime import date

sys.path.insert(0, PROJECT_ROOT)
os.chdir(PROJECT_ROOT)
try:
    from dotenv import load_dotenv
    load_dotenv(os.path.join(PROJECT_ROOT, ".env"))
except ImportError:                                    # .env support is optional
    pass

from toolbox import ToolboxError, ai_provider as ap, indictrans, model_training, parallel, translator
from toolbox.languages import LANGUAGES
from toolbox.languages import report

ENGLISH = " ".join(report.SENTENCES)
INDIAN = [k for k, v in LANGUAGES.items() if v.get("group") == "indian"]


def single_chain(name):
    """
    A chain with only one configured provider (no fallback, so that provider itself is measured).

    Inputs:
        name (str): "openai" or "ollama".

    Returns:
        ai_provider.ProviderChain | None: The chain, or None when that provider is not configured.
    """
    found = [p for p in ap.load_providers() if p.name == name]
    if not found:
        return None
    provider = found[0]
    if not provider.model:                             # the app's own choice when .env names no model
        from toolbox import model_catalog, model_policy
        policy = model_policy.settings()
        provider.model = policy["default_openai_model"] or model_catalog.recommend_openai() if name == "openai" \
            else policy["default_ollama_model"]
    provider.status = {"available": True, "reason": "ready"}
    return ap.ProviderChain([provider], max_session_tokens=0)


def model_of(chain):
    """
    The model name of a single-provider chain.

    Inputs:
        chain (ProviderChain): The chain.

    Returns:
        str: The model.
    """
    return str(chain.providers[0].model or "?")


def measure(job):
    """
    Translate into one language with one engine, translate back with the judge, and score it.

    Inputs:
        job (tuple): (language key, engine kind, chain or None, judge chain).

    Returns:
        dict: {"language", "engine", "score", "badge", "script", "seconds", "tokens", "sample", "error"}.
    """
    language, kind, chain, judge = job
    started = time.time()
    try:
        result = translator.translate(ENGLISH, [language], client=chain, source="english",
                                      engine="indictrans" if kind == "indictrans" else "ai")
        entry = result["results"][0]
        if not entry["ok"]:
            raise ToolboxError("; ".join(entry["errors"])[:200] or "not translated")
        back = translator.translate(entry["text"], ["english"], client=judge, source=language, engine="ai")
        back_text = back["results"][0]["text"]
        score = report.chrf(back_text, ENGLISH)
        language_ok = report.language_ok(entry["text"], language)
        return {"language": language, "engine": kind, "score": score,
                "badge": report.badge(score) if language_ok else "weak", "language_ok": language_ok,
                "script": report.script_share(entry["text"], language), "seconds": round(time.time() - started, 1),
                "tokens": result["tokens"], "sample": entry["text"][:600], "back": back_text[:300], "error": ""}
    except Exception as error:                         # one failure must not stop the benchmark
        return {"language": language, "engine": kind, "score": 0.0, "badge": "weak", "script": 0.0,
                "seconds": round(time.time() - started, 1), "tokens": 0, "sample": "", "back": "",
                "error": f"{type(error).__name__}: {str(error)[:200]}"}


def main(argv):
    """
    Run the benchmark and save the results.

    Inputs:
        argv (list[str]): [engine] [language,language...].

    Returns:
        int: 0 on success, 1 when nothing could be measured.
    """
    candidate = None
    if "--model" in argv:                              # measure a trained local model against the base model
        at = argv.index("--model")
        candidate = argv[at + 1] if at + 1 < len(argv) else None
        argv = argv[:at] + argv[at + 2:]
        if not candidate:
            print("--model needs a model name, e.g. --model rishi-indic")
            return 1
        if not argv or argv[0] != "ollama":           # "--model NAME hindi,tamil" = the local engine
            argv = ["ollama", *argv]
    candidate_scores = {}
    wanted_engines = [argv[0]] if argv else ["openai", "ollama", "indictrans"]
    languages = argv[1].split(",") if len(argv) > 1 else INDIAN
    judge = single_chain("openai")
    if judge is None:
        print("The benchmark needs OPENAI_API_KEY (the judge).")
        return 1
    chains = {"openai": judge, "ollama": single_chain("ollama"), "indictrans": None}
    if candidate and chains["ollama"] is not None:
        chains["ollama"].providers[0].model = candidate
    engines = []
    for kind in wanted_engines:
        if kind == "indictrans" and not indictrans.ready():
            print(f"IndicTrans2 skipped: {indictrans.status()['reason']}")
        elif kind != "indictrans" and chains.get(kind) is None:
            print(f"{kind} skipped: not configured.")
        else:
            engines.append(kind)
    data = report.load_benchmark()
    data.setdefault("scores", {})
    data.setdefault("engines", {})
    data["judge"] = f"OpenAI {model_of(judge)}"
    data["date"] = date.today().isoformat()
    data["sentences"] = len(report.SENTENCES)
    for kind in engines:
        data["engines"][kind] = "IndicTrans2 distilled (200M / 320M)" if kind == "indictrans" else \
            f"{model_of(chains[kind])}"
        jobs = [(language, kind, chains[kind], judge) for language in languages]
        workers = 6 if kind == "openai" else 1
        print(f"\n== {kind} ({data['engines'][kind]}): {len(jobs)} languages, {workers} at a time", flush=True)
        if workers == 1:                               # one at a time: save and show each language as it ends
            outcomes = (("ok", measure(job)) for job in jobs)
        else:
            outcomes = iter(parallel.map_threads(measure, jobs, workers=workers))
        for (status, value), (language, *_rest) in zip(outcomes, jobs):
            row = value if status == "ok" else {"language": language, "engine": kind, "score": 0.0, "badge": "weak",
                                                "script": 0.0, "error": str(value)}
            fields = {k: row.get(k) for k in ("score", "badge", "language_ok", "script", "seconds", "tokens",
                                                "sample", "error")}
            if candidate:                              # a trained model: recorded with it, not in the table
                candidate_scores[language] = fields
            else:
                data["scores"].setdefault(language, {})[kind] = fields
            print(f"   {language:<10} {row['score']:>5.1f} {row['badge']:<5} script {row['script']:.0%} "
                  f"{row.get('seconds', 0):>5.1f}s {row['error'][:80]}", flush=True)
            if candidate:
                model_training.record(candidate, {"scores": candidate_scores})
            else:
                report.save_benchmark(data)            # saved after every language: a crash keeps the rest
    if candidate:
        decision = model_training.decide({k: v["ollama"] for k, v in data["scores"].items() if "ollama" in v},
                                         candidate_scores)
        model_training.record(candidate, {"decision": decision})
        print(f"\n{candidate}: {decision['reason']}")
        return 0
    path = report.write_languages_markdown(benchmark=data)
    print(f"\nSaved {report.BENCHMARK_FILE.name} and the report in {path.name} (Appendix C).")
    return 0 if engines else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
