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
def checkout_view(request):
    idempotency_key = (
        request.headers.get("X-Idempotency-Key")
        or request.data.get("idempotency_key")
        or None
    )
    if idempotency_key:
        existing_order = Order.objects.filter(
            checkout_idempotency_key=idempotency_key,
            user=request.user,
        ).first()
        if existing_order:
            return Response(
                {
                    "order_code": existing_order.order_code,
                    "status": existing_order.status,
                    "total_toman": existing_order.total_toman,
                    "idempotent_replay": True,
                },
                status=status.HTTP_200_OK,
            )

    shipping_toman = int(
        request.data.get("shipping_toman", getattr(settings, "DEFAULT_SHIPPING_TOMAN", 50000))
    )
    if shipping_toman < 0:
        return Response({"detail": "هزینه ارسال نمی‌تواند منفی باشد."}, status=status.HTTP_400_BAD_REQUEST)

    price_lock_minutes = getattr(settings, "DEFAULT_PRICE_LOCK_MINUTES", 15)
    simulate_payment = bool(request.data.get("simulate_payment", False))
    if simulate_payment and not settings.DEBUG:
        return Response(
            {"detail": "شبیه‌ساز پرداخت در محیط تولید غیرفعال است."},
            status=status.HTTP_403_FORBIDDEN,
        )

    try:
        with transaction.atomic():
            cart = get_object_or_404(Cart, user=request.user)
            cart_items = list(cart.items.select_related("product").all())
            if not cart_items:
                return Response({"detail": "سبد خرید خالی است."}, status=status.HTTP_400_BAD_REQUEST)

            for ci in cart_items:
                if ci.product.status != CanonicalProduct.Status.PUBLISHED:
                    raise InsufficientStockError(f"محصول «{ci.product.title}» منتشر شده نیست.")
                if ci.quantity <= 0:
                    raise ValueError("تعداد باید مثبت باشد.")

            order = create_order_snapshot(
                user=request.user,
                items=[(ci.product, ci.quantity) for ci in cart_items],
                shipping_toman=shipping_toman,
                price_lock_minutes=price_lock_minutes,
            )
            if idempotency_key:
                order.checkout_idempotency_key = idempotency_key
                order.save(update_fields=["checkout_idempotency_key"])

            for ci in cart_items:
                if ci.product.supply_mode in (
                    CanonicalProduct.SupplyMode.OWNED,
                    CanonicalProduct.SupplyMode.HYBRID,
                ):
                    sl = StockLevel.objects.filter(product=ci.product).first()
                    if not sl:
                        raise InsufficientStockError(
                            f"رکورد موجودی انبار برای «{ci.product.title}» ثبت نشده است."
                        )
                    reserve_owned_stock(
                        warehouse_id=sl.warehouse_id,
                        product_id=ci.product_id,
                        quantity=ci.quantity,
                        reference_code=order.order_code,
                    )
                else:
                    # External supplier fulfillment: require fresh offer with sufficient estimate
                    fresh_offer = ci.product.supplier_offers.filter(
                        freshness_status="fresh",
                        stock_estimate__gte=ci.quantity,
                    ).first()
                    if not fresh_offer:
                        raise InsufficientStockError(
                            f"تأمین‌کننده مجاز یا موجودی معتبر برای «{ci.product.title}» در دسترس نیست."
                        )

            if simulate_payment:
                verify_payment_idempotent(
                    order=order,
                    idempotency_key=f"dev-{order.order_code}",
                    amount_toman=order.total_toman,
                    provider="null_dev",
                )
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
    except InsufficientStockError as exc:
        return Response({"detail": str(exc)}, status=status.HTTP_409_CONFLICT)
    except ValueError as exc:
        return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)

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
