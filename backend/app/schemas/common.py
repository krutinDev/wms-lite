from __future__ import annotations

from typing import Any, Optional

from pydantic import BaseModel


class ApiError(BaseModel):
    code: str
    message: str
    details: Any | None = None


class ApiResponse(BaseModel):
    success: bool
    data: Any | None = None
    meta: Any | None = None
    error: Optional[ApiError] = None


class PageMeta(BaseModel):
    page: int
    size: int
    total: int
    sort_by: str | None = None
    sort_dir: str | None = None
