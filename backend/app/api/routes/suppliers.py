from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.deps import get_db, get_current_user, require_roles
from app.core.responses import ok
from app.models.user import Role
from app.schemas.supplier import SupplierCreate, SupplierUpdate
from app.services.catalog_service import CatalogService


router = APIRouter(dependencies=[Depends(get_current_user)])


@router.get("")
def list_suppliers(
    page: int = Query(1, ge=1),
    size: int = Query(50, ge=1, le=200),
    q: str | None = None,
    db: Session = Depends(get_db),
):
    service = CatalogService(db)
    items, total = service.suppliers.list(page=page, size=size, q=q)
    data = [{"id": s.id, "name": s.name, "contact_info": s.contact_info} for s in items]
    return ok(data, meta={"page": page, "size": size, "total": total})


@router.post("", dependencies=[Depends(require_roles([Role.ADMIN, Role.MANAGER]))])
def create_supplier(payload: SupplierCreate, db: Session = Depends(get_db)):
    service = CatalogService(db)
    s = service.create_supplier(name=payload.name, contact_info=payload.contact_info)
    return ok({"id": s.id, "name": s.name, "contact_info": s.contact_info})


@router.patch("/{supplier_id}", dependencies=[Depends(require_roles([Role.ADMIN, Role.MANAGER]))])
def update_supplier(supplier_id: int, payload: SupplierUpdate, db: Session = Depends(get_db)):
    service = CatalogService(db)
    s = service.update_supplier(supplier_id, name=payload.name, contact_info=payload.contact_info)
    return ok({"id": s.id, "name": s.name, "contact_info": s.contact_info})


@router.delete("/{supplier_id}", dependencies=[Depends(require_roles([Role.ADMIN, Role.MANAGER]))])
def delete_supplier(supplier_id: int, db: Session = Depends(get_db)):
    service = CatalogService(db)
    service.delete_supplier(supplier_id)
    return ok({"deleted": True})
