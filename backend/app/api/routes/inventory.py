from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import select, func

from app.core.deps import get_db, get_current_user, require_roles
from app.core.responses import ok
from app.models.user import Role
from app.schemas.inventory import ReceiptRequest, WriteOffRequest, InventoryCountRequest
from app.services.inventory_service import InventoryService
from app.models.inventory import InventoryLot, InventoryTransaction


router = APIRouter(dependencies=[Depends(get_current_user)])


@router.post("/receipt", dependencies=[Depends(require_roles([Role.ADMIN, Role.MANAGER, Role.STOREKEEPER]))])
def receipt(payload: ReceiptRequest, db: Session = Depends(get_db), user=Depends(get_current_user)):
    service = InventoryService(db)
    lot = service.receipt(
        product_id=payload.product_id,
        supplier_id=payload.supplier_id,
        qty=payload.qty,
        unit_price=payload.unit_price,
        expiry_date=payload.expiry_date,
        note=payload.note,
        actor_user_id=user.id,
    )
    return ok(
        {
            "id": lot.id,
            "product_id": lot.product_id,
            "supplier_id": lot.supplier_id,
            "received_qty": float(lot.received_qty),
            "remaining_qty": float(lot.remaining_qty),
            "unit_price": float(lot.unit_price) if lot.unit_price is not None else None,
            "expiry_date": lot.expiry_date,
            "received_at": lot.received_at,
        }
    )


@router.post("/writeoff", dependencies=[Depends(require_roles([Role.ADMIN, Role.STOREKEEPER]))])
def writeoff(payload: WriteOffRequest, db: Session = Depends(get_db), user=Depends(get_current_user)):
    service = InventoryService(db)
    txns = service.writeoff(
        product_id=payload.product_id,
        qty=payload.qty,
        method=payload.method,
        note=payload.note,
        actor_user_id=user.id,
    )
    return ok([_txn_dict(t) for t in txns])


@router.get("/stock")
def stock(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=200),
    q: str | None = None,
    db: Session = Depends(get_db),
):
    service = InventoryService(db)
    lines, total = service.list_stock(page=page, size=size, q=q)
    return ok(lines, meta={"page": page, "size": size, "total": total})


@router.get("/products/{product_id}/lots")
def list_lots(
    product_id: int,
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=200),
    db: Session = Depends(get_db),
):
    service = InventoryService(db)
    lots, total = service.repo.list_lots(product_id=product_id, page=page, size=size)
    data = [
        {
            "id": l.id,
            "product_id": l.product_id,
            "supplier_id": l.supplier_id,
            "received_qty": float(l.received_qty),
            "remaining_qty": float(l.remaining_qty),
            "unit_price": float(l.unit_price) if l.unit_price is not None else None,
            "expiry_date": l.expiry_date,
            "received_at": l.received_at,
        }
        for l in lots
    ]
    return ok(data, meta={"page": page, "size": size, "total": total})


@router.get("/transactions")
def list_transactions(
    page: int = Query(1, ge=1),
    size: int = Query(50, ge=1, le=200),
    product_id: int | None = None,
    reference: str | None = None,
    db: Session = Depends(get_db),
):
    stmt = select(InventoryTransaction)
    if product_id is not None:
        stmt = stmt.where(InventoryTransaction.product_id == product_id)
    if reference is not None:
        stmt = stmt.where(InventoryTransaction.reference == reference)

    total = int(db.execute(select(func.count()).select_from(stmt.subquery())).scalar_one())
    items = (
        db.execute(stmt.order_by(InventoryTransaction.performed_at.desc()).offset((page - 1) * size).limit(size))
        .scalars()
        .all()
    )

    return ok([_txn_dict(t) for t in items], meta={"page": page, "size": size, "total": total})


@router.post("/counts", dependencies=[Depends(require_roles([Role.ADMIN, Role.STOREKEEPER]))])
def create_count(payload: InventoryCountRequest, db: Session = Depends(get_db), user=Depends(get_current_user)):
    service = InventoryService(db)
    c = service.create_inventory_count(
        product_id=payload.product_id,
        counted_qty=payload.counted_qty,
        note=payload.note,
        actor_user_id=user.id,
    )
    return ok({"id": c.id, "product_id": c.product_id, "counted_qty": float(c.counted_qty), "is_applied": c.is_applied})


@router.post("/counts/{count_id}/apply", dependencies=[Depends(require_roles([Role.ADMIN, Role.STOREKEEPER]))])
def apply_count(count_id: int, db: Session = Depends(get_db), user=Depends(get_current_user)):
    service = InventoryService(db)
    result = service.apply_inventory_count(count_id, actor_user_id=user.id)
    # txns уже сохранены в БД
    return ok({"diff": result["diff"], "txns": [_txn_dict(t) for t in result["txns"]]})


def _txn_dict(t: InventoryTransaction):
    return {
        "id": t.id,
        "type": t.type,
        "product_id": t.product_id,
        "lot_id": t.lot_id,
        "qty": float(t.qty),
        "unit_price": float(t.unit_price) if t.unit_price is not None else None,
        "reference": t.reference,
        "note": t.note,
        "performed_at": t.performed_at,
    }
