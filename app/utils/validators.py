
"""
Reusable validation helpers used across schemas and services.
"""
from urllib.parse import urlparse


def is_valid_url(url: str) -> bool:
    """Return True if the string is a valid http/https URL."""
    try:
        result = urlparse(url)
        return result.scheme in ("http", "https") and bool(result.netloc)
    except Exception:
        return False


def is_same_domain(url: str, base_domain: str) -> bool:
    """Return True if the URL belongs to base_domain."""
    try:
        return urlparse(url).netloc == base_domain
    except Exception:
        return False


def normalize_url(url: str) -> str:
    """Strip trailing slashes and URL fragments."""
    parsed = urlparse(url.strip())
    return parsed._replace(fragment="").geturl().rstrip("/")


def is_crawlable_scheme(url: str) -> bool:
    """Return False for mailto:, tel:, javascript:, etc."""
    skip = ("mailto:", "tel:", "javascript:", "data:", "#")
    return not any(url.startswith(s) for s in skip)