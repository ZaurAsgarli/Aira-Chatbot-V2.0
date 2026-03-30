# -*- coding: utf-8 -*-
import asyncio
import logging
from typing import Any, Dict, List, Optional

import httpx

from src.config import settings

logger = logging.getLogger(__name__)

# Keywords that signal a local-market / Azerbaijan-specific query needing deep scraping.
_LOCAL_CONTEXT_KEYWORDS = [
    "azərbaycan",
    "azerbaycan",
    "azerbaijan",
    "dim",
    "bakı",
    "baki",
    "gəncə",
    "gence",
    "sumqayıt",
    "sumqayit",
    "reallığında",
    "realliqinda",
    "maaş",
    "maas",
    "keçid bal",
    "kecid bal",
    "yerli bazar",
    "local market",
]

# Maximum characters to extract from a scraped page body.
_SCRAPE_MAX_CHARS = 3000
# Timeout for individual page scrape (seconds).
_SCRAPE_TIMEOUT = 10.0


def _is_local_context(query: str) -> bool:
    """Return True if the query targets Azerbaijan-specific / local-market data."""
    q = (query or "").casefold()
    return any(kw in q for kw in _LOCAL_CONTEXT_KEYWORDS)


async def _scrape_url(client: httpx.AsyncClient, url: str) -> str:
    """
    Fetch a URL and return its plain-text body (capped at _SCRAPE_MAX_CHARS).
    Returns empty string on any failure.
    """
    try:
        headers = {
            "User-Agent": (
                "Mozilla/5.0 (compatible; AiraBot/2.0; +https://mynera.az)"
            )
        }
        resp = await client.get(url, headers=headers, timeout=_SCRAPE_TIMEOUT, follow_redirects=True)
        resp.raise_for_status()
        content_type = resp.headers.get("content-type", "")
        if "html" not in content_type and "text" not in content_type:
            return ""
        # Strip HTML tags via a simple regex – lightweight, no lxml dependency needed.
        import re
        text = re.sub(r"<[^>]+>", " ", resp.text)
        text = re.sub(r"\s{2,}", " ", text).strip()
        return text[:_SCRAPE_MAX_CHARS]
    except Exception as exc:
        logger.debug(f"Scrape failed for {url}: {exc}")
        return ""


class WebSearchService:
    """
    Search layer utilising Tavily API (HTTPx Async) optimised for the AZ market.

    Scrape & Extract Post-process
    ─────────────────────────────
    When the query is local-context (Azerbaijan / DİM / salary / city) OR when
    the caller explicitly requests deep scraping, the service:
      1. Fetches the top `scrape_top_n` result URLs concurrently.
      2. Extracts meaningful text from each page (up to _SCRAPE_MAX_CHARS chars).
      3. Attaches the scraped text back to each result dict under the key
         `scraped_content`.

    This converts raw link + snippet tuples into rich factual context that the
    LLM can use directly — solving the "link vs data" shallow-result problem.
    """

    def __init__(self) -> None:
        self.api_key = settings.TAVILY_API_KEY
        self.base_url = "https://api.tavily.com/search"

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    async def search(
        self,
        query: str,
        max_results: int = 5,
        force_scrape: bool = False,
        scrape_top_n: int = 2,
    ) -> List[Dict[str, Any]]:
        """
        Perform a web search and optionally enrich top results with scraped text.

        Args:
            query:        Search query string.
            max_results:  Maximum SERP results to retrieve.
            force_scrape: If True, always scrape regardless of query type.
            scrape_top_n: Number of top results to scrape (default 2).

        Returns:
            List of result dicts; local-context results carry `scraped_content`.
        """
        if not self.api_key:
            logger.warning("TAVILY_API_KEY boşdur. Veb axtarış deaktiv edildi.")
            return []

        results = await self._tavily_search(query, max_results)
        if not results:
            return []

        should_scrape = force_scrape or _is_local_context(query)
        if should_scrape:
            results = await self._enrich_with_scrape(results, top_n=scrape_top_n)

        return results

    async def search_university_scores(self, group: str) -> str:
        """
        Deep search targeted at DİM (State Exam Centre) Azerbaijan cutoff scores.
        Always triggers scraping since this is quintessentially local context.
        """
        query = f"DİM {group} qrup keçid balları 2024 2025 Azərbaycan universitetlər"
        results = await self.search(query, max_results=3, force_scrape=True, scrape_top_n=2)

        if not results:
            return "Təəssüf ki, keçid balları haqqında ən son məlumatı internetdən tapa bilmədim."

        lines: List[str] = []
        for r in results:
            title = r.get("title", "")
            snippet = r.get("content", "")
            scraped = r.get("scraped_content", "")
            if scraped:
                lines.append(f"### {title}\n{scraped}")
            else:
                lines.append(f"- {title}: {snippet}")

        return "\n\n".join(lines)

    async def search_market_data(self, topic: str) -> str:
        """
        Fetch salary / market trend data for Azerbaijan tech roles.
        Triggers deep scraping automatically.
        """
        query = f"{topic} maaş Azərbaycan IT bazar 2024 2025"
        results = await self.search(query, max_results=4, force_scrape=True, scrape_top_n=2)

        if not results:
            return ""

        lines: List[str] = []
        for r in results:
            title = r.get("title", "")
            scraped = r.get("scraped_content", "") or r.get("content", "")
            if scraped:
                lines.append(f"### {title}\n{scraped}")

        return "\n\n".join(lines)

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    async def _tavily_search(self, query: str, max_results: int) -> List[Dict[str, Any]]:
        """Raw Tavily API call. Returns result list or [] on failure."""
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    self.base_url,
                    json={
                        "api_key": self.api_key,
                        "query": query,
                        "search_depth": "advanced",
                        "include_answer": False,
                        "max_results": max_results,
                    },
                    timeout=12.0,
                )
                response.raise_for_status()
                data = response.json()
                return data.get("results", [])
        except httpx.HTTPError as exc:
            logger.error(f"HTTPError on Tavily search: {exc}")
            return []
        except Exception as exc:
            logger.error(f"Gözlənilməz xəta (Tavily): {exc}")
            return []

    async def _enrich_with_scrape(
        self, results: List[Dict[str, Any]], top_n: int = 2
    ) -> List[Dict[str, Any]]:
        """
        Concurrently scrape the body of the top_n results and attach
        the extracted text under the `scraped_content` key.
        """
        to_scrape = results[:top_n]
        rest = results[top_n:]

        async with httpx.AsyncClient() as client:
            tasks = [_scrape_url(client, r.get("url", "")) for r in to_scrape]
            scraped_texts = await asyncio.gather(*tasks, return_exceptions=True)

        for result, scraped in zip(to_scrape, scraped_texts):
            if isinstance(scraped, str) and scraped:
                result["scraped_content"] = scraped
            else:
                result["scraped_content"] = ""

        return to_scrape + rest
