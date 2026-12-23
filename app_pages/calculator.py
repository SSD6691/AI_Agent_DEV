"""
app_pages/calculator.py

The 🧮 Calculator page of the web app (signed-in users): questions in mathematics, physics, chemistry and
computer science answered with steps, and every calculator of the toolbox (primary school to PhD).

"❓ Ask questions" (toolbox/question_solver.py) - the main part of the page:
    Subject  - Automatic (each question's subject is worked out; a set may mix subjects) or one or more of
               Mathematics, Physics, Chemistry, Computer science.
    Input    - type or paste one or many questions (numbered, one per line or separated by blank lines), or
               upload a file of any type the document reader supports (Word, PDF, Excel - one question per row -,
               PowerPoint, text, pictures with OCR ...; toolbox/page_files.py), or read them from a database table
               (PostgreSQL, MySQL, SQL Server, Oracle, Snowflake, SQLite; read-only - webui/db_input.py).
    Answers  - one card per question, in order, each shown as soon as it is ready (all questions are worked on
               at the same time): the toolbox's calculators answer first (📏, no AI, no tokens) and only a
               question they cannot answer goes to the AI - the local Ollama model first (45 s), then OpenAI.
               Answers are drawn with LaTeX (webui/rich_output.py); each card says who answered, how long it took
               and the tokens used. Every answer is saved (database page_results). Download: one PDF.
    Safety   - the chemistry safety guardrail is checked before anything else.
    Look     - one subject (chosen, or all answers in one subject) gives the page that subject's own look
               (toolbox/page_themes.py, original designs that borrow a mood only): Mathematics a chalkboard with
               handwritten equations, Physics deep cosmic blue with stars and formulas, Chemistry desert sand and
               lab green with element tiles, Computer science dark cracked glass with code; several subjects (or
               none yet) keep the visitor's look with a faint mixed formula watermark.

"🧮 Browse all 1,070 calculators" - a collapsed section at the bottom, for picking one calculator by hand:
    Subject  - Mathematics, Physics, Chemistry or Computer science (with the number of calculators).
    Finding  - "Search" (plain words such as "compound interest" or "half life") or "Browse" (stage ->
               topic -> calculator, in roadmap order).
    The card - what the calculator does, its inputs and its example; the full description in an expander.
    The form - one field per input, built automatically from the calculator (toolbox/calculator_forms.py) and
               filled with its example, so "Calculate" works at once. Numbers, lists, matrices, True/False and
               simple arithmetic are read safely; formulas stay text.
    Result   - drawn with LaTeX (webui/rich_output.py + toolbox/math_latex.py): the final answer in a highlighted
               box, the other values as formulas (expressions, matrices, chemical equations, numbers), the steps
               with their maths drawn, tables, the rest as data, and the time it took. The last 10 results of
               this visit are listed.

How it works:
    - The calculation runs in a worker thread with a time limit (toolbox/calculator_forms.run), so a slow
      calculation cannot freeze the page; errors are shown as messages, never as a broken page.
    - The page look follows the visitor's role and text size like the chat (webui/session.apply_look); the
      left panel (persona, files, AI model, settings) is drawn by app.py on every page.

This file is run by st.navigation (app.py) as a page script; it calls render() at the end.
"""

import datetime
import time

import streamlit as st

import assistant_5 as a5
from toolbox import ToolboxError, calculator_forms as forms, chat_export, math_latex, page_files, question_solver as qs
from toolbox.subjects import STAGE_NAMES, SUBJECTS
from toolbox import page_themes
from webui import db_input, history, rich_output, session

HISTORY_SIZE = 10
FILE_MAX_CHARS = 20000
ASK_SUBJECTS = {"auto": "✨ Automatic", "math": "➗ Mathematics", "physics": "⚛️ Physics", "chemistry": "⚗️ Chemistry",
                "cs": "💻 Computer science"}
LAYER_BADGES = {"rules": "📏 Toolbox (no AI)", "ollama": "🦙 Ollama", "openai": "🤖 OpenAI", "ai": "🤖 AI",
                "server": "🖥️ AI server", "safety": "🛡️ Safety", "error": "⚠️ Not answered"}
EXAMPLES = ("1. Solve 3x + 5 = 20\n"
            "2. Find the derivative of x^3 sin(x)\n"
            "3. A current of 2 A flows through a resistance of 6 ohm. Find the voltage.\n"
            "4. Balance Fe + O2 -> Fe2O3\n"
            "5. Convert 255 to binary\n"
            "6. Compound interest on a principal of 1000 at 5% for 3 years compounded quarterly")


def subject_label(key):
    """
    How a subject is shown in the subject switch: icon, name and number of calculators.

    Inputs:
        key (str): A subject key ("math", "physics", "chemistry", "cs").

    Returns:
        str: E.g. "➗ Mathematics (537)".
    """
    data = SUBJECTS.get(key, {"name": key, "icon": ""})
    return f"{data['icon']} {data['name']} ({forms.counts().get(key, 0)})"


def choose_calculator(subject):
    """
    Search or browse for one calculator of a subject.

    Inputs:
        subject (str): The subject key.

    Returns:
        str | None: The chosen operation name, or None when nothing matches.
    """
    ss = st.session_state
    mode = st.segmented_control("Find a calculator", ["browse", "search"], key="calc_mode", default="browse",
                                required=True, format_func={"browse": "Browse by stage", "search": "Search"}.get)
    if mode == "search":
        query = st.text_input("What do you want to work out?", key=f"calc_query_{subject}",
                              placeholder="e.g. compound interest · half life · ohm's law · big o")
        if not query.strip():
            st.caption("Type a few words; the best matches appear here.")
            return None
        names = forms.search(query, subject)
        if not names:
            st.info("No calculator matches these words. Try other words, or browse by stage.")
            return None
        return st.selectbox("Calculator", names, key=f"calc_pick_search_{subject}",
                            format_func=lambda n: f"{n.replace('_', ' ')} · {forms.describe(n)['topic']}")
    groups = forms.catalogue(subject)
    stages = list(groups)
    left, right = st.columns(2)
    stage = left.selectbox("Stage", stages, key=f"calc_stage_{subject}", format_func=lambda s:
                           f"{STAGE_NAMES.get(s, s)} ({sum(len(v) for v in groups[s].values())})")
    topics = list(groups[stage])
    topic = right.selectbox("Topic", topics, key=f"calc_topic_{subject}_{stage}",
                            format_func=lambda t: f"{t} ({len(groups[stage][t])})")
    names = groups[stage][topic]
    if ss.get(f"calc_pick_{subject}_{stage}_{topic}") not in names:
        ss.pop(f"calc_pick_{subject}_{stage}_{topic}", None)
    return st.selectbox("Calculator", names, key=f"calc_pick_{subject}_{stage}_{topic}",
                        format_func=lambda n: n.replace("_", " "))


def show_card(info):
    """
    What the chosen calculator does, its inputs and example, and its full description.

    Inputs:
        info (dict): calculator_forms.describe() result.

    Returns:
        None.
    """
    with st.container(border=True):
        st.markdown(f"#### {info['title']}")
        st.caption(f"{SUBJECTS.get(info['subject'], {}).get('name', info['subject'])} · "
                   f"{STAGE_NAMES.get(info['stage'], info['stage'])} · {info['topic']}")
        if info["summary"]:
            st.markdown(info["summary"])
        st.code(f"{info['name']}{info['inputs']}", language="python", wrap_lines=True)
        if info["example"]:
            st.caption(f"Example: `{info['example']}`")
        with st.expander("Full description", icon=":material/menu_book:"):
            st.text(info["documentation"] or "No description.")


def show_result(entry):
    """
    Show one result, drawn with LaTeX (webui/rich_output.py): the final answer in a highlighted box, the other
    values as formulas, the steps with their maths drawn, tables and the remaining data.

    Inputs:
        entry (dict): {"name", "result", "seconds", "inputs"} from calculator_forms.run().

    Returns:
        None.
    """
    st.html(rich_output.css())
    rich_output.show_answer(entry["result"], title=f"Result · {entry['name'].replace('_', ' ')}",
                            caption_text=f"Worked out by the toolbox in {entry['seconds']} s · no AI used",
                            key=f"calc_{entry['name']}")


def calculator_form(name):
    """
    The automatic form for one calculator and the Calculate button.

    Inputs:
        name (str): The operation name.

    Returns:
        None. A result is stored in st.session_state.calc_result and the history.
    """
    ss = st.session_state
    fields = forms.form_fields(name)
    with st.form(f"calc_form_{name}", border=True):
        st.markdown("##### Inputs")
        if not fields:
            st.caption("This calculator needs no inputs.")
        texts = {}
        for field in fields:
            label = field["label"] + ("" if field["required"] else " (optional)")
            multiline = len(field["text"]) > 60 or "\n" in field["text"]
            widget = st.text_area if multiline else st.text_input
            texts[field["name"]] = widget(label, value=field["text"], key=f"calc_in_{name}_{field['name']}",
                                          help=field["help"])
        submitted = st.form_submit_button("Calculate", type="primary", icon=":material/calculate:")
    if submitted:
        started = history.timer()
        question = f"{name}(" + ", ".join(f"{key}={value}" for key, value in texts.items()) + ")"
        try:
            with st.spinner("Working it out…"):
                outcome = forms.run(name, texts)
            history.record("calculator", question, str(outcome["result"])[:20000], started=started,
                           details={"calculator": name, "subject": forms.describe(name).get("subject")})
            ss.calc_result = {"name": name, **outcome}
            ss.calc_history.insert(0, {"time": datetime.datetime.now().strftime("%H:%M"), "name": name,
                                       "answer": str(outcome["result"])[:160]})
            del ss.calc_history[HISTORY_SIZE:]
        except ToolboxError as error:
            ss.calc_result = None
            history.record("calculator", question, str(error), started=started, ok=False, details={"calculator": name})
            st.error(str(error), icon=":material/error:")
        except Exception as error:                     # a calculator problem must not break the page
            ss.calc_result = None
            history.record("calculator", question, f"{type(error).__name__}: {error}", started=started, ok=False,
                           details={"calculator": name})
            st.error(f"The calculation failed: {type(error).__name__}: {str(error)[:200]}")


# ---------------------------------------------------------------------------
# Ask questions
# ---------------------------------------------------------------------------
def use_examples():
    """
    Fill the question box with a few example questions (a button callback).

    Inputs:
        None.

    Returns:
        None.
    """
    st.session_state.ask_text = EXAMPLES
    st.session_state.ask_mode = "type"


def chosen_subjects():
    """
    The subjects the visitor allowed (empty = automatic).

    Inputs:
        None (reads the "Subject" chips).

    Returns:
        list[str]: question_solver subject keys.
    """
    picked = st.session_state.get("ask_subjects") or ["auto"]
    return [] if "auto" in picked else [s for s in picked if s in qs.SUBJECT_NAMES]


def question_input():
    """
    The question box or the file upload.

    Inputs:
        None.

    Returns:
        tuple[str, str | None]: (the text, the document kind - "spreadsheet" for Excel / CSV - or None).
    """
    ss = st.session_state
    mode = st.segmented_control("Questions", ["type", "file", "db"], key="ask_mode", default="type", required=True,
                                format_func={"type": "✍️ Type or paste", "file": "📄 Upload a file",
                                             "db": "🗄️ From a database"}.get,
                                label_visibility="collapsed")
    if mode == "db":                                   # one question per row of a table (read-only)
        found = db_input.database_box("ask", "questions")
        return (found["text"], found["kind"]) if found else ("", None)
    if mode == "type":
        st.text_area("Question(s)", key="ask_text", height=170, max_chars=FILE_MAX_CHARS,
                     placeholder="One or many questions, e.g.\n1. Solve 3x + 5 = 20\n2. Molar mass of H2SO4\n"
                                 "3. A 5 kg ball moves at 3 m/s. What is its kinetic energy?")
        st.button("Try example questions", icon=":material/lightbulb:", key="ask_examples", on_click=use_examples,
                  type="tertiary")
        return ss.get("ask_text") or "", None
    upload = st.file_uploader("File with questions", type=page_files.EXTENSIONS, key="ask_file",
                              help=f"Any document, spreadsheet (one question per row), presentation, text or picture "
                                   f"file, up to {page_files.MAX_FILE_BYTES // (1024 * 1024)} MB.")
    if upload is None:
        ss.ask_upload = None
        return "", None
    signature = f"{upload.name}|{upload.size}"
    if (ss.get("ask_upload") or {}).get("signature") != signature:
        try:
            info = page_files.read_upload(upload.name, upload.getvalue(), max_chars=FILE_MAX_CHARS, purpose="answered")
            ss.ask_upload = dict(info, signature=signature)
        except ToolboxError as error:
            ss.ask_upload = None
            st.error(str(error), icon=":material/error:")
            return "", None
    info = ss.ask_upload
    st.caption(f"📄 {info['name']} · {info['characters']:,} characters")
    with st.expander("Preview", icon=":material/visibility:"):
        st.text(info["text"][:3000] + ("…" if len(info["text"]) > 3000 else ""))
    return info["text"], info.get("kind")


def show_question_answer(answer):
    """
    One question's card: the question, who answered, the answer with LaTeX, and the time and tokens.

    Inputs:
        answer (dict): question_solver.solve_one() answer.

    Returns:
        None.
    """
    usage = answer.get("usage") or {}
    subject = qs.SUBJECT_NAMES.get(answer["subject"], answer["subject"])
    badge = LAYER_BADGES.get(answer["layer"], answer["layer"])
    with st.container(border=True):
        st.markdown(f"**Question {answer['number']}** · {subject} · {badge}")
        st.markdown("> " + math_latex.step_markdown(answer["question"]).replace("\n", "\n> "))
        if answer["layer"] == "rules":
            rich_output.show_answer(answer["result"], key=f"ask_{answer['number']}",
                                    caption_text=f"Worked out by the toolbox ({answer['operation']}) in "
                                                 f"{answer['seconds']} s · no AI used")
            if answer.get("note"):
                st.caption(f"ℹ️ {answer['note']}")
        elif answer["ok"]:
            rich_output.markdown(answer["text"])
            st.caption(f"{badge}{' · ' + answer['provider'] if answer.get('provider') else ''} · {answer['seconds']} s · "
                       f"{usage.get('input_tokens', 0):,} in / {usage.get('output_tokens', 0):,} out / "
                       f"{usage.get('total_tokens', 0):,} tokens")
        elif answer["layer"] == "safety":
            st.warning(answer["text"], icon=":material/shield:")
        else:
            st.error(answer["text"], icon=":material/error:")


def save_answer(answer):
    """
    Save one answer in the visitor's history (database page_results).

    Inputs:
        answer (dict): question_solver.solve_one() answer.

    Returns:
        None.
    """
    layer = "rules" if answer["layer"] in ("rules", "safety") else answer["layer"]
    history.record("calculator", answer["question"], qs.answer_text(answer), layer=layer,
                   started=time.perf_counter() - float(answer.get("seconds") or 0), usage=answer.get("usage"),
                   ok=bool(answer["ok"] or answer["layer"] == "safety"), item=answer["number"],
                   details={"subject": answer["subject"], "operation": answer.get("operation"), "mode": "question"})


def answers_pdf(answers):
    """
    All answers as one PDF.

    Inputs:
        answers (list[dict]): question_solver answers.

    Returns:
        bytes: The PDF.
    """
    messages = []
    for answer in answers:
        messages.append({"who": "user", "text": f"Question {answer['number']}: {answer['question']}", "time": "",
                         "qr": [], "secret": False})
        badge = LAYER_BADGES.get(answer["layer"], answer["layer"])
        messages.append({"who": "assistant", "text": f"{badge}\n{qs.answer_text(answer)}", "time": "", "qr": [],
                         "secret": False})
    chat = chat_export.make_chat(messages, "Calculator – answers", st.session_state.get("role", ""),
                                 session.current_look())
    return chat_export.export(chat, "pdf")[0]


def solve(questions):
    """
    Answer the questions (all at the same time) and show each card as soon as it is ready, in order.

    Inputs:
        questions (list[str]): The questions.

    Returns:
        list[dict]: The answers.
    """
    ss = st.session_state
    chain = ss.get("chain")
    answers = []
    progress = st.progress(0.0, text=f"Working on {len(questions)} question(s)…")
    with a5.use_state(ss.engine):
        recorder = a5.STATE.get("recorder")
        if recorder is not None and chain is not None:
            a5.set_chain_context(chain, recorder.chain_context("calculator"))
        try:
            for answer in qs.solve_stream(questions, allowed=chosen_subjects(), chain=chain):
                answers.append(answer)
                show_question_answer(answer)
                save_answer(answer)
                progress.progress(len(answers) / len(questions),
                                  text=f"{len(answers)} of {len(questions)} answered")
        finally:
            if recorder is not None and chain is not None:
                a5.set_chain_context(chain, recorder.chain_context("chat"))
    progress.empty()
    return answers


def ask_tab():
    """
    The "Ask questions" tab: subjects, the questions (typed or uploaded), Solve, the answers and the PDF.

    Inputs:
        None.

    Returns:
        None.
    """
    ss = st.session_state
    st.pills("Subject", list(ASK_SUBJECTS), selection_mode="multi", default=["auto"], key="ask_subjects",
             format_func=ASK_SUBJECTS.get,
             help="Automatic works out the subject of each question (a set may mix subjects).")
    text, kind = question_input()
    questions = qs.split_questions(text, kind)
    left, right = st.columns([2, 1], vertical_alignment="center")
    clicked = left.button(f"Solve {len(questions)} question(s)" if len(questions) > 1 else "Solve", type="primary",
                          icon=":material/function:", key="ask_solve", disabled=not questions, width="stretch")
    right.caption("📏 the toolbox first · 🦙 Ollama · 🤖 OpenAI")
    st.html(rich_output.css())
    if clicked:
        ss.ask_answers = solve(questions)
    elif ss.get("ask_answers"):
        for answer in ss.ask_answers:
            show_question_answer(answer)
    if ss.get("ask_answers"):
        answers = ss.ask_answers
        free = sum(1 for a in answers if a["layer"] in ("rules", "safety"))
        st.caption(f"{len(answers)} answer(s) · {free} by the toolbox without AI · "
                   f"{sum((a.get('usage') or {}).get('total_tokens', 0) for a in answers):,} tokens")
        row = st.container(horizontal=True)
        row.download_button("Download the answers (PDF)", data=lambda: answers_pdf(answers),
                            file_name=f"calculator_answers_{datetime.datetime.now():%Y%m%d_%H%M}.pdf",
                            mime="application/pdf", icon=":material/picture_as_pdf:", key="ask_pdf")
        if row.button("Clear the answers", icon=":material/delete_sweep:", key="ask_clear"):
            ss.ask_answers = []
            st.rerun()


def calculators_tab():
    """
    The "Browse all 1,070 calculators" section: subject, search or browse, the form and the result.

    Inputs:
        None.

    Returns:
        None.
    """
    ss = st.session_state
    subject = st.segmented_control("Subject", list(forms.SUBJECT_PACKAGES), key="calc_subject",
                                   default="math", required=True, format_func=subject_label)
    name = choose_calculator(subject)
    if name:
        show_card(forms.describe(name))
        calculator_form(name)
        if ss.get("calc_result") and ss.calc_result["name"] == name:
            show_result(ss.calc_result)
    if ss.calc_history:
        with st.expander(f"Recent results ({len(ss.calc_history)})", icon=":material/history:"):
            for item in ss.calc_history:
                st.markdown(f"**{item['time']}** · {item['name'].replace('_', ' ')}")
                st.caption(item["answer"])


def watermark_subjects():
    """
    The subjects whose formulas form the page's watermark: the subjects chosen under "Ask questions", else the
    subjects of the last answers (a mixed set mixes them), else all four subjects.

    Inputs:
        None (reads the session).

    Returns:
        list[str]: Subject keys ("math", "physics", "chemistry", "cs").
    """
    ss = st.session_state
    chosen = chosen_subjects()
    if chosen:
        return chosen
    answered = []
    for answer in ss.get("ask_answers") or []:
        if answer.get("subject") in qs.SUBJECT_NAMES and answer["subject"] not in answered:
            answered.append(answer["subject"])
    return answered or list(qs.SUBJECT_NAMES)          # nothing chosen or answered yet: all four, mixed


def render():
    """
    Draw the Calculator page.

    Inputs:
        None.

    Returns:
        None.
    """
    ss = st.session_state
    look_key = session.apply_look()
    if not session.refresh_user():
        st.stop()
    ss.setdefault("calc_history", [])
    try:                                               # one subject: its own look; several: their formulas
        subjects = watermark_subjects()
        kind = page_themes.subject_kind(subjects)
        mode = ss.get("pref_look", "role")
        if kind and mode == "role":
            st.html(page_themes.theme_css(kind, font_size=ss.get("pref_font", "medium"), mode=mode))
        else:
            st.html(page_themes.calculator_css(subjects, look_key, mode))
    except Exception:                                  # a decoration must never break the page
        pass
    st.title("Calculator", anchor=False)
    st.caption("Mathematics, physics, chemistry and computer science, primary school to PhD. The toolbox's own "
               "calculators answer first; the AI only answers what they cannot.")
    problems = {k: v for k, v in forms.load_subjects().items() if v}
    for subject, problem in problems.items():
        st.warning(f"{SUBJECTS.get(subject, {}).get('name', subject)} could not be loaded: {problem}")
    try:
        ask_tab()
    except ToolboxError as error:
        st.error(str(error))
    except Exception as error:                         # one broken part must not take the page down
        st.error(f"This part could not be shown: {type(error).__name__}: {error}")
    with st.expander("🧮 Browse all 1,070 calculators (pick one and fill in its form)", expanded=False):
        try:
            calculators_tab()
        except ToolboxError as error:
            st.error(str(error))
        except Exception as error:                     # one broken part must not take the page down
            st.error(f"This part could not be shown: {type(error).__name__}: {error}")


render()
