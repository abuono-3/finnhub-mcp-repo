# Finnhub MCP Server

A [Model Context Protocol](https://modelcontextprotocol.io/) server that gives AI agents structured access to real-time market data from [Finnhub](https://finnhub.io). Built for Claude Desktop, this MCP powers automated market briefings, trading frameworks, and financial content pipelines — replacing fragile web scraping with reliable, typed API calls.

## Why This Exists

Most AI-powered market analysis relies on web search — slow, inconsistent, and impossible to automate reliably. This MCP server gives Claude direct access to Finnhub's financial data API, returning structured JSON that agents can reason over, compare, and publish without manual intervention.

In production, this server powers daily pre-market briefings, earnings intelligence reports, and insider activity analysis — all running on scheduled automation with zero human input.

## Tools

| Tool | Description | Example Query |
|------|-------------|---------------|
| `get_quote` | Real-time price, volume, change, high/low | "What's NVDA trading at?" |
| `get_earnings_calendar` | Upcoming earnings dates + EPS estimates | "Who reports this week?" |
| `get_insider_transactions` | Form 4 filings — who bought/sold, price, share count | "Show me AAPL insider buying" |
| `get_company_news` | Headlines with source, summary, URL | "Latest news on TSLA" |
| `get_financials` | P/E, revenue, margins, market cap, 52-week range | "Give me MSFT's key metrics" |
| `get_insider_sentiment` | MSPR score (-100 to 100) — predictive 30-90 day signal | "What's insider sentiment on AAPL?" |

### Insider Sentiment (MSPR)

The Monthly Share Purchase Ratio aggregates insider buying and selling into a single score from -100 (heavy selling) to 100 (heavy buying). Academic research shows MSPR is predictive of 30-90 day price direction — insiders consistently outperform the market on their own stock. Most retail investors never look at this data.

## Quick Start

### 1. Get a Finnhub API Key

Sign up at [finnhub.io](https://finnhub.io) — the free tier provides 60 API calls per minute, which is more than enough for most use cases.

### 2. Clone and Install

```bash
git clone https://github.com/abuono-3/finnhub-mcp-repo.git
cd finnhub-mcp-repo
pip install -e .
```

### 3. Configure Environment

```bash
cp .env.example .env
# Edit .env and add your FINNHUB_API_KEY
```

### 4. Add to Claude Desktop

Add this to your Claude Desktop MCP config (`claude_desktop_config.json`):

```json
{
  "mcpServers": {
    "finnhub": {
      "command": "finnhub-mcp",
      "env": {
        "FINNHUB_API_KEY": "your_key_here"
      }
    }
  }
}
```

## Architecture

```
finnhub-mcp-repo/
├── src/
│   └── finnhub_mcp/
│       ├── __init__.py
│       └── server.py          # All 6 tools + async HTTP client
├── .env.example               # Template for API key config
├── .gitignore
├── pyproject.toml              # Package config + entry point
└── README.md
```

- **Transport:** stdio (local execution, zero hosting cost)
- **Runtime:** Python 3.10+
- **Dependencies:** `mcp[cli]`, `httpx`, `python-dotenv`
- **API tier:** Finnhub free (60 calls/min)
- **Entry point:** `finnhub-mcp` CLI command via `pyproject.toml` scripts

## Example Output

```json
{
  "symbol": "NVDA",
  "current_price": 117.06,
  "change": 1.84,
  "percent_change": 1.597,
  "high": 117.19,
  "low": 114.50,
  "open": 115.43,
  "previous_close": 115.22
}
```

## Roadmap

- [ ] FRED MCP — Federal Reserve economic data (GDP, CPI, rates, employment)
- [ ] Perplexity Sonar API MCP — search-grounded LLM for research augmentation

## License

MIT
