"""
tests/test_indictrans.py

Tests for the optional offline translator IndicTrans2 (toolbox/indictrans.py), the engine choice in the
translator (toolbox/translator.py: auto / ai / indictrans, the "via English" route, quality badges), the
language report (toolbox/languages/report.py: chrF, badges, script share, the README's Appendix C) and their commands and
pages:
  - language codes and directions (English <-> Indian, Indian <-> Indian, unsupported pairs)
  - sentence splitting with each script's full stops and line breaks
  - pre-processing (tags, NFC, script unification into Devanagari; Perso-Arabic, Ol Chiki, Meetei Mayek and
    English untouched) and post-processing (Devanagari output written back in the target script)
  - batching with a stand-in model: order kept, empty sentences kept, batches of the right size
  - status and model downloads with a stand-in downloader (ok, skipped, refused access explained, unknown)
  - engine plans: cloud available, OpenAI missing or forced local, IndicTrans2 ready or not, the pivot route
  - translate(engine="indictrans") without any AI client, translate via English with a stand-in AI
  - chrF, badges, script share, the README's Appendix C in sync with the saved benchmark
  - /engines, --offline / --engine=, Admin → Translation engines, the engine switch on the Anuvāda page

Everything runs offline with stand-ins: no model, no network, no tokens.

How to run (from any folder):  python tests/test_indictrans.py
It prints "FAILURES: 0" when everything passes.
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
import shutil
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace as NS

TEMP = tempfile.mkdtemp(prefix="assistant5_indictrans_test_")
os.environ["INDICTRANS_DIR"] = str(Path(TEMP) / "models")
os.environ.setdefault("DATABASE_URL", f"sqlite:///{(Path(TEMP) / 'engines.db').as_posix()}")
os.environ["AI_WELCOME"] = "off"
os.environ.pop("HF_TOKEN", None)
sys.path.insert(0, PROJECT_ROOT)
os.chdir(PROJECT_ROOT)
import assistant_5 as a5
from toolbox import ToolboxError, ai_provider as ap, indictrans, translator
from toolbox.languages import report

fails = 0
APP_FILE = str(Path(PROJECT_ROOT) / "app.py")


def check(label, got, expected):
    """
    Compare a result with the expected value; print and count a failure when they differ.

    Inputs:
        label (str):       What is checked.
        got (object):      The actual value.
        expected (object): The expected value.

    Returns:
        None.
    """
    global fails
    if got == expected:
        print(f"ok   {label}")
    else:
        fails += 1
        print(f"FAIL {label}: got {got!r}, expected {expected!r}")


def raises(label, function, *args, errors=(ToolboxError,), **kwargs):
    """
    Check that a call raises one of the given errors.

    Inputs:
        label (str):         What is checked.
        function (callable): The call.
        *args, **kwargs:     Its inputs.
        errors (tuple):      The accepted error types.

    Returns:
        None.
    """
    try:
        function(*args, **kwargs)
    except errors:
        check(label, "raised", "raised")
        return
    except Exception as error:                      # the wrong error type is a failure too
        check(label, type(error).__name__, "/".join(e.__name__ for e in errors))
        return
    check(label, "no error", "/".join(e.__name__ for e in errors))


class FakeModel:
    """
    A stand-in for IndicTrans2: answers in Devanagari for Indian targets, in English otherwise.

    Attributes:
        batches (list): Every batch it was given.
    """

    def __init__(self):
        """
        Start with no batches.

        Inputs:
            None.

        Returns:
            None.
        """
        self.batches = []

    def __call__(self, which, batch):
        """
        Translate a batch.

        Inputs:
            which (str):       The direction.
            batch (list[str]): Pre-processed sentences ("src tgt text").

        Returns:
            list[str]: One output per sentence.
        """
        self.batches.append((which, list(batch)))
        outputs = []
        for line in batch:
            src, tgt, text = line.split(" ", 2)
            outputs.append(f"good morning ({len(text)})" if tgt == "eng_Latn" else f"नमस्ते {len(text)}")
        return outputs


class FakeAI:
    """
    A stand-in AI client that answers a translation request with fixed JSON.

    Attributes:
        requests (list): The messages of every request.
    """

    def __init__(self):
        """
        Start with no requests.

        Inputs:
            None.

        Returns:
            None.
        """
        self.requests = []
        self.chat = NS(completions=NS(create=self.create))

    def create(self, model=None, messages=None, **kwargs):
        """
        Record the request and reply with a French translation.

        Inputs:
            model (str | None): Ignored.
            messages (list):    The chat messages.
            **kwargs:           Ignored.

        Returns:
            object: An OpenAI-style response.
        """
        self.requests.append(messages)
        return NS(choices=[NS(message=NS(content='{"translation": "Bonjour", "notes": ""}', tool_calls=None))],
                  model="gpt-test", usage=NS(prompt_tokens=3, completion_tokens=3, total_tokens=6))


def chain(names_available):
    """
    A provider chain with stand-in providers.

    Inputs:
        names_available (dict): {"openai": available?, "ollama": available?}.

    Returns:
        ai_provider.ProviderChain: The chain.
    """
    providers = []
    for name, available in names_available.items():
        url = "https://api.openai.com/v1" if name == "openai" else "http://localhost:11434/v1"
        provider = ap.Provider(name, url, "sk-test-not-real-1234567890", "test-model", client=FakeAI())
        provider.status = {"available": available, "reason": "ready" if available else "no key"}
        providers.append(provider)
    return ap.ProviderChain(providers, max_session_tokens=50_000)


try:
    # ---------------- codes and directions ----------------
    check("codes", [indictrans.language_code(k) for k in ("tamil", "English", "santali", "manipuri", "french")],
          ["tam_Taml", "eng_Latn", "sat_Olck", "mni_Mtei", None])
    check("directions", [indictrans.direction(*p) for p in (("english", "hindi"), ("tamil", "english"),
                                                            ("bengali", "urdu"), ("hindi", "french"),
                                                            ("hindi", "hindi"))],
          ["en-indic", "indic-en", "indic-indic", None, None])

    # ---------------- text handling ----------------
    sentences, separators = indictrans.split_sentences("राम घर गया। सीता आई!\nWhat now? Fine.")
    check("sentences", sentences, ["राम घर गया।", "सीता आई!", "What now?", "Fine."])
    check("separators kept", separators, [" ", "\n", " ", ""])
    check("tags and unification", indictrans.preprocess("வணக்கம் நண்பரே", "tamil", "english"),
          "tam_Taml eng_Latn वणक्कं नण्परे")
    check("Urdu stays Urdu", indictrans.preprocess("آپ کیسے ہیں", "urdu", "english"), "urd_Arab eng_Latn آپ کیسے ہیں")
    check("Ol Chiki stays", indictrans.preprocess("ᱡᱚᱦᱟᱨ", "santali", "english").endswith("ᱡᱚᱦᱟᱨ"), True)
    check("English untouched", indictrans.preprocess("  Good   morning ", "english", "hindi"),
          "eng_Latn hin_Deva Good morning")
    check("Devanagari back to Tamil", indictrans.postprocess("नमस्ते", "tamil"), "நமஸ்தே")
    check("Hindi stays Devanagari", indictrans.postprocess("नमस्ते", "hindi"), "नमस्ते")
    check("Bengali output", indictrans.postprocess("भारत", "bengali"), "ভারত")
    check("English output", indictrans.postprocess(" Good  morning ", "english"), "Good morning")

    # ---------------- batching with a stand-in model ----------------
    model = FakeModel()
    texts = ["one.", "", "three three three.", "two two."] * 20
    out = indictrans.translate_sentences(texts, "english", "tamil", generate=model, batch_size=32)
    check("order kept", (out[0], out[1], out[2]), ("நமஸ்தே 4", "", "நமஸ்தே 18"))
    check("batches of 32", [len(batch) for _, batch in model.batches], [32, 28])
    check("direction used", {which for which, _ in model.batches}, {"en-indic"})
    joined = indictrans.translate("Good morning. How are you?\nBye.", "english", "hindi", generate=FakeModel())
    check("whole text", joined, "नमस्ते 13 नमस्ते 12\nनमस्ते 4")
    raises("unsupported pair", indictrans.translate_sentences, ["Bonjour"], "french", "hindi", generate=FakeModel())

    # ---------------- status and downloads ----------------
    info = indictrans.status()
    check("nothing downloaded", (info["ready"], info["models"]), (False, {d: False for d in indictrans.MODELS}))
    check("token missing explained", "HF_TOKEN" in info["reason"] or "pip install" in info["reason"], True)

    def fake_downloader(repo_id, local_dir, token):
        """Write a config file like a real download. Inputs: repo, folder, token. Returns: folder."""
        if "indic-indic" in repo_id:
            raise OSError("401 Client Error: gated repo")
        Path(local_dir, "config.json").write_text("{}", encoding="utf-8")
        return local_dir

    seen = []
    results = {r["direction"]: r for r in indictrans.download_models(downloader=fake_downloader, on_progress=seen.append)}
    check("downloads", (results["en-indic"]["status"], results["indic-en"]["status"], results["indic-indic"]["status"]),
          ("ok", "ok", "error"))
    check("refused access explained", "accept the model terms" in results["indic-indic"]["error"], True)
    check("progress", len(seen), 3)
    check("skipped when present", indictrans.download_models(["en-indic"], downloader=fake_downloader)[0]["status"],
          "skipped")
    raises("unknown direction", indictrans.download_models, ["en-fr"], downloader=fake_downloader)
    packages = not indictrans.status()["missing"]
    check("ready when packages and a model exist", (indictrans.ready("en-indic"), indictrans.ready("indic-indic")),
          (packages, False))

    # ---------------- engine plans ----------------
    targets = translator.resolve_targets(["hindi", "french", "english"])
    cloud = chain({"openai": True, "ollama": True})
    local = chain({"openai": False, "ollama": True})
    real_ready = indictrans.ready
    indictrans.ready = lambda which=None: True
    try:
        check("cloud available: AI", translator.plan_engines("auto", cloud, "english", targets), ["ai", "ai", "ai"])
        check("no OpenAI: IndicTrans2 for Indian pairs", translator.plan_engines("auto", local, "english", targets),
              ["indictrans", "ai", "ai"])
        check("Indian source to a world language: via English",
              translator.plan_engines("auto", local, "tamil", translator.resolve_targets(["french", "english", "hindi"])),
              ["pivot", "indictrans", "indictrans"])
        local.force("ollama")
        check("forced local counts as no OpenAI", translator.plan_engines("auto", local, "english", targets)[0], "indictrans")
        check("engine ai", translator.plan_engines("ai", local, "english", targets), ["ai", "ai", "ai"])
        real_translate = indictrans.translate
        indictrans.translate = lambda text, source, target, generate=None: "नमस्ते" if target == "hindi" else "Hello"
        try:
            offline = translator.translate("Hello", ["hindi"], client=None, source="english", engine="indictrans")
            entry = offline["results"][0]
            check("offline translation without any AI", (entry["text"], entry["engines"], entry["tokens"], entry["ok"]),
                  ("नमस्ते", ["IndicTrans2 (offline)"], 0, True))
            check("no local-model warning for IndicTrans2", entry["warning"], "")
            check("romanised line", entry["romanised"], "namaste")
            pivot = translator.translate("வணக்கம்", ["french"], client=local, source="tamil", engine="auto")
            entry = pivot["results"][0]
            check("via English", (entry["text"], entry["engines"][0].startswith("IndicTrans2 (offline) →"),
                                  "Translated via English." in " ".join(entry["notes"])), ("Bonjour", True, True))
        finally:
            indictrans.translate = real_translate
    finally:
        indictrans.ready = real_ready
    raises("unknown engine", translator.plan_engines, "magic", cloud, "english", targets)
    if not indictrans.ready():
        raises("indictrans not ready", translator.translate, "Hello", ["hindi"], client=None, source="english",
               engine="indictrans")
    raises("no client for AI", translator.translate, "Hello", ["hindi"], client=None, source="english", engine="ai")

    # ---------------- badges and the report ----------------
    check("engine kinds", [translator.engine_kind(x) for x in ("OpenAI gpt-6-luna", "Ollama qwen3:4b",
                                                               "IndicTrans2 (offline)", "IndicTrans2 (offline) → Ollama x",
                                                               "?")],
          ["openai", "ollama", "indictrans", "pivot", ""])
    translator._BADGES = {"scores": {"tamil": {"openai": {"score": 85.4, "badge": "good"}}}}
    check("badge", translator.quality_badge("tamil", ["OpenAI gpt-6-luna"]),
          {"badge": "good", "score": 85.4, "engine": "openai"})
    check("no badge when not measured", translator.quality_badge("tamil", ["Ollama qwen3"]), None)
    check("no badge for mixed engines", translator.quality_badge("tamil", ["OpenAI a", "Ollama b"]), None)
    translator._BADGES = None
    check("chrF identical", report.chrf("The train leaves at seven.", "The train leaves at seven."), 100.0)
    check("chrF empty", report.chrf("", "text"), 0.0)
    check("chrF order", report.chrf("The train goes at seven", "The train leaves at seven") >
          report.chrf("bananas are yellow", "The train leaves at seven"), True)
    check("badges", [report.badge(x) for x in (90, 55, 54.9, 40, 10)], ["good", "good", "fair", "fair", "weak"])
    check("script share", (report.script_share("नमस्ते दोस्त", "hindi"), report.script_share("hello", "hindi"),
                           report.script_share("১২৩", "assamese")), (1.0, 0.0, 1.0))
    readme = (Path(PROJECT_ROOT) / "README.md").read_text(encoding="utf-8")
    block = readme.split(report.README_START, 1)[1].split(report.README_END, 1)[0].lstrip("\n")
    check("README Appendix C matches the saved benchmark", block == report.readme_block(), True)
    standalone = Path(tempfile.mkdtemp()) / "languages.md"
    check("a stand-alone report can still be written", report.write_languages_markdown(standalone).read_text(
        encoding="utf-8") == report.languages_markdown(), True)
    check("report without a benchmark", "Not measured yet" in report.languages_markdown({}), True)

    # ---------------- commands ----------------
    check("/engines", "IndicTrans2" in a5.handle_command("/engines"), True)
    check("--offline", a5.parse_translate_command("/translate --offline to tamil Good morning")["engine"], "indictrans")
    check("--engine=ai", a5.parse_translate_command("/translate --engine=ai to tamil Good morning")["engine"], "ai")
    raises("--engine=bad", a5.parse_translate_command, "/translate --engine=bad to tamil hi", errors=(a5.CommandError,))

    # ---------------- web ----------------
    from streamlit.testing.v1 import AppTest
    from toolbox import auth, database
    admin_app = AppTest.from_file(APP_FILE, default_timeout=120)
    admin_app.session_state["user"] = auth.public_user(database.create_user("engines-admin@example.com", role="admin",
                                                                            is_verified=True))
    admin_app.run()
    admin_app.switch_page("app_pages/admin.py").run()
    check("admin engines tab", any(t.label == "Translation engines" for t in admin_app.tabs), True)
    table = next((df for df in admin_app.dataframe if "direction" in df.value.columns), None)
    check("admin model table", table is not None and len(table.value) == 3, True)
    check("admin page has no errors", [e.value for e in admin_app.exception], [])
    page = AppTest.from_file(APP_FILE, default_timeout=120)
    page.session_state["user"] = auth.public_user(database.create_user("engines-user@example.com", is_verified=True))
    page.run()
    page.switch_page("app_pages/translate.py").run()
    check("engine switch on the page", page.segmented_control(key="anuvada_engine").value, "auto")
    chat = AppTest.from_file(APP_FILE, default_timeout=120)
    chat.session_state["user"] = auth.public_user(database.create_user("engines-chat@example.com", is_verified=True))
    chat.run()
    chat.chat_input[0].set_value("/engines download").run()
    check("visitors cannot download models", "needs an admin account" in chat.session_state["messages"][-1]["content"],
          True)
    check("pages have no errors", ([e.value for e in page.exception], [e.value for e in chat.exception]), ([], []))
    for cached in list(database._engines.values()):
        cached.dispose()
    database.reset_engines()
except Exception as error:                            # an unexpected crash counts as a failure
    import traceback
    traceback.print_exc()
    fails += 1
    print(f"FAIL unexpected error: {type(error).__name__}: {error}")
finally:
    shutil.rmtree(TEMP, ignore_errors=True)

print(f"FAILURES: {fails}")
sys.exit(1 if fails else 0)
