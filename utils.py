"""
utils.py
Helper functions for formatting numbers, computing performance stats,
technical indicators, price alerts, and watchlist persistence.
"""

import json
import os
import pandas as pd

WATCHLIST_FILE = "watchlist.json"

# ---------- Currency display ----------

# Symbols for the currencies the app lets the user pick as a *display* currency.
# (Stocks themselves can be denominated in other currencies too — see stock_api.py —
# but these are the two the UI toggle switches between.)
CURRENCY_SYMBOLS = {"USD": "$", "INR": "₹"}


def get_currency_symbol(currency_code: str) -> str:
    """Return the display symbol for a currency code, falling back to the code itself."""
    if not currency_code:
        return "$"
    return CURRENCY_SYMBOLS.get(currency_code.upper(), f"{currency_code.upper()} ")


def convert_amount(value, rate):
    """
    Convert a numeric value using an exchange rate (multiply by rate).
    Returns None if value or rate is missing/invalid, so downstream
    formatting functions can keep showing 'N/A' rather than erroring.
    """
    if value is None or rate is None:
        return None
    try:
        return float(value) * float(rate)
    except (TypeError, ValueError):
        return None


def format_currency(value, currency_symbol="$"):
    """Format a number as currency with 2 decimal places. Returns 'N/A' if value is missing."""
    if value is None or value == "N/A":
        return "N/A"
    try:
        return f"{currency_symbol}{float(value):,.2f}"
    except (ValueError, TypeError):
        return "N/A"


def format_large_number(value):
    """Format large numbers (like volume or market cap) into readable K/M/B/T units."""
    if value is None or value == "N/A":
        return "N/A"
    try:
        value = float(value)
    except (ValueError, TypeError):
        return "N/A"

    abs_value = abs(value)
    if abs_value >= 1_000_000_000_000:
        return f"{value / 1_000_000_000_000:.2f}T"
    elif abs_value >= 1_000_000_000:
        return f"{value / 1_000_000_000:.2f}B"
    elif abs_value >= 1_000_000:
        return f"{value / 1_000_000:.2f}M"
    elif abs_value >= 1_000:
        return f"{value / 1_000:.2f}K"
    else:
        return f"{value:,.0f}"


def calc_percentage_change(current, previous):
    """Return the percentage change between two values, or None if inputs are invalid."""
    try:
        current = float(current)
        previous = float(previous)
        if previous == 0:
            return None
        return ((current - previous) / previous) * 100
    except (ValueError, TypeError):
        return None


def calc_performance_summary(history_df: pd.DataFrame):
    """
    Given a historical price DataFrame with a 'Close' column,
    return a dict with highest, lowest, average close, and % gain/loss
    over the period (first close -> last close).
    """
    if history_df is None or history_df.empty or "Close" not in history_df.columns:
        return {
            "highest": None,
            "lowest": None,
            "average": None,
            "pct_change": None,
        }

    closes = history_df["Close"].dropna()
    if closes.empty:
        return {
            "highest": None,
            "lowest": None,
            "average": None,
            "pct_change": None,
        }

    highest = closes.max()
    lowest = closes.min()
    average = closes.mean()
    first_close = closes.iloc[0]
    last_close = closes.iloc[-1]
    pct_change = calc_percentage_change(last_close, first_close)

    return {
        "highest": highest,
        "lowest": lowest,
        "average": average,
        "pct_change": pct_change,
    }


def period_to_yf_params(period_label: str):
    """
    Map a human-friendly period label to yfinance (period, interval) parameters.
    """
    mapping = {
        "1 Day": ("1d", "5m"),
        "5 Days": ("5d", "15m"),
        "1 Month": ("1mo", "1d"),
        "6 Months": ("6mo", "1d"),
        "1 Year": ("1y", "1d"),
    }
    return mapping.get(period_label, ("1mo", "1d"))


# ---------- Watchlist persistence ----------

def load_watchlist(default=None):
    """
    Load the saved watchlist from a local JSON file. Falls back to a
    default list (or a small starter list) if the file doesn't exist yet
    or can't be read.
    """
    if default is None:
        default = ["AAPL", "MSFT", "TCS.NS", "INFY.NS"]

    if not os.path.exists(WATCHLIST_FILE):
        return list(default)

    try:
        with open(WATCHLIST_FILE, "r") as f:
            data = json.load(f)
        if isinstance(data, list):
            return data
        return list(default)
    except (json.JSONDecodeError, OSError):
        return list(default)


def save_watchlist(watchlist):
    """Persist the watchlist to a local JSON file. Fails silently on error."""
    try:
        with open(WATCHLIST_FILE, "w") as f:
            json.dump(watchlist, f)
    except OSError:
        pass


# ---------- Technical indicators ----------

def add_technical_indicators(history_df: pd.DataFrame, sma_window=20, ema_window=20) -> pd.DataFrame:
    """
    Return a copy of history_df with SMA_<window> and EMA_<window> columns
    added, computed on the 'Close' price. Safe to call on short DataFrames
    (values will just be NaN until enough data points exist).
    """
    if history_df is None or history_df.empty or "Close" not in history_df.columns:
        return history_df

    df = history_df.copy()
    df[f"SMA_{sma_window}"] = df["Close"].rolling(window=sma_window, min_periods=1).mean()
    df[f"EMA_{ema_window}"] = df["Close"].ewm(span=ema_window, adjust=False).mean()
    return df


# ---------- Price alerts ----------

def check_price_alert(current_price, target_price, direction="above"):
    """
    Check whether the current price has crossed a target price.
    direction: "above" triggers when current_price >= target_price,
               "below" triggers when current_price <= target_price.
    Returns True if the alert condition is met, else False.
    """
    if current_price is None or target_price is None:
        return False
    try:
        current_price = float(current_price)
        target_price = float(target_price)
    except (TypeError, ValueError):
        return False

    if direction == "above":
        return current_price >= target_price
    elif direction == "below":
        return current_price <= target_price
    return False


# ---------- Multi-stock comparison ----------

def normalize_to_percentage(history_df: pd.DataFrame) -> pd.Series:
    """
    Convert a 'Close' price series into a % change series relative to its
    first value, so multiple stocks can be compared on the same scale
    regardless of their absolute price.
    """
    if history_df is None or history_df.empty or "Close" not in history_df.columns:
        return pd.Series(dtype=float)

    closes = history_df["Close"]
    first_valid = closes.dropna().iloc[0] if not closes.dropna().empty else None
    if not first_valid:
        return pd.Series(dtype=float)

    return ((closes - first_valid) / first_valid) * 100


# ---------- Market status ----------

def format_market_status(market_state: str) -> str:
    """
    Convert yfinance's raw marketState value (e.g. 'REGULAR', 'CLOSED',
    'PRE', 'POST') into a friendly, human-readable label with an emoji.
    """
    if not market_state:
        return "⚪ Unknown"

    mapping = {
        "REGULAR": "🟢 Market Open",
        "CLOSED": "🔴 Market Closed",
        "PRE": "🟡 Pre-Market",
        "PREPRE": "🟡 Pre-Market",
        "POST": "🟡 After-Hours",
        "POSTPOST": "🟡 After-Hours",
    }
    return mapping.get(market_state.upper(), f"⚪ {market_state}")


# ---------- Object-oriented Watchlist & PriceAlert ----------

class Watchlist:
    """
    Object-oriented wrapper around the user's saved tickers. Handles adding,
    removing, and automatically persisting to disk (via load_watchlist /
    save_watchlist) so calling code never has to remember to save manually.

    Supports iteration and membership tests directly, so it drops into
    existing code like `for ticker in watchlist:` or `if t in watchlist:`
    exactly like a plain list would.
    """

    def __init__(self, tickers=None):
        self._tickers = list(tickers) if tickers is not None else load_watchlist()

    @property
    def tickers(self):
        return list(self._tickers)

    def add(self, ticker: str) -> bool:
        """Add a ticker if it's not already present. Returns True if it was added."""
        ticker = ticker.strip().upper()
        if not ticker or ticker in self._tickers:
            return False
        self._tickers.append(ticker)
        self.save()
        return True

    def remove(self, ticker: str) -> bool:
        """Remove a ticker if present. Returns True if it was removed."""
        ticker = ticker.strip().upper()
        if ticker not in self._tickers:
            return False
        self._tickers.remove(ticker)
        self.save()
        return True

    def save(self):
        save_watchlist(self._tickers)

    def __iter__(self):
        return iter(self._tickers)

    def __contains__(self, ticker):
        return ticker in self._tickers

    def __len__(self):
        return len(self._tickers)

    def __repr__(self):
        return f"Watchlist({self._tickers})"


class PriceAlert:
    """
    Represents a single price-alert condition (e.g. "notify me when AAPL
    goes above $220"). Encapsulates the comparison logic and the message
    formatting together, instead of scattering both across the UI code.
    """

    def __init__(self, target_price: float, direction: str = "above", currency_symbol: str = "$"):
        self.target_price = target_price
        self.direction = direction
        self.currency_symbol = currency_symbol

    def is_triggered(self, current_price) -> bool:
        return check_price_alert(current_price, self.target_price, self.direction)

    def message(self, ticker: str, current_price) -> str:
        return (
            f"🔔 Alert triggered: {ticker} is now {format_currency(current_price, self.currency_symbol)}, "
            f"which is {self.direction} your target of {format_currency(self.target_price, self.currency_symbol)}."
        )

    def __repr__(self):
        return f"PriceAlert(target={self.target_price}, direction='{self.direction}')"
