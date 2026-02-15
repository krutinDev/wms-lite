from __future__ import annotations

from sqlalchemy.orm import Session
from sqlalchemy import select

from app.models.category import Category
from app.repositories.base import BaseRepository


class CategoryRepository(BaseRepository[Category]):
    def __init__(self, db: Session):
        super().__init__(db, Category)

    def get_by_name(self, name: str) -> Category | None:
        return self.db.execute(select(Category).where(Category.name == name)).scalar_one_or_none()

    def list(self, *, page: int, size: int, q: str | None = None):
        stmt = select(Category)
        if q:
            stmt = stmt.where(Category.name.ilike(f"%{q}%"))
        total = self.count(stmt)
        stmt = stmt.order_by(Category.name.asc()).offset((page - 1) * size).limit(size)
        items = self.db.execute(stmt).scalars().all()
        return items, total
