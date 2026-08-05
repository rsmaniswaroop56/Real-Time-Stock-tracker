"""
stock_api.py
Handles all communication with yfinance to fetch stock info and historical data.
"""

import yfinance as yf
import pandas as pd
from utils import period_to_yf_params


class StockDataError(Exception):
    """Raised when stock data cannot be retrieved for a given ticker."""
    pass


def fetch_stock_info(ticker: str) -> dict:
    """
    Fetch current snapshot info for a given ticker symbol.
    Returns a dict with company name, current price, open, previous close,
    day high/low, volume, and market cap.
    Raises StockDataError if the ticker is invalid or data is unavailable.
    """
    ticker = ticker.strip().upper()
    if not ticker:
        raise StockDataError("No ticker symbol provided.")

    try:
        stock = yf.Ticker(ticker)
        info = stock.info
    except Exception as e:
        raise StockDataError(f"Failed to fetch data for '{ticker}': {e}")

    if not info or info.get("regularMarketPrice") is None and info.get("currentPrice") is None:
        # Some tickers return an empty/near-empty info dict when invalid
        if not info or len(info) <= 1:
            raise StockDataError(f"'{ticker}' does not appear to be a valid ticker symbol.")

    current_price = info.get("currentPrice") or info.get("regularMarketPrice")

    return {
        "ticker": ticker,
        "company_name": info.get("longName") or info.get("shortName") or ticker,
        "current_price": current_price,
        "open_price": info.get("open") or info.get("regularMarketOpen"),
        "previous_close": info.get("previousClose") or info.get("regularMarketPreviousClose"),
        "day_high": info.get("dayHigh") or info.get("regularMarketDayHigh"),
        "day_low": info.get("dayLow") or info.get("regularMarketDayLow"),
        "volume": info.get("volume") or info.get("regularMarketVolume"),
        "market_cap": info.get("marketCap"),
        "currency": info.get("currency", "USD"),
        "fifty_two_week_high": info.get("fiftyTwoWeekHigh"),
        "fifty_two_week_low": info.get("fiftyTwoWeekLow"),
        "market_state": info.get("marketState"),
    }


def fetch_exchange_rate(from_currency: str, to_currency: str) -> float:
    """
    Fetch the current exchange rate to convert 1 unit of from_currency into
    to_currency (e.g. fetch_exchange_rate("USD", "INR") -> ~83.0).
    Returns 1.0 immediately if the two currencies are the same (no network call).
    Raises StockDataError if the rate can't be retrieved.
    """
    from_currency = (from_currency or "USD").strip().upper()
    to_currency = (to_currency or "USD").strip().upper()

    if from_currency == to_currency:
        return 1.0

    pair_ticker = f"{from_currency}{to_currency}=X"
    try:
        fx = yf.Ticker(pair_ticker)
        fx_info = fx.info
        rate = fx_info.get("regularMarketPrice") or fx_info.get("previousClose")
        if rate is None:
            hist = fx.history(period="5d")
            if not hist.empty:
                rate = hist["Close"].iloc[-1]
    except Exception as e:
        raise StockDataError(f"Failed to fetch exchange rate for {pair_ticker}: {e}")

    if rate is None:
        raise StockDataError(f"No exchange rate available for {pair_ticker}.")

    return float(rate)


def fetch_historical_data(ticker: str, period_label: str) -> pd.DataFrame:
    """
    Fetch historical price data for a ticker over a given human-friendly period label
    (e.g. "1 Day", "5 Days", "1 Month", "6 Months", "1 Year").
    Returns a DataFrame indexed by datetime with OHLCV columns.
    """
    ticker = ticker.strip().upper()
    if not ticker:
        raise StockDataError("No ticker symbol provided.")

    period, interval = period_to_yf_params(period_label)

    try:
        stock = yf.Ticker(ticker)
        history = stock.history(period=period, interval=interval)
    except Exception as e:
        raise StockDataError(f"Failed to fetch historical data for '{ticker}': {e}")

    if history is None or history.empty:
        raise StockDataError(
            f"No historical data available for '{ticker}' over '{period_label}'."
        )

    history = history.reset_index()
    # yfinance names the datetime column either "Date" or "Datetime" depending on interval
    date_col = "Datetime" if "Datetime" in history.columns else "Date"
    history = history.rename(columns={date_col: "Date"})

    return history[["Date", "Open", "High", "Low", "Close", "Volume"]]


def fetch_historical_data_range(ticker: str, start_date, end_date) -> pd.DataFrame:
    """
    Fetch historical price data for a ticker over an explicit custom date range
    (start_date/end_date as date or datetime objects). Uses a daily interval.
    """
    ticker = ticker.strip().upper()
    if not ticker:
        raise StockDataError("No ticker symbol provided.")
    if start_date >= end_date:
        raise StockDataError("Start date must be before end date.")

    try:
        stock = yf.Ticker(ticker)
        history = stock.history(start=start_date, end=end_date, interval="1d")
    except Exception as e:
        raise StockDataError(f"Failed to fetch historical data for '{ticker}': {e}")

    if history is None or history.empty:
        raise StockDataError(
            f"No historical data available for '{ticker}' between {start_date} and {end_date}."
        )

    history = history.reset_index()
    date_col = "Datetime" if "Datetime" in history.columns else "Date"
    history = history.rename(columns={date_col: "Date"})

    return history[["Date", "Open", "High", "Low", "Close", "Volume"]]


def fetch_multiple_histories(tickers: list, period_label: str) -> dict:
    """
    Fetch historical data for several tickers at once, for comparison charts.
    Returns a dict of {ticker: DataFrame}. Tickers that fail to fetch are
    skipped silently (e.g. typos) rather than failing the whole batch.
    """
    results = {}
    for ticker in tickers:
        try:
            results[ticker.strip().upper()] = fetch_historical_data(ticker, period_label)
        except StockDataError:
            continue
    return results


def fetch_watchlist_snapshot(tickers: list) -> dict:
    """
    Fetch a lightweight current-price snapshot (via fetch_stock_info) for
    several tickers at once — used to compute top gainers/losers across a
    watchlist. Tickers that fail to fetch are skipped rather than failing
    the whole batch.
    """
    snapshot = {}
    for ticker in tickers:
        try:
            snapshot[ticker.strip().upper()] = fetch_stock_info(ticker)
        except StockDataError:
            continue
    return snapshot


def validate_ticker(ticker: str) -> bool:
    """Quick check whether a ticker symbol resolves to real data."""
    try:
        fetch_stock_info(ticker)
        return True
    except StockDataError:
        return False


class Stock:
    """
    Object-oriented representation of a single stock. Wraps the module-level
    fetch functions above so calling code works with a `Stock` object instead
    of passing ticker strings around everywhere — and caches results for the
    lifetime of the instance so re-reading `.info` or `.history` twice in the
    same run doesn't trigger a second network call.

    Example:
        apple = Stock("AAPL")
        apple.info["current_price"]
        apple.get_history("1 Month")
    """

    def __init__(self, ticker: str):
        if not ticker or not ticker.strip():
            raise StockDataError("No ticker symbol provided.")
        self.ticker = ticker.strip().upper()
        self._info = None
        self._history_cache = {}

    @property
    def info(self) -> dict:
        """Lazily fetch and cache the current snapshot info for this stock."""
        if self._info is None:
            self._info = fetch_stock_info(self.ticker)
        return self._info

    def get_history(self, period_label: str) -> pd.DataFrame:
        """Fetch (and cache per period_label) historical OHLCV data."""
        if period_label not in self._history_cache:
            self._history_cache[period_label] = fetch_historical_data(self.ticker, period_label)
        return self._history_cache[period_label]

    def get_history_range(self, start_date, end_date) -> pd.DataFrame:
        """Fetch historical OHLCV data over a custom date range (not cached, since the range varies)."""
        return fetch_historical_data_range(self.ticker, start_date, end_date)

    def refresh(self):
        """Clear cached info/history so the next access re-fetches fresh data."""
        self._info = None
        self._history_cache = {}

    def is_valid(self) -> bool:
        return validate_ticker(self.ticker)

    def __repr__(self):
        return f"Stock('{self.ticker}')"

    def __eq__(self, other):
        return isinstance(other, Stock) and self.ticker == other.ticker

    def __hash__(self):
        return hash(self.ticker)
