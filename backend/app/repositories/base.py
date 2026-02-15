from __future__ import annotations

from typing import Generic, TypeVar, Type, Any

from sqlalchemy.orm import Session
from sqlalchemy import select, func

T = TypeVar("T")


class BaseRepository(Generic[T]):
    def __init__(self, db: Session, model: Type[T]):
        self.db = db
        self.model = model

    def get(self, obj_id: int) -> T | None:
        return self.db.get(self.model, obj_id)

    def add(self, obj: T) -> T:
        self.db.add(obj)
        return obj

    def delete(self, obj: T) -> None:
        self.db.delete(obj)

    def count(self, stmt) -> int:
        # Подсчёт для пагинации
        sub = stmt.subquery()
        return int(self.db.execute(select(func.count()).select_from(sub)).scalar_one())
