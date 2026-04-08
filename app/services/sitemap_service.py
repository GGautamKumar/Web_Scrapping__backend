from __future__ import annotations

import asyncio
import sys
from typing import Any
from urllib.parse import urlparse

import httpx

from app.core.config import settings
from app.core.logging import get_logger
from app.schemas.sitemap import LinkItem, SitemapRequest, SitemapResponse
from app.utils.html_parser import extract_links

logger = get_logger(__name__)

try:
    from crawl4ai import AsyncWebCrawler, CrawlerRunConfig
    from crawl4ai.deep_crawling import BFSDeepCrawlStrategy
except ImportError:  # pragma: no cover - depends on optional dependency
    AsyncWebCrawler = None
    CrawlerRunConfig = None
    BFSDeepCrawlStrategy = None


async def crawl_sitemap(request: SitemapRequest) -> SitemapResponse:
    """
    Crawl a website sitemap-style and return discovered same-domain pages.

    Prefers crawl4ai deep crawling when installed, and falls back to the
    existing HTTP-based BFS crawler otherwise.
    """
    if AsyncWebCrawler and CrawlerRunConfig and BFSDeepCrawlStrategy:
        return await _crawl_sitemap_with_crawl4ai(request)
    return await _crawl_sitemap_with_httpx(request)


async def _crawl_sitemap_with_crawl4ai(request: SitemapRequest) -> SitemapResponse:
    base_url = request.url.rstrip("/")
    max_depth = request.max_depth or 2
    max_links = request.max_links or 500
    errors: list[str] = []

    logger.info(
        "Starting sitemap crawl with crawl4ai: %s | depth=%s | max=%s",
        base_url,
        max_depth,
        max_links,
    )

    try:
        results = await _run_crawl4ai(base_url, max_depth, max_links)
    except Exception as exc:
        logger.exception("crawl4ai sitemap crawl failed for %s", base_url)
        fallback_result = await _crawl_sitemap_with_httpx(request)
        fallback_result.errors.insert(0, f"crawl4ai error: {exc}")
        return fallback_result

    links = [_map_crawl4ai_result(result, base_url) for result in results[:max_links]]

    for result in results[:max_links]:
        if getattr(result, "success", True):
            continue
        error_message = getattr(result, "error_message", None) or "Unknown crawl error"
        result_url = getattr(result, "url", base_url)
        errors.append(f"{result_url}: {error_message}")

    logger.info(
        "crawl4ai sitemap crawl complete: %s links found, %s errors",
        len(links),
        len(errors),
    )

    return SitemapResponse(
        base_url=base_url,
        total_links=len(links),
        links=links,
        errors=errors,
    )


def _map_crawl4ai_result(result: Any, base_url: str) -> LinkItem:
    metadata = getattr(result, "metadata", {}) or {}
    source_url = metadata.get("parent_url") or metadata.get("source_url") or base_url
    depth = _safe_int(metadata.get("depth"), default=0)
    status_code = _safe_int(getattr(result, "status_code", None))
    link_text = metadata.get("anchor_text") or metadata.get("link_text") or ""

    return LinkItem(
        url=getattr(result, "url", base_url),
        source_url=source_url,
        depth=depth,
        status_code=status_code,
        link_text=link_text,
    )


async def _crawl_sitemap_with_httpx(request: SitemapRequest) -> SitemapResponse:
    base_url = request.url.rstrip("/")
    base_domain = urlparse(base_url).netloc
    max_depth = request.max_depth or 2
    max_links = request.max_links or 500

    visited: set[str] = set()
    queue: list[tuple[str, str, int]] = [(base_url, base_url, 0)]
    found: list[LinkItem] = []
    errors: list[str] = []

    logger.info(
        "Starting sitemap crawl with httpx fallback: %s | depth=%s | max=%s",
        base_url,
        max_depth,
        max_links,
    )

    async with httpx.AsyncClient(
        timeout=settings.REQUEST_TIMEOUT,
        follow_redirects=True,
        headers={"User-Agent": settings.USER_AGENT},
    ) as client:
        while queue and len(found) < max_links:
            current_url, source_url, depth = queue.pop(0)

            if current_url in visited or depth > max_depth:
                continue

            visited.add(current_url)

            try:
                response = await client.get(current_url)
                found.append(
                    LinkItem(
                        url=current_url,
                        source_url=source_url,
                        depth=depth,
                        status_code=response.status_code,
                        link_text="",
                    )
                )

                if response.status_code != 200:
                    continue

                for link in extract_links(response.text, current_url, base_domain):
                    if link not in visited:
                        queue.append((link, current_url, depth + 1))

            except httpx.TimeoutException:
                logger.warning("Timeout while crawling %s", current_url)
                errors.append(f"TIMEOUT: {current_url}")
            except Exception as exc:
                logger.exception("Failed to crawl %s", current_url)
                errors.append(f"ERROR: {current_url} - {exc}")

    if not AsyncWebCrawler:
        errors.append(
            "crawl4ai is not installed; used built-in httpx fallback for sitemap crawling."
        )

    logger.info(
        "HTTP fallback sitemap crawl complete: %s links found, %s errors",
        len(found),
        len(errors),
    )

    return SitemapResponse(
        base_url=base_url,
        total_links=len(found),
        links=found,
        errors=errors,
    )


def _safe_int(value: Any, default: int | None = None) -> int | None:
    try:
        return int(value) if value is not None else default
    except (TypeError, ValueError):
        return default


async def _run_crawl4ai(base_url: str, max_depth: int, max_links: int) -> list[Any]:
    if sys.platform == "win32":
        return await asyncio.to_thread(
            _run_crawl4ai_in_thread,
            base_url,
            max_depth,
            max_links,
        )
    return await _execute_crawl4ai(base_url, max_depth, max_links)


def _run_crawl4ai_in_thread(base_url: str, max_depth: int, max_links: int) -> list[Any]:
    asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())
    return asyncio.run(_execute_crawl4ai(base_url, max_depth, max_links))


async def _execute_crawl4ai(base_url: str, max_depth: int, max_links: int) -> list[Any]:
    config = CrawlerRunConfig(
        deep_crawl_strategy=BFSDeepCrawlStrategy(
            max_depth=max_depth,
            include_external=False,
            max_pages=max_links,
        ),
        verbose=settings.DEBUG,
    )

    async with AsyncWebCrawler() as crawler:
        return await crawler.arun(base_url, config=config)
