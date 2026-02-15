from __future__ import annotations

from sqlalchemy.orm import Session
from sqlalchemy import select

from app.models.supplier import Supplier
from app.repositories.base import BaseRepository


class SupplierRepository(BaseRepository[Supplier]):
    def __init__(self, db: Session):
        super().__init__(db, Supplier)

    def get_by_name(self, name: str) -> Supplier | None:
        return self.db.execute(select(Supplier).where(Supplier.name == name)).scalar_one_or_none()

    def list(self, *, page: int, size: int, q: str | None = None):
        stmt = select(Supplier)
        if q:
            stmt = stmt.where(Supplier.name.ilike(f"%{q}%"))
        total = self.count(stmt)
        stmt = stmt.order_by(Supplier.name.asc()).offset((page - 1) * size).limit(size)
        items = self.db.execute(stmt).scalars().all()
        return items, total
