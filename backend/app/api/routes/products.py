from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.deps import get_db, get_current_user, require_roles
from app.core.responses import ok
from app.models.user import Role
from app.schemas.product import ProductCreate, ProductUpdate
from app.services.catalog_service import CatalogService
from app.core.exceptions import NotFound


router = APIRouter(dependencies=[Depends(get_current_user)])


@router.get("")
def list_products(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=200),
    q: str | None = None,
    category_id: int | None = None,
    is_active: bool | None = None,
    sort_by: str | None = Query(None, description="id|sku|name|created_at"),
    sort_dir: str | None = Query(None, description="asc|desc"),
    db: Session = Depends(get_db),
):
    service = CatalogService(db)
    items, total = service.products.list(
        page=page,
        size=size,
        q=q,
        category_id=category_id,
        is_active=is_active,
        sort_by=sort_by,
        sort_dir=sort_dir,
    )
    data = [
        {
            "id": p.id,
            "sku": p.sku,
            "name": p.name,
            "description": p.description,
            "category_id": p.category_id,
            "unit": p.unit,
            "is_active": p.is_active,
        }
        for p in items
    ]
    return ok(data, meta={"page": page, "size": size, "total": total, "sort_by": sort_by, "sort_dir": sort_dir})


@router.get("/{product_id}")
def get_product(product_id: int, db: Session = Depends(get_db)):
    service = CatalogService(db)
    p = service.products.get(product_id)
    if not p:
        raise NotFound(message="Товар не найден")
    return ok(
        {
            "id": p.id,
            "sku": p.sku,
            "name": p.name,
            "description": p.description,
            "category_id": p.category_id,
            "unit": p.unit,
            "is_active": p.is_active,
        }
    )


@router.post("", dependencies=[Depends(require_roles([Role.ADMIN, Role.MANAGER]))])
def create_product(payload: ProductCreate, db: Session = Depends(get_db)):
    service = CatalogService(db)
    p = service.create_product(
        sku=payload.sku,
        name=payload.name,
        description=payload.description,
        category_id=payload.category_id,
        unit=payload.unit,
    )
    return ok(
        {
            "id": p.id,
            "sku": p.sku,
            "name": p.name,
            "description": p.description,
            "category_id": p.category_id,
            "unit": p.unit,
            "is_active": p.is_active,
        }
    )


@router.patch("/{product_id}", dependencies=[Depends(require_roles([Role.ADMIN, Role.MANAGER]))])
def update_product(product_id: int, payload: ProductUpdate, db: Session = Depends(get_db)):
    service = CatalogService(db)
    p = service.update_product(
        product_id,
        sku=payload.sku,
        name=payload.name,
        description=payload.description,
        category_id=payload.category_id,
        unit=payload.unit,
        is_active=payload.is_active,
    )
    return ok(
        {
            "id": p.id,
            "sku": p.sku,
            "name": p.name,
            "description": p.description,
            "category_id": p.category_id,
            "unit": p.unit,
            "is_active": p.is_active,
        }
    )


@router.delete("/{product_id}", dependencies=[Depends(require_roles([Role.ADMIN, Role.MANAGER]))])
def delete_product(product_id: int, db: Session = Depends(get_db)):
    service = CatalogService(db)
    service.delete_product(product_id)
    return ok({"deleted": True})
