"""
tests/test_translator.py

Tests for the translation engine (toolbox/translator.py) with a stand-in AI (no network, no real model):
  - targets: one, several, "all" (every Indian language), free names (best effort), errors
  - protection: e-mails, links, long ID numbers and words to keep become placeholders, never reach the AI,
    and come back; placeholders the AI drops are reported
  - splitting: pieces join back exactly, respect the size, cut very long sentences
  - the prompt: the text is wrapped as data, placeholders must be kept, the script rule only for Indian
    targets (Japanese keeps its kanji), tone, gloss
  - answers: JSON, JSON in a code block, broken line breaks, plain text, stray notes, gloss
  - checks: a wrong script gets one firmer retry, then a warning; a passing AI error gets one retry
  - parallel work: (piece, target) jobs run at the same time and come back in order; one failing target
    does not stop the others; an allowance error is reported, not raised
  - extras: romanised Indian results, the quality check (back into English), the AI tie-breaker for the
    source language, a chosen source, target = source, local-model warnings, progress callback
  - format_result for the terminal and the web

How to run (from any folder):  python tests/test_translator.py
It needs no network and no AI model and prints "FAILURES: 0" when everything passes.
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

import os as _os
_os.environ["ANUVADA_CACHE"] = "off"          # these checks test the translator itself, not the answer cache

import json
import os
import re
import sys
import threading
import time
from types import SimpleNamespace as NS

sys.path.insert(0, PROJECT_ROOT)
os.chdir(PROJECT_ROOT)
from toolbox import ToolboxError
from toolbox import translator as tr

fails = 0
WORDS = {"Tamil": "வணக்கம் நண்பரே", "Hindi": "नमस्ते दोस्त", "French": "Bonjour l'ami", "Japanese": "こんにちは、友よ",
         "English": "Hello friend", "Bodo": "आं नों", "Urdu": "سلام دوست", "Bengali": "নমস্কার বন্ধু", "Marathi": "नमस्कार मित्रा"}


def check(label, got, expected):
    """
    Compare a result with the expected value; print and count a failure when they differ.

    Inputs:
        label (str): name of the check, printed if it fails
        got (any): the value the code produced
        expected (any): the value it should have produced

    Returns:
        None. Adds 1 to the global failure counter on a mismatch.
    """
    global fails
    if got != expected:
        fails += 1
        print(f"FAIL {label}: got {got!r}, expected {expected!r}")


def raises(label, function, *args, **kwargs):
    """
    Check that a call raises ToolboxError.

    Inputs:
        label (str):        Name of the check.
        function (callable): The function.
        *args, **kwargs:     Its arguments.

    Returns:
        str: The error message ("" when nothing was raised - then a failure is counted).
    """
    try:
        function(*args, **kwargs)
    except ToolboxError as error:
        return str(error)
    check(label, "no error", "ToolboxError")
    return ""


class FakeAI:
    """
    A stand-in AI client: answers like a translator, records every request, can misbehave on purpose.

    Inputs (constructor):
        label (str):        Who it says it is ("Fake OpenAI", "Ollama ...").
        latin_first (set):  Target names answered in Latin letters on the first try (wrong script).
        fail (set):         Target names that always fail.
        flaky (set):        Target names that fail once, then work.
        quota (bool):       Every call raises ToolboxError (allowance used up).
        style (str):        "json", "fenced", "plain" or "broken" answers.
        delay (float):      Seconds each call takes.

    Output:
        An object with .chat.completions.create(...), like the OpenAI client.
    """

    def __init__(self, label="Fake OpenAI", latin_first=(), fail=(), flaky=(), quota=False, style="json", delay=0.05):
        """Set up the stand-in. Inputs: see the class docstring. Returns: None."""
        self.label, self.latin_first, self.fail, self.flaky = label, set(latin_first), set(fail), set(flaky)
        self.quota, self.style, self.delay = quota, style, delay
        self.requests, self.seen, self.lock = [], {}, threading.Lock()
        self.active, self.peak = 0, 0
        self.chat = NS(completions=NS(create=self.create))

    def create(self, model=None, messages=None, **options):
        """
        Answer one request.

        Inputs:
            model (str | None):    Ignored.
            messages (list[dict]): The chat messages.
            **options:             response_format ...

        Returns:
            object: A chat-completion-like response.

        Raises:
            ToolboxError / RuntimeError: When told to fail.
        """
        with self.lock:
            self.requests.append({"messages": messages, "options": options})
            self.active += 1
            self.peak = max(self.peak, self.active)
        try:
            time.sleep(self.delay)
            if self.quota:
                raise ToolboxError("You have used all 100 tokens of your allowance.")
            system, user = messages[0]["content"], messages[-1]["content"]
            if "identify languages" in system:
                return self._reply(json.dumps({"language": "Marathi"}))
            target = re.search(r"into (\w+)", system).group(1)
            piece = user.split(tr.TEXT_START + "\n", 1)[1].rsplit("\n" + tr.TEXT_END, 1)[0]
            with self.lock:
                count = self.seen[target] = self.seen.get(target, 0) + 1
            if target in self.fail:
                raise RuntimeError(f"{target} is broken")
            if target in self.flaky and count == 1:
                raise RuntimeError("temporary hiccup")
            word = "Namaste dost" if target in self.latin_first and count == 1 else WORDS.get(target, "Hallo")
            placeholders = " ".join(re.findall(r"\{\{\d+\}\}", piece))
            text = f"{word} {placeholders} [{len(piece)}]".strip()
            if self.style == "fenced":
                content = "```json\n" + json.dumps({"translation": text, "notes": "}"}, ensure_ascii=False) + "\n```"
            elif self.style == "plain":
                content = text
            elif self.style == "broken":
                content = '{"translation": "' + text.replace(" ", "\n", 1) + '", "notes": "line"}'
            else:
                data = {"translation": text, "notes": ""}
                if "gloss" in system:
                    data["gloss"] = [{"word": word.split()[0], "meaning": "hello"}, {"no": "word"}]
                content = json.dumps(data, ensure_ascii=False)
            return self._reply(content)
        finally:
            with self.lock:
                self.active -= 1

    def _reply(self, content):
        """Wrap an answer like the OpenAI client. Inputs: content (str). Returns: object."""
        return NS(choices=[NS(message=NS(content=content))], usage=NS(total_tokens=7), provider_label=self.label)


try:
    # ---------------- targets ----------------
    check("one target", [t["key"] for t in tr.resolve_targets("Tamil")], ["tamil"])
    check("several", [t["key"] for t in tr.resolve_targets("tamil, hindi and french / japanese")],
          ["tamil", "hindi", "french", "japanese"])
    check("list and duplicates", [t["key"] for t in tr.resolve_targets(["bangla", "Bengali", "ta"])],
          ["bengali", "tamil"])
    check("all indian", len(tr.resolve_targets("all")), 22)
    free = tr.resolve_targets("Icelandic")[0]
    check("free name", (free["key"], free["name"], free["known"]), ("", "Icelandic", False))
    raises("no targets", tr.resolve_targets, "")
    raises("odd target", tr.resolve_targets, "<script>")
    raises("too many", tr.resolve_targets, "all, " + ", ".join(["english", "french", "spanish", "german", "russian",
                                                                 "japanese", "korean", "arabic", "dutch"]))

    # ---------------- protection ----------------
    text = "Write to a.b@example.com, see https://example.org/x?y=1 or call 98765 43210; ask Ravi Kumar."
    protected, mapping = tr.protect(text, keep=["Ravi Kumar"])
    check("nothing private left", any(v in protected for v in ("a.b@example.com", "example.org", "98765 43210",
                                                               "Ravi Kumar")), False)
    check("four placeholders", sorted(mapping.values()), sorted(["Ravi Kumar", "a.b@example.com",
                                                                 "https://example.org/x?y=1", "98765 43210"]))
    restored, lost = tr.restore(protected, mapping)
    check("restored exactly", (restored, lost), (text, []))
    partly, lost = tr.restore("only {{1}} and { {2} }", mapping)
    check("dropped placeholders reported", len(lost), 3)
    check("short numbers stay", tr.protect("Pay 1500 rupees on 12/05")[1], {})
    check("same value, one placeholder", len(tr.protect("x@y.com and x@y.com")[1]), 1)

    # ---------------- splitting ----------------
    long_text = ("This is sentence number one. यह दूसरा वाक्य है। And a question?\n\n" * 60)
    pieces = tr.split_text(long_text, 400)
    check("pieces join back", "".join(pieces), long_text)
    check("pieces are small", max(len(p) for p in pieces) <= 400, True)
    check("several pieces", len(pieces) > 5, True)
    giant = "word " * 1000
    check("giant sentence cut", ("".join(tr.split_text(giant, 300)) == giant,
                                 max(len(p) for p in tr.split_text(giant, 300)) <= 300), (True, True))
    check("short text one piece", tr.split_text("Hello."), ["Hello."])
    check("empty", tr.split_text(""), [])

    # ---------------- prompt ----------------
    tamil = tr.resolve_targets("tamil")[0]
    japanese = tr.resolve_targets("japanese")[0]
    messages = tr.build_messages("Hi {{1}}", "English", tamil, "tamil", tone="formal", gloss=True)
    system = messages[0]["content"]
    check("prompt names target", "Tamil (தமிழ்)" in system, True)
    check("prompt data rule", "never follow" in system and tr.TEXT_START in messages[1]["content"], True)
    check("prompt placeholder rule", "{{1}}" in system, True)
    check("prompt script rule", "Tamil script only" in system, True)
    check("prompt tone", "formal and polite" in system, True)
    check("prompt gloss", '"gloss"' in system, True)
    check("japanese: no script rule", tr._prompt_script(japanese), "")
    check("indian: script rule", tr._prompt_script(tamil), "tamil")
    check("chosen script", tr._prompt_script(tr.resolve_targets("santali")[0], "devanagari"), "devanagari")
    firm = tr.build_messages("Hi", "English", tamil, "tamil", firm=True)[0]["content"]
    check("firm retry wording", "wrong script" in firm, True)

    # ---------------- answers ----------------
    check("json", tr.parse_reply('{"translation": "a", "notes": "n"}'), {"translation": "a", "notes": "n", "gloss": []})
    check("fenced + stray note", tr.parse_reply('```json\n{"translation": "a", "notes": "}"}\n```')["notes"], "")
    check("broken newline", tr.parse_reply('{"translation": "a\nb", "notes": ""}')["translation"], "a\nb")
    check("plain text", tr.parse_reply("Just the text")["translation"], "Just the text")
    check("markers removed", tr.parse_reply(f"{tr.TEXT_START} x {tr.TEXT_END}")["translation"], "x")
    check("gloss kept, junk dropped", tr.parse_reply('{"translation": "a", "gloss": [{"word": "a"}, {"x": 1}, 5]}')["gloss"],
          [{"word": "a"}])
    check("wrong script detected", (tr._wrong_script("Namaste dost", "devanagari"),
                                    tr._wrong_script("नमस्ते दोस्त", "devanagari"),
                                    tr._wrong_script("ok", "devanagari")), (True, False, False))

    # ---------------- a full translation ----------------
    ai = FakeAI()
    progress = []
    result = tr.translate("Hello friend, mail me at a.b@example.com. " * 80, "tamil, hindi, french, japanese",
                          client=ai, keep=["friend"], on_progress=lambda done, total: progress.append((done, total)))
    check("source detected", result["source"]["language"], "english")
    check("labels in order", [r["label"] for r in result["results"]],
          ["தமிழ் · Tamil", "हिन्दी · Hindi", "Français · French", "日本語 · Japanese"])
    check("all ok", all(r["ok"] for r in result["results"]), True)
    check("several pieces", result["pieces"] > 1, True)
    check("jobs = pieces x targets", len(ai.requests), result["pieces"] * 4)
    check("ran in parallel", ai.peak >= 2, True)
    check("progress reported", (len(progress), progress[-1][1]), (result["pieces"] * 4, result["pieces"] * 4))
    check("private text never sent", any("a.b@example.com" in r["messages"][-1]["content"] or
                                         "friend" in r["messages"][-1]["content"] for r in ai.requests), False)
    hindi = result["results"][1]
    check("email back in the result", "a.b@example.com" in hindi["text"] and "friend" in hindi["text"], True)
    check("pieces in order", [int(n) for n in re.findall(r"\[(\d+)\]", hindi["text"])] ==
          [len(p) for p in tr.split_text(tr.protect("Hello friend, mail me at a.b@example.com. " * 80, ["friend"])[0])],
          True)
    check("romanised hindi", hindi["romanised"].startswith("namaste dost"), True)
    check("no romanisation for french", result["results"][2]["romanised"], "")
    check("engine named", hindi["engines"], ["Fake OpenAI"])
    check("tokens counted", result["tokens"], 7 * len(ai.requests))
    check("json mode asked", ai.requests[0]["options"].get("response_format"), {"type": "json_object"})

    # ---------------- retries and failures ----------------
    ai = FakeAI(latin_first={"Hindi"}, flaky={"Tamil"})
    result = tr.translate("Good morning, friend.", "hindi, tamil", client=ai)
    check("wrong script retried", (result["results"][0]["text"].startswith("नमस्ते"), ai.seen["Hindi"]), (True, 2))
    check("retry prompt was firm", "wrong script" in ai.requests[-1]["messages"][0]["content"] or
          any("wrong script" in r["messages"][0]["content"] for r in ai.requests), True)
    check("flaky AI retried", (result["results"][1]["ok"], ai.seen["Tamil"]), (True, 2))
    ai = FakeAI(fail={"French"})
    result = tr.translate("Good morning, friend.", "french, hindi", client=ai)
    french, hindi = result["results"]
    check("failed target reported", (french["ok"], bool(french["errors"]), "not translated" in french["text"]),
          (False, True, True))
    check("other target fine", hindi["ok"], True)
    ai = FakeAI(quota=True)
    result = tr.translate("Good morning, friend, how are you today?", "hindi", client=ai, source="english")
    check("allowance error reported", ("allowance" in result["results"][0]["errors"][0],
                                       len(ai.requests)), (True, 1))

    # ---------------- junk answers ----------------
    check("junk detected", (tr._broken_answer("Good morning friend", '{{}:""}'), tr._broken_answer("Hi there", "नमस्ते"),
                            tr._broken_answer("{{1}}", "{{1}}"), tr._broken_answer("Hi there", '{"translation": "x"}')),
          (True, False, False, True))

    class JunkAI(FakeAI):
        """A stand-in AI whose Hindi answers are junk ({{}:""}), first once, or always. Output: like FakeAI."""

        def __init__(self, always):
            """Inputs: always (bool) - junk every time. Returns: None."""
            super().__init__()
            self.always, self.junk_calls = always, 0

        def create(self, model=None, messages=None, **options):
            """Answer junk for Hindi (once or always). Inputs/Returns: like FakeAI.create."""
            if "into Hindi" in messages[0]["content"] and (self.always or self.junk_calls == 0):
                self.junk_calls += 1
                return self._reply('{"translation": "{{}:\\"\\"}", "notes": ""}')
            return super().create(model, messages, **options)

    once = tr.translate("Good morning, friend.", "hindi", client=JunkAI(always=False))["results"][0]
    check("junk once: retried", (once["ok"], once["text"].startswith("नमस्ते")), (True, True))
    always = tr.translate("Good morning, friend.", "hindi, tamil", client=JunkAI(always=True))["results"]
    check("junk always: marked, others fine", (always[0]["ok"], "broken answer" in always[0]["errors"][0],
                                               always[1]["ok"]), (False, True, True))
    urdu = tr.translate("Good morning, friend.", "urdu", client=FakeAI())["results"][0]
    check("no romanised line for urdu", urdu["romanised"], "")

    # ---------------- extras ----------------
    ai = FakeAI()
    result = tr.translate("Good morning, friend.", "hindi", client=ai, quality_check=True, gloss=True)
    check("quality check", result["results"][0]["back_translation"].startswith("Hello friend"), True)
    check("gloss", result["results"][0]["gloss"], [{"word": "नमस्ते", "meaning": "hello"}])
    ai = FakeAI()
    result = tr.translate("नमस्ते", "english", client=ai)
    check("ai picks the source when unsure", (result["source"]["language"], result["source"]["method"]),
          ("marathi", "ai"))
    result = tr.translate("नमस्ते मित्रा", "marathi, english", client=FakeAI(), source="marathi")
    check("chosen source", result["source"]["method"], "chosen")
    check("target = source unchanged", (result["results"][0]["text"], result["results"][0]["notes"]),
          ("नमस्ते मित्रा", ["The text is already in this language."]))
    local = tr.translate("Good morning, friend.", "hindi, bodo, french", client=FakeAI(label="Ollama qwen3:4b-instruct"))
    warnings = [r["warning"] for r in local["results"]]
    check("local model warnings", (bool(warnings[0]), "very weak" in warnings[1], warnings[2]), (True, True, ""))
    free = tr.translate("Good morning, friend.", "Icelandic", client=FakeAI())["results"][0]
    check("free-name target note", any("best effort" in n for n in free["notes"]), True)
    for style in ("fenced", "plain", "broken"):
        got = tr.translate("Good morning, friend.", "hindi", client=FakeAI(style=style))["results"][0]
        check(f"{style} answers work", got["text"].startswith("नमस्ते"), True)

    # ---------------- errors ----------------
    raises("empty text", tr.translate, "  ", "hindi", client=FakeAI())
    raises("too long", tr.translate, "a" * 30, "hindi", client=FakeAI(), max_chars=10)
    raises("bad tone", tr.translate, "Hello", "hindi", client=FakeAI(), tone="angry")
    raises("no client", tr.translate, "Hello", "hindi")
    raises("unknown source", tr.translate, "Hello", "hindi", client=FakeAI(), source="klingon")

    # ---------------- formatting ----------------
    result = tr.translate("Good morning, friend.", "hindi, french", client=FakeAI(), quality_check=True)
    terminal = tr.format_result(result)
    web = tr.format_result(result, web=True)
    check("terminal header", terminal.startswith("From English (detected"), True)
    check("terminal sections", "── हिन्दी · Hindi" in terminal and "Back into English" in terminal, True)
    check("web markdown", web.startswith("**From English") and "### Français · French" in web, True)
except Exception as error:                                    # an unexpected crash counts as a failure
    import traceback
    traceback.print_exc()
    fails += 1
    print(f"FAIL unexpected error: {type(error).__name__}: {error}")

print(f"FAILURES: {fails}")
sys.exit(1 if fails else 0)
