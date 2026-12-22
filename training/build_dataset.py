"""
training/build_dataset.py

Builds the training data for level 3 of the local model's training (fine-tuning on Google Colab with
notebooks/train_rishi_on_colab.ipynb). Output: train.jsonl and eval.jsonl in chat format
({"messages": [system, user, assistant], "language", "source"}) plus sources.json (what went in, with licences).

Where the examples come from:
    grammar     - every written topic of the 22 grammar packs: "Explain <topic> in <language> grammar" -> the
                  pack's rule and examples; every exercise -> its answer. (This project's own content.)
    literature  - the verified catalogue cards: who wrote it, when, what it is about. Unverified titles teach
                  the model to say that the details could not be confirmed - never to invent them. Summaries
                  only: no text of protected works.
    parallel    - OPTIONAL sentence pairs you supply in --parallel DIR as en-<language>.tsv files
                  ("english<TAB>translation" per line), for example from AI4Bharat's BPCC (CC-BY-4.0) or
                  Samanantar (CC0). They become translation examples in both directions.
    The benchmark sentences (toolbox/languages/report.py) and test sets such as FLORES-200 / IN22 are NEVER
    used for training - they are only for scoring.

Processing: Unicode NFC, whitespace tidied, too short / too long pairs dropped, duplicates removed (by text),
each (language, source) capped at --max examples so no language drowns the others, then a fixed share of
every language goes to eval.jsonl (chosen by a hash of the text, so the split never changes between runs).
Big parallel files are cleaned in a process pool.

    python training/build_dataset.py                       grammar + literature only
    python training/build_dataset.py --parallel data/bpcc  plus your sentence pairs
    python training/build_dataset.py --max 3000 --out training/out
"""

import argparse
import hashlib
import json
import os
import random
import sys
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from toolbox import parallel                                    # noqa: E402  (after the path is set)
from toolbox.model_training import RISHI_SYSTEM                 # noqa: E402

DEFAULT_OUT = PROJECT_ROOT / "training" / "out"
DEFAULT_MAX = 5000                  # examples per (language, source)
EVAL_SHARE = 0.05                   # share of each language kept apart for evaluation
MIN_CHARS, MAX_CHARS = 2, 1200      # pair texts outside this range are dropped
PROCESS_MIN_LINES = 200_000         # this many parallel lines (in total) are cleaned in separate processes
LICENCES = {
    "grammar": "This project's grammar packs (same licence as the project).",
    "literature": "This project's catalogue cards: facts and own summaries only, no text of protected works.",
    "parallel": "Your sentence pairs - check their licence (BPCC: CC-BY-4.0, Samanantar: CC0).",
}


def tidy(text):
    """
    Normalise a text: NFC, single spaces, no control characters.

    Inputs:
        text (str): Any text.

    Returns:
        str: The tidy text.
    """
    text = unicodedata.normalize("NFC", str(text or ""))
    text = "".join(c for c in text if c in "\n\t" or unicodedata.category(c)[0] != "C")
    return " ".join(text.split())


def example(user, assistant, language, source):
    """
    One chat example.

    Inputs:
        user (str):      The user's message.
        assistant (str): The answer.
        language (str):  The language it is about.
        source (str):    "grammar", "literature" or "parallel".

    Returns:
        dict: {"messages": [...], "language", "source"}.
    """
    return {"messages": [{"role": "system", "content": RISHI_SYSTEM}, {"role": "user", "content": user},
                         {"role": "assistant", "content": assistant}], "language": language, "source": source}


def grammar_examples():
    """
    Examples from the grammar packs.

    Inputs:
        None.

    Returns:
        list[dict]: Chat examples.
    """
    from toolbox.languages import LANGUAGES, grammar
    out = []
    for language, data in LANGUAGES.items():
        if data.get("group") != "indian":
            continue
        name = data["name"]
        for item in grammar.topics(language):
            if not item["covered"]:
                continue
            entry = grammar.topic(language, item["id"])
            answer = entry["rule"]
            if entry["examples"]:
                answer += "\nExamples: " + "; ".join(
                    f"{e['native']}" + (f" ({e['roman']})" if e["roman"] else "") + f" - {e['english']}"
                    for e in entry["examples"][:4])
            out.append(example(f"Explain {entry['title'].lower()} in {name} grammar.", answer, language, "grammar"))
            for exercise in entry["exercises"]:
                out.append(example(f"{name} grammar ({entry['title']}): {exercise['question']}",
                                   exercise["answer"].split("|")[0].strip(), language, "grammar"))
    return out


def literature_examples():
    """
    Examples from the literature catalogue (facts and own summaries; unverified titles teach "not confirmed").

    Inputs:
        None.

    Returns:
        list[dict]: Chat examples.
    """
    from toolbox import literature
    from toolbox.languages import LANGUAGES
    out = []
    for card in literature.catalogue():
        name = LANGUAGES[card["language"]]["name"]
        title = card["roman"]
        if not card["verified"]:
            out.append(example(f"Who wrote the {name} work '{title}'?",
                               f"I could not confirm the author or date of '{title}' in published sources, so I "
                               "would rather not guess.", card["language"], "literature"))
            continue
        when = f" ({card['year']})" if card["year"] else ""
        out.append(example(f"Who wrote '{title}'?", f"'{title}'{when} is a {name} {card['kind']} by "
                                                    f"{card['author']}.", card["language"], "literature"))
        out.append(example(f"What is the {name} {card['kind']} '{title}' about?", card["summary"], card["language"],
                           "literature"))
        if card["awards"]:
            out.append(example(f"Did '{title}' win any awards?", f"Yes: {', '.join(card['awards'])}.",
                               card["language"], "literature"))
    return out


def _clean_lines(job):
    """
    Clean one parallel file (top-level so that it can run in a separate process).

    Inputs:
        job (tuple): (path, language key, language name).

    Returns:
        list[dict]: Translation examples in both directions.
    """
    path, language, name = job
    out = []
    with open(path, encoding="utf-8", errors="replace") as handle:
        for line in handle:
            parts = line.rstrip("\n").split("\t")
            if len(parts) < 2:
                continue
            english, other = tidy(parts[0]), tidy(parts[1])
            if not (MIN_CHARS <= len(english) <= MAX_CHARS and MIN_CHARS <= len(other) <= MAX_CHARS):
                continue
            out.append(example(f"Translate into {name}: {english}", other, language, "parallel"))
            out.append(example(f"Translate into English: {other}", english, language, "parallel"))
    return out


def parallel_examples(folder):
    """
    Translation examples from en-<language>.tsv files (cleaned in parallel; processes for big inputs).

    Inputs:
        folder (str | Path | None): The folder (None = none).

    Returns:
        list[dict]: Chat examples.
    """
    if not folder:
        return []
    from toolbox.languages import LANGUAGES, find_language
    jobs = []
    for path in sorted(Path(folder).glob("en-*.tsv")):
        key = find_language(path.stem.split("-", 1)[1])
        if key and LANGUAGES[key].get("group") == "indian":
            jobs.append((str(path), key, LANGUAGES[key]["name"]))
        else:
            print(f"   skipped {path.name}: not an Indian language")
    if not jobs:
        return []
    lines = sum(sum(1 for _ in open(p, encoding="utf-8", errors="replace")) for p, _, _ in jobs)
    runner = parallel.map_processes if len(jobs) > 1 and lines >= PROCESS_MIN_LINES else parallel.map_threads
    try:
        results = runner(_clean_lines, jobs)
    except Exception:                                  # no process pool here: threads
        results = parallel.map_threads(_clean_lines, jobs)
    out = []
    for job, (status, value) in zip(jobs, results):
        if status == "ok":
            out.extend(value)
        else:
            print(f"   {Path(job[0]).name} failed: {value}")
    return out


def _key(item):
    """
    The identity of an example (for duplicates and the eval split).

    Inputs:
        item (dict): A chat example.

    Returns:
        str: A hash of its user and assistant texts.
    """
    text = item["messages"][1]["content"] + "\u241f" + item["messages"][2]["content"]
    return hashlib.sha1(text.encode("utf-8")).hexdigest()


def balance(items, cap, seed=7):
    """
    Remove duplicates and cap each (language, source) group.

    Inputs:
        items (list[dict]): Examples.
        cap (int):          Most examples per (language, source).
        seed (int):         Random seed for which examples are kept when a group is too big.

    Returns:
        list[dict]: The kept examples.
    """
    seen, groups = set(), defaultdict(list)
    for item in items:
        key = _key(item)
        if key in seen or not item["messages"][2]["content"].strip():
            continue
        seen.add(key)
        groups[(item["language"], item["source"])].append(item)
    rng, kept = random.Random(seed), []
    for group in sorted(groups):
        members = groups[group]
        if len(members) > cap:
            members = rng.sample(members, cap)
        kept.extend(members)
    return kept


def split(items, share=EVAL_SHARE):
    """
    Split examples into training and evaluation sets (by hash: the same example always lands in the same set).

    Inputs:
        items (list[dict]): Examples.
        share (float):      Share for evaluation (0-0.5).

    Returns:
        tuple[list, list]: (train, eval).
    """
    train, evaluation = [], []
    for item in items:
        bucket = int(_key(item)[:8], 16) / 0xFFFFFFFF
        (evaluation if bucket < share else train).append(item)
    return train, evaluation


def _write_jsonl(path, items):
    """
    Write examples as JSON lines (via a .tmp file).

    Inputs:
        path (Path):        The file.
        items (list[dict]): The examples.

    Returns:
        None.
    """
    temporary = path.with_suffix(".tmp")
    with open(temporary, "w", encoding="utf-8") as handle:
        for item in items:
            handle.write(json.dumps(item, ensure_ascii=False) + "\n")
    os.replace(temporary, path)


def build(out=None, parallel_dir=None, cap=DEFAULT_MAX, share=EVAL_SHARE, seed=7):
    """
    Build train.jsonl, eval.jsonl and sources.json.

    Inputs:
        out (str | Path | None):          Output folder (None = training/out, git-ignored).
        parallel_dir (str | Path | None): Folder with en-<language>.tsv sentence pairs (optional).
        cap (int):                        Most examples per (language, source).
        share (float):                    Evaluation share.
        seed (int):                       Random seed.

    Returns:
        dict: {"folder", "train", "eval", "sources": {source: count}, "languages": {language: count}}.

    Raises:
        ValueError: For a bad cap or share.
    """
    if cap < 1 or not 0 <= share <= 0.5:
        raise ValueError("cap must be at least 1 and share between 0 and 0.5")
    folder = Path(out or DEFAULT_OUT)
    folder.mkdir(parents=True, exist_ok=True)
    builders = [grammar_examples, literature_examples, lambda: parallel_examples(parallel_dir)]
    items = []
    for status, value in parallel.map_threads(lambda f: f(), builders):
        if status == "ok":
            items.extend(value)
        else:
            print(f"   one source failed: {value}")
    kept = balance(items, cap, seed)
    train, evaluation = split(kept, share)
    random.Random(seed).shuffle(train)
    _write_jsonl(folder / "train.jsonl", train)
    _write_jsonl(folder / "eval.jsonl", evaluation)
    sources = Counter(item["source"] for item in kept)
    summary = {"folder": str(folder), "train": len(train), "eval": len(evaluation), "sources": dict(sources),
               "languages": dict(Counter(item["language"] for item in kept))}
    manifest = {**summary, "licences": {k: LICENCES[k] for k in sources}, "system_prompt": RISHI_SYSTEM,
                "never_used_for_training": ["toolbox/languages/report.SENTENCES (benchmark)", "FLORES-200", "IN22"]}
    (folder / "sources.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")
    return summary


def main(argv=None):
    """
    Command line entry point.

    Inputs:
        argv (list[str] | None): Arguments (None = sys.argv).

    Returns:
        int: 0 on success.
    """
    parser = argparse.ArgumentParser(description="Build the Rishi fine-tuning data (train.jsonl, eval.jsonl).")
    parser.add_argument("--out", default=None, help="output folder (default training/out)")
    parser.add_argument("--parallel", default=None, help="folder with en-<language>.tsv sentence pairs")
    parser.add_argument("--max", type=int, default=DEFAULT_MAX, help="examples per language and source")
    args = parser.parse_args(argv)
    summary = build(args.out, args.parallel, args.max)
    print(f"train.jsonl {summary['train']:,} · eval.jsonl {summary['eval']:,} → {summary['folder']}")
    print("by source: " + ", ".join(f"{k} {v:,}" for k, v in sorted(summary["sources"].items())))
    return 0


if __name__ == "__main__":
    sys.exit(main())
