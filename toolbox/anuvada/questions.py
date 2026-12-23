"""
toolbox/anuvada/questions.py

The अनुवाद page's "Ask, one by one" mode: many requests - typed, pasted or read from an uploaded file - each
understood and answered on its own, with the steps that led to the answer.

What happens in this file:
  1. split_requests(text, kind) cuts the text into requests (numbered lines, blank lines, one per line in a
     spreadsheet; shared with the Calculator's question splitter).
  2. parse_request(text, default_targets) understands one request (rules only, no AI):
         "Translate 'Good morning' into Tamil and Hindi" · "How do you say thank you in Bengali?"
         "What is 'thank you' in Bengali?" · "Good night in Marathi"           -> translate (named languages)
         "Meaning of कर्मण्येवाधिकारस्ते" · "What does धर्म mean?"               -> meaning (into English, word meanings)
         "Write नमस्ते भारत in Telugu script" · "Transliterate … to Greek"      -> script (no translation)
         "Split the sandhi in वसुधैव कुटुम्बकम्" · "sandhi-viccheda of …"        -> sandhi (Sanskrit word analysis)
         anything else                                                        -> translate into the chosen languages
     Urdu is not offered on this page: a request for Urdu gets a short message and no AI call.
  3. answer(request, chain) answers it in this order:
         the rules (phrase book, approved translations, dictionary, sandhi-viccheda, script converter)
         -> IndicTrans2 (offline, when installed) -> the local Ollama model (OLLAMA_TIMEOUT s) -> OpenAI.
     The order is made by OrderedClient, which wraps the visitor's provider chain: the translator sees no
     cloud provider (so it prefers IndicTrans2) and every AI request is sent with provider_order
     ["ollama", "openai"] and the Ollama time limit (ai_provider.ProviderChain.complete).
     Each answer lists its steps (clean-up, spelling repairs, a recognised verse, sandhi equations, word
     meanings, who translated each language) and carries its own tokens and time (capture_usage).
  4. answer_stream(requests, chain) answers all requests at the same time and yields them in order.

What this file provides:
    split_requests, parse_request, OrderedClient, answer, answer_stream, answer_text, KIND_LABELS
"""

import concurrent.futures
import contextvars
import re
import time
from types import SimpleNamespace

from toolbox import ai_provider
from toolbox.errors import ToolboxError

OLLAMA_TIMEOUT = 45
AI_ORDER = ["ollama", "openai"]
EXCLUDED = {"urdu"}
EXCLUDED_MESSAGE = "Urdu is not offered on the अनुवाद page."
MAX_TARGETS = 5
KIND_LABELS = {"translate": "🪔 Translation", "meaning": "📖 Meaning", "script": "🔁 Script", "sandhi": "✂️ Sandhi",
               "excluded": "🚫 Not offered"}
_QUOTES = "'\"‘’“”«»„"


def split_requests(text, kind=None):
    """
    Cut a text into separate requests.

    Inputs:
        text (str):        Typed or pasted text, or an uploaded file's text.
        kind (str | None): The document reader's kind ("spreadsheet" = one request per row).

    Returns:
        list[str]: The requests (at most 30).
    """
    from toolbox import question_solver
    return question_solver.split_questions(text, kind)


def _unquote(text):
    """A text without surrounding quotes and end punctuation. Inputs: text (str). Returns: str."""
    text = str(text or "").strip().rstrip("?.!").strip()
    while len(text) >= 2 and text[0] in _QUOTES and text[-1] in _QUOTES:
        text = text[1:-1].strip()
    return text


def _languages(names):
    """
    Language keys from a list of names ("Tamil and Hindi", "tamil, bengali & hindi").

    Inputs:
        names (str): The names.

    Returns:
        list[str] | None: Keys (in order, no repeats), or None when any name is not a language.
    """
    from toolbox import languages as langs
    keys = []
    for part in re.split(r"\s*(?:,|&|\band\b|\bor\b)\s*", str(names or "").strip().rstrip("?.!")):
        part = re.sub(r"^(?:the|both)\s+", "", part.strip(), flags=re.IGNORECASE)
        part = re.sub(r"\s+(?:language|languages)$", "", part, flags=re.IGNORECASE)
        if not part:
            continue
        try:
            key = langs.find_language(part)
        except Exception:                               # an odd name is simply not a language
            key = None
        if not key:
            return None
        if key not in keys:
            keys.append(key)
    return keys or None


def _script_key(name):
    """
    The script converter's key for a script name ("Telugu", "Greek", "Devanagari", "IAST", "Ol Chiki").

    Inputs:
        name (str): The name.

    Returns:
        str | None: An all_scripts key, a transliterate target, or None.
    """
    from toolbox.anuvada import all_scripts
    from toolbox.languages import transliterate as ltrans
    wanted = re.sub(r"\s+", " ", str(name or "").strip().lower())
    for key, info in all_scripts.TARGET_INFO.items():
        if wanted in (key.replace("_", " "), info["name"].lower(), info["name"].lower().split(" (")[0]):
            return key
    try:
        target, _language = ltrans.resolve_target(wanted)
        return target
    except Exception:                                   # not a script this page can write
        return None


def parse_request(text, default_targets=None, default_source="auto"):
    """
    Understand one request (rules only).

    Inputs:
        text (str):                      The request.
        default_targets (list | None):   Languages for a plain text ("translate into the chosen languages").
        default_source (str):            "auto" or a language key.

    Returns:
        dict: {"kind": "translate" | "meaning" | "script" | "sandhi" | "excluded", "text": the text to work on,
               "targets": [language keys], "script": script key or None, "source": "auto" or a key,
               "request": the request as typed}.
    """
    raw = str(text or "").strip()
    defaults = [t for t in (default_targets or []) if t][:MAX_TARGETS]
    request = {"kind": "translate", "text": raw, "targets": defaults, "script": None, "source": default_source,
               "request": raw}
    match = re.match(r"^(?:please\s+)?(?:split\s+(?:up\s+)?(?:the\s+)?sandhi\s+(?:in|of)|sandhi[- ]?viccheda\s+"
                     r"(?:of|for)|break\s+(?:up\s+)?(?:the\s+)?sandhi\s+(?:in|of))\s*[:\-]?\s*(.+)$", raw, re.IGNORECASE)
    if match:
        return dict(request, kind="sandhi", text=_unquote(match.group(1)), targets=["english"], source="sanskrit")
    match = (re.match(r"^(?:please\s+)?(?:write|transliterate|convert|show)\s+(.+?)\s+(?:in|into|to)\s+(?:the\s+)?"
                      r"(.+?)\s+(?:script|letters|alphabet)\s*[?.!]?$", raw, re.IGNORECASE)
             or re.match(r"^(?:please\s+)?transliterate\s+(.+?)\s+(?:in|into|to)\s+(.+?)\s*[?.!]?$", raw, re.IGNORECASE)
             or re.match(r"^(.+?)\s+in\s+(.+?)\s+script\s*[?.!]?$", raw, re.IGNORECASE))
    if match:
        key = _script_key(match.group(2))
        if key:
            return dict(request, kind="script", text=_unquote(match.group(1)), script=key, targets=[])
    match = (re.match(r"^(?:what\s+(?:is|'s)\s+the\s+meaning\s+of|meaning\s+of|define)\s+(.+?)\s*[?.!]?$", raw,
                      re.IGNORECASE)
             or re.match(r"^what\s+does\s+(.+?)\s+mean\s*[?.!]?$", raw, re.IGNORECASE))
    if match:
        return dict(request, kind="meaning", text=_unquote(match.group(1)), targets=["english"])
    patterns = (r"^(?:please\s+)?translate\s+(.+?)\s+(?:in|into|to)\s+(.+?)\s*[?.!]?$",
                r"^how\s+(?:do\s+(?:you|i|we)|to|would\s+you)\s+say\s+(.+?)\s+in\s+(.+?)\s*[?.!]?$",
                r"^what\s+(?:is|'s)\s+(.+?)\s+in\s+(.+?)\s*[?.!]?$",
                r"^(.+?)\s+(?:in|into|to)\s+(.+?)\s*[?.!]?$")
    for pattern in patterns:
        match = re.match(pattern, raw, re.IGNORECASE)
        if match:
            keys = _languages(match.group(2))
            if keys:
                if any(k in EXCLUDED for k in keys):
                    return dict(request, kind="excluded", text=_unquote(match.group(1)), targets=keys)
                return dict(request, text=_unquote(match.group(1)), targets=keys[:MAX_TARGETS])
    match = re.match(r"^(?:please\s+)?translate\s*:?\s+(.+)$", raw, re.IGNORECASE)
    if match:
        request["text"] = _unquote(match.group(1))
    return request


class OrderedClient:
    """
    The visitor's provider chain, made to answer in the अनुवाद question order: IndicTrans2 is preferred by the
    translator (this client shows it no cloud provider), and every AI request goes to Ollama first (with a
    time limit), then OpenAI. Token allowance and usage records still go through the chain.

    Inputs (constructor):
        chain (ProviderChain): The visitor's chain.

    Output:
        An OpenAI-style client: .chat.completions.create(model=None, messages=[...], **options).
    """

    providers = ()                                       # translator.plan_engines: "no cloud" -> IndicTrans2 first

    def __init__(self, chain):
        """Wrap the chain. Inputs: chain (ProviderChain). Returns: None."""
        self.chain = chain
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self.create))

    def create(self, model=None, messages=None, **options):
        """
        Send one request: Ollama first (OLLAMA_TIMEOUT s), then OpenAI.

        Inputs:
            model (str | None):    Ignored (each provider uses its own).
            messages (list[dict]): The chat messages.
            **options:             Request options (response_format, temperature ...).

        Returns:
            object: The chat completion response.
        """
        options.pop("model", None)
        return self.chain.complete(messages, provider_order=list(AI_ORDER),
                                   provider_timeouts={"ollama": OLLAMA_TIMEOUT}, **options)


def _steps_from_rules(rules):
    """
    The steps the rules took: clean-up, repairs, a recognised verse, sandhi equations, word meanings.

    Inputs:
        rules (dict | None): translator.translate()["rules"] (or pipeline.prepare()).

    Returns:
        list[str]: Markdown steps (LaTeX for the sandhi equations).
    """
    from toolbox import math_latex
    from toolbox.anuvada import pipeline
    steps = []
    rules = rules or {}
    for change in rules.get("changes") or []:
        steps.append(f"Cleaned up: {math_latex.md_escape(change)}")
    for repair in rules.get("repairs") or []:
        steps.append(f"Spelling repaired: {math_latex.md_escape(repair['from'])} → {math_latex.md_escape(repair['to'])}")
    reference = rules.get("reference")
    if reference:
        steps.append(f"Recognised as **{math_latex.md_escape(reference['source'])}**"
                     + ("" if reference.get("exact") else " (some letters differ)"))
    for line in math_latex.sandhi_latex(rules):
        steps.append(f"Sandhi: ${line}$")
    rows = pipeline.word_table(rules)
    if rows:
        words = "; ".join(f"{math_latex.md_escape(r['word'])} – {math_latex.md_escape(r['meaning'])}"
                          for r in rows[:12])
        steps.append(f"Word meanings: {words}")
    return steps


def _layer_of(result, usage):
    """
    Who answered a translation: the AI provider when an AI call was made, else the rules / saved answer /
    IndicTrans2.

    Inputs:
        result (dict):  translator.translate() result.
        usage (dict):   capture_usage() box.

    Returns:
        str: "rules", "cache", "indictrans", "ollama", "openai" or "ai".
    """
    if usage.get("calls") and usage.get("providers"):
        return usage["providers"][-1]
    layers = {entry.get("layer") for entry in result.get("results", [])}
    engines = " ".join(e for entry in result.get("results", []) for e in entry.get("engines", []))
    if "IndicTrans" in engines:
        return "indictrans"
    return "cache" if "saved" in layers else "rules"     # no AI call: the rules (or nothing to translate)


def rules_source(text, targets, source="auto"):
    """
    The source language worked out by the rules, so a known phrase needs no AI to identify its language: the
    language detector's answer when it is certain, or when the phrase book knows the text in that language
    (a Devanagari text the phrase book knows as a Sanskrit verse is Sanskrit).

    Inputs:
        text (str):           The text.
        targets (list[str]):  The target language keys.
        source (str):         The source chosen ("auto" = work it out).

    Returns:
        str: A language key, or "auto" when the rules cannot tell.
    """
    if source and source != "auto":
        return source
    try:
        from toolbox.anuvada import memory
        from toolbox.languages import detect
        found = detect.detect(text)
        language = found.get("language")
        if not language:
            return "auto"
        if found.get("certain") or any(memory.find(text, language, target) for target in targets or []):
            return language
        from toolbox.anuvada.pipeline import DEVANAGARI_NEIGHBOURS
        if language in DEVANAGARI_NEIGHBOURS and any(memory.find(text, "sanskrit", t) for t in targets or []):
            return "sanskrit"                              # a known Sanskrit verse in Devanagari
    except Exception:                                   # the translator still detects it
        pass
    return "auto"


def _meaning_by_rules(text, out):
    """
    Answer "meaning of …" from the rules: the Sanskrit word analysis (word meanings, sandhi, a word-by-word line).

    Inputs:
        text (str):  The word or verse.
        out (dict):  The answer being built (filled in when the rules answer).

    Returns:
        bool: True when the rules answered.
    """
    try:
        from toolbox.anuvada import pipeline, sanskrit
        from toolbox.languages import detect
        if not sanskrit.ready() or not re.search(r"[\u0900-\u097f]", text):
            return False
        found = detect.detect(text).get("language") or "sanskrit"
        rules = pipeline.prepare(text, "sanskrit" if found != "sanskrit" else found, ["english"])
        rows = pipeline.word_table(rules)
        if not rows or not any(row.get("meaning") not in ("", "—") for row in rows):
            return False
        literal = rules.get("literal") or "; ".join(row["meaning"] for row in rows)
        out.update(layer="rules", ok=True, rules=rules, steps=_steps_from_rules(rules),
                   translations=[{"target": "english", "label": "English – word by word (rules)", "text": literal,
                                  "romanised": "", "layer": "rules", "engines": ["📏 Rules"], "notes": [],
                                  "ok": True}])
        return True
    except Exception:                                   # the AI can still answer
        return False


def answer(request, chain=None, number=1):
    """
    Answer one parsed request.

    Inputs:
        request (dict):               From parse_request().
        chain (ProviderChain | None): The visitor's AI chain (None = rules and IndicTrans2 only).
        number (int):                 The request's number (1, 2 ...).

    Returns:
        dict: {"number", "request", "kind", "text", "targets", "layer", "ok", "message", "steps" [Markdown],
               "translations" [{"target", "label", "text", "romanised", "layer", "engines"}], "script_result"
               (script converter card) or None, "rules" (the rules' findings) or None, "seconds", "usage"}.
    """
    started = time.perf_counter()
    out = {"number": number, "request": request["request"], "kind": request["kind"], "text": request["text"],
           "targets": request["targets"], "layer": "error", "ok": False, "message": "", "steps": [],
           "translations": [], "script_result": None, "rules": None, "seconds": 0.0, "usage": {}}
    with ai_provider.capture_usage() as usage:
        try:
            if request["kind"] == "excluded":
                out.update(layer="rules", message=EXCLUDED_MESSAGE)
            elif not request["text"].strip():
                out.update(message="There is no text to work on in this request.")
            elif request["kind"] == "script":
                from toolbox.anuvada import all_scripts
                from toolbox.languages import transliterate as ltrans
                if request["script"] in all_scripts.TARGET_INFO:
                    converted = all_scripts.convert(request["text"], request["script"])
                else:
                    plain = ltrans.transliterate(request["text"], request["script"])
                    converted = {"key": request["script"], "name": plain["target_name"], "text": plain["text"],
                                 "converted": plain["converted"], "note": "; ".join(plain["notes"]),
                                 "approximate": plain["approximate"], "where": "", "script_code": "Zyyy",
                                 "font": None, "rtl": False, "group": "indian"}
                if not converted.get("converted"):
                    out.update(message="Nothing to convert: use an Indian script, or Latin letters in a named "
                                       "romanisation (e.g. 'namaste' in ITRANS on the Script converter tab).")
                else:
                    out.update(layer="rules", ok=True, script_result=converted,
                               steps=[f"Written in {converted['name']} letters by the script converter – nothing "
                                      "translated, no AI."] + ([f"Note: {converted['note']}"] if converted.get("note")
                                                              else []))
            elif request["kind"] == "sandhi":
                from toolbox.anuvada import pipeline, sanskrit
                if not sanskrit.ready():
                    out.update(message="The Sanskrit word analysis is not installed on this server "
                                       "(python -m toolbox.anuvada setup).")
                else:
                    rules = pipeline.prepare(request["text"], "sanskrit", [])
                    steps = _steps_from_rules(rules)
                    out.update(layer="rules", ok=bool(steps), rules=rules, steps=steps,
                               message="" if steps else "No sandhi split was found in this text.")
            elif request["kind"] == "meaning" and _meaning_by_rules(request["text"], out):
                pass                                    # the word analysis answered: no AI needed
            else:
                from toolbox import translator
                if not request["targets"]:
                    raise ToolboxError("Say which language to translate into (e.g. '… into Tamil'), or choose the "
                                       "languages above.")
                client = OrderedClient(chain) if chain is not None else None
                source = rules_source(request["text"], request["targets"], request["source"])
                result = translator.translate(request["text"], request["targets"], client=client,
                                              source=source, gloss=request["kind"] == "meaning")
                out["rules"] = result.get("rules")
                out["steps"] = _steps_from_rules(result.get("rules"))
                for entry in result["results"]:
                    out["translations"].append({"target": entry["target"], "label": entry["label"],
                                                "text": entry["text"], "romanised": entry.get("romanised", ""),
                                                "layer": entry.get("layer"), "engines": entry.get("engines", []),
                                                "notes": entry.get("notes", []), "ok": entry.get("ok", True)})
                    who = ", ".join(entry.get("engines") or []) or "the translator"
                    out["steps"].append(f"{entry['label']}: translated by {who}")
                out.update(layer=_layer_of(result, usage), ok=all(e.get("ok", True) for e in result["results"]))
        except ToolboxError as error:
            out.update(message=str(error))
        except Exception as error:                     # one request must never stop the others
            out.update(message=f"This request could not be answered: {type(error).__name__}: {str(error)[:200]}")
    out["usage"] = dict(usage)
    out["seconds"] = round(time.perf_counter() - started, 2)
    return out


def answer_stream(requests, chain=None, workers=4):
    """
    Answer all requests at the same time and yield the answers in order, each as soon as it and the ones
    before it are ready.

    Inputs:
        requests (list[dict]):        From parse_request().
        chain (ProviderChain | None): The visitor's AI chain.
        workers (int):                Requests worked on at once.

    Returns:
        generator of dict: answer() results, in order.
    """
    requests = list(requests)[:30]
    if not requests:
        return
    count = max(1, min(int(workers or 1), len(requests)))
    with concurrent.futures.ThreadPoolExecutor(max_workers=count, thread_name_prefix="anuvada-ask") as pool:
        futures = [pool.submit(contextvars.copy_context().run, answer, request, chain, number)
                   for number, request in enumerate(requests, 1)]
        for future in futures:
            yield future.result()


def answer_text(item):
    """
    One answer as plain text (for the PDF and the history).

    Inputs:
        item (dict): An answer() result.

    Returns:
        str: The answer and its steps.
    """
    lines = []
    for translation in item.get("translations") or []:
        lines.append(f"{translation['label']}: {translation['text']}"
                     + (f" ({translation['romanised']})" if translation.get("romanised") else ""))
    if item.get("script_result"):
        lines.append(f"{item['script_result']['name']}: {item['script_result']['text']}")
    if item.get("message"):
        lines.append(item["message"])
    if item.get("steps"):
        lines.append("Steps:")
        lines += [f"{n}. {re.sub(r'[$*]', '', step)}" for n, step in enumerate(item["steps"], 1)]
    return "\n".join(lines)
