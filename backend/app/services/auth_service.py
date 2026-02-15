from __future__ import annotations

from sqlalchemy.orm import Session

from app.core.exceptions import Conflict, Unauthorized
from app.core.security import hash_password, verify_password, create_access_token
from app.models.user import User, Role
from app.repositories.user_repo import UserRepository


class AuthService:
    def __init__(self, db: Session):
        self.db = db
        self.users = UserRepository(db)

    def register(self, *, email: str, password: str, full_name: str | None = None) -> User:
        if self.users.get_by_email(email):
            raise Conflict(message="Пользователь с таким email уже существует")

        user = User(email=email, hashed_password=hash_password(password), full_name=full_name, role=Role.MANAGER)
        self.users.add(user)
        self.db.commit()
        self.db.refresh(user)
        return user

    def authenticate(self, *, email: str, password: str) -> User:
        user = self.users.get_by_email(email)
        if not user or not user.is_active:
            raise Unauthorized(message="Неверный логин или пароль")

        if not verify_password(password, user.hashed_password):
            raise Unauthorized(message="Неверный логин или пароль")

        return user
    
    def create_token_for_user(self, user: User) -> str:
        return create_access_token(str(user.id), extra={"role": user.role})
