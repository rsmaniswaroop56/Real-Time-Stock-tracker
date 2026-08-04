# Real-Time Stock Tracker

A **Python project** (Streamlit for the UI) that demonstrates core programming skills through an
object-oriented design — `Stock`, `Watchlist`, and `PriceAlert` classes — rather than a loose
collection of functions. It searches stocks, tracks live prices, and displays candlestick charts,
returns, a persistent watchlist, price alerts, and multi-stock comparison.

## Interface

The dashboard uses a trading-terminal theme (`ui.py`) instead of Streamlit's plain default look —
navy/dark or clean/light (your choice, via a **Theme** toggle at the top of the sidebar), with
monospaced prices (JetBrains Mono, like real trading platforms use for price alignment), green/red
for gains/losses, and a **live scrolling ticker tape** at the top showing your watchlist's prices
and % change, similar to what you'd see on Yahoo Finance or CNBC. All charts (`charts.py`) restyle
themselves to match whichever theme is active, so nothing looks mismatched.

## What makes this a "Python project" and not just a dashboard

Most beginner stock-tracker projects are one flat script that calls an API and prints results.
This one is built around three real classes, each demonstrating a distinct OOP concept:

| Class | File | Demonstrates |
|---|---|---|
| `Stock` | `stock_api.py` | **Encapsulation** — a ticker's data-fetching and its own cache live together; `Stock("AAPL").info` and `.get_history(...)` read naturally, and repeated calls reuse cached data instead of re-fetching |
| `Watchlist` | `utils.py` | **Abstraction + operator overloading** — implements `__iter__`, `__contains__`, `__len__` so it's used exactly like a list (`for t in watchlist`, `"AAPL" in watchlist`) while transparently persisting to disk on every change |
| `PriceAlert` | `utils.py` | **Single-responsibility design** — bundles a condition (`is_triggered`) and its human-readable message (`message`) into one object instead of scattering that logic across the UI code |

Combined with proper exception handling (`StockDataError`, custom and caught explicitly rather
than letting the app crash), type-hinted function signatures, and a clean multi-module structure,
this is meant to show real Python programming ability — not just familiarity with an API.

## Setup

```bash
cd stock_tracker
pip install -r requirements.txt
```

## Run

```bash
streamlit run app.py
```

## Features & Usage

- **Search** — enter a ticker in the sidebar (e.g. `AAPL`, `TSLA`, `MSFT`, `TCS.NS`, `INFY.NS`).
  Indian stocks need an exchange suffix: `.NS` for NSE, `.BO` for BSE.
- **Stock overview** — current price, change %, open, previous close, day high/low, volume,
  market cap, 52-week high/low, and market status (🟢 Open / 🔴 Closed / 🟡 Pre/After-Hours).
- **Historical period** — 1 Day, 5 Days, 1 Month, 6 Months, 1 Year, or a **custom date range**
  (toggle "Use custom date range" in the sidebar).
- **Price Analysis tab** — switch between a **line chart** and a **candlestick (OHLC) chart**;
  overlay **SMA (20)** / **EMA (20)** on either.
- **Volume tab** — trading volume bar chart over the selected period.
- **Returns & Volatility tab** — daily, 7-day, 30-day, and 1-year % returns; annualized
  historical volatility; and the 52-week high/low range. Returns show "insufficient history"
  rather than a misleading number when the selected period doesn't cover enough data.
- **Compare tab** — overlay the active ticker against other watchlist stocks on one normalized
  (% change) chart, so stocks at very different price levels can be compared fairly.
- **Watchlist** — save/remove tickers (persisted to `watchlist.json`, survives restarts); click
  a saved ticker to jump to it.
- **Top Gainers / Losers** — sidebar panel showing the best/worst performers in your watchlist
  right now, by % change from previous close.
- **Price Alert** — set a target price and direction (above/below); a banner appears on the
  dashboard when the current price crosses it. (In-app only — not a push/email notification.)
- **Auto-refresh** — poll for the latest price every 30 or 60 seconds.
- **CSV export** — download the historical data behind the current chart.

## Project Structure

```
stock_tracker/
├── app.py            # Streamlit UI and page layout
├── stock_api.py        # yfinance data fetching + error handling
├── analysis.py           # Returns, volatility, 52-week range, top movers
├── charts.py              # Plotly chart builders (line, candlestick, volume, comparison)
├── ui.py                    # Dark theme CSS + scrolling ticker tape component
├── utils.py                  # Formatting, watchlist persistence, indicators, alerts, market status
├── requirements.txt
├── watchlist.json      # auto-created on first run to persist your watchlist
└── assets/
```

## Notes

- Data comes from Yahoo Finance via `yfinance`, so prices are typically delayed ~15 minutes
  (standard for free data sources), not true tick-by-tick.
- **Volatility** is the standard deviation of daily % returns, annualized by √252 (the usual
  trading-days-per-year convention) so it's comparable across different lookback periods.
  Higher = more price fluctuation/risk; lower = more stable.
- **Returns** are calculated using the closest available trading day on or before each target
  lookback date (7/30/365 calendar days back) — not naive row-counting — so they stay accurate
  even with gaps for weekends/holidays.
- **Price alerts** are checked only when the page loads or refreshes (including auto-refresh);
  this is an in-dashboard visual banner, not a background notification system.
- The watchlist persists across restarts via `watchlist.json`, auto-created next to the app.
  Delete that file to reset to the default starter list.
