"""Common schema utilities - OData response wrappers, pagination, error envelopes."""
from typing import Generic, List, Optional, TypeVar

from pydantic import BaseModel, Field

T = TypeVar("T")


class ODataResponse(BaseModel, Generic[T]):
    """OData V4 single-entity envelope."""
    context: str = Field(default="$metadata#Entity", alias="@odata.context")
    value: T

    model_config = {"populate_by_name": True}


class ODataCollection(BaseModel, Generic[T]):
    """OData V4 collection envelope."""
    context: str = Field(default="$metadata#Collection", alias="@odata.context")
    count: int
    value: List[T]

    model_config = {"populate_by_name": True}


class PaginatedResponse(BaseModel, Generic[T]):
    page: int
    page_size: int
    total: int
    total_pages: int
    items: List[T]


class ErrorResponse(BaseModel):
    code: str
    message: str
    details: Optional[dict] = None
