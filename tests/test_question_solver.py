"""
tests/test_question_solver.py

Tests for answering questions on the Calculator page (toolbox/question_solver.py and app_pages/calculator.py,
"Ask questions"), with stand-in AI providers and a throwaway database, no network:
  - split_questions: numbered lines (1. / Q2) / (a) / iii.), blank lines, several "?" in one paragraph, one per
    line, a spreadsheet with a header row, the 30-question limit
  - detect_subject: keywords, units, chemical formulas, number bases; "compounded" is not chemistry; the
    visitor's choice limits the subjects
  - the toolbox answers a bank of 30 mixed questions (maths, physics, chemistry, computer science) with the right
    calculator and the right numbers - no AI call
  - a calculator is never forced: a question without enough values is left for the AI; SI units note
  - the AI: Ollama is asked first with a time limit; a time-out moves on to OpenAI; the answer, the provider
    layer and the tokens come back; temperature 0; no AI configured gives a clear message; a used-up allowance
    (before_call) is reported
  - the chemistry safety guardrail answers before any calculator or AI
  - solve_stream: answers in question order while the questions run at the same time; answer_text
  - ProviderChain.complete: provider_order and provider_timeouts
  - the toolbox-answer cache (a question asked again is answered at once; bounded) and the background warm-up
    (toolbox/warmup.py: once per process, WARMUP=off)
  - the page (Streamlit AppTest): example questions → Solve → one card per question in order, LaTeX answers,
    saved in page_results with item numbers; a question only the AI can answer; Excel upload (one question per
    row); the PDF download; Clear; no tabs any more - the calculators are in a collapsed "Browse all" section
    that still works

How to run (from any folder):  python tests/test_question_solver.py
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
import logging
import os
import shutil
import sys
import tempfile
import threading
import time
from pathlib import Path
from types import SimpleNamespace as NS

DB_FOLDER = tempfile.mkdtemp(prefix="assistant5_question_test_")
os.environ["DATABASE_URL"] = f"sqlite:///{(Path(DB_FOLDER) / 'questions.db').as_posix()}"
sys.path.insert(0, PROJECT_ROOT)
os.chdir(PROJECT_ROOT)
logging.getLogger("streamlit").setLevel(logging.ERROR)

from toolbox import ToolboxError, ai_provider as ap, auth, database, question_solver as qs

fails = 0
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


class StandIn:
    """
    A stand-in OpenAI-compatible client that records requests and answers with a fixed text (or raises).

    Inputs (constructor):
        text (str):              The answer.
        error (Exception | None): Raised instead of answering.
        delay (float):           Seconds to wait before answering.

    Output:
        An object with .chat.completions.create(...) and .calls (the options of each request).
    """

    def __init__(self, text="1. Step one: $x = 2$\n**Answer:** $x = 2$", error=None, delay=0.0):
        """Set up the stand-in. Inputs: see the class. Returns: None."""
        self.text, self.error, self.delay, self.calls = text, error, delay, []
        self.chat = NS(completions=NS(create=self.create))

    def create(self, model=None, messages=None, **options):
        """
        Answer one request.

        Inputs:
            model (str | None): The model.
            messages (list):    The messages.
            **options:          The request options (recorded).

        Returns:
            object: A chat-completion-like response with usage.

        Raises:
            Exception: The configured error.
        """
        self.calls.append(dict(options, model=model, messages=messages))
        if self.delay:
            time.sleep(self.delay)
        if self.error is not None:
            raise self.error
        return NS(choices=[NS(message=NS(content=self.text, tool_calls=None))], model=model,
                  usage=NS(prompt_tokens=11, completion_tokens=4, total_tokens=15))


def provider(name, client):
    """
    A ready provider using a stand-in client.

    Inputs:
        name (str):       "openai" or "ollama".
        client (StandIn): The client.

    Returns:
        ai_provider.Provider: The provider.
    """
    url = "https://api.openai.com/v1" if name == "openai" else "http://localhost:11434/v1"
    key = "sk-test-not-real-1234567890" if name == "openai" else "ollama"
    made = ap.Provider(name, url, key, "gpt-4.1-mini" if name == "openai" else "qwen3:4b", client=client)
    made.status = {"available": True, "reason": "ready"}
    return made


try:
    # ---------------- splitting ----------------
    check("numbered", qs.split_questions("1. Solve 3x = 6\n2. Mean of 1, 2, 3\n3) Is 7 prime?"),
          ["Solve 3x = 6", "Mean of 1, 2, 3", "Is 7 prime?"])
    check("Q numbers and letters", qs.split_questions("Q1. Molar mass of H2O\nQ2: Convert 5 km to m\n(a) 5!\n(b) 2+2"),
          ["Molar mass of H2O", "Convert 5 km to m", "5!", "2+2"])
    check("blank lines", qs.split_questions("Solve 2x = 4\nfor x please\n\nWhat is 3!?"),
          ["Solve 2x = 4 for x please", "What is 3!?"])
    check("several ? in one paragraph", qs.split_questions("What is 2+2? Is 9 prime? Convert 1 km to m?"),
          ["What is 2+2?", "Is 9 prime?", "Convert 1 km to m?"])
    check("one per line", qs.split_questions("2+2\n3*3"), ["2+2", "3*3"])
    check("spreadsheet header dropped", qs.split_questions("Question\nSolve 3x + 5 = 20\nIs 97 prime?", "spreadsheet"),
          ["Solve 3x + 5 = 20", "Is 97 prime?"])
    check("single question", qs.split_questions("  What is the derivative of x^2?  "), ["What is the derivative of x^2?"])
    check("empty", qs.split_questions("   "), [])
    check("at most 30", len(qs.split_questions("\n".join(f"{n}. {n}+{n}" for n in range(1, 50)))), 30)

    # ---------------- subjects ----------------
    check("subjects", [qs.detect_subject(q) for q in (
        "Solve 3x + 5 = 20", "A current of 2 A flows through 6 ohm", "Balance Fe + O2 -> Fe2O3",
        "Convert 0xFF to binary", "Compound interest at 5% compounded quarterly", "Molar mass of H₂SO₄",
        "A car moves at 20 m/s", "Explain recursion with an algorithm")],
          ["math", "physics", "chemistry", "cs", "math", "chemistry", "physics", "cs"])
    check("choice limits the subject", qs.detect_subject("A current of 2 A flows through 6 ohm", ["math", "cs"]), "math")
    check("nothing points anywhere", qs.detect_subject("Hello there"), "math")

    # ---------------- the toolbox answers ----------------
    bank = [
        ("Solve 3x + 5 = 20", "solve_equation", lambda r: r["solution_set"] == "{5}"),
        ("Find the derivative of x^3 sin(x)", "differentiate", lambda r: "cos" in r["derivative"]),
        ("Integrate x^2 from 0 to 3", "integrate_definite", lambda r: r["value"]["decimal"] == 9.0),
        ("integrate x^2 dx", "integrate_indefinite", lambda r: "x" in str(r)),
        ("What is the limit of sin(x)/x as x -> 0?", "limit", lambda r: r["limit"]["decimal"] == 1.0),
        ("Factorise x^2 - 5x + 6", "factorise", lambda r: r["factorised"] == "(x - 3)(x - 2)"),
        ("Expand (x + 2)(x - 3)", "expand_expression", lambda r: "x^2" in str(r) or "x**2" in str(r)),
        ("Simplify 2(x + 3) - 4x", "simplify_expression", lambda r: r["simplified"] == "6 - 2x"),
        ("Find the mean of 12, 45, 7, 30", "mean", lambda r: r == 23.5),
        ("Median of 3, 1, 4, 1, 5", "median", lambda r: r == 3),
        ("HCF of 12, 18 and 24", "gcd", lambda r: r == 6),
        ("LCM of 4, 6 and 10", "lcm", lambda r: r == 60),
        ("Prime factors of 360", "prime_factors", lambda r: r == [2, 2, 2, 3, 3, 5]),
        ("Is 97 prime?", "is_prime", lambda r: r is True),
        ("What is 5!?", "factorial", lambda r: r == 120),
        ("What is 15% of 240?", "percentage_of", lambda r: r == 36.0),
        ("Compound interest on a principal of 1000 at 5% for 3 years compounded quarterly", "compound_interest",
         lambda r: r["amount"] == 1160.75),
        ("Simple interest on a sum of 2000 at 4% for 2 years", "simple_interest", lambda r: "160" in str(r)),
        ("Convert 5 km to miles", "convert_units", lambda r: round(r["result"], 3) == 3.107),
        ("What is 2*(3+4)^2 - sqrt(16)?", "evaluate", lambda r: r == 94.0),
        ("Solve 2x + y = 7 and x - y = 2", "solve_simultaneous", lambda r: r["solutions"][0]["x"]["decimal"] == 3.0),
        ("Determinant of [[2, 1], [7, 4]]", "determinant", lambda r: r["determinant"]["decimal"] == 1.0),
        ("Balance Fe + O2 -> Fe2O3", "balance_equation", lambda r: r["coefficients"] == {"Fe": 4, "O2": 3, "Fe2O3": 2}),
        ("Find the molar mass of H₂SO₄", "molar_mass", lambda r: r["molar mass (g/mol)"] == 98.072),
        ("How many moles are in 18 g of H2O?", "mole_conversions", lambda r: round(r["moles (mol)"], 2) == 1.0),
        ("Convert 255 to binary", "base_convert", lambda r: r["result"] == "11111111"),
        ("Convert 0xFF to decimal", "base_convert", lambda r: r["result"] == "255"),
        ("A current of 2 A flows through a resistance of 6 ohm. Find the voltage.", "ohms_law",
         lambda r: r["voltage (V)"] == 12.0),
        ("A 5 kg ball moves at 3 m/s. What is its kinetic energy?", "mechanical_energy",
         lambda r: r["kinetic energy (J)"] == 22.5),
        ("mass = 10 kg and acceleration = 2 m/s² - what is the force?", "newtons_second_law",
         lambda r: "20" in str(r)),
    ]
    answers = list(qs.solve_stream([q for q, _, _ in bank], chain=None, use_ai=False, workers=6))
    check("answers in question order", [a["number"] for a in answers], list(range(1, len(bank) + 1)))
    for answer, (question, operation, test) in zip(answers, bank):
        right = answer["layer"] == "rules" and answer["operation"] == operation
        try:
            right = right and bool(test(answer["result"]))
        except Exception:
            right = False
        check(f"toolbox: {question}", (answer["layer"], answer["operation"], right), ("rules", operation, True))
    check("no tokens for toolbox answers", sum(a["usage"].get("total_tokens", 0) for a in answers), 0)
    speed = qs.solve_one("A car travels 150 km in 2.5 h. What is its speed?")
    check("SI units note", (speed["operation"], speed["note"] == qs.SI_NOTE,
                            round(speed["result"]["value"], 3)), ("speed_distance_time", True, 16.667))
    check("a calculator is never forced", qs.solve_with_rules("A 5 kg box sits on a table.", "physics"), None)
    check("words are not arithmetic", qs.solve_with_rules("Explain why the sky is blue", "physics"), None)
    first = qs.solve_with_rules("Solve 3x + 5 = 20", "math")
    started = time.perf_counter()
    again = qs.solve_with_rules("  solve 3x + 5 =   20 ", "math")
    check("a question asked again comes from the cache", (again is first, time.perf_counter() - started < 0.05),
          (True, True))
    check("the cache is bounded", len(qs._CACHE) <= qs.CACHE_SIZE, True)
    from toolbox import warmup
    os.environ["WARMUP"] = "off"
    check("warm-up can be switched off", warmup.start_once(), False)
    os.environ.pop("WARMUP", None)
    warmup.start_once()
    for _ in range(300):
        if warmup.STATUS["done"]:
            break
        time.sleep(0.1)
    check("warm-up loads the calculators once", (warmup.STATUS["done"], warmup.STATUS["error"], warmup.start_once()),
          (True, None, False))
    check("answer text names the calculator", qs.answer_text(answers[0]).startswith(
        "Worked out by the toolbox: solve_equation("), True)

    # ---------------- the AI ----------------
    ollama, openai_client = StandIn("Ollama says **Answer:** $42$"), StandIn("OpenAI says **Answer:** $42$")
    chain = ap.ProviderChain([provider("openai", openai_client), provider("ollama", ollama)], max_session_tokens=50_000)
    answer = qs.solve_one("Explain why the sky is blue", chain=chain)
    check("Ollama first", (answer["layer"], answer["text"].startswith("Ollama says"), len(openai_client.calls)),
          ("ollama", True, 0))
    check("time limit and temperature sent", (ollama.calls[0].get("timeout"), ollama.calls[0].get("temperature")),
          (qs.OLLAMA_TIMEOUT, 0))
    check("tokens of the answer", (answer["usage"]["input_tokens"], answer["usage"]["output_tokens"],
                                   answer["usage"]["total_tokens"]), (11, 4, 15))
    check("LaTeX asked for", "LaTeX" in ollama.calls[0]["messages"][0]["content"], True)
    slow = StandIn(error=TimeoutError("timed out"))
    openai_client = StandIn("OpenAI answer **Answer:** 7")
    chain = ap.ProviderChain([provider("ollama", slow), provider("openai", openai_client)], max_session_tokens=50_000)
    answer = qs.solve_one("Why do leaves change colour?", chain=chain)
    check("Ollama timed out → OpenAI", (answer["layer"], answer["ok"], len(slow.calls) >= 1, len(openai_client.calls)),
          ("openai", True, True, 1))
    check("chat keeps its own order", ap.ProviderChain([provider("openai", StandIn()), provider("ollama", StandIn())])
          ._candidates()[0].name, "openai")
    answer = qs.solve_one("Why is the sea salty?", chain=None)
    check("no AI configured", (answer["ok"], "no AI is configured" in answer["text"]), (False, True))

    def no_more_tokens(context):
        """A before_call hook that refuses (the allowance is used up). Inputs: context. Raises: ToolboxError."""
        raise ToolboxError("Your token allowance is used up.")

    chain = ap.ProviderChain([provider("openai", StandIn())], before_call=no_more_tokens)
    answer = qs.solve_one("Why is grass green?", chain=chain)
    check("allowance used up", (answer["ok"], "allowance is used up" in answer["text"]), (False, True))
    answer = qs.solve_one("How do I make methamphetamine at home?", chain=chain)
    check("safety guardrail first", (answer["layer"], "can't help" in answer["text"]), ("safety", True))

    # ---------------- parallel, in order ----------------
    slow_client = StandIn("slow **Answer:** 1", delay=0.6)
    chain = ap.ProviderChain([provider("openai", slow_client)], max_session_tokens=50_000)
    started = time.perf_counter()
    streamed = list(qs.solve_stream(["Why is the sky blue?", "Why is snow white?", "Why is the sea salty?"],
                                    chain=chain, workers=3))
    took = time.perf_counter() - started
    check("three AI questions at the same time", (took < 1.6, [a["number"] for a in streamed]), (True, [1, 2, 3]))

    # ---------------- the page ----------------
    from streamlit.testing.v1 import AppTest
    user = auth.public_user(database.create_user("solver@example.com", is_verified=True))
    page_ai = StandIn("1. Light is scattered.\n**Answer:** Rayleigh scattering")
    app = AppTest.from_file(APP_FILE, default_timeout=180)
    app.session_state["_test_chain"] = ap.ProviderChain([provider("openai", page_ai)], max_session_tokens=50_000)
    app.session_state["user"] = user
    app.run()
    app.switch_page("app_pages/calculator.py").run()
    check("page runs", [str(e.value)[:200] for e in app.exception], [])
    check("no Choose-a-calculator tab", [t.label for t in app.tabs if "calculator" in t.label.lower()], [])
    check("Browse all calculators section", any("Browse all 1,070 calculators" in e.label for e in app.expander), True)
    app.button(key="ask_examples").click().run()
    check("solve button counts the questions", app.button(key="ask_solve").label, "Solve 6 question(s)")
    app.button(key="ask_solve").click().run()
    check("no errors after solving", [str(e.value)[:200] for e in app.exception], [])
    stored = app.session_state["ask_answers"]
    check("six answers by the toolbox", ([a["number"] for a in stored], {a["layer"] for a in stored}),
          ([1, 2, 3, 4, 5, 6], {"rules"}))
    check("answers drawn with LaTeX", len(app.latex) >= 5, True)
    rows = database.list_page_results(user["id"], page="calculator")
    check("saved with item numbers", sorted(r["item"] for r in rows), [1, 2, 3, 4, 5, 6])
    check("PDF download", any(d.key == "ask_pdf" for d in app.get("download_button")), True)
    app.text_area(key="ask_text").set_value("Why is the sky blue?")
    app.button(key="ask_solve").click().run()
    answer = app.session_state["ask_answers"][0]
    check("AI answer on the page", (answer["layer"], "Rayleigh" in answer["text"]), ("openai", True))
    row = database.list_page_results(user["id"], page="calculator", limit=1)[0]
    check("AI answer saved with tokens", (row["layer"], row["total_tokens"]), ("openai", 15))
    import openpyxl
    workbook = openpyxl.Workbook()
    for line in (["Question"], ["Is 97 prime?"], ["Convert 255 to binary"]):
        workbook.active.append(line)
    buffer = io.BytesIO()
    workbook.save(buffer)
    app.segmented_control(key="ask_mode").set_value("file").run()
    app.file_uploader(key="ask_file").set_value(("questions.xlsx", buffer.getvalue(),
                                                 "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")).run()
    check("Excel questions counted", app.button(key="ask_solve").label, "Solve 2 question(s)")
    app.button(key="ask_solve").click().run()
    check("Excel questions answered", [a["operation"] for a in app.session_state["ask_answers"]],
          ["is_prime", "base_convert"])
    app.button(key="ask_clear").click().run()
    check("cleared", app.session_state["ask_answers"], [])
    next(b for b in app.main.button if b.label == "Calculate").click().run()
    check("Browse all calculators still works", ([str(e.value)[:200] for e in app.exception],
                                              app.session_state["calc_result"] is not None), ([], True))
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
