from __future__ import annotations

from pydantic import BaseModel, Field


class ProductCreate(BaseModel):
    sku: str = Field(min_length=2, max_length=64)
    name: str = Field(min_length=2, max_length=255)
    description: str | None = None
    category_id: int | None = None
    unit: str = Field(min_length=1, max_length=32)


class ProductUpdate(BaseModel):
    sku: str | None = Field(default=None, min_length=2, max_length=64)
    name: str | None = Field(default=None, min_length=2, max_length=255)
    description: str | None = None
    category_id: int | None = None
    unit: str | None = Field(default=None, min_length=1, max_length=32)
    is_active: bool | None = None


class ProductOut(BaseModel):
    id: int
    sku: str
    name: str
    description: str | None
    category_id: int | None
    unit: str
    is_active: bool
