from __future__ import annotations

from sqlalchemy.orm import Session
from sqlalchemy import select, func

from app.models.inventory import InventoryLot, InventoryReservation, ReservationStatus, InventoryTransaction
from app.models.product import Product


class InventoryRepository:
    def __init__(self, db: Session):
        self.db = db

    def create_lot(self, lot: InventoryLot) -> InventoryLot:
        self.db.add(lot)
        return lot

    def add_txn(self, txn: InventoryTransaction) -> InventoryTransaction:
        self.db.add(txn)
        return txn

    def list_lots(self, *, product_id: int, page: int, size: int):
        stmt = select(InventoryLot).where(InventoryLot.product_id == product_id)
        total = int(self.db.execute(select(func.count()).select_from(stmt.subquery())).scalar_one())
        items = (
            self.db.execute(
                stmt.order_by(InventoryLot.received_at.desc()).offset((page - 1) * size).limit(size)
            )
            .scalars()
            .all()
        )
        return items, total

    def get_total_on_hand(self, product_id: int) -> float:
        val = self.db.execute(
            select(func.coalesce(func.sum(InventoryLot.remaining_qty), 0)).where(InventoryLot.product_id == product_id)
        ).scalar_one()
        return float(val)

    def get_total_reserved(self, product_id: int) -> float:
        val = self.db.execute(
            select(func.coalesce(func.sum(InventoryReservation.qty), 0)).where(
                InventoryReservation.product_id == product_id,
                InventoryReservation.status == ReservationStatus.ACTIVE,
            )
        ).scalar_one()
        return float(val)

    def list_stock(self, *, page: int, size: int, q: str | None = None):
        # Остатки считаем как агрегаты по товарам
        prod_stmt = select(Product)
        if q:
            prod_stmt = prod_stmt.where((Product.name.ilike(f"%{q}%")) | (Product.sku.ilike(f"%{q}%")))

        total = int(self.db.execute(select(func.count()).select_from(prod_stmt.subquery())).scalar_one())

        products = (
            self.db.execute(prod_stmt.order_by(Product.id.asc()).offset((page - 1) * size).limit(size)).scalars().all()
        )

        return products, total

    def get_lots_for_outflow(self, *, product_id: int, method: str):
        stmt = select(InventoryLot).where(
            InventoryLot.product_id == product_id,
            InventoryLot.remaining_qty > 0,
        )
        if method == "FIFO":
            stmt = stmt.order_by(InventoryLot.received_at.asc(), InventoryLot.id.asc())
        else:
            stmt = stmt.order_by(InventoryLot.received_at.desc(), InventoryLot.id.desc())
        
        return self.db.execute(stmt.with_for_update()).scalars().all()

    def create_reservation(self, res: InventoryReservation) -> InventoryReservation:
        self.db.add(res)
        return res

    def get_active_reservations_by_order(self, order_id: int):
        stmt = select(InventoryReservation).where(
            InventoryReservation.order_id == order_id,
            InventoryReservation.status == ReservationStatus.ACTIVE,
        )
        return self.db.execute(stmt).scalars().all()
