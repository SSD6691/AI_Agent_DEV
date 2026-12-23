"""
tests/test_anuvada_questions.py

Tests for the अनुवाद page's "Ask, one by one" mode (toolbox/anuvada/questions.py and the tab in
app_pages/translate.py), with stand-in AI providers and a throwaway database, no network:
  - parse_request: translate with named languages (into / how do you say / what is … in / "… in Marathi"), a
    plain text into the chosen languages, meaning, script (Telugu, Greek, IAST), sandhi, Urdu refused, words
    that are not languages ("I live in Delhi") left as text, quotes removed
  - OrderedClient: the translator sees no cloud provider (IndicTrans2 is preferred when installed); every AI
    request goes to Ollama first with the time limit, then OpenAI when Ollama times out
  - answer: a phrase-book answer without AI; an AI translation with its provider and tokens; meaning and sandhi
    from the rules (when the Sanskrit data is installed); a script conversion; Urdu; no AI configured; a text
    already in the target language needs no AI
  - answer_stream: the answers come back in request order; answer_text
  - the page (Streamlit AppTest): example requests → one card per request, in order, saved in page_results with
    item numbers; the PDF download; an Excel upload (one request per row); Clear

How to run (from any folder):  python tests/test_anuvada_questions.py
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

import io
import json
import logging
import os
import re
import shutil
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace as NS

DB_FOLDER = tempfile.mkdtemp(prefix="assistant5_anuvada_ask_test_")
os.environ["DATABASE_URL"] = f"sqlite:///{(Path(DB_FOLDER) / 'ask.db').as_posix()}"
os.environ["ANUVADA_CACHE"] = "off"
sys.path.insert(0, PROJECT_ROOT)
os.chdir(PROJECT_ROOT)
logging.getLogger("streamlit").setLevel(logging.ERROR)

from toolbox import ai_provider as ap, auth, database, translator
from toolbox.anuvada import questions as aq, sanskrit

fails = 0
APP_FILE = str(Path(PROJECT_ROOT) / "app.py")
WORDS = {"Tamil": "காலை வணக்கம் நண்பா", "Hindi": "सुप्रभात मित्र", "Marathi": "शुभ रात्री", "English": "Hello"}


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


class Translator:
    """
    A stand-in OpenAI-compatible client that translates into the language named in the system message (or raises).

    Inputs (constructor):
        error (Exception | None): Raised instead of answering.

    Output:
        An object with .chat.completions.create(...) and .calls (the options of each request).
    """

    def __init__(self, error=None):
        """Set up the stand-in. Inputs: error. Returns: None."""
        self.error, self.calls = error, []
        self.chat = NS(completions=NS(create=self.create))

    def create(self, model=None, messages=None, **options):
        """
        Answer one request.

        Inputs:
            model (str | None): The model.
            messages (list):    The messages.
            **options:          Recorded.

        Returns:
            object: A chat-completion-like response with usage.

        Raises:
            Exception: The configured error.
        """
        self.calls.append(dict(options))
        if self.error is not None:
            raise self.error
        system = messages[0]["content"]
        if "identify languages" in system:
            content = json.dumps({"language": "English"})
        else:
            target = (re.search(r"into (\w+)", system) or [None, "English"])[1]
            content = json.dumps({"translation": WORDS.get(target, "Hallo"), "notes": ""}, ensure_ascii=False)
        return NS(choices=[NS(message=NS(content=content, tool_calls=None))], model=model,
                  usage=NS(prompt_tokens=9, completion_tokens=3, total_tokens=12))


def provider(name, client):
    """
    A ready provider using a stand-in client.

    Inputs:
        name (str):          "openai" or "ollama".
        client (Translator): The client.

    Returns:
        ai_provider.Provider: The provider.
    """
    url = "https://api.openai.com/v1" if name == "openai" else "http://localhost:11434/v1"
    key = "sk-test-not-real-1234567890" if name == "openai" else "ollama"
    made = ap.Provider(name, url, key, "gpt-4.1-mini" if name == "openai" else "qwen3:4b", client=client)
    made.status = {"available": True, "reason": "ready"}
    return made


try:
    # ---------------- parsing ----------------
    parsed = {r: aq.parse_request(r, ["hindi"]) for r in (
        "Translate 'Good morning, my friend' into Tamil and Hindi", "How do you say good night in Marathi?",
        "What is 'thank you' in Bengali?", "Good evening in Telugu", "Meaning of कर्मण्येवाधिकारस्ते",
        "What does धर्म mean?", "Write नमस्ते भारत in Telugu script", "Transliterate धर्म to Greek",
        "नमस्ते in IAST script", "Split the sandhi in वसुधैव कुटुम्बकम्", "Thank you in Urdu", "I live in Delhi",
        "सत्यमेव जयते", "Translate: How are you?")}
    check("kinds", [p["kind"] for p in parsed.values()],
          ["translate", "translate", "translate", "translate", "meaning", "meaning", "script", "script", "script",
           "sandhi", "excluded", "translate", "translate", "translate"])
    check("texts", [p["text"] for p in parsed.values()],
          ["Good morning, my friend", "good night", "thank you", "Good evening", "कर्मण्येवाधिकारस्ते", "धर्म",
           "नमस्ते भारत", "धर्म", "नमस्ते", "वसुधैव कुटुम्बकम्", "Thank you", "I live in Delhi", "सत्यमेव जयते",
           "How are you"])
    check("targets", [p["targets"] for p in parsed.values()][:4] + [parsed["I live in Delhi"]["targets"]],
          [["tamil", "hindi"], ["marathi"], ["bengali"], ["telugu"], ["hindi"]])
    check("scripts", [parsed[r]["script"] for r in ("Write नमस्ते भारत in Telugu script", "Transliterate धर्म to Greek",
                                                     "नमस्ते in IAST script")], ["telugu", "greek", "iast"])
    check("split requests", aq.split_requests("1. Good morning in Tamil\n2. Meaning of धर्म"),
          ["Good morning in Tamil", "Meaning of धर्म"])

    # ---------------- the order of engines ----------------
    ollama, openai_client = Translator(), Translator()
    chain = ap.ProviderChain([provider("openai", openai_client), provider("ollama", ollama)], max_session_tokens=50_000)
    client = aq.OrderedClient(chain)
    check("translator sees no cloud provider (IndicTrans2 first)", translator._cloud_ready(client), False)
    item = aq.answer(aq.parse_request("Translate 'Good morning, my friend' into Tamil and Hindi"), chain)
    check("AI translation: Ollama first", (item["layer"], item["ok"], len(ollama.calls) > 0, len(openai_client.calls)),
          ("ollama", True, True, 0))
    check("Ollama time limit sent", ollama.calls[0].get("timeout"), aq.OLLAMA_TIMEOUT)
    check("translations", [t["text"] for t in item["translations"]], [WORDS["Tamil"], WORDS["Hindi"]])
    check("tokens of the request", (item["usage"]["calls"] >= 2, item["usage"]["total_tokens"] % 12), (True, 0))
    check("steps name who translated", any("translated by" in step for step in item["steps"]), True)
    slow, openai_client = Translator(error=TimeoutError("timed out")), Translator()
    chain = ap.ProviderChain([provider("ollama", slow), provider("openai", openai_client)], max_session_tokens=50_000)
    item = aq.answer(aq.parse_request("How do you say good night in Marathi?"), chain)
    check("Ollama timed out → OpenAI", (item["layer"], [t["text"] for t in item["translations"]]),
          ("openai", [WORDS["Marathi"]]))

    # ---------------- answers without AI ----------------
    item = aq.answer(aq.parse_request("What is 'thank you' in Bengali?"), None)
    check("phrase book, no AI", (item["layer"], item["ok"], item["translations"][0]["text"]), ("rules", True, "ধন্যবাদ"))
    item = aq.answer(aq.parse_request("Write नमस्ते भारत in Telugu script"), None)
    check("script", (item["layer"], item["script_result"]["text"]), ("rules", "నమస్తే భారత"))
    item = aq.answer(aq.parse_request("Thank you in Urdu"), None)
    check("Urdu refused", (item["kind"], item["message"]), ("excluded", aq.EXCLUDED_MESSAGE))
    item = aq.answer(aq.parse_request("Translate 'Good morning, my friend' into Tamil"), None)
    check("no AI configured", (item["ok"], "not configured" in item["message"]), (False, True))
    item = aq.answer(aq.parse_request("I live in Delhi", ["english"]), None)
    check("already in the target language", (item["layer"], item["translations"][0]["text"]), ("rules", "I live in Delhi"))
    if sanskrit.ready():
        item = aq.answer(aq.parse_request("Meaning of कर्मण्येवाधिकारस्ते"), None)
        check("meaning from the rules", (item["layer"], item["translations"][0]["text"]),
              ("rules", "action + only + right + you"))
        check("sandhi step", any("\\text{कर्मणि}" in step for step in item["steps"]), True)
        item = aq.answer(aq.parse_request("Split the sandhi in वसुधैव कुटुम्बकम्"), None)
        check("sandhi request", (item["layer"], item["ok"], any("\\text{वसुधा}" in s for s in item["steps"])),
              ("rules", True, True))
    answers = list(aq.answer_stream([aq.parse_request(r) for r in ("Thank you in Bengali", "Write धर्म in Greek script",
                                                                   "Thank you in Urdu")]))
    check("answers in order", [a["number"] for a in answers], [1, 2, 3])
    check("answer text", "ধন্যবাদ" in aq.answer_text(answers[0]).splitlines()[0], True)

    # ---------------- the page ----------------
    from streamlit.testing.v1 import AppTest
    user = auth.public_user(database.create_user("ask@example.com", is_verified=True))
    app = AppTest.from_file(APP_FILE, default_timeout=180)
    app.session_state["_test_chain"] = ap.ProviderChain([provider("openai", Translator())], max_session_tokens=50_000)
    app.session_state["user"] = user
    app.run()
    app.switch_page("app_pages/translate.py").run()
    check("page runs", [str(e.value)[:200] for e in app.exception], [])
    app.button(key="anuvada_ask_examples").click().run()
    check("answer button counts", app.button(key="anuvada_ask_go").label, "Answer 6 request(s)")
    app.button(key="anuvada_ask_go").click().run()
    check("no errors", [str(e.value)[:200] for e in app.exception], [])
    items = app.session_state["anuvada_ask_answers"]
    check("six cards in order", [i["number"] for i in items], [1, 2, 3, 4, 5, 6])
    check("kinds on the page", [i["kind"] for i in items], ["translate", "translate", "meaning", "sandhi", "script",
                                                             "translate"])
    check("phrase-book answers need no AI", (items[1]["layer"], items[5]["layer"]), ("rules", "rules"))
    rows = database.list_page_results(user["id"], page="anuvada")
    check("saved with item numbers", sorted(r["item"] for r in rows if (r["details"] or {}).get("mode") == "ask"),
          [1, 2, 3, 4, 5, 6])
    check("PDF download", any(d.key == "anuvada_ask_pdf" for d in app.get("download_button")), True)
    import openpyxl
    workbook = openpyxl.Workbook()
    for line in (["Request"], ["Thank you in Bengali"], ["Write धर्म in Greek script"]):
        workbook.active.append(line)
    buffer = io.BytesIO()
    workbook.save(buffer)
    app.segmented_control(key="anuvada_ask_mode").set_value("file").run()
    app.file_uploader(key="anuvada_ask_file").set_value(
        ("requests.xlsx", buffer.getvalue(), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")).run()
    check("Excel requests counted", app.button(key="anuvada_ask_go").label, "Answer 2 request(s)")
    app.button(key="anuvada_ask_go").click().run()
    check("Excel requests answered", [i["kind"] for i in app.session_state["anuvada_ask_answers"]],
          ["translate", "script"])
    app.button(key="anuvada_ask_clear").click().run()
    check("cleared", app.session_state["anuvada_ask_answers"], [])
except Exception as error:                                    # an unexpected crash counts as a failure
    import traceback
    traceback.print_exc()
    fails += 1
    print(f"FAIL unexpected error: {type(error).__name__}: {error}")
finally:
    try:
        for cached in list(database._engines.values()):
            cached.dispose()
        database.reset_engines()
    except Exception:
        pass
    shutil.rmtree(DB_FOLDER, ignore_errors=True)

print(f"FAILURES: {fails}")
sys.exit(1 if fails else 0)
