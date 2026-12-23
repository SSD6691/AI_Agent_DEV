"""
app_pages/world_clock.py

The 🕰️ World clock page of the web app (signed-in users): the time now in chosen cities and a time converter
between time zones, worked out by toolbox/world_clock.py (no AI, no internet).

What the page shows:
    Look      - the "interstellar" theme (toolbox/page_themes.py): deep space, a drifting starfield with
                time-dilation formulas, a black-hole emblem and orbit rings around the clock cards.
    Clocks    - a card per city (time, day, date, UTC offset, time-zone abbreviation, summer time), from
                west to east; cities are chosen from the major cities, and any other city or IANA time zone
                (for example "Asia/Kathmandu") can be added. The cards refresh every 30 seconds.
    Converter - a time (and optional date) in one place shown in another, with "next day" / "previous day".

How it works:
    - toolbox/world_clock.py resolves cities and zones with the standard zoneinfo database; unknown names
      are reported as messages, never as a broken page.
    - The clock cards are a fragment that reruns on its own every 30 seconds, so the rest of the page stays still.
    - The left panel is drawn by app.py on every page; the look follows the visitor's role and text size.

This file is run by st.navigation (app.py) as a page script; it calls render() at the end.
"""

import html

import streamlit as st

from toolbox import ToolboxError, world_clock
from toolbox import page_themes
from webui import history, session

DEFAULT_CITIES = ["Mumbai", "London", "New York", "Tokyo", "Sydney", "Dubai"]
PER_ROW = 3


@st.fragment(run_every="30s")
def clocks(zones):
    """
    The clock cards (rerun every 30 seconds on their own).

    Inputs:
        zones (list[str]): Cities or time-zone names.

    Returns:
        None.
    """
    if not zones:
        st.caption("Choose at least one city.")
        return
    try:
        times = world_clock.get_world_times(list(zones))
    except ToolboxError as error:
        st.error(str(error), icon=":material/error:")
        return
    for start in range(0, len(times), PER_ROW):
        columns = st.columns(PER_ROW)
        for offset, (column, item) in enumerate(zip(columns, times[start:start + PER_ROW])):
            with column.container(border=True, height="stretch", key=f"clock_card_{start + offset}"):
                st.markdown(f"**{html.escape(item['city'])}**")
                st.markdown(f"<div style='font-size:1.8rem;font-weight:600'>{html.escape(item['time_12h'])}</div>",
                            unsafe_allow_html=True)
                summer = " · summer time" if item.get("is_dst") else ""
                st.caption(f"{item['day']}, {item['date']} · UTC{item['utc_offset']} {item['abbreviation']}{summer}")


def converter():
    """
    Convert a time from one place to another.

    Inputs:
        None.

    Returns:
        None.
    """
    places = list(world_clock.MAJOR_TIMEZONES)
    with st.form("clock_convert_form", border=True):
        st.markdown("##### Convert a time")
        left, right = st.columns(2)
        moment = left.text_input("Time", value="09:00", key="clock_time", help="24-hour (14:30) or 12-hour (2:30 PM).")
        day = right.text_input("Date (optional)", key="clock_date", placeholder="YYYY-MM-DD, empty = today")
        left, right = st.columns(2)
        source = left.selectbox("From", places, index=places.index("Mumbai"), key="clock_from",
                                accept_new_options=True)
        target = right.selectbox("To", places, index=places.index("London"), key="clock_to",
                                 accept_new_options=True)
        submitted = st.form_submit_button("Convert", type="primary", icon=":material/schedule:")
    if not submitted:
        return
    started = history.timer()
    question = f"{moment.strip()} {day.strip()} in {source} -> {target}".replace("  ", " ")
    try:
        result = world_clock.convert_time(moment.strip(), source, target, date=day.strip() or None)
        start, end = result["from"], result["to"]
        answer = (f"{start['time_12h']} {start['day']} in {start['city']} = **{end['time_12h']} {end['day']}** "
                  f"in {end['city']} ({result['day_change']})")
        history.record("clock", question, answer.replace("**", ""), started=started)
        st.success(answer)
    except ToolboxError as error:
        history.record("clock", question, str(error), started=started, ok=False)
        st.error(str(error), icon=":material/error:")


def render():
    """
    Draw the World clock page.

    Inputs:
        None.

    Returns:
        None.
    """
    themed = session.apply_tool_theme("interstellar")       # toolbox/page_themes.py
    if not session.refresh_user():
        st.stop()
    st.title("World clock", anchor=False)
    if themed:
        st.html(page_themes.banner_html("interstellar"))
    st.caption("The time now around the world, and a converter between time zones.")
    try:
        cities = list(world_clock.MAJOR_TIMEZONES)
        chosen = st.multiselect("Cities", cities, default=DEFAULT_CITIES, key="clock_cities", accept_new_options=True,
                                placeholder="Choose cities, or type any city or time zone (e.g. Asia/Kathmandu)")
        clocks(tuple(chosen))
        converter()
    except Exception as error:                         # a clock problem must not break the page
        st.error(f"The clock could not be shown: {type(error).__name__}: {str(error)[:200]}")


render()
