from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

PROJECT_ROOT = Path(__file__).resolve().parent.parent
WORKSPACE_DIR = PROJECT_ROOT / "workspace"
OUTPUT_DIR = WORKSPACE_DIR / "output"
SKILLS_DIR = PROJECT_ROOT / "skills"

DEFAULT_PROMPT = "Should I invest in Tata Motors or Mahindra?"

MAIN_MODEL = os.getenv("OPENAI_MODEL", "openai:gpt-4o")
SUBAGENT_MODEL = os.getenv("OPENAI_SUBAGENT_MODEL", "openai:gpt-4o-mini")

# Tata Motors demerged in 2025: TMCV (commercial), TMPV (passenger). Legacy TATAMOTORS.NS is inactive on Yahoo.
TATA_MOTORS_TICKERS = ["TMCV.NS", "TMPV.NS"]
DEFAULT_TATA_MOTORS_TICKER = "TMCV.NS"

TICKER_MAP = {
    "tata_motors": DEFAULT_TATA_MOTORS_TICKER,
    "tata motors": DEFAULT_TATA_MOTORS_TICKER,
    "tatamotors": DEFAULT_TATA_MOTORS_TICKER,
    "tmcv": "TMCV.NS",
    "tmpv": "TMPV.NS",
    "mahindra": "M&M.NS",
    "m&m": "M&M.NS",
    "mahindra and mahindra": "M&M.NS",
}

TICKER_FALLBACKS: dict[str, list[str]] = {
    "TATAMOTORS.NS": TATA_MOTORS_TICKERS,
    "TATAMOTORS.BO": TATA_MOTORS_TICKERS,
}

COMPANY_IR_URLS = {
    "tata_motors": {
        "name": "Tata Motors",
        "ticker": DEFAULT_TATA_MOTORS_TICKER,
        "related_tickers": TATA_MOTORS_TICKERS,
        "demerger_note": "Tata Motors demerged into TMCV (commercial) and TMPV (passenger) in 2025.",
        "ir_page": "https://www.tatamotors.com/investors/financial-performance/",
        "annual_report_page": "https://www.tatamotors.com/investors/financial-performance/annual-reports/",
    },
    "mahindra": {
        "name": "Mahindra & Mahindra",
        "ticker": "M&M.NS",
        "ir_page": "https://www.mahindra.com/investors/financial-information",
        "annual_report_page": "https://www.mahindra.com/investors/financial-information/annual-reports",
    },
}

OUTPUT_FILES = [
    "comparison_table.md",
    "risk_summary.md",
    "due_diligence.md",
    "research_memo.md",
]


def ensure_dirs() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def get_openai_api_key() -> str:
    key = os.getenv("OPENAI_API_KEY")
    if not key:
        raise ValueError(
            "OPENAI_API_KEY is not set. Copy .env.example to .env and add your key."
        )
    return key
