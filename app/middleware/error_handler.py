
"""
Global exception handlers registered on the FastAPI app.
Add new handlers here as new exception types are introduced.
"""
import logging
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError

from app.core.exceptions import (
    CrawlerException,
    InvalidURLException,
    PageFetchException,
    TimeoutException,
)

logger = logging.getLogger(__name__)


def register_exception_handlers(app: FastAPI) -> None:

    @app.exception_handler(RequestValidationError)
    async def validation_error_handler(request: Request, exc: RequestValidationError):
        logger.warning(f"Validation error on {request.url}: {exc.errors()}")
        return JSONResponse(
            status_code=422,
            content={
                "success": False,
                "message": "Validation error",
                "errors": [
                    f"{' → '.join(str(l) for l in e['loc'])}: {e['msg']}"
                    for e in exc.errors()
                ],
            },
        )

    @app.exception_handler(InvalidURLException)
    async def invalid_url_handler(request: Request, exc: InvalidURLException):
        return JSONResponse(
            status_code=400,
            content={"success": False, "message": exc.message, "errors": [exc.message]},
        )

    @app.exception_handler(TimeoutException)
    async def timeout_handler(request: Request, exc: TimeoutException):
        return JSONResponse(
            status_code=504,
            content={"success": False, "message": exc.message, "errors": [exc.message]},
        )

    @app.exception_handler(PageFetchException)
    async def fetch_error_handler(request: Request, exc: PageFetchException):
        return JSONResponse(
            status_code=502,
            content={"success": False, "message": exc.message, "errors": [exc.message]},
        )

    @app.exception_handler(CrawlerException)
    async def crawler_error_handler(request: Request, exc: CrawlerException):
        logger.error(f"CrawlerException: {exc.message}")
        return JSONResponse(
            status_code=500,
            content={"success": False, "message": exc.message, "errors": [exc.message]},
        )

    @app.exception_handler(Exception)
    async def generic_error_handler(request: Request, exc: Exception):
        logger.exception(f"Unhandled exception on {request.url}")
        return JSONResponse(
            status_code=500,
            content={"success": False, "message": "Internal server error", "errors": []},
        )