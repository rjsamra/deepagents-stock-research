from __future__ import annotations

import json
from typing import Any, Literal

import pandas as pd
import yfinance as yf

from stock_research.config import TICKER_FALLBACKS


def _safe_float(value: Any) -> float | None:
    if value is None:
        return None
    try:
        if pd.isna(value):
            return None
        return float(value)
    except (TypeError, ValueError):
        return None


def _df_to_period_dict(df: pd.DataFrame | None, max_periods: int = 4) -> dict[str, dict[str, float | None]]:
    if df is None or df.empty:
        return {}
    result: dict[str, dict[str, float | None]] = {}
    cols = list(df.columns[:max_periods])
    for col in cols:
        period_key = str(col.date()) if hasattr(col, "date") else str(col)
        row_data: dict[str, float | None] = {}
        for idx in df.index:
            row_data[str(idx)] = _safe_float(df.loc[idx, col])
        result[period_key] = row_data
    return result


def _format_large_number(value: float | None) -> float | None:
    if value is None:
        return None
    return round(value, 4)


def _resolve_ticker(ticker: str) -> tuple[str, dict[str, Any]]:
    """Resolve ticker with fallbacks for renamed/demerged symbols."""
    candidates = [ticker, *TICKER_FALLBACKS.get(ticker.upper(), [])]
    seen: set[str] = set()
    for candidate in candidates:
        if candidate in seen:
            continue
        seen.add(candidate)
        info = yf.Ticker(candidate).info or {}
        if info.get("longName") or info.get("shortName"):
            return candidate, info
    return ticker, yf.Ticker(ticker).info or {}


def get_company_profile(ticker: str) -> str:
    """Get company profile: sector, market cap, valuation, beta, and 52-week range.

    Args:
        ticker: Yahoo Finance ticker (e.g. TMCV.NS, M&M.NS). Legacy TATAMOTORS.NS resolves to TMCV/TMPV.
    """
    resolved, info = _resolve_ticker(ticker)

    profile = {
        "ticker": resolved,
        "requested_ticker": ticker if resolved != ticker else None,
        "name": info.get("longName") or info.get("shortName"),
        "sector": info.get("sector"),
        "industry": info.get("industry"),
        "country": info.get("country"),
        "currency": info.get("currency"),
        "market_cap": info.get("marketCap"),
        "enterprise_value": info.get("enterpriseValue"),
        "trailing_pe": _safe_float(info.get("trailingPE")),
        "forward_pe": _safe_float(info.get("forwardPE")),
        "price_to_book": _safe_float(info.get("priceToBook")),
        "beta": _safe_float(info.get("beta")),
        "dividend_yield": _safe_float(info.get("dividendYield")),
        "fifty_two_week_low": _safe_float(info.get("fiftyTwoWeekLow")),
        "fifty_two_week_high": _safe_float(info.get("fiftyTwoWeekHigh")),
        "current_price": _safe_float(info.get("currentPrice") or info.get("regularMarketPrice")),
        "website": info.get("website"),
    }
    return json.dumps(profile, indent=2)


def get_financials(ticker: str, period: Literal["annual", "quarterly"] = "annual") -> str:
    """Get income statement, balance sheet, and cash flow for the last 4 periods.

    Args:
        ticker: Yahoo Finance ticker (e.g. TATAMOTORS.NS).
        period: 'annual' or 'quarterly'.
    """
    stock = yf.Ticker(ticker)
    freq = "yearly" if period == "annual" else "quarterly"

    try:
        income = stock.get_income_stmt(freq=freq)
    except Exception:
        income = stock.income_stmt if period == "annual" else stock.quarterly_income_stmt

    try:
        balance = stock.get_balance_sheet(freq=freq)
    except Exception:
        balance = stock.balance_sheet if period == "annual" else stock.quarterly_balance_sheet

    try:
        cashflow = stock.get_cashflow(freq=freq)
    except Exception:
        cashflow = stock.cashflow if period == "annual" else stock.quarterly_cashflow

    data = {
        "ticker": ticker,
        "period": period,
        "income_statement": _df_to_period_dict(income),
        "balance_sheet": _df_to_period_dict(balance),
        "cash_flow": _df_to_period_dict(cashflow),
    }
    return json.dumps(data, indent=2, default=str)


def _extract_metrics_from_info(ticker: str, info: dict[str, Any]) -> dict[str, Any]:
    return {
        "ticker": ticker,
        "name": info.get("longName") or info.get("shortName"),
        "revenue": info.get("totalRevenue"),
        "revenue_growth": _safe_float(info.get("revenueGrowth")),
        "gross_margins": _safe_float(info.get("grossMargins")),
        "operating_margins": _safe_float(info.get("operatingMargins")),
        "profit_margins": _safe_float(info.get("profitMargins")),
        "return_on_equity": _safe_float(info.get("returnOnEquity")),
        "return_on_assets": _safe_float(info.get("returnOnAssets")),
        "debt_to_equity": _safe_float(info.get("debtToEquity")),
        "current_ratio": _safe_float(info.get("currentRatio")),
        "trailing_pe": _safe_float(info.get("trailingPE")),
        "forward_pe": _safe_float(info.get("forwardPE")),
        "price_to_book": _safe_float(info.get("priceToBook")),
        "eps_trailing": _safe_float(info.get("trailingEps")),
        "eps_forward": _safe_float(info.get("forwardEps")),
        "earnings_growth": _safe_float(info.get("earningsGrowth")),
        "dividend_yield": _safe_float(info.get("dividendYield")),
        "beta": _safe_float(info.get("beta")),
        "market_cap": info.get("marketCap"),
        "enterprise_value": info.get("enterpriseValue"),
        "ebitda": info.get("ebitda"),
        "total_debt": info.get("totalDebt"),
        "total_cash": info.get("totalCash"),
        "free_cashflow": info.get("freeCashflow"),
    }


def compare_key_metrics(tickers: list[str]) -> str:
    """Compare key financial and valuation metrics across multiple tickers.

    Args:
        tickers: List of Yahoo Finance tickers to compare (e.g. ['TATAMOTORS.NS', 'M&M.NS']).
    """
    comparison = []
    for ticker in tickers:
        resolved, info = _resolve_ticker(ticker)
        comparison.append(_extract_metrics_from_info(resolved, info))

    return json.dumps({"comparison": comparison}, indent=2)


def get_analyst_sentiment(ticker: str) -> str:
    """Get analyst recommendations, price targets, and recommendation trends.

    Args:
        ticker: Yahoo Finance ticker.
    """
    stock = yf.Ticker(ticker)
    info = stock.info or {}

    recommendations = None
    try:
        rec_df = stock.recommendations
        if rec_df is not None and not rec_df.empty:
            recommendations = rec_df.tail(10).reset_index().to_dict(orient="records")
    except Exception:
        pass

    summary = {
        "ticker": ticker,
        "recommendation_key": info.get("recommendationKey"),
        "recommendation_mean": _safe_float(info.get("recommendationMean")),
        "number_of_analyst_opinions": info.get("numberOfAnalystOpinions"),
        "target_mean_price": _safe_float(info.get("targetMeanPrice")),
        "target_high_price": _safe_float(info.get("targetHighPrice")),
        "target_low_price": _safe_float(info.get("targetLowPrice")),
        "current_price": _safe_float(info.get("currentPrice") or info.get("regularMarketPrice")),
        "recent_recommendations": recommendations,
    }
    return json.dumps(summary, indent=2, default=str)


def get_stock_news(ticker: str, limit: int = 8) -> str:
    """Get recent news headlines for a stock from Yahoo Finance.

    Args:
        ticker: Yahoo Finance ticker.
        limit: Maximum number of news items to return.
    """
    stock = yf.Ticker(ticker)
    news_items = []

    try:
        raw_news = stock.get_news(count=limit)
        for item in raw_news[:limit]:
            content = item.get("content", item)
            news_items.append(
                {
                    "title": content.get("title") or item.get("title"),
                    "publisher": content.get("provider", {}).get("displayName")
                    if isinstance(content.get("provider"), dict)
                    else content.get("publisher"),
                    "link": content.get("canonicalUrl", {}).get("url")
                    if isinstance(content.get("canonicalUrl"), dict)
                    else content.get("link") or item.get("link"),
                    "published": content.get("pubDate") or item.get("providerPublishTime"),
                }
            )
    except Exception as exc:
        news_items.append({"error": str(exc)})

    return json.dumps({"ticker": ticker, "news": news_items}, indent=2, default=str)
