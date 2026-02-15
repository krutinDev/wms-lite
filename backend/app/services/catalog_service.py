from __future__ import annotations

from sqlalchemy.orm import Session

from app.core.exceptions import Conflict, NotFound
from app.models.category import Category
from app.models.product import Product
from app.models.supplier import Supplier
from app.repositories.category_repo import CategoryRepository
from app.repositories.product_repo import ProductRepository
from app.repositories.supplier_repo import SupplierRepository


class CatalogService:
    def __init__(self, db: Session):
        self.db = db
        self.categories = CategoryRepository(db)
        self.suppliers = SupplierRepository(db)
        self.products = ProductRepository(db)

    # --------- Categories ---------
    def create_category(self, *, name: str, description: str | None) -> Category:
        if self.categories.get_by_name(name):
            raise Conflict(message="Категория с таким именем уже существует")
        obj = Category(name=name, description=description)
        self.categories.add(obj)
        self.db.commit()
        self.db.refresh(obj)
        return obj

    def update_category(self, category_id: int, *, name: str | None, description: str | None) -> Category:
        obj = self.categories.get(category_id)
        if not obj:
            raise NotFound(message="Категория не найдена")
        if name and name != obj.name and self.categories.get_by_name(name):
            raise Conflict(message="Категория с таким именем уже существует")
        if name is not None:
            obj.name = name
        obj.description = description
        self.db.commit()
        self.db.refresh(obj)
        return obj

    def delete_category(self, category_id: int) -> None:
        obj = self.categories.get(category_id)
        if not obj:
            raise NotFound(message="Категория не найдена")
        self.categories.delete(obj)
        self.db.commit()

    # --------- Suppliers ---------
    def create_supplier(self, *, name: str, contact_info: str | None) -> Supplier:
        if self.suppliers.get_by_name(name):
            raise Conflict(message="Поставщик с таким именем уже существует")
        obj = Supplier(name=name, contact_info=contact_info)
        self.suppliers.add(obj)
        self.db.commit()
        self.db.refresh(obj)
        return obj

    def update_supplier(self, supplier_id: int, *, name: str | None, contact_info: str | None) -> Supplier:
        obj = self.suppliers.get(supplier_id)
        if not obj:
            raise NotFound(message="Поставщик не найден")
        if name and name != obj.name and self.suppliers.get_by_name(name):
            raise Conflict(message="Поставщик с таким именем уже существует")
        if name is not None:
            obj.name = name
        obj.contact_info = contact_info
        self.db.commit()
        self.db.refresh(obj)
        return obj

    def delete_supplier(self, supplier_id: int) -> None:
        obj = self.suppliers.get(supplier_id)
        if not obj:
            raise NotFound(message="Поставщик не найден")
        self.suppliers.delete(obj)
        self.db.commit()

    # --------- Products ---------
    def create_product(
        self,
        *,
        sku: str,
        name: str,
        description: str | None,
        category_id: int | None,
        unit: str,
    ) -> Product:
        if self.products.get_by_sku(sku):
            raise Conflict(message="Товар с таким SKU уже существует")
        obj = Product(sku=sku, name=name, description=description, category_id=category_id, unit=unit)
        self.products.add(obj)
        self.db.commit()
        self.db.refresh(obj)
        return obj

    def update_product(
        self,
        product_id: int,
        *,
        sku: str | None,
        name: str | None,
        description: str | None,
        category_id: int | None,
        unit: str | None,
        is_active: bool | None,
    ) -> Product:
        obj = self.products.get(product_id)
        if not obj:
            raise NotFound(message="Товар не найден")

        if sku and sku != obj.sku and self.products.get_by_sku(sku):
            raise Conflict(message="Товар с таким SKU уже существует")

        if sku is not None:
            obj.sku = sku
        if name is not None:
            obj.name = name
        obj.description = description
        obj.category_id = category_id
        if unit is not None:
            obj.unit = unit
        if is_active is not None:
            obj.is_active = is_active

        self.db.commit()
        self.db.refresh(obj)
        return obj

    def delete_product(self, product_id: int) -> None:
        obj = self.products.get(product_id)
        if not obj:
            raise NotFound(message="Товар не найден")
        self.products.delete(obj)
        self.db.commit()
