"""
tests/test_literature.py

Tests for the literature catalogue and its free texts (toolbox/literature), the terminal commands and chat tools
(assistant_5.py) and the Literature tabs of the web app:
  - catalogue: every language module loads, validate_catalogue() finds no problems, about 210 cards, the merged
    duplicates, the two Mrityunjay books, unverified cards without invented details, Urdu added
  - finding works by id, title, alias, native script and close spelling; catalogue search; helpful errors
  - copyright: life + 60 years from the next 1 January, ancient works, unknown dates; free texts only for
    public-domain works
  - free texts: the Project Gutenberg header is removed; passages and citations (chapters, books and cantos,
    acts, works inside one book, all-caps tale titles with Roman numerals, scripts without capitals, the stop
    line); downloads with a stand-in network (ok, skipped, forced, failed, unknown id, no half-written files)
  - search: words in every script, accents, Chinese / Japanese pairs, work and source filters, own copies,
    empty / long queries
  - quiz, the grounded "Ask the Rishi" request (card + numbered passages, data markers, unverified warning)
  - LITERATURE.md matches the catalogue
  - /books (summary, language, search, texts, passages, quiz, add), /book, /ask-book, the two chat tools and
    their tool line, the web chat refusing /books download for visitors
  - the Literature tab of the Anuvāda page (card, free-text search, Ask the Rishi, quiz) and Admin → Literature

Everything runs offline: texts are written into a temporary LITERATURE_DIR, the network and the AI are
stand-ins.

How to run (from any folder):  python tests/test_literature.py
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
import re
import shutil
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace as NS

TEMP = tempfile.mkdtemp(prefix="assistant5_literature_test_")
LIT_DIR = Path(TEMP) / "literature"
os.environ["LITERATURE_DIR"] = str(LIT_DIR)
os.environ.setdefault("DATABASE_URL", f"sqlite:///{(Path(TEMP) / 'literature.db').as_posix()}")
os.environ["AI_WELCOME"] = "off"
sys.path.insert(0, PROJECT_ROOT)
os.chdir(PROJECT_ROOT)
import assistant_5 as a5
from toolbox import ToolboxError, ai_provider as ap
from toolbox import literature as lit
from toolbox.languages import grammar
from toolbox.literature import texts
from toolbox.literature.catalogue import LANGUAGE_MODULES

fails = 0
APP_FILE = str(Path(PROJECT_ROOT) / "app.py")

GITA = """The Project Gutenberg eBook of The Song Celestial

*** START OF THE PROJECT GUTENBERG EBOOK THE SONG CELESTIAL ***

PREFACE

""" + "This preface comes before the first chapter and is not part of the poem. " * 16 + """

CONTENTS

CHAPTER I

Dhritirashtra: Ranged thus for battle on the sacred plain,
On Kurukshetra, say, Sanjaya! say what wrought my people.

Arjuna saw his kinsmen standing in both armies.

  CHAPTER II

Let right deeds be thy motive, not the fruit which comes from them.
And live in action! Labour! Make thine acts thy piety, casting all self aside.

*** END OF THE PROJECT GUTENBERG EBOOK THE SONG CELESTIAL ***
Licence text that must not be kept.
"""


def check(label, got, expected):
    """
    Compare a result with the expected value; print and count a failure when they differ.

    Inputs:
        label (str):     What is checked.
        got (object):    The actual value.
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
        label (str):        What is checked.
        function (callable): The call.
        *args, **kwargs:    Its inputs.
        errors (tuple):     The accepted error types.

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


class FakeAI:
    """
    A stand-in AI client that records requests and answers with a fixed text.

    Attributes:
        requests (list): The messages of every request.
    """

    def __init__(self, answer="The Rishi says: act without attachment [1]."):
        """
        Set the answer.

        Inputs:
            answer (str): What the AI replies.

        Returns:
            None.
        """
        self.answer = answer
        self.requests = []
        self.chat = NS(completions=NS(create=self.create))

    def create(self, model=None, messages=None, **kwargs):
        """
        Record the request and reply.

        Inputs:
            model (str | None): Ignored.
            messages (list):    The chat messages.
            **kwargs:           Ignored.

        Returns:
            object: An OpenAI-style response.
        """
        self.requests.append(messages)
        return NS(choices=[NS(message=NS(content=self.answer, tool_calls=None))], model="gpt-4.1-mini",
                  usage=NS(prompt_tokens=5, completion_tokens=5, total_tokens=10))


def make_chain(client):
    """
    A real ProviderChain whose OpenAI provider uses a stand-in client.

    Inputs:
        client (object): The stand-in.

    Returns:
        ai_provider.ProviderChain: The chain.
    """
    provider = ap.Provider("openai", "https://api.openai.com/v1", "sk-test-not-real-1234567890", "gpt-4.1-mini",
                           client=client)
    provider.status = {"available": True, "reason": "ready"}
    return ap.ProviderChain([provider], max_session_tokens=50_000)


def fake_fetch(url):
    """
    A stand-in network: the Gita sample for 2388, a too-short page for 35060, an error for 11938, a short
    tale book for anything else.

    Inputs:
        url (str): The address.

    Returns:
        bytes: The content.

    Raises:
        OSError: For 11938 (a network failure).
    """
    if "/2388/" in url:
        return GITA.encode("utf-8")
    if "/35060/" in url:
        return b"<html>error</html>"
    if "/11938/" in url:
        raise OSError("network down")
    body = "THE MAGIC FIDDLE\n\n" + ("Once upon a time a fiddle sang in the forest of the Santals. " * 40) + "\n"
    return ("*** START OF THE PROJECT GUTENBERG EBOOK X ***\n" + body + "*** END OF THE PROJECT GUTENBERG EBOOK X ***")\
        .encode("utf-8")


def button(at, label):
    """
    Find a button by its label.

    Inputs:
        at (AppTest): The running app.
        label (str):  The label.

    Returns:
        object: The button.
    """
    return next(b for b in at.button if b.label == label)


try:
    # ---------------- catalogue ----------------
    cards = lit.catalogue()
    check("no catalogue problems", lit.validate_catalogue(), [])
    check("about 210 works", 200 <= len(cards) <= 230, True)
    check("22 languages", len(LANGUAGE_MODULES), 22)
    check("every language has works", [k for k in LANGUAGE_MODULES if len(lit.works(k)) < 9], [])
    check("Urdu added", len(lit.works("urdu")), 10)
    check("merged Kamba Ramayanam", lit.find_work("Kamba Ramayanam")["id"], lit.find_work("Kambaramayanam")["id"])
    check("merged Darshak", lit.find_work("Jher To Pidhan Chhe")["id"], lit.find_work("Zer To Pidhan Chhe Jani Jani")["id"])
    check("merged Santali", lit.find_work("Mare Hapramko Reak Katha")["id"],
          lit.find_work("Horkoren Mare Hapramko Reak Katha")["id"])
    check("two Mrityunjay books", (lit.find_work("mrityunjay", "assamese")["author"],
                                    lit.find_work("mrityunjay", "marathi")["author"]),
          ("Birendra Kumar Bhattacharya", "Shivaji Sawant"))
    unverified = [c for c in cards if not c["verified"]]
    check("unverified cards exist", len(unverified) > 10, True)
    check("nothing invented on unverified cards", [c["id"] for c in unverified if c["author"] or c["year"] or
                                                   c["summary"]], [])
    check("Nami Chetna is a magazine", lit.find_work("nami chetna")["kind"], "magazine")
    check("every verified card has author, kind, summary",
          [c["id"] for c in cards if c["verified"] and not (c["author"] and c["kind"] and c["summary"])], [])
    check("grammar links are real topics",
          sorted({t for c in cards for t in lit.grammar_links(c) if t not in grammar.TOPICS}), [])

    # ---------------- finding works ----------------
    check("by id", lit.find_work("pather_panchali")["roman"], "Pather Panchali")
    check("by alias", lit.find_work("Gita")["id"], "bhagavad_gita")
    check("by native title", lit.find_work("திருக்குறள்")["id"], "tirukkural")
    check("by English title", lit.find_work("The Cloud-Messenger")["id"], "meghaduta")
    check("close spelling", lit.find_work("godan")["id"], "godaan")
    check("nothing close", lit.find_work("zzzz qqqq"), None)
    raises("require_work explains", lit.require_work, "zzzz qqqq")
    try:
        lit.require_work("pather panchaali novel by apu")
        check("suggestion", "found", "found")
    except ToolboxError as error:
        check("suggestion", "Did you mean" in str(error) or "/books" in str(error), True)
    check("search Partition", {"tamas", "pinjar", "toba_tek_singh"} <= {c["id"] for c in lit.search_catalogue("partition")},
          True)
    check("search by author", {c["id"] for c in lit.search_catalogue("Kalidasa")}, {"abhijnanashakuntalam", "meghaduta"})
    check("search in one language", [c["language"] for c in lit.search_catalogue("novel", "odia")][:1], ["odia"])
    raises("unknown catalogue language", lit.works, "klingon")

    # ---------------- copyright ----------------
    pather = lit.find_work("pather panchali")
    check("public domain after 60 years", lit.copyright_status(pather, 2026)["status"], "public_domain")
    check("free from 1 January of the 61st year", (lit.copyright_status(pather, 2010)["status"],
                                                   lit.copyright_status(pather, 2011)["status"]),
          ("protected", "public_domain"))
    check("protected", lit.copyright_status(lit.find_work("pinjar"), 2026)["free_from"], 2066)
    check("ancient", lit.copyright_status(lit.find_work("rigveda"))["status"], "public_domain")
    check("unknown dates", lit.copyright_status(lit.find_work("karmelin"))["status"], "unknown")
    check("free texts only for public-domain works",
          [c["id"] for c in cards if c["texts"] and lit.copyright_status(c)["status"] != "public_domain"], [])

    # ---------------- free texts: cutting into passages ----------------
    body = texts.strip_gutenberg(GITA)
    check("header and licence removed", ("START OF" in body, "Licence text" in body, "Arjuna" in body),
          (False, False, True))
    gita_rules = texts.SOURCES["gutenberg_2388"]["rules"]
    passages = texts.split_passages(body, gita_rules, "gutenberg_2388", "Gita", ("bhagavad_gita",))
    check("chapter citations", [p["citation"] for p in passages], ["Gita · Chapter I · ¶1", "Gita · Chapter II · ¶1"])
    check("passage work", {p["work"] for p in passages}, {"bhagavad_gita"})
    book = "SHAKUNTALA\n\nOld contents\n\nSHAKUNTALA\n\nACT I\n\nThe king hunts a deer in the forest near the hermitage.\n\n" \
           "THE CLOUD-MESSENGER\n\nFORMER CLOUD\n\nA yaksha in exile speaks to a cloud about his wife far away.\n\n" \
           "THE SEASONS\n\nSummer burns the land and the lakes are low and warm.\n\nEVERYMAN'S LIBRARY\n\nA list of books" \
           " that should not be kept in the index at all.\n"
    rules = texts.SOURCES["gutenberg_16659"]["rules"]
    parts = texts.split_passages(book, rules, "gutenberg_16659", "Kalidasa", ("abhijnanashakuntalam", "meghaduta"))
    check("works inside one book", [(p["work"], p["citation"]) for p in parts],
          [("abhijnanashakuntalam", "Kalidasa · Shakuntala · Act I · ¶1"),
           ("meghaduta", "Kalidasa · The Cloud-Messenger · Former Cloud · ¶1"), ("", "Kalidasa · The Seasons · ¶1")])
    tales = texts.split_passages("PART IV\n\nTHE MAGIC FIDDLE\n\nThere were seven brothers and one sister.\n\n"
                                 "அகர முதல எழுத்தெல்லாம் ஆதி\nபகவன் முதற்றே உலகு.\n", {"caps": True}, "x", "Tales")
    check("all-caps tale titles, Roman numerals kept, Tamil not a heading",
          [p["citation"] for p in tales], ["Tales · The Magic Fiddle · ¶1"])
    check("Tamil text kept in the passage", "பகவன்" in tales[0]["text"], True)
    check("tokens", texts.tokens("Rámáyan of Válmíki: राम गच्छति 日本語"),
          ["ramayan", "valmiki", "राम", "गच्छति", "日本", "本語"])

    # ---------------- downloads (stand-in network) ----------------
    results = {r["id"]: r for r in texts.download_texts(["gutenberg_2388", "gutenberg_35060", "gutenberg_11938",
                                                         "gutenberg_53506"], fetch=fake_fetch)}
    check("download ok", (results["gutenberg_2388"]["status"], results["gutenberg_53506"]["status"]), ("ok", "ok"))
    check("short page refused", (results["gutenberg_35060"]["status"], "too short" in results["gutenberg_35060"]["error"]),
          ("error", True))
    check("network error reported", (results["gutenberg_11938"]["status"], "network down" in
                                     results["gutenberg_11938"]["error"]), ("error", True))
    check("no half-written files", sorted(p.name for p in LIT_DIR.iterdir()),
          ["gutenberg_2388.txt", "gutenberg_53506.txt"])
    check("saved body only", "Licence text" in (LIT_DIR / "gutenberg_2388.txt").read_text(encoding="utf-8"), False)
    again = texts.download_texts(["gutenberg_2388"], fetch=fake_fetch)
    check("present text skipped", again[0]["status"], "skipped")
    progress = []
    forced = texts.download_texts(["gutenberg_2388"], fetch=fake_fetch, force=True, on_progress=progress.append)
    check("forced download and progress", (forced[0]["status"], len(progress)), ("ok", 1))
    raises("unknown text id", texts.download_texts, ["gutenberg_1"], fetch=fake_fetch)
    status = {r["id"]: r["present"] for r in texts.text_status()}
    check("status", (status["gutenberg_2388"], status["gutenberg_7164"]), (True, False))

    # ---------------- search ----------------
    hits = texts.search_texts("fruit of right deeds")
    check("search finds the verse", hits[0]["citation"], "Bhagavad Gita (Arnold) · Chapter II · ¶1")
    check("score given", hits[0]["score"] > 0, True)
    check("work filter", [h["work"] for h in texts.search_texts("forest", work="bhagavad_gita")], [])
    check("source filter", {h["source"] for h in texts.search_texts("fiddle forest", sources=["gutenberg_53506"])},
          {"gutenberg_53506"})
    check("no texts for a work", texts.search_texts("love", work="godaan"), [])
    raises("empty query", texts.search_texts, "  ")
    raises("long query", texts.search_texts, "x" * 1001)
    raises("bad own id", texts.add_own_text, "Bad Id!", "text")
    raises("empty own text", texts.add_own_text, "tirukkural", "  ")
    texts.add_own_text("tirukkural", "கற்க கசடறக் கற்பவை கற்றபின்\nநிற்க அதற்குத் தக.")
    check("own copy searchable", [h["citation"] for h in texts.search_texts("கற்க", work="tirukkural")],
          ["Your copy · ¶1"])
    view = lit.card_view(lit.find_work("tirukkural"))
    check("card shows own copy", [t["id"] for t in view["free_texts"]], ["own_tirukkural"])
    check("card view fields", (view["language_label"].endswith("Tamil"), view["copyright"]["status"]),
          (True, "public_domain"))

    # ---------------- quiz ----------------
    round_one = lit.quiz(seed=7, count=5)
    check("quiz size", len(round_one), 5)
    check("answers among options", all(q["answer"] in q["options"] and len(set(q["options"])) == 4 for q in round_one),
          True)
    check("quiz repeatable with a seed", lit.quiz(seed=7, count=5), round_one)
    check("language quiz asks for authors", all(q["question"].startswith("Who wrote") for q in lit.quiz("hindi", 4, 1)),
          True)
    check("only verified works in quizzes", all(lit.find_work(q["work"])["verified"] for q in lit.quiz(count=20, seed=3)),
          True)

    # ---------------- Ask the Rishi ----------------
    gita = lit.find_work("gita")
    messages = lit.ask_messages(gita, "What is karma yoga?", hits[:1])
    check("grounded request", ("<<<REFERENCE>>>" in messages[1]["content"], "[1] Bhagavad Gita (Arnold)" in
                               messages[1]["content"], "Bhagavad Gita" in messages[1]["content"],
                               "ONLY" in messages[0]["content"]), (True, True, True, True))
    check("unverified warning", "UNVERIFIED" in lit.ask_messages(lit.find_work("daokha"), "Who wrote it?")[1]["content"],
          True)
    raises("empty question", lit.ask_messages, gita, " ")
    raises("long question", lit.ask_messages, gita, "x" * 2001)
    raises("no AI", lit.ask_about_work, None, "gita", "why?")
    ai = FakeAI()
    answer = lit.ask_about_work(ai, "gita", "What is right action?")
    check("answer and citations", (answer["answer"].startswith("The Rishi"), answer["citations"][:1]),
          (True, ["Bhagavad Gita (Arnold) · Chapter II · ¶1"]))
    check("passages sent", "Let right deeds be thy motive" in ai.requests[-1][1]["content"], True)

    # ---------------- LITERATURE.md ----------------
    document = (Path(PROJECT_ROOT) / "LITERATURE.md").read_text(encoding="utf-8")
    year = int(re.search(r"Status column as of (\d{4})", document).group(1))
    check("LITERATURE.md matches the catalogue", document == lit.catalogue_markdown(year), True)

    # ---------------- terminal commands and chat tools ----------------
    check("/books", "217 works" in a5.handle_command("/books") or "works in 22 languages" in a5.handle_command("/books"),
          True)
    check("/books tamil", "Tirukkural" in a5.handle_command("/books tamil"), True)
    check("/books search", "Pinjar" in a5.handle_command("/books search partition"), True)
    check("/books texts", "gutenberg_2388" in a5.handle_command("/books texts"), True)
    check("/books passages", "Chapter II" in a5.handle_command("/books passages right deeds motive"), True)
    check("/books quiz", "Answers:" in a5.handle_command("/books quiz hindi"), True)
    check("/book", "Shivaji Sawant" in a5.handle_command("/book Mrityunjay marathi"), True)
    check("/book unverified", "Unverified" in a5.handle_command("/book daokha"), True)
    raises("/book unknown", a5.handle_command, "/book zzzz qqqq")
    raises("/books unknown language", a5.handle_command, "/books klingon")
    out = a5.ask_book_command(FakeAI("Karma yoga is acting without attachment [1]."),
                              "/ask-book Bhagavad Gita :: what is karma yoga?")
    check("/ask-book", ("Karma yoga" in out, "Sources:" in out, "Chapter" in out), (True, True, True))
    raises("/ask-book usage", a5.ask_book_command, FakeAI(), "/ask-book gita why", errors=(a5.CommandError,))
    check("/ask-book is an AI command", "/ask-book" in a5.AI_COMMANDS, True)
    _, card = a5.run_tool("literature_card", {"title": "Chemmeen"})
    check("tool literature_card", (card["author"], "Protected" in card["copyright"]),
          ("Thakazhi Sivasankara Pillai", True))
    _, found = a5.run_tool("search_literature", {"query": "right deeds motive"})
    check("tool search_literature", (len(found["passages"]) >= 1, found["passages"][0]["citation"].startswith("Bhagavad")),
          (True, True))
    check("tool line", "1 work(s)" in a5.describe_tool_use("search_literature", {}, {"works": [1], "passages": []})
          or "work(s)" in a5.describe_tool_use("search_literature", {}, {"works": [1], "passages": []}), True)
    check("literature questions pick the language tools",
          bool(a5.TOOL_GROUP_PATTERNS["languages"].search("who wrote Godaan?")), True)

    # ---------------- web: Anuvāda → Literature, Admin → Literature ----------------
    from streamlit.testing.v1 import AppTest
    from toolbox import auth, database
    at = AppTest.from_file(APP_FILE, default_timeout=120)
    at.session_state["_test_chain"] = make_chain(FakeAI("The Song Celestial teaches duty [1]."))
    at.session_state["user"] = auth.public_user(database.create_user("reader@example.com", is_verified=True))
    at.run()
    at.switch_page("app_pages/translate.py").run()
    check("page runs", [e.value for e in at.exception], [])
    check("literature tab", any(t.label == "📚 Literature" for t in at.tabs), True)
    at.selectbox(key="lit_lang").set_value("sanskrit").run()
    at.selectbox(key="lit_work").set_value("bhagavad_gita").run()
    page = "\n".join(str(getattr(e, "value", "") or getattr(e, "body", "")) for e in at.html)
    check("card shown", ("Bhagavad Gita" in page, "भगवद्गीता" in page, "Public domain" in page), (True, True, True))
    at.text_input(key="lit_query").set_value("right deeds").run()
    page = "\n".join(str(getattr(e, "value", "") or getattr(e, "body", "")) for e in at.html)
    check("free-text search on the page", "Chapter II" in page, True)
    at.text_input(key="lit_question").set_value("What does the Gita teach about duty?").run()
    at.button(key="lit_ask").click().run()
    check("Rishi answer on the page", at.session_state["lit_answer"]["answer"], "The Song Celestial teaches duty [1].")
    check("quiz shown", len([r for r in at.radio if r.key and r.key.startswith("lit_quiz_")]), 5)
    check("no errors on the page", [e.value for e in at.exception], [])
    chat = AppTest.from_file(APP_FILE, default_timeout=120)
    chat.session_state["_test_chain"] = make_chain(FakeAI("The Gita teaches duty."))
    chat.session_state["user"] = auth.public_user(database.create_user("chat-reader@example.com", is_verified=True))
    chat.run()
    chat.chat_input[0].set_value("/books download all").run()
    check("visitors cannot download on the server", "needs an admin account" in
          chat.session_state["messages"][-1]["content"], True)
    chat.chat_input[0].set_value("/ask-book gita :: what is duty?").run()
    check("/ask-book in the web chat", "The Gita teaches duty." in chat.session_state["messages"][-1]["content"], True)
    check("chat has no errors", [e.value for e in chat.exception], [])
    admin_app = AppTest.from_file(APP_FILE, default_timeout=120)
    admin_app.session_state["_test_chain"] = make_chain(FakeAI())
    admin_app.session_state["user"] = auth.public_user(database.create_user("lit-admin@example.com", role="admin",
                                                                            is_verified=True))
    admin_app.run()
    admin_app.switch_page("app_pages/admin.py").run()
    check("admin literature tab", any(t.label == "Literature" for t in admin_app.tabs), True)
    table = next((df for df in admin_app.dataframe if "downloaded" in df.value.columns), None)
    check("admin text table (free texts + own copies)", table is not None and len(table.value) == len(texts.SOURCES) + 1,
          True)
    check("admin page has no errors", [e.value for e in admin_app.exception], [])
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
