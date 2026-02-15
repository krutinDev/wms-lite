from __future__ import annotations

from datetime import date, datetime

from pydantic import BaseModel, Field

from app.models.inventory import WriteOffMethod, InventoryTxnType, ReservationStatus


class ReceiptRequest(BaseModel):
    product_id: int
    supplier_id: int | None = None
    qty: float = Field(gt=0)
    unit_price: float | None = Field(default=None, ge=0)
    expiry_date: date | None = None
    note: str | None = None


class WriteOffRequest(BaseModel):
    product_id: int
    qty: float = Field(gt=0)
    method: WriteOffMethod = WriteOffMethod.FIFO
    note: str | None = None


class InventoryCountRequest(BaseModel):
    product_id: int
    counted_qty: float = Field(ge=0)
    note: str | None = None


class StockLine(BaseModel):
    product_id: int
    sku: str
    name: str
    unit: str
    on_hand_qty: float
    reserved_qty: float
    available_qty: float


class InventoryLotOut(BaseModel):
    id: int
    product_id: int
    supplier_id: int | None
    received_qty: float
    remaining_qty: float
    unit_price: float | None
    expiry_date: date | None
    received_at: datetime


class InventoryTxnOut(BaseModel):
    id: int
    type: InventoryTxnType
    product_id: int
    lot_id: int | None
    qty: float
    unit_price: float | None
    reference: str | None
    note: str | None
    performed_at: datetime


class ReservationOut(BaseModel):
    id: int
    order_id: int
    product_id: int
    qty: float
    status: ReservationStatus
    created_at: datetime
