
from fastapi import HTTPException


class CrawlerException(Exception):
    """Base exception for all crawler errors."""
    def __init__(self, message: str):
        self.message = message
        super().__init__(message)


class InvalidURLException(CrawlerException):
    """Raised when a URL fails validation."""
    pass


class CrawlDepthExceededException(CrawlerException):
    """Raised when crawl depth exceeds configured limit."""
    pass


class ExternalDomainException(CrawlerException):
    """Raised when crawl tries to leave the target domain."""
    pass


class PageFetchException(CrawlerException):
    """Raised when a page cannot be fetched."""
    pass


class TimeoutException(CrawlerException):
    """Raised when a request times out."""
    pass