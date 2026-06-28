from __future__ import annotations

import json
import re
from html import unescape

import httpx
from bs4 import BeautifulSoup
from ddgs import DDGS


MAX_TEXT_CHARS = 8000
USER_AGENT = (
    "Mozilla/5.0 (compatible; StockResearchAgent/1.0; +https://github.com/langchain-ai/deepagents)"
)


def _strip_html(html: str) -> str:
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style", "nav", "footer", "header"]):
        tag.decompose()
    text = soup.get_text(separator="\n")
    text = unescape(text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    text = re.sub(r"[ \t]+", " ", text)
    return text.strip()


def search_web(query: str, max_results: int = 5) -> str:
    """Search the web using DuckDuckGo for news, filings, and company information.

    Args:
        query: Search query string.
        max_results: Maximum number of results to return.
    """
    results = []
    try:
        with DDGS() as ddgs:
            for item in ddgs.text(query, max_results=max_results):
                results.append(
                    {
                        "title": item.get("title"),
                        "url": item.get("href"),
                        "snippet": item.get("body"),
                    }
                )
    except Exception as exc:
        return json.dumps({"query": query, "error": str(exc), "results": []})

    return json.dumps({"query": query, "results": results}, indent=2)


def fetch_url(url: str) -> str:
    """Fetch a web page and return readable text content (HTML stripped).

    Args:
        url: Full URL to fetch (must start with http:// or https://).
    """
    if not url.startswith(("http://", "https://")):
        return json.dumps({"error": "URL must start with http:// or https://", "url": url})

    try:
        with httpx.Client(
            follow_redirects=True,
            timeout=30.0,
            headers={"User-Agent": USER_AGENT},
        ) as client:
            response = client.get(url)
            response.raise_for_status()

        content_type = response.headers.get("content-type", "")
        if "pdf" in content_type.lower() or url.lower().endswith(".pdf"):
            return json.dumps(
                {
                    "url": url,
                    "content_type": content_type,
                    "note": "PDF detected. Use fetch_annual_report for PDF extraction.",
                }
            )

        text = _strip_html(response.text)
        truncated = len(text) > MAX_TEXT_CHARS
        if truncated:
            text = text[:MAX_TEXT_CHARS]

        return json.dumps(
            {
                "url": url,
                "content_type": content_type,
                "truncated": truncated,
                "text": text,
            },
            indent=2,
        )
    except Exception as exc:
        return json.dumps({"url": url, "error": str(exc)})
