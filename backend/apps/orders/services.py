import secrets
from datetime import timedelta
from django.conf import settings
from django.db import transaction
from django.utils import timezone

from apps.accounts.models import User
from apps.catalog.models import CanonicalProduct
from .models import Order, OrderItem, PaymentTransaction


@transaction.atomic
def create_order_snapshot(
    *,
    user: User,
    items: list[tuple[CanonicalProduct, int]],
    shipping_toman: int = 0,
    price_lock_minutes: int = 15,
) -> Order:
    if not items:
        raise ValueError("سبد خرید خالی است.")

    total = shipping_toman
    order = Order.objects.create(
        order_code=f"NB-{secrets.token_hex(4).upper()}",
        user=user,
        total_toman=0,
        shipping_toman=shipping_toman,
        price_lock_expires_at=timezone.now() + timedelta(minutes=price_lock_minutes),
    )

    for product, qty in items:
        if qty <= 0:
            raise ValueError("تعداد باید مثبت باشد.")
        OrderItem.objects.create(
            order=order,
            product=product,
            quantity=qty,
            unit_price_toman=product.selling_price_toman,
            unit_cost_toman=product.base_cost_toman,
        )
        total += product.selling_price_toman * qty

    order.total_toman = total
    order.save(update_fields=["total_toman"])
    return order


@transaction.atomic
def verify_payment_idempotent(
    *,
    order: Order,
    idempotency_key: str,
    amount_toman: int,
    provider: str = "null_dev",
) -> tuple[PaymentTransaction, bool]:
    """Verify payment idempotently. Fail closed unless dev simulator in DEBUG."""
    if not settings.DEBUG or provider != "null_dev":
        raise ValueError("درگاه پرداخت معتبر پیکربندی نشده است.")

    existing = PaymentTransaction.objects.select_for_update().filter(idempotency_key=idempotency_key).first()
    if existing:
        if existing.order_id != order.id or existing.amount_toman != amount_toman:
            raise ValueError("کلید یکتا با سفارش یا مبلغ متفاوت قبلاً ثبت شده است.")
        return existing, False

    if order.status != Order.Status.PENDING_PAYMENT:
        raise ValueError("این سفارش در وضعیت در انتظار پرداخت نیست.")

    if amount_toman != order.total_toman:
        raise ValueError("مبلغ پرداخت با مبلغ سفارش مطابقت ندارد.")

    tx = PaymentTransaction.objects.create(
        order=order,
        idempotency_key=idempotency_key,
        amount_toman=amount_toman,
        status=PaymentTransaction.Status.VERIFIED,
    )
    if order.status == Order.Status.PENDING_PAYMENT:
        order.transition_to(Order.Status.PAID)
    return tx, True
