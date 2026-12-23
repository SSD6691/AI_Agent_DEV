"""
toolbox/anuvada/pipeline.py

The rules-first part of every translation: what the rules can work out on their own, before IndicTrans2 or
the AI is asked anything. toolbox/translator.py calls prepare() first and only sends to an engine what the
rules could not answer - together with what the rules found.

The layers, in order (each result says which layer produced it):
    0  clean-up              normalise.normalise(): Unicode, invisible characters, | and || as dandas, spaces.
    1  spelling repair        sanskrit.analyse(): a group of letters that cannot be read as words is repaired
                              when exactly one common typing slip explains it; every repair is reported.
    2  phrase memory          memory.find(): approved translations, the project phrase book, and near matches
                              of known verses (with the letters that differ).
    3  Sanskrit analysis      sanskrit.analyse(): sandhi-viccheda, the grammar and meaning of every word.
    4  dictionaries           lexicon.lookup(): word meanings (Monier-Williams for Sanskrit, imported
                              Wiktionary lists for other languages).
    -> complete answers       a phrase-memory match for that target, or one word whose dictionary meaning is
                              the English translation.
    -> everything else        goes to IndicTrans2 / the AI (toolbox/translator.py) with reference_for(): the
                              known meaning of a recognised verse and the word analysis, which the AI is told to
                              follow. Its answer is kept by cache.py, so it is repeatable.

What this file provides:
    prepare(text, source, targets)   - the rules' result (see its docstring).
    reference_for(rules, target)     - the text given to the AI as a reference.
    word_table(rules)                - rows for the word-meaning table of the अनुवाद page.
    status()                         - what the rules layers have available.
"""

import re

from toolbox.anuvada import lexicon, memory, sanskrit
from toolbox.anuvada.normalise import normalise

MAX_ANALYSED_CHARS = 3000             # longer texts are cleaned and matched, but not analysed word by word
MAX_REFERENCE_WORDS = 80              # most words described to the AI
SANSKRIT_LIKE = {"sanskrit"}          # languages analysed with the Sanskrit analyser
DEVANAGARI_NEIGHBOURS = {"hindi", "marathi", "nepali", "konkani", "maithili", "dogri", "bodo"}


def status():
    """
    What the rules layers have available.

    Inputs:
        None.

    Returns:
        dict: {"sanskrit": sanskrit.status(), "lexicon": lexicon.status(), "phrases": int}.
    """
    return {"sanskrit": sanskrit.status(), "lexicon": lexicon.status(), "phrases": len(memory.phrase_book())}


def _target_key(target):
    """
    The language key of a target (resolve_targets() dict or a plain key).

    Inputs:
        target (dict | str): The target.

    Returns:
        str: The key ("" for a free-name target).
    """
    return target.get("key", "") if isinstance(target, dict) else str(target or "")


def _other_language_words(text, language):
    """
    Dictionary meanings of the words of a non-Sanskrit text (only when a dictionary for it was imported).

    Inputs:
        text (str):     The text.
        language (str): The language key.

    Returns:
        list[dict]: One group per word: {"surface", "split": False, "found", "repaired": None, "words": [...]}.
    """
    groups = []
    for word in re.findall(r"[^\W\d_]+", text)[:sanskrit.MAX_WORDS]:
        meaning = lexicon.best_meaning(language, lexicon.word_key(language, word))
        groups.append({"surface": word, "split": False, "found": meaning is not None, "repaired": None,
                       "words": [{"word": word, "iast": "", "slp1": "", "stem": "", "grammar":
                                  (meaning or {}).get("grammar", ""), "meaning": (meaning or {}).get("meaning", ""),
                                  "source": (meaning or {}).get("source", ""), "known": meaning is not None,
                                  "alternatives": 0}]})
    return groups


def prepare(text, source, targets):
    """
    Everything the rules can do for a text before any engine is asked.

    Inputs:
        text (str):                   The text to translate.
        source (str):                 The source language key ("" when unknown).
        targets (list[dict | str]):   Targets (translator.resolve_targets() dicts or keys).

    Returns:
        dict: {"text": the cleaned text, "changes": [clean-up notes], "repairs": [{"from", "to"}],
               "analysis": {"language", "groups", "complete", "ready", "reason"} | None,
               "literal": a word-by-word English line, "reference": the phrase-book entry the text matches
               (any target) | None, "answers": {target key: {"text", "layer", "notes"}} for targets the rules
               answered completely, "source": the source language (changed to "sanskrit" when a
               Devanagari text is a known Sanskrit verse)}.
    """
    cleaned = normalise(text)
    value = cleaned["text"]
    rules = {"text": value, "changes": list(cleaned["changes"]), "repairs": [], "analysis": None, "literal": "",
             "reference": None, "answers": {}, "source": source}
    # Sanskrit verses are often detected as Hindi or Marathi (same letters): a known verse settles it
    if source in DEVANAGARI_NEIGHBOURS:
        try:
            if memory.reference(value, "sanskrit"):
                source = rules["source"] = "sanskrit"
                rules["changes"].append("recognised as a Sanskrit verse from the phrase book (source set to Sanskrit)")
        except Exception:                              # the phrase book is optional
            pass
    # layer 2: phrase memory, per target
    for target in targets or []:
        key = _target_key(target)
        if not key or key == source:
            continue
        try:
            found = memory.find(value, source, key)
        except Exception:                              # a broken phrase book must not stop the translation
            found = None
        if found:
            notes = [f"From the {found['origin']}" + (f" ({found['source']})" if found["source"] else "") + "."]
            if not found["exact"]:
                notes.append("The text was recognised as a known verse with some letters different: "
                             + "; ".join(found["differences"]) + f". Known text: {found['matched']}")
            rules["answers"][key] = {"text": found["text"], "layer": found["origin"], "notes": notes}
    try:
        rules["reference"] = memory.reference(value, source) if source else None
    except Exception:
        rules["reference"] = None
    # layers 1, 3, 4: word analysis
    if source and len(value) <= MAX_ANALYSED_CHARS:
        try:
            if source in SANSKRIT_LIKE:
                analysis = sanskrit.analyse(value)
                rules["repairs"] = analysis["repairs"]
                rules["analysis"] = dict(analysis, language=source)
                rules["literal"] = sanskrit.literal(analysis) if analysis["ready"] else ""
            elif lexicon.status()["counts"].get(f"{source} · Wiktionary"):
                groups = _other_language_words(value, source)
                rules["analysis"] = {"language": source, "groups": groups, "ready": True, "reason": "ready",
                                     "complete": bool(groups) and all(g["found"] for g in groups),
                                     "repairs": [], "words": len(groups)}
        except Exception as error:                     # an analysis problem never stops the translation
            rules["analysis"] = {"language": source, "groups": [], "ready": False, "complete": False,
                                 "reason": f"{type(error).__name__}: {error}", "repairs": [], "words": 0}
    # a single word: its dictionary meaning is the English translation
    analysis = rules["analysis"]
    if analysis and analysis.get("ready") and len(analysis["groups"]) == 1 and \
            len(analysis["groups"][0]["words"]) == 1:
        word = analysis["groups"][0]["words"][0]
        for target in targets or []:
            if _target_key(target) == "english" and word["meaning"] and "english" not in rules["answers"]:
                rules["answers"]["english"] = {
                    "text": word["meaning"], "layer": "dictionary",
                    "notes": [f"One word: its meaning from the {word['source']}"
                              + (f" ({word['grammar']})" if word["grammar"] else "") + "."]}
    return rules


def reference_for(rules, target):
    """
    What the rules found, written for the AI as a reference it must follow.

    Inputs:
        rules (dict | None):  prepare() result.
        target (dict | str):  The target.

    Returns:
        str: The reference text ("" when the rules found nothing useful).
    """
    if not rules:
        return ""
    lines = []
    reference = rules.get("reference")
    if reference:
        how = "is" if reference["exact"] else "appears to be (with some letters different)"
        lines.append(f"The text {how} a known verse ({reference['source']}): {reference['matched']} - "
                     f"its meaning in English: \"{reference['english']}\". Keep to this meaning.")
    analysis = rules.get("analysis") or {}
    if analysis.get("ready") and analysis.get("groups"):
        words = []
        for group in analysis["groups"]:
            for word in group["words"]:
                if word.get("meaning"):
                    words.append(f"{word['word']} ({word['iast'] or word['word']}): "
                                 + "; ".join(x for x in (word.get("grammar"), word["meaning"]) if x))
        if words:
            lines.append("Word analysis by rules (sandhi split, grammar, dictionary meaning) - use these meanings:")
            lines += [f"- {w}" for w in words[:MAX_REFERENCE_WORDS]]
    if rules.get("repairs"):
        lines.append("Spelling repaired by rules: " + "; ".join(f"{r['from']} -> {r['to']}" for r in rules["repairs"]))
    return "\n".join(lines)


def word_table(rules):
    """
    Rows for the word-meaning table: one row per word, with the group it came from.

    Inputs:
        rules (dict | None): prepare() result.

    Returns:
        list[dict]: [{"as written", "split", "word", "stem / root", "grammar", "meaning", "from"}].
    """
    rows = []
    analysis = (rules or {}).get("analysis") or {}
    for group in analysis.get("groups", []):
        split = " + ".join(w["word"] for w in group["words"])
        for word in group["words"]:
            rows.append({"as written": group["surface"], "split": split if group["split"] else "",
                         "word": f"{word['word']}" + (f" ({word['iast']})" if word.get("iast") else ""),
                         "stem / root": word.get("stem", ""), "grammar": word.get("grammar", ""),
                         "meaning": word.get("meaning", "") or "—", "from": word.get("source", "")})
    return rows
