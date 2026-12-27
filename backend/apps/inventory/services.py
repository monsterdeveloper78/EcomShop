from datetime import timedelta
from django.db import transaction
from django.utils import timezone

from .models import InventoryMovement, StockLevel, StockReservation


class InsufficientStockError(Exception):
    pass


@transaction.atomic
def reserve_owned_stock(
    *,
    warehouse_id: int,
    product_id: int,
    quantity: int,
    reference_code: str,
    ttl_minutes: int = 15,
) -> StockReservation:
    if quantity <= 0:
        raise ValueError("quantity must be positive")

    stock = StockLevel.objects.select_for_update().get(
        warehouse_id=warehouse_id,
        product_id=product_id,
    )
    if stock.available_qty < quantity:
        raise InsufficientStockError("موجودی قابل رزرو کافی نیست.")

    stock.reserved_qty += quantity
    stock.save(update_fields=["reserved_qty"])

    InventoryMovement.objects.create(
        stock_level=stock,
        delta_qty=-quantity,
        reason="reservation",
        reference_code=reference_code,
    )

    return StockReservation.objects.create(
        stock_level=stock,
        quantity=quantity,
        reference_code=reference_code,
        expires_at=timezone.now() + timedelta(minutes=ttl_minutes),
    )
