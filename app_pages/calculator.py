"""
app_pages/calculator.py

The 🧮 Calculator page of the web app (signed-in users): every calculator of the toolbox - mathematics,
physics, chemistry and computer science, primary school to PhD - on one page, worked out by the toolbox's
own code (no AI, no tokens used).

What the page shows:
    Subject  - Mathematics, Physics, Chemistry or Computer science (with the number of calculators).
    Finding  - "Search" (plain words such as "compound interest" or "half life") or "Browse" (stage ->
               topic -> calculator, in roadmap order).
    The card - what the calculator does, its inputs and its example; the full description in an expander.
    The form - one field per input, built automatically from the calculator (toolbox/calculator_forms.py) and
               filled with its example, so "Calculate" works at once. Numbers, lists, matrices, True/False and
               simple arithmetic are read safely; formulas stay text.
    Result   - the headline values, the steps (when the calculator gives them), the rest as data, and the
               time it took. The last 10 results of this visit are listed.

How it works:
    - The calculation runs in a worker thread with a time limit (toolbox/calculator_forms.run), so a slow
      calculation cannot freeze the page; errors are shown as messages, never as a broken page.
    - The page look follows the visitor's role and text size like the chat (webui/session.apply_look); the
      left panel (persona, files, AI model, settings) is drawn by app.py on every page.

This file is run by st.navigation (app.py) as a page script; it calls render() at the end.
"""

import datetime

import streamlit as st

from toolbox import ToolboxError, calculator_forms as forms
from toolbox.subjects import STAGE_NAMES, SUBJECTS
from webui import session

HISTORY_SIZE = 10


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
    Show one result: the headline values, the steps and the remaining data.

    Inputs:
        entry (dict): {"name", "result", "seconds", "inputs"} from calculator_forms.run().

    Returns:
        None.
    """
    view = forms.result_view(entry["result"])
    with st.container(border=True):
        st.markdown(f"##### Result · {entry['name'].replace('_', ' ')}")
        if view["headline"]:
            # st.dataframe, not st.table: table cells read Markdown, and "2*3*4" would turn into italics
            st.dataframe([{"name": name, "value": value} for name, value in view["headline"]], hide_index=True,
                         key=f"calc_headline_{entry['name']}", alt=f"Results of {entry['name'].replace('_', ' ')}")
        if view["steps"]:
            st.markdown("**Steps**")
            st.markdown("\n".join(f"{n}. {step}" for n, step in enumerate(view["steps"], 1)))
        if view["details"] is not None:
            with st.expander("All the details", icon=":material/data_object:", expanded=not view["headline"]):
                st.json(view["details"], expanded=2)
        st.caption(f"Worked out by the toolbox in {entry['seconds']} s · no AI used")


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
        try:
            with st.spinner("Working it out…"):
                outcome = forms.run(name, texts)
            ss.calc_result = {"name": name, **outcome}
            ss.calc_history.insert(0, {"time": datetime.datetime.now().strftime("%H:%M"), "name": name,
                                       "answer": str(outcome["result"])[:160]})
            del ss.calc_history[HISTORY_SIZE:]
        except ToolboxError as error:
            ss.calc_result = None
            st.error(str(error), icon=":material/error:")
        except Exception as error:                     # a calculator problem must not break the page
            ss.calc_result = None
            st.error(f"The calculation failed: {type(error).__name__}: {str(error)[:200]}")


def render():
    """
    Draw the Calculator page.

    Inputs:
        None.

    Returns:
        None.
    """
    ss = st.session_state
    session.apply_look()
    if not session.refresh_user():
        st.stop()
    ss.setdefault("calc_history", [])
    st.title("Calculator", anchor=False)
    st.caption("Mathematics, physics, chemistry and computer science, primary school to PhD. Every answer is "
               "worked out by the toolbox's own code: no AI, no tokens.")
    problems = {k: v for k, v in forms.load_subjects().items() if v}
    for subject, problem in problems.items():
        st.warning(f"{SUBJECTS.get(subject, {}).get('name', subject)} could not be loaded: {problem}")
    try:
        subject = st.segmented_control("Subject", list(forms.SUBJECT_PACKAGES), key="calc_subject",
                                       default="math", required=True, format_func=subject_label)
        name = choose_calculator(subject)
        if name:
            show_card(forms.describe(name))
            calculator_form(name)
            if ss.get("calc_result") and ss.calc_result["name"] == name:
                show_result(ss.calc_result)
    except ToolboxError as error:
        st.error(str(error))
    except Exception as error:                         # one broken calculator must not take the page down
        st.error(f"This part could not be shown: {type(error).__name__}: {error}")
    if ss.calc_history:
        with st.expander(f"Recent results ({len(ss.calc_history)})", icon=":material/history:"):
            for item in ss.calc_history:
                st.markdown(f"**{item['time']}** · {item['name'].replace('_', ' ')}")
                st.caption(item["answer"])


render()
