from __future__ import annotations

from pydantic import BaseModel, Field


class SupplierCreate(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    contact_info: str | None = None


class SupplierUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=160)
    contact_info: str | None = None


class SupplierOut(BaseModel):
    id: int
    name: str
    contact_info: str | None
