"""
analysis.py
Financial calculations that go beyond simple display: period returns,
historical volatility, 52-week high/low, and top gainers/losers across
a watchlist.
"""

import pandas as pd

from utils import calc_percentage_change


def _closest_close_on_or_before(history_df: pd.DataFrame, target_date):
    """
    Find the closing price on the latest available trading day on or before
    target_date. Returns None if no such row exists (not enough history).
    """
    eligible = history_df[history_df["Date"] <= target_date]
    if eligible.empty:
        return None
    return eligible["Close"].iloc[-1]


def calc_returns_summary(history_df: pd.DataFrame) -> dict:
    """
    Calculate daily, 7-day, 30-day, and 1-year returns from a historical
    price DataFrame (needs a 'Date' and 'Close' column, sorted ascending).
    Returns None for any period where there isn't enough history to
    measure it honestly, rather than guessing.
    """
    empty = {"daily": None, "seven_day": None, "thirty_day": None, "one_year": None}
    if history_df is None or history_df.empty or "Close" not in history_df.columns:
        return empty

    df = history_df.dropna(subset=["Close"]).reset_index(drop=True)
    if df.empty:
        return empty

    latest_close = df["Close"].iloc[-1]
    latest_date = df["Date"].iloc[-1]

    daily = None
    if len(df) >= 2:
        daily = calc_percentage_change(latest_close, df["Close"].iloc[-2])

    def _return_over(days):
        target_date = latest_date - pd.Timedelta(days=days)
        past_close = _closest_close_on_or_before(df, target_date)
        if past_close is None:
            return None
        return calc_percentage_change(latest_close, past_close)

    return {
        "daily": daily,
        "seven_day": _return_over(7),
        "thirty_day": _return_over(30),
        "one_year": _return_over(365),
    }


def calc_volatility(history_df: pd.DataFrame, annualize: bool = True) -> float:
    """
    Calculate historical volatility as the standard deviation of daily
    percentage returns, expressed as a percentage. If annualize=True,
    scales by sqrt(252) (the standard trading-days-per-year convention)
    so it's comparable across different lookback periods.
    Returns None if there isn't enough data (fewer than 2 daily returns).
    """
    if history_df is None or history_df.empty or "Close" not in history_df.columns:
        return None

    closes = history_df["Close"].dropna()
    if len(closes) < 3:
        return None

    daily_returns = closes.pct_change().dropna()
    if daily_returns.empty:
        return None

    volatility = daily_returns.std()
    if annualize:
        volatility *= (252 ** 0.5)

    return float(volatility * 100)


def calc_52_week_range(info: dict, history_df: pd.DataFrame = None) -> dict:
    """
    Get the 52-week high/low. Prefers the figures reported directly by
    Yahoo Finance (info dict); falls back to the max/min of whatever
    historical data we have on hand if those fields are missing.
    """
    high = info.get("fifty_two_week_high") if info else None
    low = info.get("fifty_two_week_low") if info else None

    if high is None and history_df is not None and not history_df.empty:
        high = history_df["Close"].max()
    if low is None and history_df is not None and not history_df.empty:
        low = history_df["Close"].min()

    return {"high": high, "low": low}


def calc_top_movers(snapshot: dict, top_n: int = 3):
    """
    Given a dict of {ticker: stock_info_dict} (as returned by
    stock_api.fetch_watchlist_snapshot), compute each ticker's % change
    from previous close and return (gainers, losers) — each a list of
    (ticker, pct_change) tuples, sorted appropriately, capped at top_n.
    """
    changes = []
    for ticker, info in snapshot.items():
        pct = calc_percentage_change(info.get("current_price"), info.get("previous_close"))
        if pct is not None:
            changes.append((ticker, pct))

    gainers = sorted(changes, key=lambda x: x[1], reverse=True)[:top_n]
    losers = sorted(changes, key=lambda x: x[1])[:top_n]
    return gainers, losers
