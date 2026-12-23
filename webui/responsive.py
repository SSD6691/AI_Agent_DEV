"""
webui/responsive.py

Makes every page of the web app comfortable on Android and iPhone phones (and small tablets) while laptops and
desktops keep the layout they have now. Only CSS is used (media queries), so the browser itself decides from the
screen width - nothing has to guess the device, and turning a phone sideways simply gives the wider layout.

What changes on a narrow screen (PHONE_WIDTH px or less):
  - less empty space around the page, smaller titles, and the headers (the hero card, ॥ अनुवाद ॥, the tool
    banners) stacked and smaller;
  - columns one under the other, full-width cards and clock cards, the every-script grid one card wide;
  - bigger tap targets (buttons, tabs, chips at least 44 px high, as Apple and Google recommend) and full-width
    main buttons;
  - text boxes at 16 px, so the iPhone does not zoom in when one is tapped;
  - wide tables, code and formulas scroll sideways instead of breaking the page;
  - the top navigation scrolls sideways when the page names do not fit;
  - the background drawings (watermarks, falling code, stars) are lighter and their animations stop, which saves
    battery; the formula watermark tiles are drawn smaller.
On touch screens of any size the tap targets are also made bigger (pointer: coarse).

What this file provides:
    PHONE_WIDTH, css() -> "<style>...</style>", apply() -> draws it on the page (never raises)
"""

import streamlit as st

PHONE_WIDTH = 640


def css():
    """
    The phone and touch-screen styles.

    Inputs:
        None.

    Returns:
        str: "<style>...</style>" with media queries only (nothing changes on a wide screen).
    """
    return f"""<style>
@media (max-width: {PHONE_WIDTH}px) {{
  [data-testid="stMainBlockContainer"], .block-container {{padding: 3.6rem .8rem 5rem .8rem !important;}}
  [data-testid="stApp"] h1 {{font-size: 1.55rem !important; line-height: 1.25;}}
  [data-testid="stApp"] h2 {{font-size: 1.3rem !important;}}
  [data-testid="stApp"] h3 {{font-size: 1.15rem !important;}}
  .hero {{flex-direction: column; align-items: flex-start; gap: .6rem; padding: .8rem 1rem;}}
  .hero img {{width: 64px !important; height: 64px !important;}}
  .hero h1 {{font-size: 1.35rem !important;}}
  .anuvada-hero {{flex-direction: column; align-items: flex-start; gap: .5rem; padding: 1.6rem 1rem .9rem 1rem;}}
  .anuvada-hero img {{width: 52px; height: 52px;}}
  .anuvada-title {{font-size: 1.7rem !important;}}
  .anuvada-sub, .anuvada-motto {{font-size: .88rem;}}
  .tool-banner svg {{width: 42px; height: 42px;}}
  .tool-tagline {{font-size: .85rem;}}
  [data-testid="stHorizontalBlock"] {{flex-wrap: wrap; gap: .5rem;}}
  [data-testid="stColumn"], [data-testid="column"] {{min-width: 100% !important; flex: 1 1 100% !important;}}
  .script-grid {{grid-template-columns: 1fr !important;}}
  .palm-card {{padding: .65rem .8rem; border-width: 2px;}}
  .indic-text {{font-size: 1.1rem;}}
  [class*="st-key-clock_card_"] {{border-radius: 18px !important;}}
  [data-testid="stElementContainer"]:has([data-testid^="stBaseButton-primary"]),
  [data-testid="stButton"]:has([data-testid^="stBaseButton-primary"]),
  [data-testid="stFormSubmitButton"]:has([data-testid^="stBaseButton-primary"]),
  [data-testid^="stBaseButton-primary"] {{width: 100% !important; max-width: 100% !important;}}
  [data-testid="stMarkdownContainer"] table, [data-testid="stMarkdownContainer"] pre,
  .katex-display, [data-testid="stCode"] {{display: block; max-width: 100%; overflow-x: auto;}}
  [data-testid="stTabs"] [role="tablist"] {{overflow-x: auto; scrollbar-width: none;}}
  header nav, [data-testid="stTopNavLinkContainer"] {{overflow-x: auto; white-space: nowrap; scrollbar-width: none;}}
  [data-testid="stApp"]::before {{animation: none !important; opacity: .7; background-size: 360px auto !important;}}
  [data-testid="stMetric"] {{padding: .4rem .6rem;}}
}}
@media (max-width: {PHONE_WIDTH}px), (pointer: coarse) {{
  [data-testid="stApp"] button, [data-testid="stApp"] [role="tab"], [data-baseweb="select"] > div,
  [data-testid="stApp"] [role="radio"], [data-testid="stApp"] [role="checkbox"] {{min-height: 44px;}}
  [data-testid="stApp"] input, [data-testid="stApp"] textarea, [data-testid="stApp"] select,
  [data-testid="stChatInputTextArea"] {{font-size: 16px !important;}}
}}
</style>"""


def apply():
    """
    Add the phone styles to the page (called by app.py for every page; never raises).

    Inputs:
        None.

    Returns:
        None.
    """
    try:
        st.html(css())
    except Exception:                                  # styles are a bonus: the page works without them
        pass
