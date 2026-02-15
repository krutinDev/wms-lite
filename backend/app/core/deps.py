from __future__ import annotations

from typing import Generator, Iterable

from fastapi import Depends
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.core.exceptions import Forbidden, Unauthorized
from app.core.security import decode_token
from app.db.session import SessionLocal
from app.repositories.user_repo import UserRepository
from app.models.user import Role


oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
):
    try:
        payload = decode_token(token)
        user_id = int(payload.get("sub"))
    except Exception:
        raise Unauthorized(message="Некорректный токен")

    user = UserRepository(db).get(user_id)
    if not user or not user.is_active:
        raise Unauthorized(message="Пользователь не найден или отключён")
    return user


def require_roles(allowed_roles: Iterable[Role]):
    """Dependency-фабрика. Пример:

    @router.get(..., dependencies=[Depends(require_roles([Role.ADMIN]))])

    или:

    def endpoint(user=Depends(require_roles([...]))): ...
    """

    def _dep(user=Depends(get_current_user)):
        if user.role not in allowed_roles:
            raise Forbidden()
        return user

    return _dep
