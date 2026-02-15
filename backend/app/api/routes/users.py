from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.deps import get_db, require_roles
from app.core.responses import ok
from app.models.user import Role
from app.schemas.user import UserUpdateRoleRequest, UserUpdateActiveRequest
from app.services.user_service import UserService


router = APIRouter(dependencies=[Depends(require_roles([Role.ADMIN]))])


@router.get("")
def list_users(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=200),
    db: Session = Depends(get_db),
):
    service = UserService(db)
    items, total = service.list_users(page=page, size=size)
    data = [
        {"id": u.id, "email": u.email, "full_name": u.full_name, "role": u.role, "is_active": u.is_active}
        for u in items
    ]
    return ok(data, meta={"page": page, "size": size, "total": total})


@router.patch("/{user_id}/role")
def set_role(user_id: int, payload: UserUpdateRoleRequest, db: Session = Depends(get_db)):
    service = UserService(db)
    u = service.set_role(user_id, payload.role)
    return ok({"id": u.id, "email": u.email, "full_name": u.full_name, "role": u.role, "is_active": u.is_active})


@router.patch("/{user_id}/active")
def set_active(user_id: int, payload: UserUpdateActiveRequest, db: Session = Depends(get_db)):
    service = UserService(db)
    u = service.set_active(user_id, payload.is_active)
    return ok({"id": u.id, "email": u.email, "full_name": u.full_name, "role": u.role, "is_active": u.is_active})
