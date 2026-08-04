"""
charts.py
Builds Plotly charts for historical stock price visualization, styled to
match the dashboard's active theme (dark or light — see ui.py).
"""

import plotly.graph_objects as go
import pandas as pd


def _apply_theme(fig: go.Figure, theme: str = "dark") -> go.Figure:
    """Apply the dashboard's active theme consistently across all charts."""
    from ui import get_chart_theme_colors
    colors = get_chart_theme_colors(theme)
    fig.update_layout(
        template=colors["template"],
        paper_bgcolor=colors["bg"],
        plot_bgcolor=colors["bg"],
        font=dict(color=colors["text"], family="Inter, sans-serif"),
    )
    fig.update_xaxes(gridcolor=colors["grid"], zerolinecolor=colors["grid"])
    fig.update_yaxes(gridcolor=colors["grid"], zerolinecolor=colors["grid"])
    return fig


def plot_price_history(df: pd.DataFrame, ticker: str, period_label: str,
                        show_sma=False, show_ema=False, theme: str = "dark",
                        currency_symbol: str = "$") -> go.Figure:
    """
    Build a line chart of closing prices over time, with a shaded fill
    and a color that reflects overall gain (green) or loss (red).
    Optionally overlays SMA/EMA lines if those columns exist on df
    (see utils.add_technical_indicators) and the corresponding flag is True.
    """
    if df is None or df.empty:
        fig = go.Figure()
        fig.update_layout(title=f"No data available for {ticker}")
        return _apply_theme(fig, theme)

    first_close = df["Close"].iloc[0]
    last_close = df["Close"].iloc[-1]
    line_color = "#16a34a" if last_close >= first_close else "#dc2626"
    fill_color = "rgba(22, 163, 74, 0.1)" if last_close >= first_close else "rgba(220, 38, 38, 0.1)"

    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=df["Date"],
            y=df["Close"],
            mode="lines",
            name="Close Price",
            line=dict(color=line_color, width=2),
            fill="tozeroy",
            fillcolor=fill_color,
        )
    )

    if show_sma:
        sma_col = next((c for c in df.columns if c.startswith("SMA_")), None)
        if sma_col:
            fig.add_trace(
                go.Scatter(
                    x=df["Date"], y=df[sma_col], mode="lines", name=sma_col,
                    line=dict(color="#f59e0b", width=1.5, dash="dot"),
                )
            )

    if show_ema:
        ema_col = next((c for c in df.columns if c.startswith("EMA_")), None)
        if ema_col:
            fig.add_trace(
                go.Scatter(
                    x=df["Date"], y=df[ema_col], mode="lines", name=ema_col,
                    line=dict(color="#8b5cf6", width=1.5, dash="dash"),
                )
            )

    fig.update_layout(
        title=f"{ticker} — {period_label} Price Trend",
        xaxis_title="Date",
        yaxis_title=f"Price ({currency_symbol})",
        height=450,
        margin=dict(l=40, r=40, t=60, b=40),
        hovermode="x unified",
    )
    fig.update_yaxes(rangemode="tozero" if False else "normal")

    return _apply_theme(fig, theme)


def plot_comparison_chart(histories: dict, period_label: str, theme: str = "dark") -> go.Figure:
    """
    Overlay multiple tickers' performance on one chart, normalized to
    % change from the start of the period so stocks with very different
    absolute prices can be compared directly.
    `histories` is a dict of {ticker: DataFrame}.
    """
    from utils import normalize_to_percentage

    fig = go.Figure()
    palette = ["#2563eb", "#16a34a", "#dc2626", "#f59e0b", "#8b5cf6", "#0891b2"]

    if not histories:
        fig.update_layout(title="No tickers to compare")
        return _apply_theme(fig, theme)

    for i, (ticker, df) in enumerate(histories.items()):
        if df is None or df.empty:
            continue
        pct_series = normalize_to_percentage(df)
        fig.add_trace(
            go.Scatter(
                x=df["Date"],
                y=pct_series,
                mode="lines",
                name=ticker,
                line=dict(color=palette[i % len(palette)], width=2),
            )
        )

    fig.update_layout(
        title=f"Relative Performance — {period_label} (% change)",
        xaxis_title="Date",
        yaxis_title="% Change",
        height=450,
        margin=dict(l=40, r=40, t=60, b=40),
        hovermode="x unified",
    )
    from ui import get_chart_theme_colors
    fig.add_hline(y=0, line_dash="dot", line_color=get_chart_theme_colors(theme)["grid"])
    return _apply_theme(fig, theme)


def plot_candlestick_chart(df: pd.DataFrame, ticker: str, period_label: str,
                            show_sma=False, show_ema=False, theme: str = "dark",
                            currency_symbol: str = "$") -> go.Figure:
    """
    Build a candlestick (OHLC) chart — the standard professional view for
    price action, showing open/high/low/close per period rather than just
    the closing line. Optionally overlays SMA/EMA lines.
    """
    required_cols = {"Open", "High", "Low", "Close"}
    if df is None or df.empty or not required_cols.issubset(df.columns):
        fig = go.Figure()
        fig.update_layout(title=f"No data available for {ticker}")
        return _apply_theme(fig, theme)

    fig = go.Figure()
    fig.add_trace(
        go.Candlestick(
            x=df["Date"],
            open=df["Open"],
            high=df["High"],
            low=df["Low"],
            close=df["Close"],
            name="Price",
            increasing_line_color="#16a34a",
            decreasing_line_color="#dc2626",
        )
    )

    if show_sma:
        sma_col = next((c for c in df.columns if c.startswith("SMA_")), None)
        if sma_col:
            fig.add_trace(
                go.Scatter(
                    x=df["Date"], y=df[sma_col], mode="lines", name=sma_col,
                    line=dict(color="#f59e0b", width=1.5, dash="dot"),
                )
            )

    if show_ema:
        ema_col = next((c for c in df.columns if c.startswith("EMA_")), None)
        if ema_col:
            fig.add_trace(
                go.Scatter(
                    x=df["Date"], y=df[ema_col], mode="lines", name=ema_col,
                    line=dict(color="#8b5cf6", width=1.5, dash="dash"),
                )
            )

    fig.update_layout(
        title=f"{ticker} — {period_label} Candlestick Chart",
        xaxis_title="Date",
        yaxis_title=f"Price ({currency_symbol})",
        height=450,
        margin=dict(l=40, r=40, t=60, b=40),
        xaxis_rangeslider_visible=False,
    )
    return _apply_theme(fig, theme)


def plot_volume(df: pd.DataFrame, ticker: str, theme: str = "dark") -> go.Figure:
    """Build a bar chart of trading volume over time."""
    if df is None or df.empty:
        fig = go.Figure()
        fig.update_layout(title=f"No volume data available for {ticker}")
        return _apply_theme(fig, theme)

    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            x=df["Date"],
            y=df["Volume"],
            name="Volume",
            marker_color="#3b82f6",
        )
    )
    fig.update_layout(
        title=f"{ticker} — Trading Volume",
        xaxis_title="Date",
        yaxis_title="Volume",
        height=250,
        margin=dict(l=40, r=40, t=50, b=40),
    )
    return _apply_theme(fig, theme)
