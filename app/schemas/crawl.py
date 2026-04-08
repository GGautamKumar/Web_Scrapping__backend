
from pydantic import BaseModel, field_validator
from typing import Optional, List


class CrawlOptions(BaseModel):
    """
    Feature flags for the single-page crawler.
    Add new fields here to unlock future features —
    the service layer will pick them up automatically.
    """
    # ── Element removal ──────────────────────────────────────────
    remove_header: bool = False
    remove_footer: bool = False
    remove_forms: bool = False
    remove_nav: bool = False
    remove_scripts: bool = True
    remove_styles: bool = False

    # ── Future: more removals ────────────────────────────────────
    # remove_images: bool = False
    # remove_ads: bool = False
    # remove_comments: bool = False
    # remove_iframes: bool = False

    # ── Future: extraction features ─────────────────────────────
    # extract_emails: bool = False
    # extract_phones: bool = False
    # extract_location: bool = False
    # extract_timezone: bool = False
    # extract_social_links: bool = False
    # extract_open_graph: bool = False


class CrawlRequest(BaseModel):
    url: str
    options: Optional[CrawlOptions] = None

    @field_validator("url")
    @classmethod
    def url_must_have_scheme(cls, v: str) -> str:
        v = v.strip()
        if not v.startswith(("http://", "https://")):
            raise ValueError("URL must start with http:// or https://")
        return v

    class Config:
        json_schema_extra = {
            "example": {
                "url": "https://example.com/about",
                "options": {
                    "remove_header": True,
                    "remove_footer": True,
                    "remove_forms": False,
                    "remove_nav": True,
                    "remove_scripts": True,
                    "remove_styles": False,
                },
            }
        }


class HeadingItem(BaseModel):
    level: int
    text: str


class CrawlResponse(BaseModel):
    url: str
    title: Optional[str] = None
    meta_description: Optional[str] = None
    text_content: str
    word_count: int
    links_found: List[str] = []
    images_found: List[str] = []
    headings: List[HeadingItem] = []
    status_code: int
    error: Optional[str] = None