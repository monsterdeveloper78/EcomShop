import secrets
from django.conf import settings
from django.db import transaction
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.accounting.models import Account
from apps.accounting.services import post_balanced_entry
from apps.catalog.models import CanonicalProduct
from apps.inventory.models import StockLevel
from apps.inventory.services import InsufficientStockError, reserve_owned_stock
from .models import Cart, CartItem, Order
from .services import create_order_snapshot, verify_payment_idempotent


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def cart_detail(request):
    cart, _ = Cart.objects.get_or_create(user=request.user)
    items = []
    total = 0
    for item in cart.items.select_related("product").all():
        line_total = item.product.selling_price_toman * item.quantity
        total += line_total
        items.append(
            {
                "id": item.id,
                "product_id": item.product.id,
                "title": item.product.title,
                "slug": item.product.slug,
                "quantity": item.quantity,
                "unit_price_toman": item.product.selling_price_toman,
                "line_total_toman": line_total,
            }
        )
    return Response({"items": items, "subtotal_toman": total})


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def cart_add_item(request):
    product_id = request.data.get("product_id")
    quantity = int(request.data.get("quantity", 1))
    if quantity <= 0:
        return Response({"detail": "تعداد باید مثبت باشد."}, status=status.HTTP_400_BAD_REQUEST)

    product = get_object_or_404(
        CanonicalProduct,
        id=product_id,
        status=CanonicalProduct.Status.PUBLISHED,
    )
    cart, _ = Cart.objects.get_or_create(user=request.user)
    item, created = CartItem.objects.get_or_create(
        cart=cart,
        product=product,
        defaults={"quantity": quantity},
    )
    if not created:
        item.quantity += quantity
        item.save(update_fields=["quantity"])
    return Response({"id": item.id, "quantity": item.quantity}, status=status.HTTP_201_CREATED)


@api_view(["DELETE"])
@permission_classes([IsAuthenticated])
def cart_remove_item(request, item_id: int):
    cart = get_object_or_404(Cart, user=request.user)
    item = get_object_or_404(CartItem, id=item_id, cart=cart)
    item.delete()
    return Response(status=status.HTTP_204_NO_CONTENT)


@api_view(["POST"])
@permission_classes([IsAuthenticated])
@transaction.atomic
def checkout_view(request):
    cart = get_object_or_404(Cart, user=request.user)
    cart_items = list(cart.items.select_related("product").all())
    if not cart_items:
        return Response({"detail": "سبد خرید خالی است."}, status=status.HTTP_400_BAD_REQUEST)

    order = create_order_snapshot(
        user=request.user,
        items=[(ci.product, ci.quantity) for ci in cart_items],
        shipping_toman=50000,
    )

    # Reserve owned stock if warehouse stock levels exist for these products
    for ci in cart_items:
        sl = StockLevel.objects.filter(product=ci.product).first()
        if sl:
            try:
                reserve_owned_stock(
                    warehouse_id=sl.warehouse_id,
                    product_id=ci.product_id,
                    quantity=ci.quantity,
                    reference_code=order.order_code,
                )
            except InsufficientStockError as exc:
                return Response({"detail": str(exc)}, status=status.HTTP_409_CONFLICT)

    simulate_payment = bool(request.data.get("simulate_payment", False))
    if simulate_payment:
        if not settings.DEBUG:
            return Response(
                {"detail": "شبیه‌ساز پرداخت در محیط تولید غیرفعال است."},
                status=status.HTTP_403_FORBIDDEN,
            )
        verify_payment_idempotent(
            order=order,
            idempotency_key=f"dev-{order.order_code}-{secrets.token_hex(4)}",
            amount_toman=order.total_toman,
            provider="null_dev",
        )
        # Post balanced double-entry accounting record
        cash_acc, _ = Account.objects.get_or_create(
            code="1010",
            defaults={"name": "بانک و صندوق", "account_type": Account.AccountType.ASSET},
        )
        sales_acc, _ = Account.objects.get_or_create(
            code="4010",
            defaults={"name": "درآمد فروش", "account_type": Account.AccountType.REVENUE},
        )
        post_balanced_entry(
            reference_code=f"JE-{order.order_code}",
            description=f"ثبت فروش سفارش {order.order_code} (شبیه‌سازی توسعه)",
            lines=[
                (cash_acc, order.total_toman, 0),
                (sales_acc, 0, order.total_toman),
            ],
        )

    cart.items.all().delete()
    return Response(
        {
            "order_code": order.order_code,
            "status": order.status,
            "total_toman": order.total_toman,
            "simulated_payment": simulate_payment,
        },
        status=status.HTTP_201_CREATED,
    )


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def my_orders_view(request):
    orders = [
        {
            "order_code": o.order_code,
            "status": o.status,
            "status_label": o.get_status_display(),
            "total_toman": o.total_toman,
            "created_at": o.created_at,
        }
        for o in Order.objects.filter(user=request.user).order_by("-created_at")
    ]
    return Response({"orders": orders})
