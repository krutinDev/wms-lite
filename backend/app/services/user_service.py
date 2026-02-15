from __future__ import annotations

from sqlalchemy.orm import Session

from app.core.exceptions import NotFound
from app.models.user import Role
from app.repositories.user_repo import UserRepository


class UserService:
    def __init__(self, db: Session):
        self.db = db
        self.users = UserRepository(db)

    def list_users(self, *, page: int, size: int):
        return self.users.list(page=page, size=size)

    def set_role(self, user_id: int, role: Role):
        user = self.users.get(user_id)
        if not user:
            raise NotFound(message="Пользователь не найден")
        user.role = role
        self.db.commit()
        self.db.refresh(user)
        return user

    def set_active(self, user_id: int, is_active: bool):
        user = self.users.get(user_id)
        if not user:
            raise NotFound(message="Пользователь не найден")
        user.is_active = is_active
        self.db.commit()
        self.db.refresh(user)
        return user
