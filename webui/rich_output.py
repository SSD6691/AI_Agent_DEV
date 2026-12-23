"""
webui/rich_output.py

Draws answers beautifully on every page: formulas with KaTeX (Streamlit's built-in LaTeX), a highlighted final
answer, numbered steps, tables and the remaining details. The LaTeX itself is made by toolbox/math_latex.py
(no code is ever run to read a formula).

What happens in this file:
  - show_answer(value, title, caption, key) draws a calculator's answer: the final answer in a highlighted box
    (st.latex), the other values as "**Name:** $formula$" lines, the steps as a numbered list whose maths is
    drawn, tables with st.dataframe, and anything else in an "All the details" expander.
  - markdown(text) / caption(text) draw text that may contain maths (AI answers, notes): LaTeX kept, AI-style
    LaTeX repaired, plain formulas drawn, prices escaped.
  - css() gives the styles for the answer box (added once per page).
Every function catches its own errors: a drawing problem shows the plain value, never a broken page.
"""

import streamlit as st

from toolbox import math_latex


def css():
    """
    The styles for answers: the final-answer box, the step list and the item lines.

    Inputs:
        None.

    Returns:
        str: "<style>...</style>".
    """
    return """<style>
[class*="st-key-answer_final_"] {background: linear-gradient(135deg, rgba(99,102,241,.10), rgba(16,185,129,.10));
  border: 1px solid rgba(99,102,241,.35); border-radius: 14px; padding: .6rem 1rem;}
[class*="st-key-answer_final_"] .katex-display {margin: .35rem 0; font-size: 1.25em;}
[class*="st-key-answer_steps_"] ol {margin-bottom: 0;}
[class*="st-key-answer_steps_"] li {margin: .25rem 0;}
</style>"""


def markdown(text):
    """
    Draw text that may contain maths.

    Inputs:
        text (str): Any text (AI answer, note, step).

    Returns:
        None.
    """
    st.markdown(math_latex.step_markdown(text))


def caption(text, prefix=""):
    """
    Draw a caption that may contain maths.

    Inputs:
        text (str):   The caption.
        prefix (str): Shown before it (an icon such as "ℹ️ "), not converted.

    Returns:
        None.
    """
    st.caption(prefix + math_latex.step_markdown(text))


def _item_line(item):
    """
    One value as a Markdown line: "**Name:** $formula$" or "**Name:** text".

    Inputs:
        item (dict): {"label", "latex", "text"}.

    Returns:
        str: Markdown.
    """
    label = math_latex.md_escape(item["label"])
    if item.get("latex"):
        return f"**{label}:** ${item['latex']}$"
    return f"**{label}:** {math_latex.md_escape(item['text'])}"


def show_answer(value, title="", caption_text="", key="answer"):
    """
    Draw a calculator's answer.

    Inputs:
        value (any):        The answer (a dict of named values, a number, a string ...).
        title (str):        A heading for the card ("" = none).
        caption_text (str): A line under the card (e.g. "Worked out by the toolbox in 0.01 s · no AI used").
        key (str):          A unique key for this answer on the page.

    Returns:
        dict: The parts that were drawn (math_latex.answer_parts()).
    """
    parts = math_latex.answer_parts(value)
    with st.container(border=True):
        try:
            if title:
                st.markdown(f"##### {math_latex.md_escape(title)}")
            final = parts["final"]
            if final:
                with st.container(key=f"answer_final_{key}"):
                    st.caption(math_latex.md_escape(final["label"]))
                    if final.get("latex"):
                        st.latex(final["latex"])
                    else:
                        st.markdown(f"**{math_latex.md_escape(final['text'])}**")
            if parts["items"]:
                st.markdown("  \n".join(_item_line(item) for item in parts["items"]))
            if parts["steps"]:
                with st.container(key=f"answer_steps_{key}"):
                    st.markdown("**Steps**")
                    st.markdown("\n".join(f"{number}. {step}" for number, step in enumerate(parts["steps"], 1)))
            for table in parts["tables"]:
                st.markdown(f"**{math_latex.md_escape(table['label'])}**")
                st.dataframe(table["rows"], hide_index=True, alt=f"{table['label']} table")
        except Exception as error:                     # draw the plain value rather than nothing
            st.warning(f"The answer could not be drawn nicely ({type(error).__name__}); here it is as data.")
            parts["details"] = value
        if parts["details"] is not None:
            with st.expander("All the details", icon=":material/data_object:", expanded=parts["final"] is None):
                try:
                    st.json(parts["details"], expanded=2)
                except Exception:                      # values JSON cannot show
                    st.code(str(parts["details"])[:5000], language=None)
        if caption_text:
            st.caption(caption_text)
    return parts
