"""
tests/test_terminal_translate.py

Tests for the translation features of assistant_5.py and app.py (with a stand-in AI, no network):
  - quick commands without AI: /detect, /translit (to a script, a romanisation, from ITRANS), /numwords,
    /languages, and their usage messages
  - /translate: reading the command (to LANG TEXT, FROM>TO TEXT, several targets, "all", options anywhere,
    line breaks kept), the formatted result, wrong usage
  - the chat loop: /translate and /tr inside a conversation; --translate with --ask (one translation) and
    without it (translation mode until "exit"); the --translate start option
  - chat tools: translate_text, detect_language, transliterate_text, list_languages through run_tool, their
    tool lines, the languages tool group chosen for translation questions (and not for sums)
  - the web app (Streamlit AppTest): "/translate to hindi ..." in the chat gives a Markdown reply

How to run (from any folder):  python tests/test_terminal_translate.py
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

import contextlib
import io
import json
import os
import re
import shutil
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace as NS

DB_FOLDER = tempfile.mkdtemp(prefix="assistant5_translate_test_")
os.environ.setdefault("DATABASE_URL", f"sqlite:///{(Path(DB_FOLDER) / 'translate.db').as_posix()}")
os.environ["AI_WELCOME"] = "off"
sys.path.insert(0, PROJECT_ROOT)
os.chdir(PROJECT_ROOT)
import assistant_5 as a5
from toolbox import ToolboxError, ai_provider as ap

fails = 0
WORDS = {"Tamil": "வணக்கம் நண்பரே", "Hindi": "नमस्ते दोस्त", "French": "Bonjour l'ami", "English": "Hello friend"}
APP_FILE = str(Path(PROJECT_ROOT) / "app.py")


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


def raises(label, function, *args, errors=(a5.CommandError, ToolboxError)):
    """
    Check that a call raises one of the expected errors.

    Inputs:
        label (str):        Name of the check.
        function (callable): The function.
        *args:               Its arguments.
        errors (tuple):      Accepted error types.

    Returns:
        str: The error message ("" when nothing was raised - then a failure is counted).
    """
    try:
        function(*args)
    except errors as error:
        return str(error)
    check(label, "no error", "an error")
    return ""


class TranslatorClient:
    """
    A stand-in OpenAI client that answers translation requests (JSON) and records them.

    Inputs (constructor):
        None.

    Output:
        An object with .chat.completions.create(...).
    """

    def __init__(self):
        """Set up the stand-in. Inputs: None. Returns: None."""
        self.requests = []
        self.chat = NS(completions=NS(create=self.create))

    def create(self, model=None, messages=None, **options):
        """
        Answer one request: a translation in the language named in the system message.

        Inputs:
            model (str | None):    Ignored.
            messages (list[dict]): The chat messages.
            **options:             Ignored.

        Returns:
            object: A chat-completion-like response.
        """
        self.requests.append(messages)
        system = messages[0]["content"]
        if "identify languages" in system:              # the tie-breaker: choose the first candidate
            first = re.search(r"Likely: ([^,]+)", messages[-1]["content"])
            content = json.dumps({"language": first.group(1).strip() if first else "English"})
        else:
            target = re.search(r"into (\w+)", system).group(1)
            content = json.dumps({"translation": WORDS.get(target, "Hallo"), "notes": ""}, ensure_ascii=False)
        return NS(choices=[NS(message=NS(content=content, tool_calls=None))], model="gpt-4.1-mini",
                  usage=NS(prompt_tokens=5, completion_tokens=5, total_tokens=10))


def make_chain():
    """
    A real ProviderChain whose OpenAI provider uses the stand-in client.

    Inputs:
        None.

    Returns:
        tuple: (chain, stand-in client)
    """
    client = TranslatorClient()
    provider = ap.Provider("openai", "https://api.openai.com/v1", "sk-test-not-real-1234567890", "gpt-4.1-mini",
                           client=client)
    provider.status = {"available": True, "reason": "ready"}
    return ap.ProviderChain([provider], max_session_tokens=50_000), client


def captured(function, *args):
    """
    Run a function and capture what it prints.

    Inputs:
        function (callable): The function.
        *args:               Its arguments.

    Returns:
        tuple[any, str]: (its result, the printed text)
    """
    printed = io.StringIO()
    with contextlib.redirect_stdout(printed):
        result = function(*args)
    return result, printed.getvalue()


saved = (a5.read_input, a5.create_ai_chain, a5.start_terminal_recording, dict(a5.STATE))
try:
    a5.STATE["recorder"] = None
    a5.STATE["web"] = False

    # ---------------- quick commands without AI ----------------
    out = a5.handle_command("/detect मी आज बाजारात जात आहे आणि घरी परत येईन")
    check("/detect marathi", out.startswith("Marathi (मराठी) · Devanagari script"), True)
    check("/detect alternatives", "also possible: Hindi" in out, True)
    check("/detect santali", a5.handle_command("/detect ᱥᱟᱱᱛᱟᱲᱤ").startswith("Santali"), True)
    check("/detect mixed", "also contains English" in a5.handle_command(
        "/detect मैं आज office जा रहा हूँ और meeting के बाद घर आऊँगा"), True)
    check("/detect nothing", "No language found" in a5.handle_command("/detect 12345"), True)
    raises("/detect usage", a5.handle_command, "/detect")
    check("/translit tamil", a5.handle_command("/translit नमस्ते भारत to tamil").splitlines()[0], "நமஸ்தே பாரத")
    check("/translit tamil note", "aspirated" in a5.handle_command("/translit नमस्ते to tamil"), True)
    check("/translit iast", a5.handle_command("/translit नमस्ते भारत to iast"), "namaste bhārata")
    check("/translit santali", a5.handle_command("/translit संताड़ी to santali").splitlines()[0], "ᱥᱚᱱᱛᱟᱲᱤ")
    check("/translit from itrans", a5.handle_command("/translit namaste to devanagari from itrans"), "नमस्ते")
    check("/translit latin hint", "from iso, iast" in a5.handle_command("/translit hello to tamil"), True)
    raises("/translit usage", a5.handle_command, "/translit नमस्ते")
    raises("/translit unknown target", a5.handle_command, "/translit नमस्ते to klingon")
    check("/numwords hindi", a5.handle_command("/numwords 1234567 hindi"),
          "12,34,567  (१२,३४,५६७)\nबारह लाख चौंतीस हज़ार पाँच सौ सड़सठ")
    check("/numwords english", a5.handle_command("/numwords 100000").splitlines()[1], "one lakh")
    raises("/numwords usage", a5.handle_command, "/numwords")
    raises("/numwords language not ready", a5.handle_command, "/numwords 5 kannada")
    languages = a5.handle_command("/languages")
    check("/languages", "Indian languages (22)" in languages and "/translate" in languages, True)
    check("unknown command lists /translate", "/translate" in raises("unknown", a5.handle_command, "/nonsense"), True)

    # ---------------- reading /translate ----------------
    options = a5.parse_translate_command("/translate to tamil,hindi --formal Good morning\nfriends --check")
    check("targets and text", (options["targets"], options["text"]), ("tamil,hindi", "Good morning\nfriends"))
    check("options", (options["tone"], options["quality_check"], options["source"]), ("formal", True, "auto"))
    options = a5.parse_translate_command("/tr hindi>french --keep=Ram,Sita --gloss --script=devanagari राम आए")
    check("source>target", (options["source"], options["targets"], options["text"]), ("hindi", "french", "राम आए"))
    check("keep, gloss, script", (options["keep"], options["gloss"], options["script"]),
          (["Ram", "Sita"], True, "devanagari"))
    check("underscores in names", a5.parse_translate_command("/translate to chinese_traditional Hi")["targets"],
          "chinese traditional")
    for wrong in ("/translate", "/translate to tamil", "/translate hello world", "/translate >tamil"):
        check(f"usage for {wrong!r}", "Usage: /translate" in raises(wrong, a5.parse_translate_command, wrong), True)

    # ---------------- /translate with the stand-in AI ----------------
    chain, client = make_chain()
    out, printed = captured(a5.translate_command, chain, "/translate to hindi,tamil,french Hello friend, how are you?")
    check("translations shown", all(word in out for word in ("नमस्ते दोस्त", "வணக்கம் நண்பரே", "Bonjour l'ami")), True)
    check("romanised line", "(namaste dost)" in out, True)
    check("source line", out.startswith("From English (detected"), True)
    web = a5.translate_command(chain, "/translate to hindi Hello friend, how are you?", True)
    check("web markdown", web.startswith("**From English") and "### हिन्दी · Hindi" in web, True)
    raises("too long on the web", a5.translate_command, chain, "/translate to hindi " + "word " * 1100, True)
    raises("unknown target", a5.translate_command, chain, "/translate to <x> hello")

    # ---------------- the chat loop and --translate ----------------
    inputs = iter(["/translate to hindi Hello friend, how are you?", "/tr to tamil Hello friend", "/translate",
                   "quit"])
    a5.read_input = lambda prompt: next(inputs)
    try:
        _, printed = captured(a5.chat_loop, chain, "gpt-4.1-mini", "https://api.openai.com/v1", "a helpful assistant")
    except a5.Goodbye:
        printed = ""
    check("chat: /translate", "नमस्ते दोस्त" in printed, True)
    check("chat: /tr", "வணக்கம் நண்பரே" in printed, True)
    check("chat: usage shown", "Usage: /translate" in printed, True)

    a5.create_ai_chain = lambda announce=True: make_chain()[0]
    a5.start_terminal_recording = lambda chain: None
    code, printed = captured(a5.main, ["--translate", "french", "--ask", "Hello friend, how are you today?"])
    check("--translate --ask", (code, "Bonjour l'ami" in printed), (0, True))
    code, printed = captured(a5.main, ["--translate", "<x>", "--ask", "Hello"])
    check("--translate unknown language", (code, "Translation failed" in printed), (1, True))
    lines = iter(["Hello friend, how are you?", "", "exit"])
    a5.read_input = lambda prompt: next(lines)
    code, printed = captured(a5.main, ["--translate", "hindi,tamil"])
    check("translation mode", (code, "Translation mode → Hindi, Tamil" in printed, "नमस्ते दोस्त" in printed),
          (0, True, True))
    a5.read_input = lambda prompt: (_ for _ in ()).throw(a5.Goodbye())
    _, printed = captured(a5.translate_loop, chain, "m", "hindi")
    check("translation mode ends on Ctrl+C", "Translation mode" in printed, True)
    _, help_text = captured(a5.print_help)
    check("help lists the language commands", all(part in help_text for part in (
        "/translate to tamil TEXT", "/detect TEXT", "/translit TEXT", "/numwords", "--translate tamil")), True)
    check("--translate option", a5.parse_arguments(["--translate", "tamil"]).translate, "tamil")

    # ---------------- chat tools ----------------
    a5.STATE["chain"] = chain
    args, result = a5.run_tool("translate_text", {"text": "Hello friend, how are you?", "target": "hindi, french"})
    check("tool translate", ([t["language"] for t in result["translations"]], result["source"]),
          (["हिन्दी · Hindi", "Français · French"], "English"))
    check("tool line", a5.describe_tool_use("translate_text", args, result),
          "   [🌏 languages: translate_text → हिन्दी · Hindi, Français · French (from English)]")
    _, result = a5.run_tool("detect_language", {"text": "আমি আজ বাজারে যাচ্ছি এবং সন্ধ্যায় বাড়ি ফিরব"})
    check("tool detect", (result["language"], result["script"], result["certain"]), ("Bengali", "Bengali", True))
    check("tool detect line", "Bengali" in a5.describe_tool_use("detect_language", {}, result), True)
    _, result = a5.run_tool("transliterate_text", {"text": "नमस्ते", "to": "tamil"})
    check("tool transliterate", (result["text"], result["approximate"]), ("நமஸ்தே", True))
    _, result = a5.run_tool("list_languages", {})
    check("tool list", (len(result["indian"]), "Tamil" in result["indian"], "French" in result["world"]),
          (22, True, True))
    a5.STATE["chain"] = None
    _, result = a5.run_tool("translate_text", {"text": "Hello", "target": "hindi"})
    check("tool without AI", "not configured" in result.get("error", ""), True)
    _, result = a5.run_tool("translate_text", {"text": "Thank you", "target": "hindi", "source": "english"})
    check("tool without AI: the rules still answer a known phrase", result["translations"][0]["text"], "धन्यवाद")
    _, result = a5.run_tool("translate_text", {"text": "Hello", "target": "<x>"})
    check("tool error", "error" in result, True)
    for question, wanted in (("Translate good morning to Tamil", True), ("how do I say thank you in Japanese", True),
                             ("what language is this: ᱥᱟᱱᱛᱟᱲᱤ", True), ("write my name in the Tamil script", True),
                             ("इसका अनुवाद करो", True), ("what is 2+2", False)):
        a5.STATE["last_groups"] = []
        check(f"group for {question!r}", "languages" in a5.select_tool_groups(question), wanted)
    check("instruction for the group", "translate_text" in a5.build_system_prompt("a helper", ["languages"]), True)
    check("abilities mention translation", "translation between the 22" in a5.ALL_ABILITIES, True)

    # ---------------- web app ----------------
    from streamlit.testing.v1 import AppTest
    from toolbox import auth, database
    at = AppTest.from_file(APP_FILE, default_timeout=90)
    at.session_state["_test_chain"] = make_chain()[0]
    at.session_state["user"] = auth.public_user(database.create_user("translate@example.com", is_verified=True))
    at.run()
    at.chat_input[0].set_value("/translate to hindi,french Hello friend, how are you?").run()
    reply = at.session_state["messages"][-1]
    check("web reply", (reply["role"], reply.get("error", False)), ("assistant", False))
    check("web translations", "नमस्ते दोस्त" in reply["content"] and "Bonjour l'ami" in reply["content"], True)
    check("web no errors", [e.value for e in at.exception], [])
    for cached in list(database._engines.values()):
        cached.dispose()
    database.reset_engines()
except Exception as error:                                    # an unexpected crash counts as a failure
    import traceback
    traceback.print_exc()
    fails += 1
    print(f"FAIL unexpected error: {type(error).__name__}: {error}")
finally:
    a5.read_input, a5.create_ai_chain, a5.start_terminal_recording = saved[0], saved[1], saved[2]
    shutil.rmtree(DB_FOLDER, ignore_errors=True)

print(f"FAILURES: {fails}")
sys.exit(1 if fails else 0)
