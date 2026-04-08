
from fastapi import APIRouter

from app.schemas.crawl import CrawlRequest, CrawlResponse
from app.services.crawl_service import crawl_single_page

router = APIRouter(prefix="/crawl", tags=["Crawl"])


@router.post(
    "/page",
    response_model=CrawlResponse,
    summary="Crawl a single page",
    description=(
        "Fetch a single URL and extract structured content. "
        "Supports optional removal of header, footer, nav, forms, scripts, styles. "
        "Easily extensible — add new options to CrawlOptions schema to unlock more features."
    ),
)
async def crawl_page(request: CrawlRequest):
    return await crawl_single_page(request)