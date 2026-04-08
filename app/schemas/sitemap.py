
from pydantic import BaseModel, field_validator
from typing import Optional, List


class SitemapRequest(BaseModel):
    url: str
    max_depth: Optional[int] = 2
    max_links: Optional[int] = 500

    @field_validator("url")
    @classmethod
    def url_must_have_scheme(cls, v: str) -> str:
        v = v.strip()
        if not v.startswith(("http://", "https://")):
            raise ValueError("URL must start with http:// or https://")
        return v

    @field_validator("max_depth")
    @classmethod
    def depth_in_range(cls, v: int) -> int:
        if v is not None and not (1 <= v <= 10):
            raise ValueError("max_depth must be between 1 and 10")
        return v

    @field_validator("max_links")
    @classmethod
    def links_in_range(cls, v: int) -> int:
        if v is not None and not (1 <= v <= 5000):
            raise ValueError("max_links must be between 1 and 5000")
        return v

    class Config:
        json_schema_extra = {
            "example": {
                "url": "https://example.com",
                "max_depth": 2,
                "max_links": 500,
            }
        }


class LinkItem(BaseModel):
    url: str
    source_url: str
    depth: int
    status_code: Optional[int] = None
    link_text: Optional[str] = None


class SitemapResponse(BaseModel):
    base_url: str
    total_links: int
    links: List[LinkItem]
    errors: List[str] = []