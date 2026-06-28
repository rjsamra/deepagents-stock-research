from __future__ import annotations

import io
import json
import re
from typing import Literal
from urllib.parse import urljoin

import httpx
from bs4 import BeautifulSoup
from pypdf import PdfReader

from stock_research.config import COMPANY_IR_URLS

USER_AGENT = (
    "Mozilla/5.0 (compatible; StockResearchAgent/1.0; +https://github.com/langchain-ai/deepagents)"
)
MAX_EXCERPT_CHARS = 12000


def _find_pdf_links(html: str, base_url: str) -> list[str]:
    soup = BeautifulSoup(html, "html.parser")
    links: list[str] = []
    for anchor in soup.find_all("a", href=True):
        href = anchor["href"]
        full_url = urljoin(base_url, href)
        if ".pdf" in full_url.lower() or "annual" in full_url.lower():
            links.append(full_url)
    return links[:5]


def _extract_pdf_text(pdf_bytes: bytes, max_pages: int = 15) -> str:
    reader = PdfReader(io.BytesIO(pdf_bytes))
    pages = []
    for i, page in enumerate(reader.pages[:max_pages]):
        text = page.extract_text() or ""
        pages.append(text)
    combined = "\n\n".join(pages)
    combined = re.sub(r"\n{3,}", "\n\n", combined)
    if len(combined) > MAX_EXCERPT_CHARS:
        return combined[:MAX_EXCERPT_CHARS] + "\n\n[... truncated ...]"
    return combined


def fetch_annual_report(
    company: Literal["tata_motors", "mahindra"],
) -> str:
    """Fetch annual report content from company investor relations pages.

    Attempts to locate and extract text from the latest annual report PDF.
    Falls back to IR page text if no PDF is found.

    Args:
        company: 'tata_motors' or 'mahindra'.
    """
    if company not in COMPANY_IR_URLS:
        return json.dumps(
            {
                "error": f"Unknown company '{company}'. Use 'tata_motors' or 'mahindra'.",
            }
        )

    meta = COMPANY_IR_URLS[company]
    annual_url = meta["annual_report_page"]

    try:
        with httpx.Client(
            follow_redirects=True,
            timeout=45.0,
            headers={"User-Agent": USER_AGENT},
        ) as client:
            page_response = client.get(annual_url)
            page_response.raise_for_status()

            pdf_links = _find_pdf_links(page_response.text, annual_url)

            for pdf_url in pdf_links:
                if not pdf_url.lower().endswith(".pdf"):
                    continue
                try:
                    pdf_response = client.get(pdf_url)
                    pdf_response.raise_for_status()
                    excerpt = _extract_pdf_text(pdf_response.content)
                    return json.dumps(
                        {
                            "company": meta["name"],
                            "ticker": meta["ticker"],
                            "source_url": pdf_url,
                            "source_type": "pdf",
                            "excerpt": excerpt,
                            "note": "Excerpt from annual report PDF. Verify full document on company IR site.",
                        },
                        indent=2,
                    )
                except Exception:
                    continue

            from stock_research.tools.web import _strip_html

            page_text = _strip_html(page_response.text)
            if len(page_text) > MAX_EXCERPT_CHARS:
                page_text = page_text[:MAX_EXCERPT_CHARS] + "\n\n[... truncated ...]"

            return json.dumps(
                {
                    "company": meta["name"],
                    "ticker": meta["ticker"],
                    "source_url": annual_url,
                    "source_type": "ir_page",
                    "excerpt": page_text,
                    "note": "No PDF found. IR page text returned. Use get_financials for structured data.",
                },
                indent=2,
            )
    except Exception as exc:
        return json.dumps(
            {
                "company": meta["name"],
                "ticker": meta["ticker"],
                "source_url": annual_url,
                "error": str(exc),
                "note": "Fetch failed. Use get_financials and search_web as fallback.",
            }
        )
