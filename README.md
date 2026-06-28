# Stock Research Agent (Deep Agents)

A stock research agent built with [LangChain Deep Agents](https://docs.langchain.com/oss/python/deepagents/overview) and OpenAI. It compares Indian equities (default: **Tata Motors** vs **Mahindra & Mahindra**) using free data from Yahoo Finance and public web sources.

## Disclaimer

This tool provides **research assistance only**, not investment advice. Yahoo Finance data for Indian stocks can be incomplete or delayed. Always verify figures from official filings (BSE/NSE, company IR) before making investment decisions.

## Prerequisites

- Python 3.11+
- OpenAI API key

## Setup

```bash
cd "Deep Agents"
python -m venv .venv
source .venv/bin/activate
pip install -e .
cp .env.example .env
# Edit .env and set OPENAI_API_KEY
```

## Usage

### CLI

```bash
python main.py "Should I invest in Tata Motors or Mahindra?"
python main.py --prompt "Compare TATAMOTORS.NS and M&M.NS on valuation"
```

Outputs are written to `workspace/output/`:

- `comparison_table.md` — side-by-side financial metrics
- `risk_summary.md` — company and sector risks
- `due_diligence.md` — areas to verify before investing
- `research_memo.md` — executive summary with evidence

### Streamlit UI

```bash
streamlit run app.py
```

## Data sources (free)

| Source | Used for |
|--------|----------|
| yfinance | Financials, valuation, analyst ratings, Yahoo news |
| DuckDuckGo | Web search for news and filings |
| Company IR pages | Annual report PDF excerpts |

## Tickers

| Company | NSE ticker | Notes |
|---------|------------|-------|
| Tata Motors (commercial) | `TMCV.NS` | Post-demerger 2025 |
| Tata Motors (passenger) | `TMPV.NS` | Post-demerger 2025 |
| Mahindra & Mahindra | `M&M.NS` | |

## Architecture

The main Deep Agent orchestrates research via `write_todos` and delegates to three subagents:

1. **fundamentals-analyst** — financial statements and key metrics
2. **news-sentiment-analyst** — news and analyst sentiment
3. **risk-analyst** — sector and company-specific risks
