from __future__ import annotations

from datetime import date, datetime
from enum import Enum

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    Enum as SAEnum,
    ForeignKey,
    Integer,
    Boolean,
    Numeric,
    String,
    Text,
    func,
    Index,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class WriteOffMethod(str, Enum):
    FIFO = "FIFO"
    LIFO = "LIFO"


class InventoryTxnType(str, Enum):
    RECEIPT = "RECEIPT"
    WRITEOFF = "WRITEOFF"
    ADJUSTMENT = "ADJUSTMENT"
    RESERVE = "RESERVE"
    RELEASE_RESERVE = "RELEASE_RESERVE"
    CONSUME_RESERVE = "CONSUME_RESERVE"


class ReservationStatus(str, Enum):
    ACTIVE = "ACTIVE"
    RELEASED = "RELEASED"
    CONSUMED = "CONSUMED"


class InventoryLot(Base):
    """Партия товара на складе (batch/lot).

    Для FIFO/LIFO списаний важно хранить отдельные партии и их остаток.
    """

    __tablename__ = "inventory_lots"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)

    product_id: Mapped[int] = mapped_column(ForeignKey("products.id", ondelete="RESTRICT"), index=True)
    supplier_id: Mapped[int | None] = mapped_column(ForeignKey("suppliers.id", ondelete="SET NULL"), nullable=True)

    received_qty: Mapped[float] = mapped_column(Numeric(14, 3), nullable=False)
    remaining_qty: Mapped[float] = mapped_column(Numeric(14, 3), nullable=False)

    unit_price: Mapped[float | None] = mapped_column(Numeric(14, 2), nullable=True)
    expiry_date: Mapped[date | None] = mapped_column(Date, nullable=True)

    received_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    created_by_user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)

    __table_args__ = (
        CheckConstraint("received_qty > 0", name="chk_lot_received_qty_gt_0"),
        CheckConstraint("remaining_qty >= 0", name="chk_lot_remaining_qty_ge_0"),
        Index("ix_lot_product_received_at", "product_id", "received_at"),
    )

    product = relationship("Product")
    supplier = relationship("Supplier")


class InventoryTransaction(Base):
    """Лог всех складских движений."""

    __tablename__ = "inventory_transactions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)

    type: Mapped[InventoryTxnType] = mapped_column(SAEnum(InventoryTxnType, name="inventory_txn_type"), index=True)

    product_id: Mapped[int] = mapped_column(ForeignKey("products.id", ondelete="RESTRICT"), index=True)
    lot_id: Mapped[int | None] = mapped_column(ForeignKey("inventory_lots.id", ondelete="SET NULL"), nullable=True)

    qty: Mapped[float] = mapped_column(Numeric(14, 3), nullable=False)
    unit_price: Mapped[float | None] = mapped_column(Numeric(14, 2), nullable=True)

    reference: Mapped[str | None] = mapped_column(String(64), index=True, nullable=True)  # например: "order:123"
    note: Mapped[str | None] = mapped_column(Text, nullable=True)

    performed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    performed_by_user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)

    __table_args__ = (
        CheckConstraint("qty != 0", name="chk_txn_qty_ne_0"),
    )

    product = relationship("Product")
    lot = relationship("InventoryLot")


class InventoryReservation(Base):
    """Резерв под заказ. Пока резерв активен, товар нельзя списать под другие операции."""

    __tablename__ = "inventory_reservations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)

    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id", ondelete="CASCADE"), index=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id", ondelete="RESTRICT"), index=True)

    qty: Mapped[float] = mapped_column(Numeric(14, 3), nullable=False)
    status: Mapped[ReservationStatus] = mapped_column(
        SAEnum(ReservationStatus, name="reservation_status"), nullable=False, default=ReservationStatus.ACTIVE
    )

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    __table_args__ = (
        CheckConstraint("qty > 0", name="chk_reserve_qty_gt_0"),
        Index("ix_reservation_order_product", "order_id", "product_id"),
    )

    product = relationship("Product")


class InventoryCount(Base):
    """Инвентаризация: фиксируем 'посчитанное' количество и затем делаем корректировку."""

    __tablename__ = "inventory_counts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)

    product_id: Mapped[int] = mapped_column(ForeignKey("products.id", ondelete="RESTRICT"), index=True)
    counted_qty: Mapped[float] = mapped_column(Numeric(14, 3), nullable=False)

    note: Mapped[str | None] = mapped_column(Text, nullable=True)

    performed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    performed_by_user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)

    is_applied: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    __table_args__ = (
        CheckConstraint("counted_qty >= 0", name="chk_count_qty_ge_0"),
    )

    product = relationship("Product")
