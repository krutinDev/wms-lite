from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field

from app.models.order import OrderStatus


class OrderItemCreate(BaseModel):
    product_id: int
    qty: float = Field(gt=0)


class OrderCreateRequest(BaseModel):
    customer_name: str | None = Field(default=None, max_length=255)
    comment: str | None = None
    items: list[OrderItemCreate] = Field(min_length=1)


class OrderItemOut(BaseModel):
    id: int
    product_id: int
    qty: float


class OrderStatusHistoryOut(BaseModel):
    id: int
    from_status: OrderStatus | None
    to_status: OrderStatus
    comment: str | None
    changed_at: datetime


class OrderOut(BaseModel):
    id: int
    customer_name: str | None
    comment: str | None
    status: OrderStatus
    created_at: datetime
    updated_at: datetime
    items: list[OrderItemOut]
    status_history: list[OrderStatusHistoryOut]


class OrderUpdateStatusRequest(BaseModel):
    status: OrderStatus
    comment: str | None = None
