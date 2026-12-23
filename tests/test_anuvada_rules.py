"""
tests/test_anuvada_rules.py

Tests for the rules-first translator (toolbox/anuvada) and how toolbox/translator.py uses it (a stand-in AI,
a throwaway database, no network):
  - normalise.py: NFC, invisible characters (joiners kept between Indian letters), | and || after Indian letters,
    the Bengali zero among Latin digits, repeated spaces; match_key ignores spaces, punctuation, dandas, verse
    numbers and nasal spellings
  - memory.py: the phrase book loads; exact matches (Sanskrit verse -> English / Hindi, English phrase -> Indian
    languages); near matches of a verse typed with a letter missing, with the differences named; no guess for
    short texts or when two verses are equally close; approved translations from the database come first
  - lexicon.py: the project word list; short meanings (verb roots give their "to ..." meaning, brackets and
    grammar notes removed); clean_mw; build_monier_williams from a small sample file through a stand-in download
  - sanskrit.py (when vidyut and its data are installed): the sandhi splits of famous lines (सत्यमेव जयते,
    वसुधैव कुटुम्बकम्, कर्मण्येवाधिकारस्ते, सद्गमय, रामो वनं गच्छति, the avagraha in सङ्गोऽस्त्वकर्मणि), the
    grammar and meaning of words, causatives, indeclinables, a repair of an unreadable group, correct text never
    "repaired", the same analysis every time
  - pipeline.py: complete answers (phrase book, one word), a Devanagari verse detected as Hindi is set to
    Sanskrit, the reference text for the AI, the word table
  - database.py (schema 4): the answer cache (put, first answer wins, hits, stats, clear) and approved
    translations (save, replace, find)
  - files.py: uploaded text, Word and PDF files become text; long files are cut at a paragraph end; wrong
    types, empty and too big files and files without text are refused with a message
  - all_scripts.py: ISO letters read as sounds; namastē in Greek, Armenian, Georgian, Hebrew (end-of-word letters),
    Arabic (sukun), katakana (long vowels, doubled consonants, the visarga's echo), hangul (final consonants)
    and Pinyin-style; the Thai/Lao vowel fix; a śloka in all 43 scripts in parallel with no failures (Tamil,
    Kashmiri digits, Sinhala verse mark, Thai); Latin input in ITRANS; too long, empty and unknown targets
    refused; the text download; cards escape their text
  - Admin → Translation engines: the rules section (status table, saved answers, approved translations)
  - translator.py: targets answered by the rules make no AI call ("📏 Rules"); the others get the rules'
    reference in the prompt; temperature 0; the same request again comes from the cache (no AI call, 0 tokens);
    ANUVADA_CACHE=off; rules=False; no AI configured: the rules still answer, other texts get a clear message

How to run (from any folder):  python tests/test_anuvada_rules.py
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
import os
import shutil
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace as NS

sys.path.insert(0, PROJECT_ROOT)
os.chdir(PROJECT_ROOT)
TEMP = tempfile.mkdtemp(prefix="assistant5_anuvada_rules_test_")
os.environ["DATABASE_URL"] = f"sqlite:///{(Path(TEMP) / 'rules.db').as_posix()}"
os.environ["ANUVADA_CACHE"] = "on"

from toolbox import ToolboxError, ai_provider as ap, database, translator
from toolbox.anuvada import all_scripts, cache, files, lexicon, memory, normalise as nm, pipeline, sanskrit

fails = 0
REQUESTS = []
TAMIL = "வாய்மையே வெல்லும்"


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
        print("FAIL", label, "-> got", repr(got)[:300], "expected", repr(expected)[:200])


class FakeAI:
    """
    A stand-in OpenAI client: answers every translation request with "[<language>] text" as JSON.

    Inputs (constructor):
        None.

    Output:
        An object with .chat.completions.create(...); every request is kept in REQUESTS.
    """

    def __init__(self):
        """Set up the stand-in. Inputs: None. Returns: None."""
        self.chat = NS(completions=NS(create=self.create))

    def create(self, model=None, messages=None, **options):
        """
        Answer one request.

        Inputs:
            model (str | None):    Ignored.
            messages (list[dict]): The chat messages.
            **options:             Request options (kept, to check the temperature).

        Returns:
            object: A chat-completion-like response.
        """
        REQUESTS.append({"messages": messages, "options": options})
        system = messages[0]["content"]
        if "identify languages" in system:
            content = json.dumps({"language": "Sanskrit"})
        else:
            target = system.split(" into ", 1)[1].split(" ", 1)[0].strip(".")
            text = messages[-1]["content"].split("\n")[1]
            answer = TAMIL if target == "Tamil" else f"[{target}] {text}"       # Tamil must come back in Tamil letters
            content = json.dumps({"translation": answer, "notes": ""}, ensure_ascii=False)
        return NS(choices=[NS(message=NS(content=content, tool_calls=None))], model="gpt-4.1-mini",
                  usage=NS(prompt_tokens=5, completion_tokens=5, total_tokens=10))


def make_chain():
    """
    A real ProviderChain whose OpenAI provider uses the stand-in.

    Inputs:
        None.

    Returns:
        ai_provider.ProviderChain: The chain.
    """
    provider = ap.Provider("openai", "https://api.openai.com/v1", "sk-test-not-real-1234567890", "gpt-4.1-mini",
                           client=FakeAI())
    provider.status = {"available": True, "reason": "ready"}
    return ap.ProviderChain([provider], max_session_tokens=50_000)


def raises(label, function, *args, **kwargs):
    """
    Check that a call raises ToolboxError and give its message.

    Inputs:
        label (str):         name of the check
        function (callable): the call
        *args, **kwargs:     its inputs

    Returns:
        str: the message ("" when nothing was raised, counted as a failure).
    """
    try:
        function(*args, **kwargs)
    except ToolboxError as error:
        return str(error)
    check(label + " raises ToolboxError", "no error", "ToolboxError")
    return ""


def splits(text):
    """
    The words of every group of a Sanskrit analysis, in IAST.

    Inputs:
        text (str): Sanskrit.

    Returns:
        list[str]: One "a + b" string per group.
    """
    return [" + ".join(w["iast"] for w in g["words"]) for g in sanskrit.analyse(text)["groups"]]


try:
    # ---------------- normalise ----------------
    result = nm.normalise("क\u093c\u200bख  ग|घ||")
    check("nfc + invisible + bars + spaces", result["text"], "क़ख ग।घ॥")
    check("changes listed", len(result["changes"]) >= 3, True)
    check("joiner kept inside Indian words", nm.normalise("क्\u200dष")["text"], "क्\u200dष")
    check("stray joiner removed", nm.normalise("\u200dabc")["text"], "abc")
    check("latin bars untouched", nm.normalise("a | b")["text"], "a | b")
    check("bengali zero among digits", nm.normalise("10\u09e65")["text"], "1005")
    check("unchanged text", nm.normalise("नमस्ते")["changed"], False)
    check("match key ignores spacing and verse numbers",
          nm.match_key("सत्यमेव  जयते ॥१॥") == nm.match_key("सत्यमेवजयते"), True)
    check("match key unifies nasals", nm.match_key("सङ्गोऽस्तु") == nm.match_key("संगोस्तु"), True)
    check("match key of Latin text", nm.match_key("Thank you!"), "thankyou")

    # ---------------- phrase memory ----------------
    check("phrase book loads", len(memory.phrase_book()) >= 25, True)
    found = memory.find("सत्यमेव जयते ।", "sanskrit", "english")
    check("exact verse", (found["text"], found["origin"], found["exact"]),
          ("Truth alone triumphs.", "phrase book", True))
    check("verse source", found["source"], "Muṇḍaka Upaniṣad 3.1.6")
    check("verse into Hindi", memory.find("सत्यमेव जयते", "sanskrit", "hindi")["text"], "सत्य की ही विजय होती है।")
    check("everyday phrase", memory.find("thank you", "english", "tamil")["text"], "நன்றி")
    check("no entry for this target", memory.find("सत्यमेव जयते", "sanskrit", "kannada"), None)
    near = memory.find("असतो मा सदगमय। तमसो मा ज्योतिर्गमय। मृत्योर्मा अमृतं गमय॥", "sanskrit", "english")
    check("near match recognised", (near["exact"], near["id"]), (False, "asato_ma"))
    check("near match names the difference", near["differences"], ["'्' is missing"])
    check("short texts only exactly", memory.find("सत्यमव", "sanskrit", "english"), None)
    check("unrelated text", memory.find("आज मौसम बहुत अच्छा है और हम बाहर जाएंगे", "hindi", "english"), None)
    check("reference for any target", memory.reference("तत्त्वमसि", "sanskrit")["english"], "You are that.")

    # ---------------- database: approved translations and the answer cache ----------------
    database.init_db(database.get_engine())
    check("schema 4 or later (translation_cache, translation_memory)", database.SCHEMA_VERSION >= 4, True)
    user = database.create_user("rules@example.com", is_verified=True)
    stored = memory.approve(user["id"], "hindi", "english", "आज मौसम अच्छा है", "The weather is nice today.")
    check("approved stored", stored["target"], "english")
    approved = memory.find("आज  मौसम अच्छा है।", "hindi", "english")
    check("approved translation used first", (approved["text"], approved["origin"]),
          ("The weather is nice today.", "approved translation"))
    memory.approve(user["id"], "hindi", "english", "आज मौसम अच्छा है", "Today the weather is good.")
    check("approval replaced", memory.find("आज मौसम अच्छा है", "hindi", "english")["text"], "Today the weather is good.")
    check("one approval kept", len(database.list_translation_memory()), 1)
    raises("empty approval", memory.approve, user["id"], "hindi", "english", "", "x")
    key = cache.request_key("piece", "Hindi", "tamil", "tamil", "neutral", False, "")
    check("key changes with the tone", key != cache.request_key("piece", "Hindi", "tamil", "tamil", "formal"), True)
    check("cache empty", cache.get(key), None)
    check("cache put", cache.put(key, "hindi", "tamil", "OpenAI x", "ஒன்று", "note"), True)
    check("first answer wins", cache.put(key, "hindi", "tamil", "OpenAI y", "இரண்டு"), False)
    check("cache get", (cache.get(key)["translation"], cache.get(key)["engine"]), ("ஒன்று", "OpenAI x"))
    check("hits counted", database.translation_cache_stats(), {"answers": 1, "hits": 2})
    os.environ["ANUVADA_CACHE"] = "off"
    check("cache off", (cache.enabled(), cache.get(key)), (False, None))
    os.environ["ANUVADA_CACHE"] = "on"
    check("cache cleared", database.clear_translation_cache(), 1)

    # ---------------- lexicon ----------------
    check("project word list", lexicon.best_meaning("sanskrit", "Darma")["meaning"], "duty, righteousness, law")
    check("root from the project list", lexicon.best_meaning("sanskrit", "gam", root=True)["meaning"], "to go")
    check("short meaning of a root", lexicon.short_meaning("gamati (; Subj. gamam ...) — to go, move, go away", True),
          "to go, move, go away")
    check("brackets removed", lexicon.short_meaning("(ifc. f(ā or ī). ) fruit (esp. of trees)"), "fruit")
    check("grammar note is not a meaning", lexicon.short_meaning("Nom. P. ˚yati"), "")
    check("cross reference is not a meaning", lexicon.short_meaning("= prec."), "")
    meaning, grammar = lexicon.clean_mw("<s>karman</s> ¦ <lex>n.</lex> (<s>kf</s>) act, action <ls>RV.</ls>; work")
    check("clean_mw", (meaning, grammar), ("(kṛ) act, action; work", "n."))
    sample = Path(TEMP) / "mw.txt"
    sample.write_text("<L>1<pc>1,1<k1>vana<k2>vana<e>1\n<s>vana</s> ¦ <lex>n.</lex> a forest, wood\n<LEND>\n"
                      "<L>2<pc>1,1<k1>vana<k2>vana<e>1A\n¦ a tree\n<LEND>\n"
                      "<L>3<pc>1,1<k1>gam<k2>gam<e>1\n<s>gam</s> ¦ cl. 1. P. gacchati ; to go, move\n<LEND>\n",
                      encoding="utf-8")
    real_dir = lexicon.LEXICON_DIR
    lexicon.LEXICON_DIR = Path(TEMP) / "lexicon"

    class FakeResponse(io.BytesIO):
        """A stand-in download. Inputs: the bytes. Output: a file-like object usable in a with block."""

        def __enter__(self):
            """Enter. Inputs: None. Returns: self."""
            return self

        def __exit__(self, *exc):
            """Leave. Inputs: exception details. Returns: False."""
            return False

    try:
        built = lexicon.build_monier_williams(opener=lambda url, timeout=0: FakeResponse(sample.read_bytes()))
        check("built from a stand-in download", (built["headwords"], built["rows"]), (2, 3))
        check("downloaded file kept", (lexicon.LEXICON_DIR / "raw" / "mw.txt").is_file(), True)
        check("built meaning (project list first)", [e["source"] for e in lexicon.lookup("sanskrit", "vana")],
              ["project word list", "Monier-Williams", "Monier-Williams"])
        check("status counts", lexicon.status()["counts"], {"sanskrit · Monier-Williams": 2})
        raises("missing file without download", lexicon.build_monier_williams, Path(TEMP) / "none.txt", False)
    finally:
        lexicon.LEXICON_DIR = real_dir
        lexicon.reset_connections()

    # ---------------- the Sanskrit analyser ----------------
    if not sanskrit.ready():
        print("NOTE: vidyut's data is not installed - the Sanskrit analyser checks are skipped "
              "(python -m toolbox.anuvada setup).")
    else:
        check("सत्यमेव जयते", splits("सत्यमेव जयते"), ["satyam + eva", "jayate"])
        check("वसुधैव कुटुम्बकम्", splits("वसुधैव कुटुम्बकम्"), ["vasudhā + eva", "kuṭumbakam"])
        check("कर्मण्येवाधिकारस्ते", splits("कर्मण्येवाधिकारस्ते मा फलेषु कदाचन"),
              ["karmaṇi + eva + adhikāraḥ + te", "mā", "phaleṣu", "kadācana"])
        check("सद्गमय and the visarga before a voiced sound", splits("असतो मा सद्गमय"), ["asataḥ", "mā", "sat + gamaya"])
        check("ज्योतिर्गमय", splits("तमसो मा ज्योतिर्गमय"), ["tamasaḥ", "mā", "jyotiḥ + gamaya"])
        check("रामो वनं गच्छति", splits("रामो वनं गच्छति"), ["rāmaḥ", "vanaṃ", "gacchati"])
        check("avagraha", splits("सङ्गोऽस्त्वकर्मणि"), ["saṅgaḥ", "astu + akarmaṇi"])
        check("तत्त्वमसि", splits("तत्त्वमसि"), ["tattvam + asi"])
        check("IAST input", splits("satyameva jayate"), ["satyam + eva", "jayate"])
        analysis = sanskrit.analyse("रामो वनं गच्छति")
        words = [w for g in analysis["groups"] for w in g["words"]]
        check("noun grammar", (words[0]["grammar"], words[0]["stem"]), ("masculine, nominative, singular", "राम (rāma)"))
        check("verb grammar", (words[2]["grammar"], words[2]["meaning"]), ("present (laṭ), 3rd person, singular", "to go"))
        check("complete analysis", analysis["complete"], True)
        gamaya = [w for g in sanskrit.analyse("गमय")["groups"] for w in g["words"]][0]
        check("causative", gamaya["meaning"], "cause to go (causative)")
        ma = [w for g in sanskrit.analyse("मा")["groups"] for w in g["words"]][0]
        check("indeclinable", (ma["grammar"], ma["meaning"]), ("indeclinable", "do not (prohibition)"))
        check("unreadable group repaired", sanskrit.analyse("अहम ब्रह्मास्मि")["repairs"], [{"from": "अहम", "to": "अहम्"}])
        check("correct text is never repaired", sanskrit.analyse("मा कर्मफलहेतुर्भूर्मा ते सङ्गोऽस्त्वकर्मणि")["repairs"], [])
        check("the same analysis every time", sanskrit.analyse("धर्मक्षेत्रे कुरुक्षेत्रे समवेता युयुत्सवः"),
              sanskrit.analyse("धर्मक्षेत्रे कुरुक्षेत्रे समवेता युयुत्सवः"))
        check("literal line", sanskrit.literal(sanskrit.analyse("रामो वनं गच्छति")), "Rāma | forest | to go")

    # ---------------- pipeline ----------------
    rules = pipeline.prepare("सत्यमेव जयते ॥", "hindi", [{"key": "english"}, {"key": "tamil"}])
    check("verse detected as Hindi becomes Sanskrit", rules["source"], "sanskrit")
    check("complete answer for English only", sorted(rules["answers"]), ["english"])
    check("answer layer", rules["answers"]["english"]["layer"], "phrase book")
    reference = pipeline.reference_for(rules, {"key": "tamil"})
    check("reference names the known meaning", "Truth alone triumphs." in reference, True)
    if sanskrit.ready():
        one = pipeline.prepare("धर्मः", "sanskrit", [{"key": "english"}])
        check("one word: dictionary meaning", (one["answers"]["english"]["text"], one["answers"]["english"]["layer"]),
              ("duty, righteousness, law", "dictionary"))
        table = pipeline.word_table(pipeline.prepare("वसुधैव कुटुम्बकम्", "sanskrit", [{"key": "tamil"}]))
        check("word table rows", [(r["as written"], r["split"], r["meaning"]) for r in table],
              [("वसुधैव", "वसुधा + एव", "the earth"), ("वसुधैव", "वसुधा + एव", "only, indeed"),
               ("कुटुम्बकम्", "", "family, household")])
        check("reference has the word analysis", "Word analysis by rules" in reference, True)
    check("plain English text: nothing answered", pipeline.prepare("The meeting is at ten.", "english",
                                                                   [{"key": "hindi"}])["answers"], {})

    # ---------------- translator: rules first, then the AI ----------------
    chain = make_chain()
    REQUESTS.clear()
    result = translator.translate("सत्यमेव जयते", ["english", "tamil"], client=chain, source="sanskrit")
    english, tamil = result["results"]
    check("English by the rules", (english["text"], english["engines"], english["layer"], english["tokens"]),
          ("Truth alone triumphs.", ["📏 Rules (phrase book)"], "rules", 0))
    check("Tamil by the AI", (tamil["layer"], tamil["text"]), ("engine", TAMIL))
    check("one AI call only (Tamil)", len(REQUESTS), 1)
    system = REQUESTS[0]["messages"][0]["content"]
    check("the AI gets the rules' reference", ("REFERENCE worked out by rules" in system,
                                               "Truth alone triumphs." in system), (True, True))
    check("temperature 0", REQUESTS[0]["options"].get("temperature"), 0)
    check("result carries the rules", result["rules"]["source"], "sanskrit")
    again = translator.translate("सत्यमेव जयते", ["english", "tamil"], client=chain, source="sanskrit")
    check("same request: no new AI call", len(REQUESTS), 1)
    check("saved answer", (again["results"][1]["text"], again["results"][1]["layer"], again["results"][1]["tokens"]),
          (tamil["text"], "saved", 0))
    check("saved answer named", "(saved answer)" in again["results"][1]["engines"][0], True)
    os.environ["ANUVADA_CACHE"] = "off"
    translator.translate("सत्यमेव जयते", ["tamil"], client=chain, source="sanskrit")
    check("cache off: the AI is asked again", len(REQUESTS), 2)
    os.environ["ANUVADA_CACHE"] = "on"
    plain = translator.translate("सत्यमेव जयते", ["english"], client=chain, source="sanskrit", rules=False)
    check("rules off: the AI translates", plain["results"][0]["layer"], "engine")
    check("rules off: no rules result", plain["rules"], None)
    offline = translator.translate("Thank you", ["hindi", "tamil"], client=None, source="english")
    check("no AI: the rules still answer", [r["text"] for r in offline["results"]], ["धन्यवाद", "நன்றி"])
    message = raises("no AI, unknown text", translator.translate, "The meeting is at ten.", "hindi", client=None,
                     source="english")
    check("clear message without AI", "not configured" in message, True)
    typo = translator.translate("असतो मा सदगमय। तमसो मा ज्योतिर्गमय। मृत्योर्मा अमृतं गमय॥", "english", client=chain,
                                source="sanskrit")
    check("verse with a missing letter answered", typo["results"][0]["text"].startswith("Lead me from the unreal"), True)
    check("the difference is shown", any("'्' is missing" in n for n in typo["results"][0]["notes"]), True)

    # ---------------- uploaded files ----------------
    text_file = files.read_upload("../../notes.txt", "पहला अनुच्छेद।\n\nSecond paragraph.".encode("utf-8"))
    check("text file", (text_file["name"], text_file["text"], text_file["truncated"]),
          ("notes.txt", "पहला अनुच्छेद।\n\nSecond paragraph.", False))
    import docx
    document = docx.Document()
    document.add_paragraph("सत्यमेव जयते")
    document.add_paragraph("Truth alone triumphs.")
    buffer = io.BytesIO()
    document.save(buffer)
    word = files.read_upload("verse.docx", buffer.getvalue())
    check("Word file", ("सत्यमेव जयते" in word["text"], "Truth alone" in word["text"], word["kind"]), (True, True, "word"))
    sys.path.insert(0, str(Path(PROJECT_ROOT) / "tests"))
    import sample_files
    pdf = files.read_upload("page.pdf", sample_files.make_pdf([["Good morning", "Thank you"]]))
    check("PDF file", "Good morning" in pdf["text"], True)
    long_text = ("A" * 300 + "\n\n") * 100
    cut = files.read_upload("long.txt", long_text.encode("utf-8"), max_chars=1000)
    check("long file cut at a paragraph end", (cut["truncated"], len(cut["text"]) <= 1000,
                                               cut["text"].endswith("A")), (True, True, True))
    check("wrong type", "cannot be translated" in raises("exe", files.read_upload, "virus.exe", b"MZ"), True)
    check("empty file", "is empty" in raises("empty", files.read_upload, "empty.txt", b""), True)
    check("too big", "larger than" in raises("big", files.read_upload, "big.txt", b"x" * (files.MAX_FILE_BYTES + 1)),
          True)
    check("no text", "no text" in raises("blank", files.read_upload, "blank.txt", b"   \n  "), True)
    # any file type (toolbox/page_files.py, shared with the Calculator page)
    from toolbox import page_files
    check("many file types offered", len(files.EXTENSIONS) > 100 and {"xlsx", "pptx", "csv", "png"} <= set(files.EXTENSIONS),
          True)
    import openpyxl
    workbook = openpyxl.Workbook()
    workbook.active.append(["Question"])
    workbook.active.append(["Solve 3x + 5 = 20"])
    buffer = io.BytesIO()
    workbook.save(buffer)
    sheet = page_files.read_upload("questions.xlsx", buffer.getvalue(), purpose="answered")
    check("Excel file read", (sheet["kind"], "Solve 3x + 5 = 20" in sheet["text"]), ("spreadsheet", True))
    check("CSV file read", "Thank you" in files.read_upload("phrases.csv", b"text\nThank you\n")["text"], True)
    from pptx import Presentation
    deck = Presentation()
    slide = deck.slides.add_slide(deck.slide_layouts[1])
    slide.shapes.title.text = "Good morning"
    buffer = io.BytesIO()
    deck.save(buffer)
    check("PowerPoint file read", "Good morning" in files.read_upload("slides.pptx", buffer.getvalue())["text"], True)
    from PIL import Image
    buffer = io.BytesIO()
    Image.new("RGB", (120, 60), "white").save(buffer, "PNG")
    picture = raises("picture", page_files.read_upload, "photo.png", buffer.getvalue())
    check("a picture without readable words is refused, not its description translated",
          ("is a picture" in picture, "Image file" in picture), (True, False))
    check("purpose in the message", "cannot be answered" in raises("exe2", page_files.read_upload, "x.exe", b"MZ",
                                                                    purpose="answered"), True)

    # ---------------- Admin → Translation engines: the rules section ----------------
    # ---------------- every script (all_scripts.py) ----------------
    check("sounds of kr̥ṣṇaḥ", all_scripts.tokens("kr̥ṣṇaḥ"),
          [("C", "k"), ("V", "r̥"), ("C", "ṣ"), ("C", "ṇ"), ("V", "a"), ("M", "ḥ")])
    check("ISO separator a:i", all_scripts.tokens("a:i"), [("V", "a"), ("V", "i")])
    namaste = {key: all_scripts.from_iso("namastē", key) for key in
               ("greek", "armenian", "georgian", "hebrew", "katakana", "hangul", "pinyin")}
    check("namastē in seven scripts", namaste,
          {"greek": "ναμαστη", "armenian": "նամաստէ", "georgian": "ნამასტე", "hebrew": "נַמַסטֵי",
           "katakana": "ナマステー", "hangul": "나마스떼", "pinyin": "na-ma-si-dei"})
    check("Greek final sigma", all_scripts.from_iso("dēvas", "greek"), "δηβας")
    check("Hebrew end-of-word letter", all_scripts.from_iso("rām", "hebrew"), "רָם")
    check("Arabic sukun and long vowel", all_scripts.from_iso("rām", "arabic"), "رَامْ")
    check("Arabic word-initial ā", all_scripts.from_iso("ātmā", "arabic"), "آتْمَا")
    check("katakana doubled consonant", all_scripts.from_iso("gaccha", "katakana"), "ガッチャ")
    check("katakana visarga echo", all_scripts.from_iso("rāmaḥ", "katakana"), "ラーマハ")
    check("hangul final consonant", all_scripts.from_iso("dharma", "hangul"), "달마")
    check("hangul anusvara", all_scripts.from_iso("ōṁ", "hangul"), "옴")
    check("Thai vowel before a word-initial cluster", all_scripts.fix_preposed_vowels("กฺษเ", "thai"), "เกฺษ")
    check("Thai vowel after a closing consonant", all_scripts.fix_preposed_vowels("วาศฺจไว", "thai"), "วาศฺไจว")
    check("Lao vowel", all_scripts.fix_preposed_vowels("ຕ຺ຣເ", "lao"), "ເຕ຺ຣ")
    raises("unknown own script", all_scripts.from_iso, "a", "klingon")

    shloka = "धर्मक्षेत्रे कुरुक्षेत्रे समवेता युयुत्सवः । मामकाः पाण्डवाश्चैव किमकुर्वत सञ्जय ॥१॥"
    every = all_scripts.convert_all(shloka)
    by_key = {r["key"]: r for r in every["results"]}
    check("all 43 scripts, none failed", (len(every["results"]), [r["key"] for r in every["results"]
                                                                   if r.get("error")]), (43, []))
    check("groups", [len([r for r in every["results"] if r["group"] == g]) for g, _ in all_scripts.GROUPS],
          [14, 7, 17, 5])
    check("21 Indian languages named", sum(len(v[1]) for v in all_scripts.INDIAN.values()), 21)
    check("no Urdu among them", any("Urdu" in v[1] for v in all_scripts.INDIAN.values()), False)
    check("language found", every["language"], "sanskrit")
    check("Tamil", by_key["tamil"]["text"].startswith("தர்மக்ஷேத்ரே"), True)
    check("Kashmiri digits", "۱" in by_key["kashmiri"]["text"] and "१" not in by_key["kashmiri"]["text"], True)
    check("Kashmiri right to left", by_key["kashmiri"]["rtl"], True)
    check("Sinhala verse mark", "෴" in by_key["sinhala"]["text"], True)
    check("Thai fixed", by_key["thai"]["text"].startswith("ธรฺมกฺเษเตฺร"), True)
    check("Brahmi", by_key["brahmi"]["text"][0], "\U00011025")
    check("IAST", by_key["iast"]["text"].startswith("dharmakṣetre"), True)
    check("approximate marked", (by_key["greek"]["approximate"], by_key["telugu"]["approximate"]), (True, False))
    check("text download", "== 21 Indian languages ==" in all_scripts.as_text(every)
          and "Japanese (katakana) (approximate)" in all_scripts.as_text(every), True)
    check("from ITRANS", all_scripts.convert("namaste", "tamil", source="itrans")["text"], "நமஸ்தே")
    check("nothing to convert", all_scripts.convert("hello", "greek")["converted"], 0)
    raises("too long", all_scripts.convert_all, "क" * (all_scripts.MAX_ALL_CHARS + 1))
    raises("empty", all_scripts.convert_all, "  ")
    raises("unknown target", all_scripts.convert, "नमस्ते", "klingon")
    card = all_scripts.card_html({**by_key["greek"], "text": "<b>x</b>"}, "sa")
    check("card escapes its text", ("<b>" not in card, "&lt;b&gt;" in card, 'lang="sa-Grek"' in card),
          (True, True, True))
    check("fonts loaded one by one", all_scripts.fonts_css(every["results"]).count("@import"), 21)

    import logging
    logging.getLogger("streamlit").setLevel(logging.ERROR)
    from streamlit.testing.v1 import AppTest
    from toolbox import auth
    admin_app = AppTest.from_file(str(Path(PROJECT_ROOT) / "app.py"), default_timeout=120)
    admin_app.session_state["user"] = auth.public_user(database.create_user("rules-admin@example.com", role="admin",
                                                                            is_verified=True))
    admin_app.run()
    admin_app.switch_page("app_pages/admin.py").run()
    check("admin page runs", [e.value for e in admin_app.exception], [])
    table = next((df for df in admin_app.dataframe if "part" in df.value.columns), None)
    check("rules status table", table is not None and len(table.value) == 5, True)
    check("approved translations listed", any(df for df in admin_app.dataframe if "translation" in df.value.columns),
          True)
    clear = next(b for b in admin_app.button if b.key == "rules_clear_cache")
    check("clear button (saved answers exist)", clear.disabled, False)
    clear.click().run()
    check("saved answers cleared", database.translation_cache_stats()["answers"], 0)
finally:
    try:
        for cached in list(database._engines.values()):
            cached.dispose()
        database.reset_engines()
    except Exception:
        pass
    lexicon.reset_connections()
    shutil.rmtree(TEMP, ignore_errors=True)
print("FAILURES:", fails)
