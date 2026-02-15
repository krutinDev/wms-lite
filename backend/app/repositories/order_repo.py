from __future__ import annotations

from sqlalchemy.orm import Session, selectinload
from sqlalchemy import select

from app.models.order import Order, OrderItem, OrderStatusHistory, OrderStatus
from app.repositories.base import BaseRepository


class OrderRepository(BaseRepository[Order]):
    def __init__(self, db: Session):
        super().__init__(db, Order)

    def get_full(self, order_id: int) -> Order | None:
        stmt = (
            select(Order)
            .where(Order.id == order_id)
            .options(selectinload(Order.items), selectinload(Order.status_history))
        )
        return self.db.execute(stmt).scalar_one_or_none()

    def list(
        self,
        *,
        page: int,
        size: int,
        status: OrderStatus | None = None,
        sort_by: str | None = None,
        sort_dir: str | None = None,
    ):
        stmt = select(Order)
        if status is not None:
            stmt = stmt.where(Order.status == status)

        total = self.count(stmt)

        sort_map = {"id": Order.id, "created_at": Order.created_at, "status": Order.status}
        col = sort_map.get(sort_by or "id", Order.id)
        if (sort_dir or "desc").lower() == "asc":
            stmt = stmt.order_by(col.asc())
        else:
            stmt = stmt.order_by(col.desc())

        stmt = stmt.offset((page - 1) * size).limit(size)
        items = self.db.execute(stmt).scalars().all()
        return items, total
