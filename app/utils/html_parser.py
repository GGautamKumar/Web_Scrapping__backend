
"""
All BeautifulSoup HTML parsing logic lives here.
Services stay clean — they just call these utility functions.
"""
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
from typing import List, Tuple, Optional

from app.schemas.crawl import CrawlOptions


# ── Link extraction ────────────────────────────────────────────────────────────

def extract_links(html: str, base_url: str, base_domain: str) -> List[str]:
    """
    Parse HTML and return all same-domain absolute URLs (fragments stripped).
    Used by the sitemap service.
    """
    soup = BeautifulSoup(html, "lxml")
    links = []
    for tag in soup.find_all("a", href=True):
        href = tag["href"].strip()
        if not href or href.startswith(("mailto:", "tel:", "javascript:")):
            continue
        absolute = urljoin(base_url, href)
        parsed = urlparse(absolute)
        if parsed.netloc != base_domain:
            continue
        clean = parsed._replace(fragment="").geturl()
        links.append(clean)
    return links


def extract_links_raw(soup: BeautifulSoup, base_url: str) -> List[str]:
    """
    Return all unique absolute links from a BeautifulSoup object.
    Used by the crawl service (before element removal).
    """
    seen = set()
    links = []
    for tag in soup.find_all("a", href=True):
        href = tag["href"].strip()
        if not href or href.startswith(("mailto:", "tel:", "javascript:")):
            continue
        absolute = urljoin(base_url, href)
        if absolute not in seen:
            seen.add(absolute)
            links.append(absolute)
    return links


# ── Image extraction ───────────────────────────────────────────────────────────

def extract_images(soup: BeautifulSoup, base_url: str) -> List[str]:
    """Return all unique absolute image src URLs."""
    seen = set()
    images = []
    for tag in soup.find_all("img", src=True):
        src = tag["src"].strip()
        if not src:
            continue
        absolute = urljoin(base_url, src)
        if absolute not in seen:
            seen.add(absolute)
            images.append(absolute)
    return images


# ── Heading extraction ─────────────────────────────────────────────────────────

def extract_headings(soup: BeautifulSoup) -> List[dict]:
    """Return all headings h1–h6 with their level and text."""
    headings = []
    for level in range(1, 7):
        for tag in soup.find_all(f"h{level}"):
            text = tag.get_text(strip=True)
            if text:
                headings.append({"level": level, "text": text})
    return headings


# ── Meta extraction ────────────────────────────────────────────────────────────

def extract_meta(soup: BeautifulSoup) -> Tuple[Optional[str], Optional[str]]:
    """Return (title, meta_description) from the page."""
    title = soup.title.get_text(strip=True) if soup.title else None

    meta_tag = soup.find("meta", attrs={"name": "description"})
    meta_description = (
        meta_tag.get("content", "").strip()
        if meta_tag
        else None
    )
    return title, meta_description


# ── Element removal ────────────────────────────────────────────────────────────

def _decompose_by_tag(soup: BeautifulSoup, *tags: str) -> None:
    for tag in soup.find_all(list(tags)):
        tag.decompose()


def _decompose_by_class_keyword(soup: BeautifulSoup, keyword: str) -> None:
    for tag in soup.find_all(
        class_=lambda c: c and keyword in " ".join(c).lower()
    ):
        tag.decompose()


def remove_elements(soup: BeautifulSoup, options: CrawlOptions) -> BeautifulSoup:
    """
    Remove HTML elements based on CrawlOptions flags.
    Add a new block here whenever a new removal option is added to CrawlOptions.
    """
    if options.remove_header:
        _decompose_by_tag(soup, "header")
        _decompose_by_class_keyword(soup, "header")

    if options.remove_footer:
        _decompose_by_tag(soup, "footer")
        _decompose_by_class_keyword(soup, "footer")

    if options.remove_nav:
        _decompose_by_tag(soup, "nav")
        _decompose_by_class_keyword(soup, "nav")

    if options.remove_forms:
        _decompose_by_tag(soup, "form")

    if options.remove_scripts:
        _decompose_by_tag(soup, "script", "noscript")

    if options.remove_styles:
        _decompose_by_tag(soup, "style")

    # ── Future removals (uncomment when option is added to schema) ──
    # if options.remove_images:
    #     _decompose_by_tag(soup, "img", "picture", "figure")
    #
    # if options.remove_ads:
    #     _decompose_by_class_keyword(soup, "ad")
    #     _decompose_by_class_keyword(soup, "advertisement")
    #     _decompose_by_class_keyword(soup, "banner")
    #
    # if options.remove_iframes:
    #     _decompose_by_tag(soup, "iframe")
    #
    # if options.remove_comments:
    #     from bs4 import Comment
    #     for comment in soup.find_all(string=lambda t: isinstance(t, Comment)):
    #         comment.extract()

    return soup