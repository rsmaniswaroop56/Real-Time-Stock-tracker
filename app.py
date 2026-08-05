"""
app.py
Main Streamlit application for the Real-Time Stock Tracker.

Built around three core classes (see stock_api.py / utils.py):
  - Stock: represents a single ticker, fetches + caches its own data
  - Watchlist: manages the saved ticker list and its persistence
  - PriceAlert: encapsulates a target-price condition and its message

This file is mostly "wiring" — connecting those objects to the Streamlit UI.
"""

import streamlit as st
import pandas as pd
from datetime import datetime, timedelta

from stock_api import (
    Stock,
    fetch_multiple_histories,
    fetch_watchlist_snapshot,
    fetch_exchange_rate,
    StockDataError,
)

from charts import (
    plot_price_history,
    plot_candlestick_chart,
    plot_volume,
    plot_comparison_chart,
)

from analysis import (
    calc_returns_summary,
    calc_volatility,
    calc_52_week_range,
    calc_top_movers,
)

from ui import (
    inject_custom_theme,
    render_ticker_tape,
)

from utils import (
    format_currency,
    format_large_number,
    calc_percentage_change,
    calc_performance_summary,
    add_technical_indicators,
    format_market_status,
    get_currency_symbol,
    convert_amount,
    Watchlist,
    PriceAlert,
)


# =========================================================
# OPTIONAL AUTO REFRESH
# =========================================================

try:
    from streamlit_autorefresh import st_autorefresh

    AUTOREFRESH_AVAILABLE = True

except ImportError:
    AUTOREFRESH_AVAILABLE = False


# =========================================================
# CACHED EXCHANGE RATE
# =========================================================

@st.cache_data(ttl=300, show_spinner=False)
def cached_exchange_rate(
    from_currency: str,
    to_currency: str
) -> float:

    """
    Cache exchange rates for 5 minutes so switching tabs/rerunning
    doesn't hammer the API.
    """

    return fetch_exchange_rate(
        from_currency,
        to_currency
    )


def get_rate_to_display(
    from_currency: str,
    target_currency: str
):

    """
    Safe wrapper around cached_exchange_rate.

    Returns:
        (rate, ok)

    Falls back gracefully if the conversion rate can't be fetched.
    """

    try:

        return (
            cached_exchange_rate(
                from_currency or "USD",
                target_currency
            ),
            True
        )

    except StockDataError:

        return 1.0, False


# =========================================================
# PAGE SETUP
# =========================================================

st.set_page_config(
    page_title="Real-Time Stock Tracker",
    page_icon="📈",
    layout="wide",
)


# =========================================================
# SESSION STATE
# =========================================================

if "theme" not in st.session_state:
    st.session_state.theme = "Dark"


if "watchlist" not in st.session_state:
    st.session_state.watchlist = Watchlist()


if "active_ticker" not in st.session_state:
    st.session_state.active_ticker = "AAPL"


if "display_currency" not in st.session_state:
    st.session_state.display_currency = "USD"


# =========================================================
# SIDEBAR
# =========================================================

st.sidebar.title(
    "📈 Real-Time Stock Tracker"
)


# ---------- Theme ----------

theme_choice = st.sidebar.radio(
    "🎨 Theme",
    ["Dark", "Light"],
    horizontal=True,
    index=(
        0
        if st.session_state.theme == "Dark"
        else 1
    ),
)

st.session_state.theme = theme_choice

current_theme = theme_choice.lower()

inject_custom_theme(
    theme_name=current_theme
)


# =========================================================
# CURRENCY
# =========================================================

st.sidebar.markdown("---")

st.sidebar.subheader(
    "💱 Currency"
)

currency_choice = st.sidebar.radio(
    "Show prices in",
    [
        "🇺🇸 Dollars ($)",
        "🇮🇳 Rupees (₹)",
    ],
    horizontal=True,
    index=(
        0
        if st.session_state.display_currency == "USD"
        else 1
    ),
)

target_currency = (
    "USD"
    if "Dollars" in currency_choice
    else "INR"
)

st.session_state.display_currency = (
    target_currency
)

currency_symbol = get_currency_symbol(
    target_currency
)


# =========================================================
# STOCK SEARCH
# =========================================================

st.sidebar.markdown("---")

ticker_input = st.sidebar.text_input(
    "Search stock ticker",
    value=st.session_state.active_ticker
).strip().upper()


# =========================================================
# HISTORICAL PERIOD
# =========================================================

st.sidebar.subheader(
    "Historical Period"
)

use_custom_range = st.sidebar.checkbox(
    "Use custom date range",
    value=False
)


if use_custom_range:

    today = datetime.now().date()

    date_range = st.sidebar.date_input(
        "Select range",
        value=(
            today - timedelta(days=90),
            today
        ),
        max_value=today,
    )

    period_label = "Custom Range"

else:

    period_label = st.sidebar.selectbox(
        "Period",
        [
            "1 Day",
            "5 Days",
            "1 Month",
            "6 Months",
            "1 Year",
        ],
        index=2,
    )


# =========================================================
# AUTO REFRESH
# =========================================================

refresh_enabled = st.sidebar.toggle(
    "Auto-refresh",
    value=False
)

refresh_interval = st.sidebar.radio(
    "Refresh every",
    [30, 60],
    index=0,
    horizontal=True,
    disabled=not refresh_enabled
)


if refresh_enabled:

    if AUTOREFRESH_AVAILABLE:

        st_autorefresh(
            interval=refresh_interval * 1000,
            key="autorefresh"
        )

    else:

        st.sidebar.warning(
            "Install `streamlit-autorefresh` "
            "(see requirements.txt) to enable "
            "auto-refresh."
        )


# =========================================================
# WATCHLIST
# =========================================================

st.sidebar.markdown("---")

st.sidebar.subheader(
    "⭐ Watchlist"
)


for wl_ticker in st.session_state.watchlist:

    cols = st.sidebar.columns(
        [3, 1]
    )


    if cols[0].button(
        wl_ticker,
        key=f"watch_{wl_ticker}",
        use_container_width=True
    ):

        st.session_state.active_ticker = (
            wl_ticker
        )

        st.rerun()


    if cols[1].button(
        "✕",
        key=f"remove_{wl_ticker}"
    ):

        st.session_state.watchlist.remove(
            wl_ticker
        )

        st.rerun()


new_watch = st.sidebar.text_input(
    "Add to watchlist",
    key="new_watch_input"
)


if st.sidebar.button("Add"):

    if st.session_state.watchlist.add(
        new_watch
    ):

        st.rerun()


# =========================================================
# WATCHLIST SNAPSHOT
# =========================================================

watchlist_snapshot = {}


if len(st.session_state.watchlist) > 0:

    try:

        with st.spinner(
            "Checking watchlist..."
        ):

            watchlist_snapshot = (
                fetch_watchlist_snapshot(
                    st.session_state.watchlist.tickers
                )
            )

    except Exception:

        watchlist_snapshot = {}


# =========================================================
# TOP MOVERS
# =========================================================

if watchlist_snapshot:

    with st.sidebar.expander(
        "📊 Top Gainers / Losers"
    ):

        try:

            gainers, losers = calc_top_movers(
                watchlist_snapshot,
                top_n=3
            )


            st.markdown(
                "**Top Gainers**"
            )


            if gainers:

                for t, pct in gainers:

                    st.write(
                        f"🟢 {t}  {pct:+.2f}%"
                    )

            else:

                st.caption(
                    "No data available."
                )


            st.markdown(
                "**Top Losers**"
            )


            if losers:

                for t, pct in losers:

                    st.write(
                        f"🔴 {t}  {pct:+.2f}%"
                    )

            else:

                st.caption(
                    "No data available."
                )


        except Exception as e:

            st.caption(
                f"Couldn't load movers: {e}"
            )


# =========================================================
# CHART SETTINGS
# =========================================================

st.sidebar.markdown("---")

st.sidebar.subheader(
    "🕯️ Chart Type"
)

chart_type = st.sidebar.radio(
    "Style",
    ["Line", "Candlestick"],
    horizontal=True
)

show_sma = st.sidebar.checkbox(
    "Show SMA (20)",
    value=False
)

show_ema = st.sidebar.checkbox(
    "Show EMA (20)",
    value=False
)


# =========================================================
# PRICE ALERT
# =========================================================

st.sidebar.markdown("---")

st.sidebar.subheader(
    "🔔 Price Alert"
)

alert_enabled = st.sidebar.checkbox(
    "Enable alert",
    value=False
)

alert_direction = st.sidebar.radio(
    "Alert when price is",
    ["above", "below"],
    horizontal=True,
    disabled=not alert_enabled
)

alert_target = st.sidebar.number_input(
    f"Target price ({currency_symbol})",
    min_value=0.0,
    value=0.0,
    step=1.0,
    disabled=not alert_enabled
)


# =========================================================
# ACTIVE TICKER
# =========================================================

if (
    ticker_input
    and ticker_input
    != st.session_state.active_ticker
):

    st.session_state.active_ticker = (
        ticker_input
    )


active_ticker = (
    st.session_state.active_ticker
)


# =========================================================
# MAIN CONTENT
# =========================================================

st.title(
    "📈 Real-Time Stock Tracker"
)

st.caption(
    f"Last updated: "
    f"{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
)


# =========================================================
# TICKER TAPE
# =========================================================

if watchlist_snapshot:

    converted_snapshot = {}


    for (
        wl_ticker_key,
        wl_info
    ) in watchlist_snapshot.items():

        wl_rate, _ = get_rate_to_display(
            wl_info.get("currency"),
            target_currency
        )


        converted_snapshot[
            wl_ticker_key
        ] = {

            **wl_info,

            "current_price": convert_amount(
                wl_info.get("current_price"),
                wl_rate
            ),

            "previous_close": convert_amount(
                wl_info.get("previous_close"),
                wl_rate
            ),

        }


    render_ticker_tape(
        converted_snapshot,
        currency_symbol=currency_symbol
    )


# =========================================================
# NO ACTIVE TICKER
# =========================================================

if not active_ticker:

    st.info(
        "Enter a stock ticker symbol in the "
        "sidebar to get started "
        "(e.g. AAPL, TSLA, INFY, TCS.NS)."
    )

    st.stop()


# =========================================================
# FETCH STOCK
# =========================================================

try:

    with st.spinner(
        f"Fetching data for {active_ticker}..."
    ):

        stock = Stock(active_ticker)

        info = stock.info


except StockDataError as e:

    st.error(str(e))

    st.stop()


except Exception as e:

    st.error(
        f"An unexpected error occurred: {e}"
    )

    st.stop()


# =========================================================
# CURRENCY CONVERSION
# =========================================================

stock_currency = (
    info.get("currency")
    or "USD"
)

fx_rate, fx_ok = get_rate_to_display(
    stock_currency,
    target_currency
)


if not fx_ok:

    st.warning(
        f"Couldn't fetch a live "
        f"{stock_currency}→{target_currency} "
        f"exchange rate — showing prices in "
        f"{stock_currency} instead."
    )

    currency_symbol = get_currency_symbol(
        stock_currency
    )


def conv(value):

    return convert_amount(
        value,
        fx_rate
    )


# =========================================================
# PRICE CALCULATIONS
# =========================================================

current_price = conv(
    info["current_price"]
)

prev_close = conv(
    info["previous_close"]
)

pct_change = calc_percentage_change(
    current_price,
    prev_close
)

price_delta = None


if (
    current_price is not None
    and prev_close is not None
):

    price_delta = (
        current_price - prev_close
    )


# =========================================================
# HEADER
# =========================================================

col_header1, col_header2, col_header3 = (
    st.columns([3, 1, 1])
)


with col_header1:

    st.subheader(
        f"{info['company_name']} "
        f"({info['ticker']})"
    )


with col_header2:

    st.write(
        format_market_status(
            info.get("market_state")
        )
    )


with col_header3:

    if (
        active_ticker
        not in st.session_state.watchlist
    ):

        if st.button(
            "☆ Add to Watchlist"
        ):

            st.session_state.watchlist.add(
                active_ticker
            )

            st.rerun()

    else:

        st.success(
            "★ In Watchlist"
        )


# =========================================================
# CURRENT PRICE SUMMARY
# =========================================================
# CHANGED FROM 1:3 TO 1:1
# This gives the Current Price enough width
# for values such as ₹29,512.35.


current_price_col, change_col = (
    st.columns(2)
)


with current_price_col:

    st.metric(
        label="Current Price",

        value=format_currency(
            current_price,
            currency_symbol
        ),

        delta=(
            f"{price_delta:+,.2f} "
            f"({pct_change:+.2f}%)"
            if (
                price_delta is not None
                and pct_change is not None
            )
            else None
        ),
    )


with change_col:

    st.metric(
        label="Price Change",

        value=(
            f"{currency_symbol}"
            f"{price_delta:+,.2f}"
            if price_delta is not None
            else "N/A"
        ),

        delta=(
            f"{pct_change:+.2f}%"
            if pct_change is not None
            else None
        ),
    )


# =========================================================
# PRICE ALERT
# =========================================================

if (
    alert_enabled
    and alert_target > 0
):

    alert = PriceAlert(
        target_price=alert_target,
        direction=alert_direction,
        currency_symbol=currency_symbol
    )


    if alert.is_triggered(
        current_price
    ):

        st.warning(
            alert.message(
                active_ticker,
                current_price
            )
        )


# =========================================================
# DETAIL GRID
# =========================================================
# CHANGED FROM 4 COLUMNS TO 2 COLUMNS.
# This gives long prices more horizontal space.


# ---------- Row 1 ----------

detail_cols = st.columns(2)


detail_cols[0].metric(
    "Open",
    format_currency(
        conv(info["open_price"]),
        currency_symbol
    )
)


detail_cols[1].metric(
    "Previous Close",
    format_currency(
        prev_close,
        currency_symbol
    )
)


# ---------- Row 2 ----------

detail_cols2 = st.columns(2)


detail_cols2[0].metric(
    "Day High",
    format_currency(
        conv(info["day_high"]),
        currency_symbol
    )
)


detail_cols2[1].metric(
    "Day Low",
    format_currency(
        conv(info["day_low"]),
        currency_symbol
    )
)


# ---------- Row 3 ----------

detail_cols3 = st.columns(2)


detail_cols3[0].metric(
    "Volume",
    format_large_number(
        info["volume"]
    )
)


detail_cols3[1].metric(
    "Market Cap",
    (
        f"{currency_symbol}"
        f"{format_large_number(
            conv(info["market_cap"])
        )}"
    )
)


# ---------- Row 4 ----------

detail_cols4 = st.columns(2)


detail_cols4[0].metric(
    "52-Week High",
    format_currency(
        conv(
            info.get(
                "fifty_two_week_high"
            )
        ),
        currency_symbol
    )
)


detail_cols4[1].metric(
    "52-Week Low",
    format_currency(
        conv(
            info.get(
                "fifty_two_week_low"
            )
        ),
        currency_symbol
    )
)


# =========================================================
# UPDATE INFO FOR DOWNSTREAM CALCULATIONS
# =========================================================

info = {
    **info,

    "fifty_two_week_high": conv(
        info.get(
            "fifty_two_week_high"
        )
    ),

    "fifty_two_week_low": conv(
        info.get(
            "fifty_two_week_low"
        )
    ),
}


st.markdown("---")


# =========================================================
# HISTORICAL DATA
# =========================================================

try:

    with st.spinner(
        "Loading historical data..."
    ):

        if (
            use_custom_range
            and isinstance(date_range, tuple)
            and len(date_range) == 2
        ):

            history_df = (
                stock.get_history_range(
                    date_range[0],
                    date_range[1]
                )
            )

        else:

            history_df = stock.get_history(
                period_label
            )


except StockDataError as e:

    st.warning(str(e))

    history_df = pd.DataFrame()


# =========================================================
# CHARTS
# =========================================================

if not history_df.empty:

    # Convert OHLC prices into display currency.

    for _col in (
        "Open",
        "High",
        "Low",
        "Close"
    ):

        if _col in history_df.columns:

            history_df[_col] = (
                history_df[_col] * fx_rate
            )


    chart_tab, volume_tab, returns_tab, data_tab, compare_tab = (
        st.tabs(
            [
                "Price Analysis",
                "Volume",
                "Returns & Volatility",
                "Raw Data",
                "Compare",
            ]
        )
    )


    # =====================================================
    # PRICE ANALYSIS
    # =====================================================

    with chart_tab:

        chart_df = (
            add_technical_indicators(
                history_df
            )
            if (
                show_sma
                or show_ema
            )
            else history_df
        )


        if chart_type == "Candlestick":

            fig = plot_candlestick_chart(
                chart_df,
                active_ticker,
                period_label,
                show_sma=show_sma,
                show_ema=show_ema,
                theme=current_theme,
                currency_symbol=currency_symbol
            )

        else:

            fig = plot_price_history(
                chart_df,
                active_ticker,
                period_label,
                show_sma=show_sma,
                show_ema=show_ema,
                theme=current_theme,
                currency_symbol=currency_symbol
            )


        st.plotly_chart(
            fig,
            use_container_width=True
        )


    # =====================================================
    # VOLUME
    # =====================================================

    with volume_tab:

        vol_fig = plot_volume(
            history_df,
            active_ticker,
            theme=current_theme
        )


        st.plotly_chart(
            vol_fig,
            use_container_width=True
        )


    # =====================================================
    # RETURNS & VOLATILITY
    # =====================================================

    with returns_tab:

        st.subheader(
            "📈 Returns"
        )


        returns = calc_returns_summary(
            history_df
        )


        # Keep four columns because these are percentages
        # and normally fit comfortably.

        ret_cols = st.columns(4)


        def _fmt_return(val):

            return (
                f"{val:+.2f}%"
                if val is not None
                else "N/A (insufficient history)"
            )


        ret_cols[0].metric(
            "Daily Return",
            _fmt_return(
                returns["daily"]
            )
        )


        ret_cols[1].metric(
            "7-Day Return",
            _fmt_return(
                returns["seven_day"]
            )
        )


        ret_cols[2].metric(
            "30-Day Return",
            _fmt_return(
                returns["thirty_day"]
            )
        )


        ret_cols[3].metric(
            "1-Year Return",
            _fmt_return(
                returns["one_year"]
            )
        )


        st.caption(
            "Returns marked 'insufficient history' "
            "need more data than the selected period "
            "provides — try a longer period "
            "(e.g. 1 Year) to see them."
        )


        # -------------------------------------------------
        # VOLATILITY
        # -------------------------------------------------

        st.markdown("---")

        st.subheader(
            "📉 Volatility"
        )


        volatility = calc_volatility(
            history_df,
            annualize=True
        )


        vol_cols = st.columns(2)


        vol_cols[0].metric(
            "Annualized Historical Volatility",

            (
                f"{volatility:.2f}%"
                if volatility is not None
                else "N/A"
            )
        )


        vol_cols[1].caption(
            "Volatility measures how much the daily "
            "closing price swings around its average, "
            "annualized for comparability. Higher = "
            "more price fluctuation and risk; lower = "
            "more stable/predictable price behavior "
            "over this period."
        )


        # -------------------------------------------------
        # 52-WEEK RANGE
        # -------------------------------------------------

        st.markdown("---")

        st.subheader(
            "52-Week Range"
        )


        week_range = calc_52_week_range(
            info,
            history_df
        )


        range_cols = st.columns(2)


        range_cols[0].metric(
            "52-Week High",

            format_currency(
                week_range["high"],
                currency_symbol
            )
        )


        range_cols[1].metric(
            "52-Week Low",

            format_currency(
                week_range["low"],
                currency_symbol
            )
        )


    # =====================================================
    # RAW DATA
    # =====================================================

    with data_tab:

        st.dataframe(
            history_df,
            use_container_width=True,
            hide_index=True
        )


    # =====================================================
    # COMPARE
    # =====================================================

    with compare_tab:

        st.caption(
            "Compare this stock's performance "
            "against others (normalized % change)."
        )


        default_compare = [
            t
            for t in st.session_state.watchlist
            if t != active_ticker
        ][:2]


        compare_tickers = st.multiselect(
            "Add tickers to compare",

            options=sorted(
                set(
                    st.session_state.watchlist.tickers
                    + [active_ticker]
                )
            ),

            default=default_compare,
        )


        all_compare_tickers = list(
            dict.fromkeys(
                [active_ticker]
                + compare_tickers
            )
        )


        if len(all_compare_tickers) > 1:

            compare_period = (
                period_label
                if not use_custom_range
                else "6 Months"
            )


            with st.spinner(
                "Fetching comparison data..."
            ):

                histories = (
                    fetch_multiple_histories(
                        all_compare_tickers,
                        compare_period
                    )
                )


            compare_fig = (
                plot_comparison_chart(
                    histories,
                    compare_period,
                    theme=current_theme
                )
            )


            st.plotly_chart(
                compare_fig,
                use_container_width=True
            )


        else:

            st.info(
                "Select at least one more ticker "
                "above to compare."
            )


    # =====================================================
    # PERFORMANCE SUMMARY
    # =====================================================
    # CHANGED FROM 4 COLUMNS TO 2 COLUMNS.
    # This prevents long INR values from being truncated.


    st.subheader(
        "📊 Performance Summary"
    )


    summary = calc_performance_summary(
        history_df
    )


    # ---------- Row 1 ----------

    perf_cols1 = st.columns(2)


    perf_cols1[0].metric(
        "Highest Price",

        format_currency(
            summary["highest"],
            currency_symbol
        )
    )


    perf_cols1[1].metric(
        "Lowest Price",

        format_currency(
            summary["lowest"],
            currency_symbol
        )
    )


    # ---------- Row 2 ----------

    perf_cols2 = st.columns(2)


    perf_cols2[0].metric(
        "Average Close",

        format_currency(
            summary["average"],
            currency_symbol
        )
    )


    gain_loss = summary["pct_change"]


    perf_cols2[1].metric(
        "Period Gain/Loss",

        (
            f"{gain_loss:+.2f}%"
            if gain_loss is not None
            else "N/A"
        )
    )


    # =====================================================
    # CSV DOWNLOAD
    # =====================================================

    csv_data = (
        history_df
        .to_csv(index=False)
        .encode("utf-8")
    )


    st.download_button(
        label="⬇️ Download historical data as CSV",

        data=csv_data,

        file_name=(
            f"{active_ticker}_"
            f"{period_label.replace(' ', '_')}.csv"
        ),

        mime="text/csv",
    )


else:

    st.info(
        "No historical data to display "
        "for this period."
    )
