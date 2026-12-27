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
    product = CanonicalProduct.objects.filter(
        status=CanonicalProduct.Status.PUBLISHED,
        supply_mode__in=[CanonicalProduct.SupplyMode.OWNED, CanonicalProduct.SupplyMode.HYBRID],
    ).first()
    wh = Warehouse.objects.create(name="انبار مرکزی", code="THR-MAIN")
    StockLevel.objects.create(warehouse=wh, product=product, owned_qty=5)

    client = APIClient()
    client.force_authenticate(user=user)

    add_res = client.post("/api/cart/items/", {"product_id": product.id, "quantity": 2}, format="json")
    assert add_res.status_code == 201

    q_res = client.post("/api/checkout/quote/", {"shipping_method": "standard"}, format="json")
    assert q_res.status_code == 201
    quote_id = q_res.json()["quote_id"]

    chk_res = client.post("/api/checkout/", {"quote_id": quote_id, "simulate_payment": True}, format="json")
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


@pytest.mark.django_db
def test_checkout_atomicity_rollback_and_cart_preserved(settings):
    settings.DEBUG = True
    call_command("seed_demo_data")
    from rest_framework.test import APIClient
    from apps.accounting.models import JournalEntry
    from apps.inventory.models import InventoryMovement, StockLevel, StockReservation, Warehouse
    from apps.orders.models import CartItem

    user = User.objects.create_user("09125555555")
    products = list(CanonicalProduct.objects.filter(status=CanonicalProduct.Status.PUBLISHED)[:2])
    wh = Warehouse.objects.create(name="انبار اتمیک", code="THR-ATOM")
    StockLevel.objects.create(warehouse=wh, product=products[0], owned_qty=5)
    StockLevel.objects.create(warehouse=wh, product=products[1], owned_qty=1)

    client = APIClient()
    client.force_authenticate(user=user)
    client.post("/api/cart/items/", {"product_id": products[0].id, "quantity": 2}, format="json")
    client.post("/api/cart/items/", {"product_id": products[1].id, "quantity": 3}, format="json")

    q_res = client.post("/api/checkout/quote/", {"shipping_method": "standard"}, format="json")
    assert q_res.status_code == 201
    res = client.post("/api/checkout/", {"quote_id": q_res.json()["quote_id"], "simulate_payment": True}, format="json")
    assert res.status_code == 409

    # Entire transaction rolled back
    assert Order.objects.count() == 0
    assert StockReservation.objects.count() == 0
    assert InventoryMovement.objects.count() == 0
    assert JournalEntry.objects.count() == 0
    assert StockLevel.objects.get(warehouse=wh, product=products[0]).reserved_qty == 0
    # Cart preserved
    assert CartItem.objects.filter(cart__user=user).count() == 2


@pytest.mark.django_db
def test_checkout_idempotency_key_replay(settings):
    settings.DEBUG = True
    call_command("seed_demo_data")
    from rest_framework.test import APIClient
    from apps.inventory.models import StockLevel, Warehouse

    user = User.objects.create_user("09126666666")
    product = CanonicalProduct.objects.filter(
        status=CanonicalProduct.Status.PUBLISHED,
        supply_mode__in=[CanonicalProduct.SupplyMode.OWNED, CanonicalProduct.SupplyMode.HYBRID],
    ).first()
    wh = Warehouse.objects.create(name="انبار تکرار", code="THR-IDEM")
    StockLevel.objects.create(warehouse=wh, product=product, owned_qty=10)

    client = APIClient()
    client.force_authenticate(user=user)
    client.post("/api/cart/items/", {"product_id": product.id, "quantity": 1}, format="json")

    q_res = client.post("/api/checkout/quote/", {"shipping_method": "standard"}, format="json")
    assert q_res.status_code == 201
    qid = q_res.json()["quote_id"]

    r1 = client.post("/api/checkout/", {"quote_id": qid, "simulate_payment": True, "idempotency_key": "chk-001"}, format="json")
    assert r1.status_code == 201
    r2 = client.post("/api/checkout/", {"quote_id": qid, "simulate_payment": True, "idempotency_key": "chk-001"}, format="json")
    assert r2.status_code == 200
    assert r2.json()["idempotent_replay"] is True
    assert Order.objects.count() == 1

    # Same key + different request fingerprint -> 409 Conflict
    r3 = client.post(
        "/api/checkout/",
        {"simulate_payment": True, "idempotency_key": "chk-001", "shipping_method": "express"},
        format="json",
    )
    assert r3.status_code == 409


@pytest.mark.django_db
def test_shipping_quote_revalidation_and_supplier_confirmation(settings):
    settings.DEBUG = True
    call_command("seed_demo_data")
    from rest_framework.test import APIClient
    from apps.inventory.models import StockLevel, Warehouse

    user = User.objects.create_user("09127777777")
    owned_p = CanonicalProduct.objects.filter(
        status=CanonicalProduct.Status.PUBLISHED,
        supply_mode__in=[CanonicalProduct.SupplyMode.OWNED, CanonicalProduct.SupplyMode.HYBRID],
    ).first()
    wh = Warehouse.objects.create(name="انبار تست", code="THR-Q")
    StockLevel.objects.create(warehouse=wh, product=owned_p, owned_qty=5)

    client = APIClient()
    client.force_authenticate(user=user)
    client.post("/api/cart/items/", {"product_id": owned_p.id, "quantity": 1}, format="json")

    # Unknown shipping method rejected
    bad_ship = client.post("/api/checkout/", {"quote_id": 1, "shipping_method": "free_hack"}, format="json")
    assert bad_ship.status_code == 400

    # Quote created, then price changes -> 409 Conflict
    q_res = client.post("/api/checkout/quote/", {"shipping_method": "standard"}, format="json")
    assert q_res.status_code == 201
    quote_id = q_res.json()["quote_id"]

    owned_p.selling_price_toman += 100000
    owned_p.save(update_fields=["selling_price_toman"])

    stale_q = client.post("/api/checkout/", {"quote_id": quote_id}, format="json")
    assert stale_q.status_code == 409
