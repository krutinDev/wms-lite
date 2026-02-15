from __future__ import annotations

from sqlalchemy.orm import Session

from app.core.exceptions import Conflict, NotFound
from app.models.order import Order, OrderItem, OrderStatusHistory, OrderStatus
from app.repositories.order_repo import OrderRepository
from app.services.inventory_service import InventoryService


class OrderService:
    def __init__(self, db: Session):
        self.db = db
        self.orders = OrderRepository(db)
        self.inventory = InventoryService(db)

    def create_order(
        self,
        *,
        customer_name: str | None,
        comment: str | None,
        items: list[dict],
        actor_user_id: int | None,
    ) -> Order:
        """Создаём заказ и сразу резервируем товары."""

        order = Order(customer_name=customer_name, comment=comment, status=OrderStatus.DRAFT, created_by_user_id=actor_user_id)
        self.db.add(order)
        self.db.flush()

        # Добавляем позиции
        for it in items:
            oi = OrderItem(order_id=order.id, product_id=it["product_id"], qty=it["qty"])
            self.db.add(oi)

        # Резервируем
        for it in items:
            self.inventory.reserve_for_order(
                order_id=order.id,
                product_id=it["product_id"],
                qty=it["qty"],
                actor_user_id=actor_user_id,
            )

        # Обновляем статус
        prev = order.status
        order.status = OrderStatus.RESERVED
        hist = OrderStatusHistory(
            order_id=order.id,
            from_status=prev,
            to_status=order.status,
            comment="Заказ создан, товары зарезервированы",
            changed_by_user_id=actor_user_id,
        )
        self.db.add(hist)

        self.db.commit()
        self.db.refresh(order)
        return self.orders.get_full(order.id)  # type: ignore

    def get_order(self, order_id: int) -> Order:
        order = self.orders.get_full(order_id)
        if not order:
            raise NotFound(message="Заказ не найден")
        return order

    def list_orders(self, *, page: int, size: int, status: OrderStatus | None, sort_by: str | None, sort_dir: str | None):
        return self.orders.list(page=page, size=size, status=status, sort_by=sort_by, sort_dir=sort_dir)

    def set_status(self, order_id: int, *, new_status: OrderStatus, comment: str | None, actor_user_id: int | None) -> Order:
        order = self.orders.get_full(order_id)
        if not order:
            raise NotFound(message="Заказ не найден")

        old_status = order.status
        if old_status == new_status:
            return order

        allowed = {
            OrderStatus.RESERVED: {OrderStatus.PICKING, OrderStatus.CANCELLED},
            OrderStatus.PICKING: {OrderStatus.SHIPPED, OrderStatus.CANCELLED},
            OrderStatus.SHIPPED: set(),
            OrderStatus.CANCELLED: set(),
            OrderStatus.DRAFT: {OrderStatus.CANCELLED},
        }

        if new_status not in allowed.get(old_status, set()):
            raise Conflict(message="Недопустимый переход статуса", details={"from": old_status, "to": new_status})

        if new_status == OrderStatus.CANCELLED:
            self.inventory.release_order_reservations(order_id=order.id, actor_user_id=actor_user_id)

        if new_status == OrderStatus.SHIPPED:
            self.inventory.consume_order_reservations(order_id=order.id, actor_user_id=actor_user_id)

        order.status = new_status
        hist = OrderStatusHistory(
            order_id=order.id,
            from_status=old_status,
            to_status=new_status,
            comment=comment,
            changed_by_user_id=actor_user_id,
        )
        self.db.add(hist)
        self.db.commit()

        return self.orders.get_full(order.id)
