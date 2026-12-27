import pytest
from django.core.management import call_command

from apps.accounts.models import User
from apps.catalog.models import CanonicalProduct
from apps.orders.models import Order
from apps.orders.services import create_order_snapshot, verify_payment_idempotent


@pytest.mark.django_db
def test_order_snapshot_payment_idempotency_and_transitions(settings):
    settings.DEBUG = True
    call_command("seed_demo_data")
    user = User.objects.create_user("09123333333")
    product = CanonicalProduct.objects.filter(status=CanonicalProduct.Status.PUBLISHED).first()

    order = create_order_snapshot(user=user, items=[(product, 2)], shipping_toman=50000)
    assert order.total_toman == product.selling_price_toman * 2 + 50000
    assert order.status == Order.Status.PENDING_PAYMENT

    tx1, created1 = verify_payment_idempotent(
        order=order,
        idempotency_key="pay-key-001",
        amount_toman=order.total_toman,
    )
    assert created1 is True
    order.refresh_from_db()
    assert order.status == Order.Status.PAID

    # Duplicate callback replay is idempotent
    tx2, created2 = verify_payment_idempotent(
        order=order,
        idempotency_key="pay-key-001",
        amount_toman=order.total_toman,
    )
    assert created2 is False
    assert tx2.id == tx1.id

    # Reusing same idempotency_key with different amount is rejected
    with pytest.raises(ValueError):
        verify_payment_idempotent(
            order=order,
            idempotency_key="pay-key-001",
            amount_toman=order.total_toman + 1000,
        )

    # Different idempotency_key on already-paid order is rejected
    with pytest.raises(ValueError):
        verify_payment_idempotent(
            order=order,
            idempotency_key="pay-key-002",
            amount_toman=order.total_toman,
        )

    # Unknown provider is rejected even in DEBUG
    with pytest.raises(ValueError):
        verify_payment_idempotent(
            order=order,
            idempotency_key="pay-key-003",
            amount_toman=order.total_toman,
            provider="arbitrary_gateway",
        )

    # Non-DEBUG environment fails closed
    settings.DEBUG = False
    with pytest.raises(ValueError):
        verify_payment_idempotent(
            order=order,
            idempotency_key="pay-key-004",
            amount_toman=order.total_toman,
            provider="null_dev",
        )


@pytest.mark.django_db
def test_end_to_end_cart_checkout_inventory_and_accounting(settings):
    settings.DEBUG = True
    call_command("seed_demo_data")
    from rest_framework.test import APIClient
    from apps.accounting.models import JournalEntry
    from apps.inventory.models import StockLevel, Warehouse

    user = User.objects.create_user("09124444444")
    product = CanonicalProduct.objects.filter(status=CanonicalProduct.Status.PUBLISHED).first()
    wh = Warehouse.objects.create(name="انبار مرکزی", code="THR-MAIN")
    StockLevel.objects.create(warehouse=wh, product=product, owned_qty=5)

    client = APIClient()
    client.force_authenticate(user=user)

    add_res = client.post("/api/cart/items/", {"product_id": product.id, "quantity": 2}, format="json")
    assert add_res.status_code == 201

    chk_res = client.post("/api/checkout/", {"simulate_payment": True}, format="json")
    assert chk_res.status_code == 201
    order_code = chk_res.json()["order_code"]
    assert chk_res.json()["status"] == Order.Status.PAID

    # Inventory reserved
    sl = StockLevel.objects.get(warehouse=wh, product=product)
    assert sl.reserved_qty == 2

    # Accounting entry posted & balanced
    je = JournalEntry.objects.get(reference_code=f"JE-{order_code}")
    assert sum(l.debit_toman for l in je.lines.all()) == chk_res.json()["total_toman"]
    assert sum(l.credit_toman for l in je.lines.all()) == chk_res.json()["total_toman"]

    # Order history shows the order
    orders_res = client.get("/api/orders/")
    assert orders_res.status_code == 200
    assert len(orders_res.json()["orders"]) == 1
