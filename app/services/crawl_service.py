from __future__ import annotations

import asyncio
import sys

import httpx
from bs4 import BeautifulSoup

from app.core.config import settings
from app.core.logging import get_logger
from app.schemas.crawl import CrawlOptions, CrawlRequest, CrawlResponse, HeadingItem
from app.utils.html_parser import (
    extract_headings,
    extract_images,
    extract_links_raw,
    extract_meta,
    remove_elements,
)

logger = get_logger(__name__)

try:
    from crawl4ai import AsyncWebCrawler
    from crawl4ai.async_configs import BrowserConfig, CacheMode, CrawlerRunConfig
except ImportError:  # pragma: no cover - depends on optional dependency
    AsyncWebCrawler = None
    BrowserConfig = None
    CacheMode = None
    CrawlerRunConfig = None


async def crawl_single_page(request: CrawlRequest) -> CrawlResponse:
    """
    Fetch a single URL and return structured page content.

    Prefers crawl4ai when available and falls back to the previous httpx-based
    parsing flow if crawl4ai is not installed or errors at runtime.
    """
    if AsyncWebCrawler and BrowserConfig and CrawlerRunConfig and CacheMode:
        try:
            return await _crawl_single_page_with_crawl4ai(request)
        except Exception as exc:
            logger.exception("crawl4ai single-page crawl failed for %s", request.url)
            fallback_result = await _crawl_single_page_with_httpx(request)
            if fallback_result.error:
                fallback_result.error = f"crawl4ai error: {exc} | fallback: {fallback_result.error}"
            else:
                fallback_result.error = f"crawl4ai error: {exc} | used httpx fallback"
            return fallback_result

    response = await _crawl_single_page_with_httpx(request)
    if not AsyncWebCrawler:
        response.error = response.error or "crawl4ai is not installed; used httpx fallback."
    return response


async def _crawl_single_page_with_crawl4ai(request: CrawlRequest) -> CrawlResponse:
    url = request.url
    options = request.options or CrawlOptions()

    logger.info("Single crawl with crawl4ai: %s", url)

    result = await _run_crawl4ai_single(url, options)
    status_code = _safe_int(getattr(result, "status_code", None), default=200) or 200

    if not getattr(result, "success", False):
        error_message = getattr(result, "error_message", None) or "Crawl failed"
        logger.warning("crawl4ai returned unsuccessful result for %s: %s", url, error_message)
        return CrawlResponse(
            url=url,
            text_content="",
            word_count=0,
            status_code=status_code,
            error=error_message,
        )

    soup = _soup_from_crawl4ai_result(result)

    title, meta_description = extract_meta(soup)
    headings = extract_headings(soup)
    links_found = _extract_crawl4ai_links(result, soup, url)
    images_found = _extract_crawl4ai_images(result, soup, url)

    text_content = _normalize_text(getattr(result, "markdown", None))
    if not text_content:
        cleaned_soup = remove_elements(soup, options)
        text_content = cleaned_soup.get_text(separator="\n", strip=True)

    word_count = len(text_content.split())

    logger.info(
        "crawl4ai crawled %s: %s words, %s links",
        url,
        word_count,
        len(links_found),
    )

    return CrawlResponse(
        url=url,
        title=title,
        meta_description=meta_description,
        text_content=text_content,
        word_count=word_count,
        links_found=links_found,
        images_found=images_found,
        headings=[HeadingItem(**item) for item in headings],
        status_code=status_code,
    )


async def _crawl_single_page_with_httpx(request: CrawlRequest) -> CrawlResponse:
    url = request.url
    options = request.options or CrawlOptions()

    logger.info("Single crawl with httpx fallback: %s", url)

    try:
        async with httpx.AsyncClient(
            timeout=settings.REQUEST_TIMEOUT,
            follow_redirects=True,
            headers={"User-Agent": settings.USER_AGENT},
        ) as client:
            response = await client.get(url)
            status_code = response.status_code

            if status_code != 200:
                logger.warning("Non-200 response %s for %s", status_code, url)
                return CrawlResponse(
                    url=url,
                    text_content="",
                    word_count=0,
                    status_code=status_code,
                    error=f"HTTP {status_code}",
                )

            soup = BeautifulSoup(response.text, "lxml")

            title, meta_description = extract_meta(soup)
            links_found = extract_links_raw(soup, url)
            images_found = extract_images(soup, url)
            headings = extract_headings(soup)

            soup = remove_elements(soup, options)
            text_content = soup.get_text(separator="\n", strip=True)
            word_count = len(text_content.split())

            logger.info("httpx crawled %s: %s words, %s links", url, word_count, len(links_found))

            return CrawlResponse(
                url=url,
                title=title,
                meta_description=meta_description,
                text_content=text_content,
                word_count=word_count,
                links_found=links_found,
                images_found=images_found,
                headings=[HeadingItem(**item) for item in headings],
                status_code=status_code,
            )

    except httpx.TimeoutException:
        logger.error("Timeout fetching %s", url)
        return CrawlResponse(
            url=url,
            text_content="",
            word_count=0,
            status_code=0,
            error="Request timed out",
        )
    except Exception as exc:
        logger.error("Unexpected error for %s: %s", url, exc)
        return CrawlResponse(
            url=url,
            text_content="",
            word_count=0,
            status_code=0,
            error=str(exc),
        )


async def _run_crawl4ai_single(url: str, options: CrawlOptions):
    if sys.platform == "win32":
        return await asyncio.to_thread(_run_crawl4ai_single_in_thread, url, options)
    return await _execute_crawl4ai_single(url, options)


def _run_crawl4ai_single_in_thread(url: str, options: CrawlOptions):
    asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())
    return asyncio.run(_execute_crawl4ai_single(url, options))


async def _execute_crawl4ai_single(url: str, options: CrawlOptions):
    excluded_tags = _build_excluded_tags(options)
    browser_config = BrowserConfig(verbose=settings.DEBUG)
    run_config = CrawlerRunConfig(
        word_count_threshold=10,
        excluded_tags=excluded_tags,
        exclude_external_links=True,
        process_iframes=True,
        remove_overlay_elements=True,
        cache_mode=CacheMode.ENABLED,
    )

    async with AsyncWebCrawler(config=browser_config) as crawler:
        return await crawler.arun(url=url, config=run_config)


def _build_excluded_tags(options: CrawlOptions) -> list[str]:
    excluded_tags: set[str] = set()

    if options.remove_header:
        excluded_tags.add("header")
    if options.remove_footer:
        excluded_tags.add("footer")
    if options.remove_nav:
        excluded_tags.add("nav")
    if options.remove_forms:
        excluded_tags.add("form")
    if options.remove_scripts:
        excluded_tags.update({"script", "noscript"})
    if options.remove_styles:
        excluded_tags.add("style")

    return sorted(excluded_tags)


def _soup_from_crawl4ai_result(result) -> BeautifulSoup:
    html = (
        getattr(result, "cleaned_html", None)
        or getattr(result, "html", None)
        or getattr(result, "fit_html", None)
        or ""
    )
    return BeautifulSoup(html, "lxml")


def _extract_crawl4ai_links(result, soup: BeautifulSoup, base_url: str) -> list[str]:
    links = getattr(result, "links", None) or {}
    collected: list[str] = []
    seen: set[str] = set()

    for group in ("internal", "external"):
        for item in links.get(group, []):
            href = item.get("href") if isinstance(item, dict) else None
            if href and href not in seen:
                seen.add(href)
                collected.append(href)

    if collected:
        return collected
    return extract_links_raw(soup, base_url)


def _extract_crawl4ai_images(result, soup: BeautifulSoup, base_url: str) -> list[str]:
    media = getattr(result, "media", None) or {}
    collected: list[str] = []
    seen: set[str] = set()

    for item in media.get("images", []):
        src = item.get("src") if isinstance(item, dict) else None
        if src and src not in seen:
            seen.add(src)
            collected.append(src)

    if collected:
        return collected
    return extract_images(soup, base_url)


def _normalize_text(markdown: object) -> str:
    if markdown is None:
        return ""
    if isinstance(markdown, str):
        return markdown.strip()

    raw_markdown = getattr(markdown, "raw_markdown", None)
    if isinstance(raw_markdown, str):
        return raw_markdown.strip()

    fit_markdown = getattr(markdown, "fit_markdown", None)
    if isinstance(fit_markdown, str):
        return fit_markdown.strip()

    return str(markdown).strip()


def _safe_int(value, default: int | None = None) -> int | None:
    try:
        return int(value) if value is not None else default
    except (TypeError, ValueError):
        return default
