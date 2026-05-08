"""
Finnhub MCP Server
==================
6 tools exposing Finnhub market data via the Model Context Protocol.

Tools:
  - get_quote: Real-time price, volume, % change
  - get_earnings_calendar: Upcoming earnings dates + EPS estimates
  - get_insider_transactions: Form 4 filings by symbol
  - get_company_news: Headlines with sentiment
  - get_financials: Key metrics (P/E, revenue, margins)
  - get_insider_sentiment: MSPR score (-100 to 100)
"""

import os
import json
from datetime import datetime, timedelta

import httpx
from dotenv import load_dotenv
from mcp.server.fastmcp import FastMCP

load_dotenv()

FINNHUB_API_KEY = os.getenv("FINNHUB_API_KEY")
BASE_URL = "https://finnhub.io/api/v1"

mcp = FastMCP(
    "finnhub-mcp",
    instructions="Finnhub market data — quotes, earnings, insider trades, sentiment, financials, and company news.",
)

# --- HTTP Client ---

async def _get(endpoint: str, params: dict = None) -> dict | list:
    """Make authenticated GET request to Finnhub API."""
    if not FINNHUB_API_KEY:
        return {"error": "FINNHUB_API_KEY not set. Add it to your .env file."}

    params = params or {}
    params["token"] = FINNHUB_API_KEY

    async with httpx.AsyncClient() as client:
        response = await client.get(f"{BASE_URL}/{endpoint}", params=params)
        response.raise_for_status()
        return response.json()


# --- Tool 1: get_quote ---

@mcp.tool()
async def get_quote(symbol: str) -> str:
    """Get real-time stock quote — current price, change, percent change, high, low, open, previous close, volume.

    Args:
        symbol: Stock ticker symbol (e.g., AAPL, MSFT, NVDA)
    """
    data = await _get("quote", {"symbol": symbol.upper()})

    if isinstance(data, dict) and "error" in data:
        return json.dumps(data)

    return json.dumps({
        "symbol": symbol.upper(),
        "current_price": data.get("c"),
        "change": data.get("d"),
        "percent_change": data.get("dp"),
        "high": data.get("h"),
        "low": data.get("l"),
        "open": data.get("o"),
        "previous_close": data.get("pc"),
        "timestamp": data.get("t"),
    }, indent=2)


# --- Tool 2: get_earnings_calendar ---

@mcp.tool()
async def get_earnings_calendar(from_date: str = "", to_date: str = "", symbol: str = "") -> str:
    """Get upcoming and recent earnings releases with EPS estimates and actuals.

    Args:
        from_date: Start date (YYYY-MM-DD). Defaults to today.
        to_date: End date (YYYY-MM-DD). Defaults to 7 days from now.
        symbol: Optional ticker to filter for a specific company.
    """
    if not from_date:
        from_date = datetime.now().strftime("%Y-%m-%d")
    if not to_date:
        to_date = (datetime.now() + timedelta(days=7)).strftime("%Y-%m-%d")

    params = {"from": from_date, "to": to_date}
    if symbol:
        params["symbol"] = symbol.upper()

    data = await _get("calendar/earnings", params)

    if isinstance(data, dict) and "error" in data:
        return json.dumps(data)

    earnings = data.get("earningsCalendar", [])

    results = []
    for item in earnings[:50]:  # Cap at 50 to avoid huge responses
        results.append({
            "symbol": item.get("symbol"),
            "date": item.get("date"),
            "hour": item.get("hour"),  # bmo = before market open, amc = after market close
            "eps_estimate": item.get("epsEstimate"),
            "eps_actual": item.get("epsActual"),
            "revenue_estimate": item.get("revenueEstimate"),
            "revenue_actual": item.get("revenueActual"),
            "quarter": item.get("quarter"),
            "year": item.get("year"),
        })

    return json.dumps({"count": len(results), "earnings": results}, indent=2)


# --- Tool 3: get_insider_transactions ---

@mcp.tool()
async def get_insider_transactions(symbol: str, from_date: str = "", to_date: str = "") -> str:
    """Get insider transactions (Form 4 filings) for a company — who bought/sold, how much, at what price.

    Args:
        symbol: Stock ticker symbol (e.g., AAPL)
        from_date: Start date (YYYY-MM-DD). Defaults to 90 days ago.
        to_date: End date (YYYY-MM-DD). Defaults to today.
    """
    if not from_date:
        from_date = (datetime.now() - timedelta(days=90)).strftime("%Y-%m-%d")
    if not to_date:
        to_date = datetime.now().strftime("%Y-%m-%d")

    data = await _get("stock/insider-transactions", {
        "symbol": symbol.upper(),
        "from": from_date,
        "to": to_date,
    })

    if isinstance(data, dict) and "error" in data:
        return json.dumps(data)

    transactions = data.get("data", [])

    results = []
    for txn in transactions[:30]:
        results.append({
            "name": txn.get("name"),
            "share": txn.get("share"),
            "change": txn.get("change"),
            "filing_date": txn.get("filingDate"),
            "transaction_date": txn.get("transactionDate"),
            "transaction_code": txn.get("transactionCode"),  # P=purchase, S=sale
            "transaction_price": txn.get("transactionPrice"),
        })

    return json.dumps({
        "symbol": symbol.upper(),
        "count": len(results),
        "transactions": results
    }, indent=2)


# --- Tool 4: get_company_news ---

@mcp.tool()
async def get_company_news(symbol: str, from_date: str = "", to_date: str = "") -> str:
    """Get recent news articles for a company with headline, source, summary, and URL.

    Args:
        symbol: Stock ticker symbol (e.g., TSLA)
        from_date: Start date (YYYY-MM-DD). Defaults to 7 days ago.
        to_date: End date (YYYY-MM-DD). Defaults to today.
    """
    if not from_date:
        from_date = (datetime.now() - timedelta(days=7)).strftime("%Y-%m-%d")
    if not to_date:
        to_date = datetime.now().strftime("%Y-%m-%d")

    data = await _get("company-news", {
        "symbol": symbol.upper(),
        "from": from_date,
        "to": to_date,
    })

    if isinstance(data, dict) and "error" in data:
        return json.dumps(data)

    results = []
    for article in data[:20]:  # Cap at 20 articles
        results.append({
            "headline": article.get("headline"),
            "source": article.get("source"),
            "summary": article.get("summary"),
            "url": article.get("url"),
            "datetime": article.get("datetime"),
            "category": article.get("category"),
        })

    return json.dumps({
        "symbol": symbol.upper(),
        "count": len(results),
        "articles": results
    }, indent=2)


# --- Tool 5: get_financials ---

@mcp.tool()
async def get_financials(symbol: str) -> str:
    """Get key financial metrics — P/E ratio, market cap, 52-week high/low, revenue, margins, EPS, dividend yield.

    Args:
        symbol: Stock ticker symbol (e.g., GOOGL)
    """
    data = await _get("stock/metric", {
        "symbol": symbol.upper(),
        "metric": "all",
    })

    if isinstance(data, dict) and "error" in data:
        return json.dumps(data)

    metrics = data.get("metric", {})

    return json.dumps({
        "symbol": symbol.upper(),
        "pe_ratio": metrics.get("peBasicExclExtraTTM"),
        "pe_forward": metrics.get("forwardPE"),
        "market_cap": metrics.get("marketCapitalization"),
        "52_week_high": metrics.get("52WeekHigh"),
        "52_week_low": metrics.get("52WeekLow"),
        "revenue_ttm": metrics.get("revenueTTM"),
        "gross_margin": metrics.get("grossMarginTTM"),
        "operating_margin": metrics.get("operatingMarginTTM"),
        "net_margin": metrics.get("netProfitMarginTTM"),
        "eps_ttm": metrics.get("epsBasicExclExtraItemsTTM"),
        "dividend_yield": metrics.get("dividendYieldIndicatedAnnual"),
        "beta": metrics.get("beta"),
        "roe": metrics.get("roeTTM"),
        "debt_to_equity": metrics.get("totalDebt/totalEquityQuarterly"),
    }, indent=2)


# --- Tool 6: get_insider_sentiment ---

@mcp.tool()
async def get_insider_sentiment(symbol: str) -> str:
    """Get insider sentiment (MSPR) for a company — aggregated score from -100 (most negative) to 100 (most positive). Predictive of 30-90 day price moves.

    Args:
        symbol: Stock ticker symbol (e.g., AAPL)
    """
    data = await _get("stock/insider-sentiment", {
        "symbol": symbol.upper(),
        "from": (datetime.now() - timedelta(days=365)).strftime("%Y-%m-%d"),
        "to": datetime.now().strftime("%Y-%m-%d"),
    })

    if isinstance(data, dict) and "error" in data:
        return json.dumps(data)

    sentiment_data = data.get("data", [])

    results = []
    for item in sentiment_data[-12:]:  # Last 12 months
        results.append({
            "year": item.get("year"),
            "month": item.get("month"),
            "change": item.get("change"),
            "mspr": item.get("mspr"),
        })

    return json.dumps({
        "symbol": symbol.upper(),
        "description": "MSPR (Monthly Share Purchase Ratio) ranges from -100 (heavy selling) to 100 (heavy buying). Signals potential 30-90 day price direction.",
        "monthly_sentiment": results,
    }, indent=2)


# --- Entry Point ---

def main():
    """Run the Finnhub MCP server via stdio."""
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()