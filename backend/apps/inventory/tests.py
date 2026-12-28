from concurrent.futures import ThreadPoolExecutor
import pytest
from django.core.management import call_command
from django.db import close_old_connections, connection
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.catalog.models import CanonicalProduct
from apps.inventory.models import StockLevel, Warehouse
from apps.inventory.services import InsufficientStockError, reserve_owned_stock


@pytest.mark.django_db
def test_admin_registry_authorization_boundary():
    customer = User.objects.create_user("09121111111", role=User.Role.CUSTOMER)
    manager = User.objects.create_user("09122222222", role=User.Role.STORE_MANAGER)

    client = APIClient()
    client.force_authenticate(user=customer)
    assert client.get("/api/admin/registry/").status_code == 403
    assert client.get("/api/admin/registry/categories/").status_code == 403

    client.force_authenticate(user=manager)
    res = client.get("/api/admin/registry/")
    assert res.status_code == 200
    assert len(res.json()["models"]) == 3


@pytest.mark.django_db
def test_inventory_reservation_prevents_overselling():
    call_command("seed_demo_data")
    wh = Warehouse.objects.create(name="انبار تهران", code="THR-01")
    product = CanonicalProduct.objects.first()
    StockLevel.objects.create(warehouse=wh, product=product, owned_qty=3)

    r1 = reserve_owned_stock(
        warehouse_id=wh.id,
        product_id=product.id,
        quantity=2,
        reference_code="ORD-1",
    )
    assert r1.quantity == 2

    with pytest.raises(InsufficientStockError):
        reserve_owned_stock(
            warehouse_id=wh.id,
            product_id=product.id,
            quantity=2,
            reference_code="ORD-2",
        )


@pytest.mark.skipif(connection.vendor != "postgresql", reason="Requires PostgreSQL for real concurrent row locking")
@pytest.mark.django_db(transaction=True)
def test_concurrent_inventory_reservation_postgres():
    call_command("seed_demo_data")
    wh = Warehouse.objects.create(name="انبار هم‌زمان", code="THR-CONC")
    product = CanonicalProduct.objects.first()
    StockLevel.objects.create(warehouse=wh, product=product, owned_qty=3)

    def attempt(idx: int) -> bool:
        close_old_connections()
        try:
            reserve_owned_stock(
                warehouse_id=wh.id,
                product_id=product.id,
                quantity=2,
                reference_code=f"CONC-{idx}",
            )
            return True
        except InsufficientStockError:
            return False
        finally:
            close_old_connections()

    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(attempt, range(4)))

    assert results.count(True) == 1
    assert results.count(False) == 3
