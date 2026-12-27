import hashlib
import json
from datetime import timedelta
from django.conf import settings
from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.accounting.models import Account
from apps.accounting.services import post_balanced_entry
from apps.catalog.models import CanonicalProduct
from apps.inventory.models import StockLevel
from apps.inventory.services import InsufficientStockError, reserve_owned_stock
from .models import Cart, CartItem, CheckoutQuote, Order
from .services import create_order_snapshot, verify_payment_idempotent
from .shipping import resolve_shipping_fee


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
def checkout_quote_view(request):
    shipping_method = str(request.data.get("shipping_method", "standard")).strip()
    try:
        shipping_toman = resolve_shipping_fee(shipping_method)
    except ValueError as exc:
        return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)

    cart = get_object_or_404(Cart, user=request.user)
    cart_items = list(cart.items.select_related("product").all())
    if not cart_items:
        return Response({"detail": "سبد خرید خالی است."}, status=status.HTTP_400_BAD_REQUEST)

    snapshot = []
    subtotal = 0
    for ci in cart_items:
        snapshot.append(
            {
                "product_id": ci.product_id,
                "quantity": ci.quantity,
                "unit_price_toman": ci.product.selling_price_toman,
            }
        )
        subtotal += ci.product.selling_price_toman * ci.quantity

    lock_minutes = getattr(settings, "DEFAULT_PRICE_LOCK_MINUTES", 15)
    quote = CheckoutQuote.objects.create(
        user=request.user,
        shipping_method=shipping_method,
        shipping_toman=shipping_toman,
        total_toman=subtotal + shipping_toman,
        items_snapshot=snapshot,
        expires_at=timezone.now() + timedelta(minutes=lock_minutes),
    )
    return Response(
        {
            "quote_id": quote.id,
            "shipping_method": quote.shipping_method,
            "shipping_toman": quote.shipping_toman,
            "total_toman": quote.total_toman,
            "expires_at": quote.expires_at,
        },
        status=status.HTTP_201_CREATED,
    )


def _request_fingerprint(
    shipping_method: str,
    quote_id,
    simulate_payment: bool,
    confirm_supplier_estimate: bool,
) -> str:
    payload = json.dumps(
        {
            "shipping_method": shipping_method,
            "quote_id": quote_id,
            "simulate_payment": simulate_payment,
            "confirm_supplier_estimate": confirm_supplier_estimate,
        },
        sort_keys=True,
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def checkout_view(request):
    shipping_method = str(request.data.get("shipping_method", "standard")).strip()
    try:
        shipping_toman = resolve_shipping_fee(shipping_method)
    except ValueError as exc:
        return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)

    quote_id = request.data.get("quote_id")
    simulate_payment = bool(request.data.get("simulate_payment", False))
    confirm_supplier_estimate = bool(request.data.get("confirm_supplier_estimate", False))
    if simulate_payment and not settings.DEBUG:
        return Response(
            {"detail": "شبیه‌ساز پرداخت در محیط تولید غیرفعال است."},
            status=status.HTTP_403_FORBIDDEN,
        )

    idempotency_key = (
        request.headers.get("X-Idempotency-Key")
        or request.data.get("idempotency_key")
        or None
    )
    req_hash = _request_fingerprint(
        shipping_method, quote_id, simulate_payment, confirm_supplier_estimate
    )

    if idempotency_key:
        existing_order = Order.objects.filter(
            checkout_idempotency_key=idempotency_key,
            user=request.user,
        ).first()
        if existing_order:
            if existing_order.checkout_request_hash != req_hash:
                return Response(
                    {"detail": "کلید یکتا با درخواست متفاوت قبلاً استفاده شده است."},
                    status=status.HTTP_409_CONFLICT,
                )
            return Response(
                {
                    "order_code": existing_order.order_code,
                    "status": existing_order.status,
                    "total_toman": existing_order.total_toman,
                    "idempotent_replay": True,
                },
                status=status.HTTP_200_OK,
            )

    price_lock_minutes = getattr(settings, "DEFAULT_PRICE_LOCK_MINUTES", 15)

    try:
        with transaction.atomic():
            cart = get_object_or_404(Cart, user=request.user)
            cart_items = list(cart.items.select_related("product").all())
            if not cart_items:
                return Response({"detail": "سبد خرید خالی است."}, status=status.HTTP_400_BAD_REQUEST)

            quote = get_object_or_404(CheckoutQuote, id=quote_id, user=request.user)
            if timezone.now() > quote.expires_at:
                raise InsufficientStockError("پیش‌فاکتور منقضی شده است؛ لطفاً دوباره تأیید کنید.")
            if quote.shipping_method != shipping_method or quote.shipping_toman != shipping_toman:
                raise InsufficientStockError("روش یا هزینه ارسال با پیش‌فاکتور مطابقت ندارد.")

            quoted_items = {
                item["product_id"]: (item["quantity"], item["unit_price_toman"])
                for item in quote.items_snapshot
            }
            current_items = {
                ci.product_id: (ci.quantity, ci.product.selling_price_toman)
                for ci in cart_items
            }
            if quoted_items != current_items:
                raise InsufficientStockError(
                    "سبد خرید یا قیمت کالاها نسبت به پیش‌فاکتور تغییر کرده است؛ لطفاً پیش‌فاکتور جدید بگیرید."
                )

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
                order.checkout_request_hash = req_hash
                order.save(update_fields=["checkout_idempotency_key", "checkout_request_hash"])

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
                    if not confirm_supplier_estimate:
                        raise InsufficientStockError(
                            f"کالای «{ci.product.title}» نیازمند تأیید تأمین‌کننده است."
                        )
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
    except IntegrityError:
        if idempotency_key:
            existing_order = Order.objects.filter(
                checkout_idempotency_key=idempotency_key,
                user=request.user,
            ).first()
            if existing_order:
                if existing_order.checkout_request_hash != req_hash:
                    return Response(
                        {"detail": "کلید یکتا با درخواست متفاوت قبلاً استفاده شده است."},
                        status=status.HTTP_409_CONFLICT,
                    )
                return Response(
                    {
                        "order_code": existing_order.order_code,
                        "status": existing_order.status,
                        "total_toman": existing_order.total_toman,
                        "idempotent_replay": True,
                    },
                    status=status.HTTP_200_OK,
                )
        return Response({"detail": "تضاد در ثبت سفارش."}, status=status.HTTP_409_CONFLICT)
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
