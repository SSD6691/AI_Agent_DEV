"""
toolbox/languages/report.py

The language report: translation quality per language and engine (from the live benchmark), grammar coverage,
review status, scripts and literature - written into the README (Appendix C, between the
<!-- languages-report:start --> and <!-- languages-report:end --> markers), and the badges the translator shows.

How quality is measured (tests/live/live_translate_benchmark.py):
    1. A fixed set of English sentences (SENTENCES) is translated into each Indian language by each engine.
    2. Every translation is translated back into English by one fixed "judge" (the OpenAI model), so all
       engines are judged the same way.
    3. The back-translation is compared with the original English with chrF (character n-gram F-score, the
       usual metric for Indian languages because it is fair to rich word forms): 0-100, higher is better.
    4. The score becomes a badge: good (>= GOOD), fair (>= FAIR) or weak. It also records whether the
       translation was written in the language's own script.
    Back-translation scores measure meaning that survives the round trip; they are a practical check, not a
    replacement for a human reviewer, and the badges say so.

What this file provides:
    SENTENCES                      - the benchmark sentences.
    chrf(hypothesis, reference)    - chrF score 0-100.
    badge(score)                   - "good", "fair" or "weak".
    script_share(text, language)   - how much of a text is in the language's own script (0-1).
    language_ok(text, language)    - False when the detector is sure the text is in another language.
    recheck(data)                  - apply that check to saved results again.
    load_benchmark(path) / save_benchmark(data, path) - the results (toolbox/languages/benchmark.json).
    languages_markdown(benchmark)  - the report as a stand-alone Markdown document (the languages of the अनुवाद
                                     page: Urdu left out).
    readme_block(benchmark)        - the same report as it appears inside the README (headings one level down).
    write_languages_markdown(...)  - put the report into the README (or write a stand-alone file to a path).
"""

import json
import os
from collections import Counter
from pathlib import Path

from toolbox.languages import LANGUAGES, label
from toolbox.languages.scripts import script_counts

GOOD, FAIR = 55.0, 40.0
OTHER_LANGUAGE_SHARE = 0.4          # a best guess this confident for another language marks the answer as wrong
BENCHMARK_FILE = Path(__file__).resolve().parent / "benchmark.json"
REPORT_EXCLUDED = {"urdu"}          # not offered on the अनुवाद page, so left out of the report (the chat keeps it)
README_START = "<!-- languages-report:start -->"
README_END = "<!-- languages-report:end -->"
ENGINE_NAMES = {"openai": "OpenAI", "ollama": "Local (Ollama)", "indictrans": "IndicTrans2 (offline)"}
SENTENCES = [
    "The train to Delhi leaves at seven in the morning.",
    "My grandmother tells us stories about the village where she grew up.",
    "Please drink enough water and rest for two days.",
    "The farmers are waiting for the rain before they plant the rice.",
    "Can you show me the way to the nearest post office?",
    "Reading books every evening has made my daughter curious about the world.",
]


def _ngrams(text, n):
    """
    Character n-grams of a text (spaces removed, as in chrF).

    Inputs:
        text (str): The text.
        n (int):    The n-gram length.

    Returns:
        Counter: n-gram -> count.
    """
    chars = "".join(str(text).split())
    return Counter(chars[i:i + n] for i in range(len(chars) - n + 1))


def chrf(hypothesis, reference, max_n=6, beta=2.0):
    """
    The chrF score of a hypothesis against a reference (character n-grams 1-6, recall weighted by beta=2).

    Inputs:
        hypothesis (str): The text to score (e.g. a back-translation).
        reference (str):  The correct text.
        max_n (int):      Longest n-gram.
        beta (float):     Weight of recall over precision.

    Returns:
        float: 0-100 (rounded to one decimal).
    """
    hypothesis, reference = str(hypothesis or "").casefold(), str(reference or "").casefold()
    precisions, recalls = [], []
    for n in range(1, max_n + 1):
        hyp, ref = _ngrams(hypothesis, n), _ngrams(reference, n)
        if not hyp or not ref:
            continue
        overlap = sum((hyp & ref).values())
        precisions.append(overlap / sum(hyp.values()))
        recalls.append(overlap / sum(ref.values()))
    if not precisions:
        return 0.0
    precision, recall = sum(precisions) / len(precisions), sum(recalls) / len(recalls)
    if precision + recall == 0:
        return 0.0
    score = (1 + beta ** 2) * precision * recall / (beta ** 2 * precision + recall)
    return round(100 * score, 1)


def badge(score):
    """
    The quality badge of a score.

    Inputs:
        score (float): chrF 0-100.

    Returns:
        str: "good", "fair" or "weak".
    """
    return "good" if score >= GOOD else "fair" if score >= FAIR else "weak"


def script_share(text, language):
    """
    How much of a text is written in the language's own script(s).

    Inputs:
        text (str):     The text.
        language (str): A language key.

    Returns:
        float: 0-1 (1.0 when the text has no letters).
    """
    counts = script_counts(str(text or ""))
    total = sum(counts.values())
    if not total:
        return 1.0
    allowed = set(LANGUAGES.get(language, {}).get("scripts", []))
    if allowed & {"assamese", "bengali"}:
        allowed |= {"assamese", "bengali"}
    return round(sum(n for s, n in counts.items() if s in allowed) / total, 3)


def language_ok(text, language):
    """
    Whether a translation is really in the language asked for (not in a neighbour sharing its script, such as
    Hindi instead of Bodo).

    Inputs:
        text (str):     The translation.
        language (str): The target language key.

    Returns:
        bool: False when the detector's best guess is another language with at least OTHER_LANGUAGE_SHARE
              confidence (or it is sure).
    """
    try:
        from toolbox.languages.detect import detect
        found = detect(str(text or ""))
    except Exception:                                  # without the detector, do not judge
        return True
    other = found.get("language") and found["language"] != language
    return not (other and (found.get("certain") or float(found.get("confidence") or 0) >= OTHER_LANGUAGE_SHARE))


def recheck(data):
    """
    Apply the language check to saved benchmark results again (after the detector improved, or for results
    saved before the check existed).

    Inputs:
        data (dict): Benchmark results (changed in place).

    Returns:
        list[tuple[str, str]]: (language, engine) pairs found to be in another language.
    """
    wrong = []
    for language, row in data.get("scores", {}).items():
        for kind, result in row.items():
            if result.get("error") or not result.get("sample"):
                continue
            result["language_ok"] = language_ok(result["sample"], language)
            result["badge"] = badge(result["score"]) if result["language_ok"] else "weak"
            if not result["language_ok"]:
                wrong.append((language, kind))
    return wrong


def load_benchmark(path=None):
    """
    The saved benchmark results.

    Inputs:
        path (str | Path | None): The file (None = toolbox/languages/benchmark.json).

    Returns:
        dict: {"date", "judge", "engines": {kind: model}, "scores": {language: {kind: {...}}}} or {}.
    """
    try:
        return json.loads(Path(path or BENCHMARK_FILE).read_text(encoding="utf-8"))
    except (OSError, ValueError):                      # no benchmark yet
        return {}


def save_benchmark(data, path=None):
    """
    Save benchmark results (written to a .tmp file first, then renamed).

    Inputs:
        data (dict):              The results.
        path (str | Path | None): The file (None = toolbox/languages/benchmark.json).

    Returns:
        Path: The file written.
    """
    target = Path(path or BENCHMARK_FILE)
    temporary = target.with_suffix(".tmp")
    temporary.write_text(json.dumps(data, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    os.replace(temporary, target)
    return target


def _cell(value):
    """
    Make text safe for a Markdown table cell.

    Inputs:
        value (object): Any value.

    Returns:
        str: Text with | escaped.
    """
    return str(value if value is not None else "").replace("|", "\\|").replace("\n", " ")


def languages_markdown(benchmark=None):
    """
    The language report as a stand-alone Markdown document.

    Inputs:
        benchmark (dict | None): Benchmark results (None = load_benchmark()).

    Returns:
        str: Markdown.
    """
    from toolbox.languages import grammar
    benchmark = load_benchmark() if benchmark is None else benchmark
    coverage = {row["language"]: row for row in grammar.coverage()}
    try:
        from toolbox import literature
        books = {row["language"]: row for row in literature.summary()}
    except Exception:                                  # the report still works without the catalogue
        books = {}
    indian = [k for k, v in LANGUAGES.items() if v.get("group") == "indian" and k not in REPORT_EXCLUDED]
    lines = [
        "# Languages",
        "",
        "<!-- Generated by toolbox.languages.report.languages_markdown() from the language registry, the grammar "
        "packs, the literature catalogue and toolbox/languages/benchmark.json. -->",
        "",
        f"What the assistant can do in each of the {len(indian)} Indian languages of the अनुवाद page, and how well "
        "each translation engine translates into it (Urdu is not offered on that page and is left out here; the "
        "chat still translates it). See also [README §2.8](README.md#28-translating) and [Appendix B]"
        "(README.md#12-appendix-b-choosing-an-ai-model).",
        "",
        "## Translation quality",
        "",
    ]
    scores = benchmark.get("scores", {})
    if scores:
        engines = [k for k in ("openai", "indictrans", "ollama") if any(k in row for row in scores.values())]
        models = benchmark.get("engines", {})
        lines += [
            f"Measured on {_cell(benchmark.get('date', '?'))}: {len(SENTENCES)} English sentences translated into "
            f"each language, translated back into English by the judge ({_cell(benchmark.get('judge', '?'))}) and "
            f"scored with **chrF** (0-100) against the original. Badges: 🟢 good ≥ {GOOD:.0f}, 🟡 fair ≥ {FAIR:.0f}, "
            "🔴 weak. *Script* is the share of letters written in the language's own script; *⚠ other language* "
            "means the language detector found the answer was written in another language (for example Hindi "
            "instead of Bodo) - such answers are always weak, whatever their score.",
            "",
            "Engines: " + "; ".join(f"**{ENGINE_NAMES.get(k, k)}** = `{_cell(models.get(k, '?'))}`" for k in engines)
            + ".",
            "",
            "| Language | " + " | ".join(ENGINE_NAMES.get(k, k) for k in engines) + " |",
            "|---|" + "---|" * len(engines),
        ]
        icons = {"good": "🟢", "fair": "🟡", "weak": "🔴"}
        for key in indian:
            row = scores.get(key, {})
            cells = []
            for kind in engines:
                result = row.get(kind)
                if not result:
                    cells.append("–")
                elif result.get("error"):
                    cells.append(f"⚠ {_cell(result['error'][:60])}")
                else:
                    wrong = " · ⚠ other language" if result.get("language_ok") is False else ""
                    cells.append(f"{icons.get(result['badge'], '')} {result['score']:.1f} · script "
                                 f"{round(100 * result.get('script', 1))}%{wrong}")
            lines.append(f"| {_cell(label(key))} | " + " | ".join(cells) + " |")
        averages = []
        for kind in engines:
            values = [scores[k][kind]["score"] for k in indian if kind in scores.get(k, {}) and
                      not scores[k][kind].get("error")]
            averages.append(f"{sum(values) / len(values):.1f}" if values else "–")
        lines += [f"| **Average** | " + " | ".join(averages) + " |", ""]
        lines += ["Back-translation scores show how much meaning survives the round trip; they do not replace a "
                  "native speaker's review. Short sentences and a single judge make small differences "
                  "(± 3 points) meaningless.", ""]
    else:
        lines += ["Not measured yet - run `python tests/live/live_translate_benchmark.py`.", ""]
    lines += ["### IndicTrans2 (offline)", "",
              "AI4Bharat's IndicTrans2 (MIT licence) is optional: `pip install -r requirements-indictrans.txt`, accept "
              "the model terms on huggingface.co (the models are gated), set `HF_TOKEN`, then `/engines download` "
              "(or Admin → Translation engines). In *Auto* mode it replaces the small local model when OpenAI is not "
              "available.", ""]
    if "indictrans" not in {k for row in scores.values() for k in row}:
        lines += ["*Not in the table above: its models were not downloaded when the benchmark ran.*", ""]
    lines += ["## Coverage by language", "",
              "| Language | Scripts | Family | Grammar topics | Examples | Review | Literature (verified) | "
              "Numbers in words |",
              "|---|---|---|---|---|---|---|---|"]
    words = {"english", "hindi", "tamil", "telugu"}
    for key in indian:
        data = LANGUAGES[key]
        row = coverage.get(key, {})
        book = books.get(key, {})
        lines.append(f"| {_cell(label(key))} | {_cell(', '.join(data['scripts']))} | {_cell(data.get('family', ''))} | "
                     f"{row.get('covered', 0)} / {row.get('total', 60)} | {row.get('examples', 0)} | "
                     f"{'needs review' if data.get('review') == 'needs review' else 'standard'} | "
                     f"{book.get('works', 0)} ({book.get('verified', 0)}) | {'✓' if key in words else '–'} |")
    lines += ["", "*Needs review* marks languages with few published references: their grammar packs are kept "
              "small and every page says that a native speaker should check them.", ""]
    return "\n".join(lines) + "\n"


def readme_block(benchmark=None):
    """
    The language report as it appears in the README's Appendix C: without its own title, headings one level
    down, links pointing inside the README.

    Inputs:
        benchmark (dict | None): Benchmark results (None = load_benchmark()).

    Returns:
        str: Markdown (no markers).
    """
    lines = languages_markdown(benchmark).split("\n")
    if lines and lines[0].startswith("# "):
        lines = lines[1:]
    out = []
    for line in lines:
        if line.startswith("## ") or line.startswith("### "):
            line = "#" + line
        out.append(line.replace("](README.md#", "](#"))
    return "\n".join(out).strip("\n") + "\n"


def write_languages_markdown(path=None, benchmark=None):
    """
    Put the language report into the README's Appendix C (between README_START and README_END), or write it
    as a stand-alone file when a path is given.

    Inputs:
        path (str | Path | None):  A stand-alone file to write (None = update the README).
        benchmark (dict | None):   Benchmark results (None = load_benchmark()).

    Returns:
        Path: The file written.

    Raises:
        ToolboxError: When the README has no Appendix C markers.
    """
    if path:
        target = Path(path)
        content = languages_markdown(benchmark)
    else:
        target = Path(__file__).resolve().parents[2] / "README.md"
        text = target.read_text(encoding="utf-8")
        if README_START not in text or README_END not in text:
            from toolbox.errors import ToolboxError
            raise ToolboxError("The README has no languages-report markers (Appendix C).")
        head, rest = text.split(README_START, 1)
        _old, tail = rest.split(README_END, 1)
        content = f"{head}{README_START}\n{readme_block(benchmark)}{README_END}{tail}"
    temporary = target.with_suffix(".tmp")
    temporary.write_text(content, encoding="utf-8")
    os.replace(temporary, target)
    return target
