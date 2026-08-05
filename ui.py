"""
ui.py
Custom visual theme and UI components for the Real-Time Stock Tracker.

Supports:
    - DARK_THEME
    - LIGHT_THEME
    - High-visibility Streamlit controls
    - High-visibility dropdown/selectbox options
    - Styled metric cards
    - Styled buttons
    - Styled tabs
    - Scrolling ticker tape
    - Market status badge
"""

import streamlit as st

from utils import calc_percentage_change


# ============================================================
# DESIGN TOKENS
# ============================================================

DARK_THEME = {
    "bg": "#0B0E14",
    "surface": "#131722",
    "surface_alt": "#1B2130",
    "border": "#39445A",
    "text": "#F5F7FA",
    "text_muted": "#B8C0D0",
    "accent": "#2C6EFF",
    "up": "#00D68F",
    "down": "#FF5C5C",
    "amber": "#FFB020",
}


LIGHT_THEME = {
    "bg": "#F5F7FA",
    "surface": "#FFFFFF",
    "surface_alt": "#EEF1F6",
    "border": "#B8C0CC",
    "text": "#111827",
    "text_muted": "#4B5563",
    "accent": "#2C6EFF",
    "up": "#0F9D58",
    "down": "#D93025",
    "amber": "#B45309",
}


THEMES = {
    "dark": DARK_THEME,
    "light": LIGHT_THEME,
}


# ============================================================
# BUILD CSS
# ============================================================

def _build_css(t: dict) -> str:
    """Build the complete CSS block from the selected theme."""

    return f"""
<style>

@import url(
    'https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600;700&display=swap'
);


/* ============================================================
   GLOBAL
   ============================================================ */

html,
body,
[class*="css"] {{
    font-family: 'Inter', sans-serif;
}}

.stApp {{
    background-color: {t['bg']} !important;
    color: {t['text']} !important;
}}


/* ============================================================
   HIDE STREAMLIT DEFAULT CHROME
   ============================================================ */

#MainMenu {{
    visibility: hidden;
}}

footer {{
    visibility: hidden;
}}


/* ============================================================
   SIDEBAR
   ============================================================ */

[data-testid="stSidebar"] {{
    background: {t['surface_alt']} !important;
    border-right: 1px solid {t['border']} !important;
}}

[data-testid="stSidebar"] * {{
    color: {t['text']} !important;
}}

[data-testid="stSidebar"] hr {{
    border-color: {t['border']} !important;
}}


/* ============================================================
   NORMAL TEXT
   IMPORTANT:
   Do NOT use "div {{ color: ... }}" globally.
   That breaks Streamlit/BaseWeb widgets.
   ============================================================ */

p,
label {{
    color: {t['text']} !important;
}}

h1,
h2,
h3,
h4,
h5,
h6 {{
    color: {t['text']} !important;
    font-weight: 700 !important;
}}

.stCaption,
[data-testid="stCaptionContainer"] {{
    color: {t['text_muted']} !important;
}}


/* ============================================================
   SIDEBAR INPUTS
   ============================================================ */

[data-testid="stSidebar"] input,
[data-testid="stSidebar"] textarea {{
    background-color: {t['surface']} !important;
    color: {t['text']} !important;
    border: 2px solid {t['border']} !important;
    border-radius: 8px !important;
    caret-color: {t['text']} !important;
}}

[data-testid="stSidebar"] input::placeholder,
[data-testid="stSidebar"] textarea::placeholder {{
    color: {t['text_muted']} !important;
    opacity: 1 !important;
}}

[data-testid="stSidebar"] input:focus,
[data-testid="stSidebar"] textarea:focus {{
    border-color: {t['accent']} !important;
    box-shadow: 0 0 0 1px {t['accent']} !important;
}}


/* ============================================================
   SELECTBOX - CLOSED STATE
   ============================================================ */

[data-baseweb="select"] {{
    width: 100% !important;
}}

[data-baseweb="select"] > div {{
    background-color: {t['surface']} !important;
    color: {t['text']} !important;

    border: 2px solid {t['border']} !important;
    border-radius: 8px !important;

    min-height: 44px !important;

    box-shadow: none !important;
}}

[data-baseweb="select"] > div:hover {{
    border-color: {t['accent']} !important;
}}

[data-baseweb="select"] > div:focus-within {{
    border-color: {t['accent']} !important;
    box-shadow: 0 0 0 1px {t['accent']} !important;
}}


/* Selected value */

[data-baseweb="select"] [data-testid="stMarkdownContainer"],
[data-baseweb="select"] [role="button"],
[data-baseweb="select"] span {{
    color: {t['text']} !important;
}}


/* Selectbox input */

[data-baseweb="select"] input {{
    color: {t['text']} !important;
    background-color: transparent !important;
    caret-color: {t['text']} !important;
}}


/* Selectbox arrow */

[data-baseweb="select"] svg {{
    fill: {t['text']} !important;
    color: {t['text']} !important;
    opacity: 1 !important;
}}


/* ============================================================
   OPEN DROPDOWN
   THIS IS THE MAIN FIX
   ============================================================ */

div[data-baseweb="popover"] {{
    background-color: {t['surface']} !important;

    border: 2px solid {t['accent']} !important;
    border-radius: 9px !important;

    box-shadow:
        0 10px 30px rgba(0, 0, 0, 0.45) !important;

    overflow: hidden !important;

    z-index: 999999 !important;
}}


/* Popover inner containers */

div[data-baseweb="popover"] > div,
div[data-baseweb="popover"] [data-baseweb="menu"],
div[data-baseweb="popover"] [role="listbox"] {{
    background-color: {t['surface']} !important;
}}


/* ============================================================
   DROPDOWN OPTIONS
   ============================================================ */

div[data-baseweb="popover"] [role="option"] {{
    background-color: {t['surface']} !important;

    color: {t['text']} !important;

    font-family: 'Inter', sans-serif !important;
    font-size: 0.95rem !important;
    font-weight: 600 !important;

    min-height: 42px !important;

    padding: 11px 14px !important;

    border-radius: 6px !important;

    cursor: pointer !important;
}}


/* EVERY ELEMENT INSIDE OPTION */

div[data-baseweb="popover"] [role="option"] span,
div[data-baseweb="popover"] [role="option"] p,
div[data-baseweb="popover"] [role="option"] div {{
    background-color: transparent !important;
    color: {t['text']} !important;
}}


/* ============================================================
   DROPDOWN OPTION HOVER
   ============================================================ */

div[data-baseweb="popover"] [role="option"]:hover {{
    background-color: {t['surface_alt']} !important;
    color: {t['accent']} !important;
}}

div[data-baseweb="popover"] [role="option"]:hover span,
div[data-baseweb="popover"] [role="option"]:hover p,
div[data-baseweb="popover"] [role="option"]:hover div {{
    background-color: transparent !important;
    color: {t['accent']} !important;
}}


/* ============================================================
   SELECTED DROPDOWN OPTION
   ============================================================ */

div[data-baseweb="popover"] [role="option"][aria-selected="true"] {{
    background-color: {t['accent']} !important;
    color: #FFFFFF !important;
}}

div[data-baseweb="popover"] [role="option"][aria-selected="true"] span,
div[data-baseweb="popover"] [role="option"][aria-selected="true"] p,
div[data-baseweb="popover"] [role="option"][aria-selected="true"] div {{
    background-color: transparent !important;
    color: #FFFFFF !important;
}}


/* ============================================================
   KEYBOARD / MOUSE HIGHLIGHT
   ============================================================ */

div[data-baseweb="popover"] [role="option"][data-highlighted="true"] {{
    background-color: {t['accent']} !important;
    color: #FFFFFF !important;
}}

div[data-baseweb="popover"] [role="option"][data-highlighted="true"] span,
div[data-baseweb="popover"] [role="option"][data-highlighted="true"] p,
div[data-baseweb="popover"] [role="option"][data-highlighted="true"] div {{
    color: #FFFFFF !important;
}}


/* ============================================================
   CHECKBOX
   ============================================================ */

[data-testid="stCheckbox"] label {{
    color: {t['text']} !important;
    font-weight: 600 !important;
}}

[data-testid="stCheckbox"] label p {{
    color: {t['text']} !important;
    font-weight: 600 !important;
}}


/* Checkbox text */

[data-testid="stCheckbox"] span {{
    color: {t['text']} !important;
}}


/* ============================================================
   RADIO BUTTON
   ============================================================ */

[data-testid="stRadio"] label {{
    color: {t['text']} !important;
    font-weight: 600 !important;
}}

[data-testid="stRadio"] label p {{
    color: {t['text']} !important;
    font-weight: 600 !important;
}}

[data-testid="stRadio"] span {{
    color: {t['text']} !important;
}}


/* ============================================================
   NUMBER INPUT
   ============================================================ */

[data-testid="stNumberInput"] input {{
    background-color: {t['surface']} !important;
    color: {t['text']} !important;

    border: 2px solid {t['border']} !important;
    border-radius: 8px !important;
}}

[data-testid="stNumberInput"] input:focus {{
    border-color: {t['accent']} !important;
    box-shadow: 0 0 0 1px {t['accent']} !important;
}}


/* Number input +/- buttons */

[data-testid="stNumberInput"] button {{
    background-color: {t['surface_alt']} !important;
    color: {t['text']} !important;
    border-color: {t['border']} !important;
}}

[data-testid="stNumberInput"] button:hover {{
    background-color: {t['accent']} !important;
    color: #FFFFFF !important;
}}


/* ============================================================
   DATE INPUT
   ============================================================ */

[data-testid="stDateInput"] input {{
    background-color: {t['surface']} !important;
    color: {t['text']} !important;

    border: 2px solid {t['border']} !important;
    border-radius: 8px !important;
}}

[data-testid="stDateInput"] input:focus {{
    border-color: {t['accent']} !important;
}}


/* ============================================================
   BUTTONS
   ============================================================ */

.stButton > button {{
    background-color: {t['surface']} !important;
    color: {t['text']} !important;

    border: 2px solid {t['border']} !important;
    border-radius: 8px !important;

    font-weight: 600 !important;

    min-height: 42px !important;
}}

.stButton > button:hover {{
    background-color: {t['surface_alt']} !important;
    color: {t['accent']} !important;
    border-color: {t['accent']} !important;
}}

.stButton > button:focus {{
    border-color: {t['accent']} !important;
    box-shadow: 0 0 0 1px {t['accent']} !important;
}}


/* Primary button */

.stButton > button[kind="primary"] {{
    background-color: {t['accent']} !important;
    color: #FFFFFF !important;

    border: 2px solid {t['accent']} !important;
}}

.stButton > button[kind="primary"]:hover {{
    background-color: #1F5DE0 !important;
    color: #FFFFFF !important;
}}


/* ============================================================
   METRIC CARDS
   ============================================================ */

div[data-testid="stMetric"] {{
    background-color: {t['surface']} !important;

    border: 1px solid {t['border']} !important;
    border-radius: 10px !important;

    padding: 14px 16px !important;

    overflow: visible !important;
}}


/* Metric value */

div[data-testid="stMetricValue"] {{
    font-family: 'JetBrains Mono', monospace !important;

    color: {t['text']} !important;

    font-size: 1.5rem !important;
    font-weight: 700 !important;

    white-space: normal !important;
    overflow: visible !important;

    text-overflow: unset !important;

    word-break: break-word;

    line-height: 1.3 !important;
}}


/* Metric label */

div[data-testid="stMetricLabel"] {{
    color: {t['text_muted']} !important;

    text-transform: uppercase;

    letter-spacing: 0.04em;

    font-size: 0.72rem !important;

    white-space: normal !important;
}}


/* Metric delta */

div[data-testid="stMetricDelta"] {{
    font-size: 0.85rem !important;

    white-space: normal !important;
}}

div[data-testid="stMetricDelta"] svg {{
    display: none !important;
}}


/* ============================================================
   TABS
   ============================================================ */

.stTabs [data-baseweb="tab-list"] {{
    gap: 4px;

    border-bottom: 1px solid {t['border']} !important;
}}

.stTabs [data-baseweb="tab"] {{
    color: {t['text_muted']} !important;

    font-weight: 600 !important;
}}

.stTabs [data-baseweb="tab"]:hover {{
    color: {t['accent']} !important;
}}

.stTabs [aria-selected="true"] {{
    color: {t['accent']} !important;

    border-bottom-color: {t['accent']} !important;
}}


/* ============================================================
   DATAFRAME
   ============================================================ */

[data-testid="stDataFrame"] {{
    border: 1px solid {t['border']} !important;

    border-radius: 8px !important;

    overflow: hidden !important;
}}


/* ============================================================
   TICKER TAPE
   ============================================================ */

.ticker-tape-wrapper {{
    width: 100%;

    overflow: hidden;

    background-color: {t['surface']} !important;

    border: 1px solid {t['border']} !important;

    border-radius: 8px;

    padding: 10px 0;

    margin-bottom: 1.2rem;
}}

.ticker-tape {{
    display: inline-block;

    white-space: nowrap;

    animation: ticker-scroll 30s linear infinite;

    font-family: 'JetBrains Mono', monospace;

    font-size: 0.95rem;
}}

.ticker-tape-wrapper:hover .ticker-tape {{
    animation-play-state: paused;
}}

.ticker-item {{
    display: inline-block;

    padding: 0 1.5rem;

    font-weight: 600;
}}

.ticker-item .ticker-symbol {{
    color: {t['text']} !important;

    margin-right: 0.5rem;
}}

.ticker-item.up {{
    color: {t['up']} !important;
}}

.ticker-item.down {{
    color: {t['down']} !important;
}}


@keyframes ticker-scroll {{
    0% {{
        transform: translateX(0%);
    }}

    100% {{
        transform: translateX(-50%);
    }}
}}


/* ============================================================
   MARKET STATUS BADGE
   ============================================================ */

.status-badge {{
    display: inline-block;

    padding: 4px 12px;

    border-radius: 999px;

    font-size: 0.8rem;

    font-weight: 600;

    border: 1px solid {t['border']} !important;

    background-color: {t['surface_alt']} !important;

    color: {t['text']} !important;
}}


/* ============================================================
   SIDEBAR HEADINGS / SECTIONS
   ============================================================ */

[data-testid="stSidebar"] h1,
[data-testid="stSidebar"] h2,
[data-testid="stSidebar"] h3,
[data-testid="stSidebar"] h4 {{
    color: {t['text']} !important;
    font-weight: 700 !important;
}}


/* ============================================================
   SIDEBAR SELECTBOX
   ============================================================ */

[data-testid="stSidebar"] [data-baseweb="select"] > div {{
    background-color: {t['surface']} !important;

    color: {t['text']} !important;

    border: 2px solid {t['border']} !important;

    border-radius: 8px !important;
}}

[data-testid="stSidebar"] [data-baseweb="select"] > div:hover {{
    border-color: {t['accent']} !important;
}}

[data-testid="stSidebar"] [data-baseweb="select"] svg {{
    fill: {t['text']} !important;
    color: {t['text']} !important;
}}


/* ============================================================
   SIDEBAR SLIDERS
   ============================================================ */

[data-testid="stSidebar"] [data-testid="stSlider"] {{
    color: {t['accent']} !important;
}}


/* ============================================================
   SCROLLBAR
   ============================================================ */

::-webkit-scrollbar {{
    width: 8px;
    height: 8px;
}}

::-webkit-scrollbar-track {{
    background: {t['bg']};
}}

::-webkit-scrollbar-thumb {{
    background: {t['border']};
    border-radius: 10px;
}}

::-webkit-scrollbar-thumb:hover {{
    background: {t['accent']};
}}

</style>
"""


# ============================================================
# INJECT THEME
# ============================================================

def inject_custom_theme(theme_name: str = "dark"):
    """
    Call once near the top of app.py after st.set_page_config().

    theme_name:
        "dark"
        "light"
    """

    theme = THEMES.get(theme_name, DARK_THEME)

    st.markdown(
        _build_css(theme),
        unsafe_allow_html=True
    )


# ============================================================
# CHART COLORS
# ============================================================

def get_chart_theme_colors(theme_name: str = "dark") -> dict:
    """
    Expose theme colors to charts.py.
    """

    resolved_name = (
        theme_name
        if theme_name in THEMES
        else "dark"
    )

    theme = THEMES[resolved_name]

    return {
        "bg": theme["surface"],
        "grid": theme["border"],
        "text": theme["text_muted"],
        "template": (
            "plotly_dark"
            if resolved_name == "dark"
            else "plotly_white"
        ),
    }


# ============================================================
# TICKER TAPE
# ============================================================

def render_ticker_tape(
    snapshot: dict,
    currency_symbol: str = "$"
):
    """
    Render a scrolling ticker tape.

    snapshot format:

        {
            "AAPL": {
                "current_price": ...,
                "previous_close": ...
            }
        }

    Prices should already be converted to the selected currency.
    """

    items_html = []

    for ticker, info in snapshot.items():

        price = info.get("current_price")

        pct = calc_percentage_change(
            price,
            info.get("previous_close")
        )

        if price is None or pct is None:
            continue

        direction_class = (
            "up"
            if pct >= 0
            else "down"
        )

        arrow = (
            "▲"
            if pct >= 0
            else "▼"
        )

        items_html.append(
            f'<span class="ticker-item {direction_class}">'
            f'<span class="ticker-symbol">{ticker}</span>'
            f'{currency_symbol}{price:,.2f} '
            f'{arrow} {abs(pct):.2f}%'
            f'</span>'
        )

    if not items_html:
        return

    # Duplicate content for seamless scrolling.
    content = "".join(items_html)

    html = (
        '<div class="ticker-tape-wrapper">'
        f'<div class="ticker-tape">'
        f'{content}{content}'
        f'</div>'
        '</div>'
    )

    st.markdown(
        html,
        unsafe_allow_html=True
    )