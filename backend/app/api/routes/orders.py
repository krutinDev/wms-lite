from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.deps import get_db, get_current_user, require_roles
from app.core.responses import ok
from app.models.user import Role
from app.models.order import OrderStatus
from app.schemas.order import OrderCreateRequest, OrderUpdateStatusRequest
from app.services.order_service import OrderService


router = APIRouter(dependencies=[Depends(get_current_user)])


@router.post("", dependencies=[Depends(require_roles([Role.ADMIN, Role.MANAGER]))])
def create_order(payload: OrderCreateRequest, db: Session = Depends(get_db), user=Depends(get_current_user)):
    service = OrderService(db)
    order = service.create_order(
        customer_name=payload.customer_name,
        comment=payload.comment,
        items=[{"product_id": i.product_id, "qty": i.qty} for i in payload.items],
        actor_user_id=user.id,
    )
    return ok(_order_dict(order))


@router.get("")
def list_orders(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=200),
    status: OrderStatus | None = None,
    sort_by: str | None = Query(None, description="id|created_at|status"),
    sort_dir: str | None = Query(None, description="asc|desc"),
    db: Session = Depends(get_db),
):
    service = OrderService(db)
    items, total = service.list_orders(page=page, size=size, status=status, sort_by=sort_by, sort_dir=sort_dir)
    data = [
        {
            "id": o.id,
            "customer_name": o.customer_name,
            "comment": o.comment,
            "status": o.status,
            "created_at": o.created_at,
            "updated_at": o.updated_at,
        }
        for o in items
    ]
    return ok(data, meta={"page": page, "size": size, "total": total, "sort_by": sort_by, "sort_dir": sort_dir})


@router.get("/{order_id}")
def get_order(order_id: int, db: Session = Depends(get_db)):
    service = OrderService(db)
    order = service.get_order(order_id)
    return ok(_order_dict(order))


@router.patch("/{order_id}/status", dependencies=[Depends(require_roles([Role.ADMIN, Role.MANAGER, Role.STOREKEEPER]))])
def set_status(order_id: int, payload: OrderUpdateStatusRequest, db: Session = Depends(get_db), user=Depends(get_current_user)):
    service = OrderService(db)
    order = service.set_status(order_id, new_status=payload.status, comment=payload.comment, actor_user_id=user.id)
    return ok(_order_dict(order))


def _order_dict(order):
    return {
        "id": order.id,
        "customer_name": order.customer_name,
        "comment": order.comment,
        "status": order.status,
        "created_at": order.created_at,
        "updated_at": order.updated_at,
        "items": [{"id": i.id, "product_id": i.product_id, "qty": float(i.qty)} for i in order.items],
        "status_history": [
            {
                "id": h.id,
                "from_status": h.from_status,
                "to_status": h.to_status,
                "comment": h.comment,
                "changed_at": h.changed_at,
            }
            for h in sorted(order.status_history, key=lambda x: x.changed_at)
        ],
    }
