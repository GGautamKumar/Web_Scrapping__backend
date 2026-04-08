
from pydantic import BaseModel
from typing import Generic, TypeVar, Optional, List

T = TypeVar("T")


class APIResponse(BaseModel, Generic[T]):
    """Standard wrapper for all API responses."""
    success: bool = True
    message: str = "OK"
    data: Optional[T] = None
    errors: List[str] = []


class PaginationMeta(BaseModel):
    total: int
    page: int
    per_page: int
    total_pages: int