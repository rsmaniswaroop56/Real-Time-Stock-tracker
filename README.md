# Real-Time Stock Price Tracker

An interactive Streamlit dashboard for searching stocks, viewing live prices, and analyzing historical performance.

## Setup

```bash
cd stock_tracker
pip install -r requirements.txt
```

## Run

```bash
streamlit run app.py
```

## Usage

- Enter a ticker symbol in the sidebar (e.g. `AAPL`, `TSLA`, `MSFT`, `TCS.NS`, `INFY.NS`).
  - Note: Indian stocks on yfinance need an exchange suffix — `.NS` for NSE, `.BO` for BSE.
- Pick a historical period (1 Day, 5 Days, 1 Month, 6 Months, 1 Year).
- Toggle "Auto-refresh" in the sidebar to poll for the latest price every 30 or 60 seconds.
- Star a ticker to save it to your watchlist (click a name in the watchlist to jump to it). The
  watchlist is now saved to `watchlist.json` next to the app, so it survives a restart.
- Turn on **SMA (20)** / **EMA (20)** in the sidebar to overlay moving averages on the price chart.
- Turn on a **Price Alert** in the sidebar (above/below a target price) — a banner appears on the
  dashboard when the current price crosses it.
- Open the **Compare** tab to overlay the active ticker against other watchlist stocks on a single
  normalized (% change) chart — useful for judging relative performance regardless of price scale.
- Use the "Download historical data as CSV" button to export the chart's underlying data.

## Project Structure

```
stock_tracker/
├── app.py            # Streamlit UI and app logic
├── stock_api.py       # yfinance data fetching + error handling
├── charts.py          # Plotly chart builders
├── utils.py           # Formatting & performance-summary helpers
├── requirements.txt
├── watchlist.json     # auto-created on first run to persist your watchlist
└── assets/
```

## Notes

- Data comes from Yahoo Finance via `yfinance`, so prices may be delayed slightly (typically 15 minutes for free data).
- The watchlist now persists across restarts via `watchlist.json` (auto-created next to the app). Delete that file to reset to the default starter list.
