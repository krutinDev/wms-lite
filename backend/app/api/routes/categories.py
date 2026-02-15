from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.deps import get_db, get_current_user, require_roles
from app.core.responses import ok
from app.models.user import Role
from app.schemas.category import CategoryCreate, CategoryUpdate
from app.services.catalog_service import CatalogService


router = APIRouter(dependencies=[Depends(get_current_user)])


@router.get("")
def list_categories(
    page: int = Query(1, ge=1),
    size: int = Query(50, ge=1, le=200),
    q: str | None = None,
    db: Session = Depends(get_db),
):
    service = CatalogService(db)
    items, total = service.categories.list(page=page, size=size, q=q)
    data = [{"id": c.id, "name": c.name, "description": c.description} for c in items]
    return ok(data, meta={"page": page, "size": size, "total": total})


@router.post("", dependencies=[Depends(require_roles([Role.ADMIN, Role.MANAGER]))])
def create_category(payload: CategoryCreate, db: Session = Depends(get_db)):
    service = CatalogService(db)
    c = service.create_category(name=payload.name, description=payload.description)
    return ok({"id": c.id, "name": c.name, "description": c.description})


@router.patch("/{category_id}", dependencies=[Depends(require_roles([Role.ADMIN, Role.MANAGER]))])
def update_category(category_id: int, payload: CategoryUpdate, db: Session = Depends(get_db)):
    service = CatalogService(db)
    c = service.update_category(category_id, name=payload.name, description=payload.description)
    return ok({"id": c.id, "name": c.name, "description": c.description})


@router.delete("/{category_id}", dependencies=[Depends(require_roles([Role.ADMIN, Role.MANAGER]))])
def delete_category(category_id: int, db: Session = Depends(get_db)):
    service = CatalogService(db)
    service.delete_category(category_id)
    return ok({"deleted": True})
