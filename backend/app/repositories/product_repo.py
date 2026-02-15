from __future__ import annotations

from sqlalchemy.orm import Session
from sqlalchemy import select

from app.models.product import Product
from app.repositories.base import BaseRepository


class ProductRepository(BaseRepository[Product]):
    def __init__(self, db: Session):
        super().__init__(db, Product)

    def get_by_sku(self, sku: str) -> Product | None:
        return self.db.execute(select(Product).where(Product.sku == sku)).scalar_one_or_none()

    def list(
        self,
        *,
        page: int,
        size: int,
        q: str | None = None,
        category_id: int | None = None,
        is_active: bool | None = None,
        sort_by: str | None = None,
        sort_dir: str | None = None,
    ):
        stmt = select(Product)

        if q:
            stmt = stmt.where((Product.name.ilike(f"%{q}%")) | (Product.sku.ilike(f"%{q}%")))
        if category_id is not None:
            stmt = stmt.where(Product.category_id == category_id)
        if is_active is not None:
            stmt = stmt.where(Product.is_active == is_active)

        total = self.count(stmt)

        # сортировка (белый список полей)
        sort_map = {
            "id": Product.id,
            "sku": Product.sku,
            "name": Product.name,
            "created_at": Product.created_at,
        }
        col = sort_map.get(sort_by or "id", Product.id)
        if (sort_dir or "asc").lower() == "desc":
            stmt = stmt.order_by(col.desc())
        else:
            stmt = stmt.order_by(col.asc())

        stmt = stmt.offset((page - 1) * size).limit(size)
        items = self.db.execute(stmt).scalars().all()
        return items, total
