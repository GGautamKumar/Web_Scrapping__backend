
import io
from fastapi import APIRouter
from fastapi.responses import StreamingResponse

from app.schemas.sitemap import SitemapRequest, SitemapResponse
from app.services.sitemap_service import crawl_sitemap
from app.utils.csv_exporter import generate_sitemap_csv

router = APIRouter(prefix="/sitemap", tags=["Sitemap"])


@router.post(
    "/crawl",
    response_model=SitemapResponse,
    summary="Crawl a website",
    description="Crawl a website starting from the given URL and return all discovered links as JSON.",
)
async def crawl_site(request: SitemapRequest):
    return await crawl_sitemap(request)


@router.post(
    "/export-csv",
    summary="Export sitemap as CSV",
    description="Crawl a website and return all discovered links as a downloadable CSV file.",
)
async def export_sitemap_csv(request: SitemapRequest):
    result = await crawl_sitemap(request)
    csv_content = generate_sitemap_csv(result.links)
    filename = f"sitemap_{result.total_links}_links.csv"

    return StreamingResponse(
        io.StringIO(csv_content),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )