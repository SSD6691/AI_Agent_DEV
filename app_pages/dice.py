"""
app_pages/dice.py

The 🎲 Roll dice page of the web app (signed-in users): rolls dice with the secure random generator of
toolbox/dice.py. No AI is used.

What the page shows:
    Look      - the "inception" theme (toolbox/page_themes.py): slate and gold, folding "dream levels" with
                probability formulas (Bayes, the binomial, the bell curve) behind the page and a spinning top.
    Dice      - quick choices d4, d6, d8, d10, d12, d20, d100 or any number of sides (2-1000), and how many
                dice (1-100).
    Roll      - each die (six-sided dice drawn as ⚀-⚅), the total, the lowest and the highest roll.
    Chances   - for two six-sided dice: the chance of the total just rolled (toolbox.dice.dice_probability).
    History   - the last 10 rolls of this visit.

How it works:
    - toolbox/dice.py checks the numbers and rolls; its errors are shown as messages.
    - The left panel is drawn by app.py on every page; the look follows the visitor's role and text size.

This file is run by st.navigation (app.py) as a page script; it calls render() at the end.
"""

import datetime

import streamlit as st

from toolbox import ToolboxError, dice
from toolbox import page_themes
from webui import history, session

FACES = "⚀⚁⚂⚃⚄⚅"
PRESETS = [4, 6, 8, 10, 12, 20, 100]
HISTORY_SIZE = 10


def faces(rolls, sides):
    """
    The rolls as text: die faces for six-sided dice, numbers otherwise.

    Inputs:
        rolls (list[int]): The rolled values.
        sides (int):       Sides on each die.

    Returns:
        str: E.g. "⚂ ⚅" or "17 · 3 · 20".
    """
    if sides == 6:
        return " ".join(FACES[value - 1] for value in rolls)
    return " · ".join(str(value) for value in rolls)


def roll(count, sides):
    """
    Roll the dice and remember the roll in this visit's history.

    Inputs:
        count (int): How many dice.
        sides (int): Sides on each die.

    Returns:
        dict: toolbox.dice.roll_dice() result.

    Raises:
        ToolboxError: For numbers outside the allowed ranges.
    """
    ss = st.session_state
    started = history.timer()
    result = dice.roll_dice(count, sides)
    history.record("dice", f"Roll {count}d{sides}", f"{faces(result['rolls'], result['sides'])} = {result['total']}",
                   started=started, details={"count": count, "sides": sides})
    ss.dice_last = result
    ss.dice_history.insert(0, {"time": datetime.datetime.now().strftime("%H:%M:%S"), **result})
    del ss.dice_history[HISTORY_SIZE:]
    return result


def show_roll(result):
    """
    Show a roll: the dice, the total, the lowest and highest, and (two six-sided dice) the chance.

    Inputs:
        result (dict): toolbox.dice.roll_dice() result.

    Returns:
        None.
    """
    with st.container(border=True):
        size = "3rem" if result["sides"] == 6 and result["count"] <= 10 else "1.4rem"
        st.markdown(f"<div style='font-size:{size};line-height:1.2'>{faces(result['rolls'], result['sides'])}</div>",
                    unsafe_allow_html=True)
        row = st.container(horizontal=True)
        row.metric("Total", result["total"], border=True)
        row.metric("Lowest", min(result["rolls"]), border=True)
        row.metric("Highest", max(result["rolls"]), border=True)
        if result["count"] == 2 and result["sides"] == 6:
            chance = dice.dice_probability(result["total"])
            st.caption(f"With two six-sided dice a total of {chance['total']} comes up {chance['ways']} ways out of "
                       f"36: {chance['fraction']} ({chance['percentage']}).")


def render():
    """
    Draw the Roll dice page.

    Inputs:
        None.

    Returns:
        None.
    """
    ss = st.session_state
    themed = session.apply_tool_theme("inception")       # toolbox/page_themes.py
    if not session.refresh_user():
        st.stop()
    ss.setdefault("dice_history", [])
    st.title("Roll dice", anchor=False)
    if themed:
        st.html(page_themes.banner_html("inception"))
    st.caption("Fair rolls from your computer's secure random generator.")
    try:
        left, right = st.columns(2, vertical_alignment="bottom")
        preset = left.pills("Die", PRESETS + ["other"], default=6, key="dice_preset",
                            format_func=lambda s: "other" if s == "other" else f"d{s}")
        if preset == "other" or preset is None:
            sides = right.number_input("Sides", 2, dice.MAX_SIDES, 6, key="dice_sides")
        else:
            sides = preset
            right.caption(f"{sides} sides")
        count = st.slider("How many dice", 1, 20, 2, key="dice_count",
                          help=f"Up to 20 here; the chat can roll up to {dice.MAX_DICE}.")
        if st.button("Roll", type="primary", icon=":material/casino:", key="dice_roll"):
            roll(int(count), int(sides))
        if ss.get("dice_last"):
            show_roll(ss.dice_last)
    except ToolboxError as error:
        st.error(str(error), icon=":material/error:")
    except Exception as error:                         # a dice problem must not break the page
        st.error(f"The dice could not be rolled: {type(error).__name__}: {str(error)[:200]}")
    if len(ss.dice_history) > 1:
        with st.expander(f"Earlier rolls ({len(ss.dice_history) - 1})", icon=":material/history:"):
            for item in ss.dice_history[1:]:
                st.caption(f"{item['time']} · {item['count']}d{item['sides']}: "
                           f"{faces(item['rolls'], item['sides'])} = {item['total']}")


render()
