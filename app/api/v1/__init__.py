
from fastapi import APIRouter
from app.api.v1.routes.sitemap import router as sitemap_router
from app.api.v1.routes.crawl import router as crawl_router

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(sitemap_router)
api_router.include_router(crawl_router)