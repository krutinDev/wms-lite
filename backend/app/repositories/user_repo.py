from __future__ import annotations

from sqlalchemy.orm import Session
from sqlalchemy import select

from app.models.user import User
from app.repositories.base import BaseRepository


class UserRepository(BaseRepository[User]):
    def __init__(self, db: Session):
        super().__init__(db, User)

    def get_by_email(self, email: str) -> User | None:
        return self.db.execute(select(User).where(User.email == email)).scalar_one_or_none()

    def list(self, *, page: int, size: int):
        stmt = select(User).order_by(User.id.asc()).offset((page - 1) * size).limit(size)
        items = self.db.execute(stmt).scalars().all()
        total = self.count(select(User))
        return items, total
