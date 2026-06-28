# Understanding This Project

A plain-language guide to how the **Stock Research Agent** works, what **Deep Agents** provides, and how the pieces fit together.

> **Disclaimer:** This tool provides research assistance only, not investment advice. Always verify figures from official filings (BSE/NSE, company IR) before making investment decisions.

---

## What This Project Does

You ask a research question — for example:

> *"Should I invest in Tata Motors or Mahindra?"*

The agent:

1. Plans the research
2. Pulls real data from Yahoo Finance and the web
3. Delegates specialized analysis to subagents
4. Writes four markdown reports to `workspace/output/`

It does **not** tell you to buy or sell. It produces structured research for a human to review.

---

## High-Level Architecture

```
┌─────────────────────────────────────────────────────────────┐
│  Entry points                                               │
│  main.py (CLI)          app.py (Streamlit UI)               │
└──────────────────────────┬──────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────┐
│  stock_research/agent.py                                    │
│  create_stock_research_agent() → LangChain Deep Agent       │
└──────────────────────────┬──────────────────────────────────┘
                           │
          ┌────────────────┼────────────────┐
          ▼                ▼                ▼
   ┌─────────────┐  ┌─────────────┐  ┌─────────────┐
   │ fundamentals│  │ news-       │  │ risk-       │
   │ -analyst    │  │ sentiment-  │  │ analyst     │
   │ (subagent)  │  │ analyst     │  │ (subagent)  │
   └──────┬──────┘  └──────┬──────┘  └──────┬──────┘
          │                │                │
          └────────────────┼────────────────┘
                           ▼
┌─────────────────────────────────────────────────────────────┐
│  Tools (stock_research/tools/)                              │
│  financials.py · web.py · reports.py                        │
└──────────────────────────┬──────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────┐
│  External data                                              │
│  Yahoo Finance · DuckDuckGo · Company IR PDFs               │
└──────────────────────────┬──────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────┐
│  Output: workspace/output/*.md                              │
└─────────────────────────────────────────────────────────────┘
```

---

## Execution Flow

1. **User prompt** — passed via CLI argument, `--prompt` flag, or Streamlit text area.
2. **Agent initialization** — `create_stock_research_agent()` validates the OpenAI API key and builds the Deep Agent.
3. **Planning** — the orchestrator uses Deep Agents' built-in `write_todos` to break the job into steps.
4. **Delegation** — the orchestrator calls subagents via the `task` tool, each with its own prompt and tool set.
5. **Tool calls** — subagents invoke Python functions (e.g. `get_financials`, `search_web`) to fetch real data.
6. **Synthesis** — the orchestrator combines findings and writes deliverables with `write_file`.
7. **Output** — four markdown files land in `workspace/output/` (mapped from the agent's virtual `/workspace/output/` path).

Streaming (CLI `--stream` or Streamlit) shows tool calls and subagent activity in real time via `stock_research/streaming.py`.

---

## Project Structure

```
Deep Agents/
├── main.py                    # CLI entry point
├── app.py                     # Streamlit web UI
├── pyproject.toml             # Dependencies and package config
├── .env.example               # Template for OPENAI_API_KEY
│
├── stock_research/            # Core package
│   ├── agent.py               # Deep Agent assembly (models, tools, subagents, backend)
│   ├── config.py              # Paths, tickers, models, env vars
│   ├── prompts.py             # System prompts for orchestrator + subagents
│   ├── streaming.py           # Stream formatting for CLI and UI
│   └── tools/
│       ├── financials.py      # yfinance: profile, financials, news, sentiment
│       ├── web.py             # DuckDuckGo search + URL fetching
│       └── reports.py         # Annual report PDF extraction from IR pages
│
├── skills/
│   └── equity-research/
│       └── SKILL.md           # Research methodology the agent can reference
│
└── workspace/
    └── output/                # Generated reports (gitignored in practice)
        ├── comparison_table.md
        ├── risk_summary.md
        ├── due_diligence.md
        └── research_memo.md
```

---

## Key Components

### 1. The Orchestrator (Main Agent)

Defined in `stock_research/agent.py` via `create_deep_agent()`. Uses:

| Setting | Source | Default |
|---------|--------|---------|
| Model | `config.MAIN_MODEL` | `openai:gpt-4o` |
| System prompt | `prompts.ORCHESTRATOR_PROMPT` | Equity research orchestrator |
| Tools | All 8 tools | See tools section below |
| Subagents | 3 specialists | fundamentals, news, risk |
| Skills | `skills/` directory | Equity research methodology |
| Backend | Composite filesystem | Virtual `/workspace/` → real `workspace/` |

The orchestrator's job: plan, delegate, synthesize, and write the four output files.

### 2. Subagents (Specialist Workers)

Each subagent is a smaller agent with a focused prompt, a subset of tools, and a cheaper model (`openai:gpt-4o-mini` by default).

| Subagent | Purpose | Tools |
|----------|---------|-------|
| `fundamentals-analyst` | Financial statements, metrics, annual reports | profile, financials, compare, annual report |
| `news-sentiment-analyst` | Headlines, analyst ratings, market narrative | news, sentiment, web search, fetch URL |
| `risk-analyst` | Company and sector risks | profile, financials, news, web search, fetch URL |

This pattern keeps each agent focused, reduces cost (cheaper model for workers), and makes behavior easier to tune per role.

### 3. Tools (The Agent's "Hands")

Tools are regular Python functions. The LLM reads their docstrings to decide when and how to call them.

| Tool | File | What it does |
|------|------|--------------|
| `get_company_profile` | financials.py | Sector, market cap, P/E, beta, 52-week range |
| `get_financials` | financials.py | Income statement, balance sheet, cash flow |
| `compare_key_metrics` | financials.py | Side-by-side metric comparison |
| `get_stock_news` | financials.py | Recent Yahoo Finance news |
| `get_analyst_sentiment` | financials.py | Analyst ratings and price targets |
| `fetch_annual_report` | reports.py | PDF text from company IR pages |
| `search_web` | web.py | DuckDuckGo search |
| `fetch_url` | web.py | Fetch and strip HTML from a URL |

All tools return JSON strings so the LLM can parse structured results.

### 4. Prompts (`stock_research/prompts.py`)

Four system prompts define agent behavior:

- **ORCHESTRATOR_PROMPT** — workflow, output files, safety rules
- **FUNDAMENTALS_ANALYST_PROMPT** — what financial data to gather and how to summarize it
- **NEWS_SENTIMENT_ANALYST_PROMPT** — news and sentiment focus areas
- **RISK_ANALYST_PROMPT** — sector-specific risk factors (JLR, EV, tractors, etc.)

Key rules embedded in prompts:

- Never issue buy/sell/hold recommendations
- Cite data sources and flag stale or missing data
- Note segment mix differences when comparing valuations

### 5. Skills (`skills/equity-research/SKILL.md`)

A reusable methodology document the agent can read at runtime. Covers:

- Research workflow (profile → financials → news → risks → synthesis)
- Key metrics to compare and why they matter
- Output standards and Indian auto sector context

Skills are a Deep Agents feature for injecting domain knowledge without bloating the system prompt.

### 6. Backend / Workspace

The agent writes files to a virtual path `/workspace/output/`. A `FilesystemBackend` maps that to the real directory `workspace/` on disk:

```python
CompositeBackend(
    default=StateBackend(),
    routes={
        "/workspace/": FilesystemBackend(root_dir="workspace/", virtual_mode=True),
    },
)
```

This gives the agent persistent file storage during a run — useful for multi-step research and final deliverables.

### 7. Configuration (`stock_research/config.py`)

| Setting | Purpose |
|---------|---------|
| `DEFAULT_PROMPT` | Default research question |
| `MAIN_MODEL` / `SUBAGENT_MODEL` | OpenAI models (overridable via env) |
| `TICKER_MAP` / `TICKER_FALLBACKS` | Resolve company names and handle demerged tickers |
| `COMPANY_IR_URLS` | Investor relations pages for annual reports |
| `OUTPUT_FILES` | Expected deliverable filenames |

**Ticker note:** Tata Motors demerged in 2025 into `TMCV.NS` (commercial) and `TMPV.NS` (passenger). Legacy `TATAMOTORS.NS` auto-fallbacks to the new symbols.

---

## Output Deliverables

| File | Contents |
|------|----------|
| `comparison_table.md` | Side-by-side financial metrics (revenue, margins, debt, ROE, P/E, etc.) |
| `risk_summary.md` | Company-specific and shared sector risks |
| `due_diligence.md` | Concrete items a human should verify before investing |
| `research_memo.md` | Executive summary answering the user's question with evidence |

---

## How to Run

### Setup

```bash
cd "Deep Agents"
python -m venv .venv
source .venv/bin/activate
pip install -e .
cp .env.example .env
# Edit .env and set OPENAI_API_KEY
```

### CLI

```bash
python main.py "Should I invest in Tata Motors or Mahindra?"
python main.py --prompt "Compare TMCV.NS and M&M.NS on valuation"
python main.py --stream   # show live progress
```

### Streamlit UI

```bash
streamlit run app.py
```

---

## Deep Agents Concepts (Agent Engineering)

This project demonstrates several patterns from the [LangChain Deep Agents](https://docs.langchain.com/oss/python/deepagents/overview) framework:

| Concept | How it's used here |
|---------|-------------------|
| **Planning** | Orchestrator uses `write_todos` to break research into steps |
| **Subagents** | Three specialists delegated via the `task` tool |
| **Tools** | Python functions for yfinance, web search, PDF extraction |
| **Skills** | `skills/equity-research/SKILL.md` provides domain methodology |
| **Filesystem backend** | Agent writes persistent reports to `workspace/output/` |
| **Streaming** | Real-time visibility into tool calls and subagent work |
| **Model routing** | GPT-4o for orchestrator, GPT-4o-mini for subagents (cost vs quality) |

### Why multi-agent instead of one big prompt?

- **Focus** — each subagent has a narrow job and smaller tool set
- **Cost** — cheaper model for routine data gathering
- **Quality** — specialist prompts produce better domain output
- **Debuggability** — streaming shows which subagent did what

### What you'd change to extend this project

| Goal | Where to look |
|------|---------------|
| Compare different stocks | Change default prompt or pass a custom question; update tickers in `config.py` |
| Add a new data source | Add a tool in `stock_research/tools/` and register it in `agent.py` |
| Add a new specialist | Add a prompt in `prompts.py`, a subagent entry in `agent.py` |
| Change output format | Edit `ORCHESTRATOR_PROMPT` and `OUTPUT_FILES` in config |
| Tune research methodology | Edit `skills/equity-research/SKILL.md` |
| Use a different model | Set `OPENAI_MODEL` or `OPENAI_SUBAGENT_MODEL` in `.env` |

---

## Data Sources and Limitations

| Source | Used for | Limitation |
|--------|----------|------------|
| Yahoo Finance (`yfinance`) | Financials, valuation, news, analyst data | Can be incomplete or delayed for Indian stocks |
| DuckDuckGo (`ddgs`) | Web search for news and filings | Result quality varies |
| Company IR pages | Annual report PDFs | PDF parsing may miss tables/charts |

The agent is instructed to flag missing or stale data, but human verification against official filings is always required.

---

## Related Files

- [README.md](README.md) — setup and usage quick reference
- [skills/equity-research/SKILL.md](skills/equity-research/SKILL.md) — research methodology skill
- [LangChain Deep Agents docs](https://docs.langchain.com/oss/python/deepagents/overview) — framework reference
