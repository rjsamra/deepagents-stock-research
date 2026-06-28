from __future__ import annotations

from deepagents import create_deep_agent
from deepagents.backends import CompositeBackend, FilesystemBackend, StateBackend

from stock_research.config import MAIN_MODEL, SKILLS_DIR, SUBAGENT_MODEL, WORKSPACE_DIR, ensure_dirs, get_openai_api_key
from stock_research.prompts import (
    FUNDAMENTALS_ANALYST_PROMPT,
    NEWS_SENTIMENT_ANALYST_PROMPT,
    ORCHESTRATOR_PROMPT,
    RISK_ANALYST_PROMPT,
)
from stock_research.tools.financials import (
    compare_key_metrics,
    get_analyst_sentiment,
    get_company_profile,
    get_financials,
    get_stock_news,
)
from stock_research.tools.reports import fetch_annual_report
from stock_research.tools.web import fetch_url, search_web

FUNDAMENTALS_TOOLS = [
    get_company_profile,
    get_financials,
    compare_key_metrics,
    fetch_annual_report,
]

NEWS_TOOLS = [
    get_stock_news,
    get_analyst_sentiment,
    search_web,
    fetch_url,
]

RISK_TOOLS = [
    get_company_profile,
    get_financials,
    get_stock_news,
    search_web,
    fetch_url,
]

ALL_TOOLS = [
    get_company_profile,
    get_financials,
    compare_key_metrics,
    get_analyst_sentiment,
    get_stock_news,
    fetch_annual_report,
    search_web,
    fetch_url,
]


def _build_subagents() -> list[dict]:
    return [
        {
            "name": "fundamentals-analyst",
            "description": (
                "Analyzes financial statements, key metrics, and annual report themes. "
                "Use for revenue, margins, debt, cash flow, and valuation comparisons."
            ),
            "system_prompt": FUNDAMENTALS_ANALYST_PROMPT,
            "tools": FUNDAMENTALS_TOOLS,
            "model": SUBAGENT_MODEL,
        },
        {
            "name": "news-sentiment-analyst",
            "description": (
                "Gathers recent news, analyst ratings, and market sentiment. "
                "Use for headlines, recommendation trends, and narrative analysis."
            ),
            "system_prompt": NEWS_SENTIMENT_ANALYST_PROMPT,
            "tools": NEWS_TOOLS,
            "model": SUBAGENT_MODEL,
        },
        {
            "name": "risk-analyst",
            "description": (
                "Identifies company-specific and sector risks. "
                "Use for regulatory, cyclical, competitive, and macro risk assessment."
            ),
            "system_prompt": RISK_ANALYST_PROMPT,
            "tools": RISK_TOOLS,
            "model": SUBAGENT_MODEL,
        },
    ]


def _build_backend() -> CompositeBackend:
    return CompositeBackend(
        default=StateBackend(),
        routes={
            "/workspace/": FilesystemBackend(
                root_dir=str(WORKSPACE_DIR),
                virtual_mode=True,
            ),
        },
    )


def create_stock_research_agent():
    """Create and return the configured Deep Agent for stock research."""
    ensure_dirs()
    get_openai_api_key()

    return create_deep_agent(
        model=MAIN_MODEL,
        tools=ALL_TOOLS,
        subagents=_build_subagents(),
        system_prompt=ORCHESTRATOR_PROMPT,
        skills=[str(SKILLS_DIR)],
        backend=_build_backend(),
    )
