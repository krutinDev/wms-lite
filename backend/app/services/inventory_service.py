from __future__ import annotations

from sqlalchemy.orm import Session

from app.core.exceptions import Conflict, NotFound
from app.models.inventory import (
    InventoryLot,
    InventoryTransaction,
    InventoryTxnType,
    WriteOffMethod,
    InventoryReservation,
    ReservationStatus,
    InventoryCount,
)
from app.repositories.inventory_repo import InventoryRepository
from app.repositories.product_repo import ProductRepository


class InventoryService:
    def __init__(self, db: Session):
        self.db = db
        self.repo = InventoryRepository(db)
        self.products = ProductRepository(db)

    def receipt(
        self,
        *,
        product_id: int,
        supplier_id: int | None,
        qty: float,
        unit_price: float | None,
        expiry_date,
        note: str | None,
        actor_user_id: int | None,
    ) -> InventoryLot:
        product = self.products.get(product_id)
        if not product:
            raise NotFound(message="Товар не найден")

        lot = InventoryLot(
            product_id=product_id,
            supplier_id=supplier_id,
            received_qty=qty,
            remaining_qty=qty,
            unit_price=unit_price,
            expiry_date=expiry_date,
            created_by_user_id=actor_user_id,
        )
        self.repo.create_lot(lot)

        txn = InventoryTransaction(
            type=InventoryTxnType.RECEIPT,
            product_id=product_id,
            lot=lot,
            qty=qty,
            unit_price=unit_price,
            reference=None,
            note=note,
            performed_by_user_id=actor_user_id,
        )
        self.repo.add_txn(txn)

        self.db.commit()
        self.db.refresh(lot)
        return lot

    def writeoff(
        self,
        *,
        product_id: int,
        qty: float,
        method: WriteOffMethod,
        note: str | None,
        actor_user_id: int | None,
    ) -> list[InventoryTransaction]:
        product = self.products.get(product_id)
        if not product:
            raise NotFound(message="Товар не найден")

        on_hand = self.repo.get_total_on_hand(product_id)
        reserved = self.repo.get_total_reserved(product_id)
        available = on_hand - reserved

        if available + 1e-9 < qty:
            raise Conflict(
                message="Недостаточно доступного остатка (часть товара зарезервирована)",
                details={"on_hand": on_hand, "reserved": reserved, "available": available},
            )

        lots = self.repo.get_lots_for_outflow(product_id=product_id, method=method.value)

        to_take = qty
        txns: list[InventoryTransaction] = []

        for lot in lots:
            if to_take <= 0:
                break
            can_take = float(lot.remaining_qty)
            take = min(can_take, to_take)
            if take <= 0:
                continue

            lot.remaining_qty = float(lot.remaining_qty) - take
            to_take -= take

            txn = InventoryTransaction(
                type=InventoryTxnType.WRITEOFF,
                product_id=product_id,
                lot_id=lot.id,
                qty=-take,  # отрицательное = расход
                unit_price=lot.unit_price,
                reference=None,
                note=note,
                performed_by_user_id=actor_user_id,
            )
            self.repo.add_txn(txn)
            txns.append(txn)

        if to_take > 1e-9:
            raise Conflict(message="Не удалось списать нужное количество (недостаточно партий)")

        self.db.commit()
        return txns

    def list_stock(self, *, page: int, size: int, q: str | None = None):
        products, total = self.repo.list_stock(page=page, size=size, q=q)
        lines = []
        for p in products:
            on_hand = self.repo.get_total_on_hand(p.id)
            reserved = self.repo.get_total_reserved(p.id)
            available = on_hand - reserved
            lines.append(
                {
                    "product_id": p.id,
                    "sku": p.sku,
                    "name": p.name,
                    "unit": p.unit,
                    "on_hand_qty": on_hand,
                    "reserved_qty": reserved,
                    "available_qty": available,
                }
            )
        return lines, total

    def create_inventory_count(
        self, *, product_id: int, counted_qty: float, note: str | None, actor_user_id: int | None
    ) -> InventoryCount:
        product = self.products.get(product_id)
        if not product:
            raise NotFound(message="Товар не найден")

        obj = InventoryCount(product_id=product_id, counted_qty=counted_qty, note=note, performed_by_user_id=actor_user_id)
        self.db.add(obj)
        self.db.commit()
        self.db.refresh(obj)
        return obj

    def apply_inventory_count(self, count_id: int, *, actor_user_id: int | None) -> dict:
        count = self.db.get(InventoryCount, count_id)
        if not count:
            raise NotFound(message="Инвентаризация не найдена")
        if count.is_applied:
            raise Conflict(message="Инвентаризация уже применена")

        product_id = count.product_id
        on_hand = self.repo.get_total_on_hand(product_id)
        reserved = self.repo.get_total_reserved(product_id)

        if float(count.counted_qty) + 1e-9 < reserved:
            raise Conflict(
                message="Нельзя применить: посчитали меньше, чем зарезервировано под заказы",
                details={"counted": float(count.counted_qty), "reserved": reserved},
            )

        diff = float(count.counted_qty) - on_hand

        txns: list[InventoryTransaction] = []

        if abs(diff) <= 1e-9:
            # Ничего не делаем, просто помечаем как применённую
            count.is_applied = True
            self.db.commit()
            return {"diff": 0.0, "txns": []}

        if diff > 0:
            # Добавляем излишек как корректирующую партию
            lot = InventoryLot(
                product_id=product_id,
                supplier_id=None,
                received_qty=diff,
                remaining_qty=diff,
                unit_price=None,
                expiry_date=None,
                created_by_user_id=actor_user_id,
            )
            self.repo.create_lot(lot)
            txn = InventoryTransaction(
                type=InventoryTxnType.ADJUSTMENT,
                product_id=product_id,
                lot=lot,
                qty=diff,
                unit_price=None,
                reference=f"count:{count.id}",
                note="Корректировка по инвентаризации (излишек)",
                performed_by_user_id=actor_user_id,
            )
            self.repo.add_txn(txn)
            txns.append(txn)
        else:
            # Недостача: уменьшаем по FIFO
            to_take = -diff
            lots = self.repo.get_lots_for_outflow(product_id=product_id, method="FIFO")
            for lot in lots:
                if to_take <= 0:
                    break
                can_take = float(lot.remaining_qty)
                take = min(can_take, to_take)
                if take <= 0:
                    continue
                lot.remaining_qty = float(lot.remaining_qty) - take
                to_take -= take
                txn = InventoryTransaction(
                    type=InventoryTxnType.ADJUSTMENT,
                    product_id=product_id,
                    lot_id=lot.id,
                    qty=-take,
                    unit_price=lot.unit_price,
                    reference=f"count:{count.id}",
                    note="Корректировка по инвентаризации (недостача)",
                    performed_by_user_id=actor_user_id,
                )
                self.repo.add_txn(txn)
                txns.append(txn)
            if to_take > 1e-9:
                raise Conflict(message="Не удалось списать недостачу: не хватает партий")

        count.is_applied = True
        self.db.commit()

        return {"diff": diff, "txns": txns}

    # ---------- Резервирование под заказы ----------
    def reserve_for_order(self, *, order_id: int, product_id: int, qty: float, actor_user_id: int | None) -> InventoryReservation:
        on_hand = self.repo.get_total_on_hand(product_id)
        reserved = self.repo.get_total_reserved(product_id)
        available = on_hand - reserved

        if available + 1e-9 < qty:
            raise Conflict(
                message="Недостаточно товара для резерва",
                details={"product_id": product_id, "available": available, "requested": qty},
            )

        res = InventoryReservation(order_id=order_id, product_id=product_id, qty=qty, status=ReservationStatus.ACTIVE)
        self.repo.create_reservation(res)

        txn = InventoryTransaction(
            type=InventoryTxnType.RESERVE,
            product_id=product_id,
            lot_id=None,
            qty=qty,
            unit_price=None,
            reference=f"order:{order_id}",
            note="Резервирование под заказ",
            performed_by_user_id=actor_user_id,
        )
        self.repo.add_txn(txn)
        return res

    def release_order_reservations(self, *, order_id: int, actor_user_id: int | None) -> int:
        reservations = self.repo.get_active_reservations_by_order(order_id)
        for r in reservations:
            r.status = ReservationStatus.RELEASED
            txn = InventoryTransaction(
                type=InventoryTxnType.RELEASE_RESERVE,
                product_id=r.product_id,
                lot_id=None,
                qty=-float(r.qty),
                unit_price=None,
                reference=f"order:{order_id}",
                note="Снятие резерва (отмена/изменение заказа)",
                performed_by_user_id=actor_user_id,
            )
            self.repo.add_txn(txn)
        return len(reservations)

    def consume_order_reservations(self, *, order_id: int, actor_user_id: int | None) -> list[InventoryTransaction]:
        """Списываем физический товар под заказ и помечаем резервы как CONSUMED."""

        reservations = self.repo.get_active_reservations_by_order(order_id)
        txns: list[InventoryTransaction] = []

        for r in reservations:
            product_id = r.product_id
            to_take = float(r.qty)

            lots = self.repo.get_lots_for_outflow(product_id=product_id, method="FIFO")

            for lot in lots:
                if to_take <= 0:
                    break
                can_take = float(lot.remaining_qty)
                take = min(can_take, to_take)
                if take <= 0:
                    continue
                lot.remaining_qty = float(lot.remaining_qty) - take
                to_take -= take

                txn = InventoryTransaction(
                    type=InventoryTxnType.CONSUME_RESERVE,
                    product_id=product_id,
                    lot_id=lot.id,
                    qty=-take,
                    unit_price=lot.unit_price,
                    reference=f"order:{order_id}",
                    note="Списание по отгрузке заказа",
                    performed_by_user_id=actor_user_id,
                )
                self.repo.add_txn(txn)
                txns.append(txn)

            if to_take > 1e-9:
                raise Conflict(
                    message="Недостаточно товара для отгрузки (возможно, остатки изменились)",
                    details={"product_id": product_id, "missing": to_take},
                )

            r.status = ReservationStatus.CONSUMED

        return txns
