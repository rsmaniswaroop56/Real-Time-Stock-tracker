"""
app.py
Main Streamlit application for the Real-Time Stock Market Analysis &
Tracking Dashboard.
"""

import streamlit as st
import pandas as pd
from datetime import datetime, timedelta

from stock_api import (
    fetch_stock_info,
    fetch_historical_data,
    fetch_historical_data_range,
    fetch_multiple_histories,
    fetch_watchlist_snapshot,
    StockDataError,
)
from charts import plot_price_history, plot_candlestick_chart, plot_volume, plot_comparison_chart
from analysis import calc_returns_summary, calc_volatility, calc_52_week_range, calc_top_movers
from utils import (
    format_currency,
    format_large_number,
    calc_percentage_change,
    calc_performance_summary,
    load_watchlist,
    save_watchlist,
    add_technical_indicators,
    check_price_alert,
    format_market_status,
)

try:
    from streamlit_autorefresh import st_autorefresh
    AUTOREFRESH_AVAILABLE = True
except ImportError:
    AUTOREFRESH_AVAILABLE = False


# ---------- Page setup ----------
st.set_page_config(
    page_title="Stock Market Analysis Dashboard",
    page_icon="📈",
    layout="wide",
)

if "watchlist" not in st.session_state:
    st.session_state.watchlist = load_watchlist()

if "active_ticker" not in st.session_state:
    st.session_state.active_ticker = "AAPL"


# ---------- Sidebar ----------
st.sidebar.title("📈 Stock Dashboard")

ticker_input = st.sidebar.text_input(
    "Search stock ticker", value=st.session_state.active_ticker
).strip().upper()

st.sidebar.subheader("Historical Period")
use_custom_range = st.sidebar.checkbox("Use custom date range", value=False)

if use_custom_range:
    today = datetime.now().date()
    date_range = st.sidebar.date_input(
        "Select range",
        value=(today - timedelta(days=90), today),
        max_value=today,
    )
    period_label = "Custom Range"
else:
    period_label = st.sidebar.selectbox(
        "Period",
        ["1 Day", "5 Days", "1 Month", "6 Months", "1 Year"],
        index=2,
    )

refresh_enabled = st.sidebar.toggle("Auto-refresh", value=False)
refresh_interval = st.sidebar.radio(
    "Refresh every", [30, 60], index=0, horizontal=True, disabled=not refresh_enabled
)

if refresh_enabled:
    if AUTOREFRESH_AVAILABLE:
        st_autorefresh(interval=refresh_interval * 1000, key="autorefresh")
    else:
        st.sidebar.warning(
            "Install `streamlit-autorefresh` (see requirements.txt) to enable auto-refresh."
        )

st.sidebar.markdown("---")
st.sidebar.subheader("⭐ Watchlist")

for wl_ticker in st.session_state.watchlist:
    cols = st.sidebar.columns([3, 1])
    if cols[0].button(wl_ticker, key=f"watch_{wl_ticker}", use_container_width=True):
        st.session_state.active_ticker = wl_ticker
        st.rerun()
    if cols[1].button("✕", key=f"remove_{wl_ticker}"):
        st.session_state.watchlist.remove(wl_ticker)
        save_watchlist(st.session_state.watchlist)
        st.rerun()

new_watch = st.sidebar.text_input("Add to watchlist", key="new_watch_input")
if st.sidebar.button("Add"):
    new_watch = new_watch.strip().upper()
    if new_watch and new_watch not in st.session_state.watchlist:
        st.session_state.watchlist.append(new_watch)
        save_watchlist(st.session_state.watchlist)
        st.rerun()

if st.session_state.watchlist:
    with st.sidebar.expander("📊 Top Gainers / Losers"):
        try:
            with st.spinner("Checking watchlist movers..."):
                snapshot = fetch_watchlist_snapshot(st.session_state.watchlist)
            gainers, losers = calc_top_movers(snapshot, top_n=3)

            st.markdown("**Top Gainers**")
            if gainers:
                for t, pct in gainers:
                    st.write(f"🟢 {t}  {pct:+.2f}%")
            else:
                st.caption("No data available.")

            st.markdown("**Top Losers**")
            if losers:
                for t, pct in losers:
                    st.write(f"🔴 {t}  {pct:+.2f}%")
            else:
                st.caption("No data available.")
        except Exception as e:
            st.caption(f"Couldn't load movers: {e}")

st.sidebar.markdown("---")
st.sidebar.subheader("🕯️ Chart Type")
chart_type = st.sidebar.radio("Style", ["Line", "Candlestick"], horizontal=True)
show_sma = st.sidebar.checkbox("Show SMA (20)", value=False)
show_ema = st.sidebar.checkbox("Show EMA (20)", value=False)

st.sidebar.markdown("---")
st.sidebar.subheader("🔔 Price Alert")
alert_enabled = st.sidebar.checkbox("Enable alert", value=False)
alert_direction = st.sidebar.radio(
    "Alert when price is", ["above", "below"], horizontal=True, disabled=not alert_enabled
)
alert_target = st.sidebar.number_input(
    "Target price", min_value=0.0, value=0.0, step=1.0, disabled=not alert_enabled
)

if ticker_input and ticker_input != st.session_state.active_ticker:
    st.session_state.active_ticker = ticker_input

active_ticker = st.session_state.active_ticker


# ---------- Main content ----------
st.title("📈 Stock Market Analysis & Tracking Dashboard")
st.caption(f"Last updated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

if not active_ticker:
    st.info("Enter a stock ticker symbol in the sidebar to get started (e.g. AAPL, TSLA, INFY, TCS.NS).")
    st.stop()

# Fetch current snapshot
try:
    with st.spinner(f"Fetching data for {active_ticker}..."):
        info = fetch_stock_info(active_ticker)
except StockDataError as e:
    st.error(str(e))
    st.stop()
except Exception as e:
    st.error(f"An unexpected error occurred: {e}")
    st.stop()

# Header: company name + market status + price + change
current_price = info["current_price"]
prev_close = info["previous_close"]
pct_change = calc_percentage_change(current_price, prev_close)
price_delta = None
if current_price is not None and prev_close is not None:
    price_delta = current_price - prev_close

col_header1, col_header2, col_header3 = st.columns([3, 1, 1])
with col_header1:
    st.subheader(f"{info['company_name']} ({info['ticker']})")
with col_header2:
    st.write(format_market_status(info.get("market_state")))
with col_header3:
    if active_ticker not in st.session_state.watchlist:
        if st.button("☆ Add to Watchlist"):
            st.session_state.watchlist.append(active_ticker)
            save_watchlist(st.session_state.watchlist)
            st.rerun()
    else:
        st.success("★ In Watchlist")

metric_col1, metric_col2 = st.columns([1, 3])
with metric_col1:
    st.metric(
        label="Current Price",
        value=format_currency(current_price),
        delta=f"{price_delta:+.2f} ({pct_change:+.2f}%)" if price_delta is not None and pct_change is not None else None,
    )

if alert_enabled and alert_target > 0:
    if check_price_alert(current_price, alert_target, alert_direction):
        st.warning(
            f"🔔 Alert triggered: {active_ticker} is now {format_currency(current_price)}, "
            f"which is {alert_direction} your target of {format_currency(alert_target)}."
        )

# Detail grid
detail_cols = st.columns(4)
detail_cols[0].metric("Open", format_currency(info["open_price"]))
detail_cols[1].metric("Previous Close", format_currency(info["previous_close"]))
detail_cols[2].metric("Day High", format_currency(info["day_high"]))
detail_cols[3].metric("Day Low", format_currency(info["day_low"]))

detail_cols2 = st.columns(4)
detail_cols2[0].metric("Volume", format_large_number(info["volume"]))
detail_cols2[1].metric("Market Cap", format_large_number(info["market_cap"]))
detail_cols2[2].metric("52-Week High", format_currency(info.get("fifty_two_week_high")))
detail_cols2[3].metric("52-Week Low", format_currency(info.get("fifty_two_week_low")))

st.markdown("---")

# Historical data
try:
    with st.spinner("Loading historical data..."):
        if use_custom_range and isinstance(date_range, tuple) and len(date_range) == 2:
            history_df = fetch_historical_data_range(active_ticker, date_range[0], date_range[1])
        else:
            history_df = fetch_historical_data(active_ticker, period_label)
except StockDataError as e:
    st.warning(str(e))
    history_df = pd.DataFrame()

if not history_df.empty:
    chart_tab, volume_tab, returns_tab, data_tab, compare_tab = st.tabs(
        ["Price Analysis", "Volume", "Returns & Volatility", "Raw Data", "Compare"]
    )

    with chart_tab:
        chart_df = add_technical_indicators(history_df) if (show_sma or show_ema) else history_df
        if chart_type == "Candlestick":
            fig = plot_candlestick_chart(chart_df, active_ticker, period_label, show_sma=show_sma, show_ema=show_ema)
        else:
            fig = plot_price_history(chart_df, active_ticker, period_label, show_sma=show_sma, show_ema=show_ema)
        st.plotly_chart(fig, use_container_width=True)

    with volume_tab:
        vol_fig = plot_volume(history_df, active_ticker)
        st.plotly_chart(vol_fig, use_container_width=True)

    with returns_tab:
        st.subheader("📈 Returns")
        returns = calc_returns_summary(history_df)
        ret_cols = st.columns(4)

        def _fmt_return(val):
            return f"{val:+.2f}%" if val is not None else "N/A (insufficient history)"

        ret_cols[0].metric("Daily Return", _fmt_return(returns["daily"]))
        ret_cols[1].metric("7-Day Return", _fmt_return(returns["seven_day"]))
        ret_cols[2].metric("30-Day Return", _fmt_return(returns["thirty_day"]))
        ret_cols[3].metric("1-Year Return", _fmt_return(returns["one_year"]))
        st.caption(
            "Returns marked 'insufficient history' need more data than the selected period "
            "provides — try a longer period (e.g. 1 Year) to see them."
        )

        st.markdown("---")
        st.subheader("📉 Volatility")
        volatility = calc_volatility(history_df, annualize=True)
        vol_cols = st.columns(2)
        vol_cols[0].metric(
            "Annualized Historical Volatility",
            f"{volatility:.2f}%" if volatility is not None else "N/A",
        )
        vol_cols[1].caption(
            "Volatility measures how much the daily closing price swings around its "
            "average, annualized for comparability. Higher = more price fluctuation "
            "and risk; lower = more stable/predictable price behavior over this period."
        )

        st.markdown("---")
        st.subheader("52-Week Range")
        week_range = calc_52_week_range(info, history_df)
        range_cols = st.columns(2)
        range_cols[0].metric("52-Week High", format_currency(week_range["high"]))
        range_cols[1].metric("52-Week Low", format_currency(week_range["low"]))

    with data_tab:
        st.dataframe(history_df, use_container_width=True, hide_index=True)

    with compare_tab:
        st.caption("Compare this stock's performance against others (normalized % change).")
        default_compare = [t for t in st.session_state.watchlist if t != active_ticker][:2]
        compare_tickers = st.multiselect(
            "Add tickers to compare",
            options=sorted(set(st.session_state.watchlist + [active_ticker])),
            default=default_compare,
        )
        all_compare_tickers = list(dict.fromkeys([active_ticker] + compare_tickers))
        if len(all_compare_tickers) > 1:
            compare_period = period_label if not use_custom_range else "6 Months"
            with st.spinner("Fetching comparison data..."):
                histories = fetch_multiple_histories(all_compare_tickers, compare_period)
            compare_fig = plot_comparison_chart(histories, compare_period)
            st.plotly_chart(compare_fig, use_container_width=True)
        else:
            st.info("Select at least one more ticker above to compare.")

    # Performance summary
    st.subheader("📊 Performance Summary")
    summary = calc_performance_summary(history_df)
    perf_cols = st.columns(4)
    perf_cols[0].metric("Highest Price", format_currency(summary["highest"]))
    perf_cols[1].metric("Lowest Price", format_currency(summary["lowest"]))
    perf_cols[2].metric("Average Close", format_currency(summary["average"]))
    gain_loss = summary["pct_change"]
    perf_cols[3].metric(
        "Period Gain/Loss",
        f"{gain_loss:+.2f}%" if gain_loss is not None else "N/A",
    )

    # CSV download
    csv_data = history_df.to_csv(index=False).encode("utf-8")
    st.download_button(
        label="⬇️ Download historical data as CSV",
        data=csv_data,
        file_name=f"{active_ticker}_{period_label.replace(' ', '_')}.csv",
        mime="text/csv",
    )
else:
    st.info("No historical data to display for this period.")
