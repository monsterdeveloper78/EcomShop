from datetime import timedelta
from decimal import Decimal
from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.accounts.models import User
from apps.pricing.services import preview_product_price, record_price_change
from .models import CanonicalProduct, Category, Supplier

ADMIN_DASHBOARD_ROLES = {
    User.Role.SUPERUSER,
    User.Role.STORE_MANAGER,
    User.Role.FINANCE_MANAGER,
    User.Role.WAREHOUSE_MANAGER,
    User.Role.CONTENT_MANAGER,
    User.Role.SUPPORT_AGENT,
}
CATALOG_READ_ROLES = {
    User.Role.SUPERUSER,
    User.Role.STORE_MANAGER,
    User.Role.FINANCE_MANAGER,
    User.Role.WAREHOUSE_MANAGER,
    User.Role.CONTENT_MANAGER,
}
COST_VIEW_ROLES = {
    User.Role.SUPERUSER,
    User.Role.STORE_MANAGER,
    User.Role.FINANCE_MANAGER,
}
CATALOG_PUBLISH_ROLES = {
    User.Role.SUPERUSER,
    User.Role.STORE_MANAGER,
}


def _has_role(user, allowed_roles: set[str]) -> bool:
    return bool(user and user.is_authenticated and (user.is_superuser or user.role in allowed_roles))


def _serialize_product_card(product: CanonicalProduct) -> dict:
    return {
        "id": product.id,
        "title": product.title,
        "slug": product.slug,
        "model_code": product.model_code,
        "brand": product.brand.name,
        "category": product.category.name,
        "category_slug": product.category.slug,
        "supply_mode": product.supply_mode,
        "supply_label": product.get_supply_mode_display(),
        "status": product.status,
        "selling_price_toman": product.selling_price_toman,
        "owned_stock": product.owned_stock,
        "rating": float(product.rating),
        "review_count": product.review_count,
        "image_url": product.image_url,
        "is_featured": product.is_featured,
    }


@api_view(["GET"])
def storefront_home(request):
    categories = [
        {"id": c.id, "name": c.name, "slug": c.slug}
        for c in Category.objects.all()
    ]
    featured_qs = CanonicalProduct.objects.filter(
        status=CanonicalProduct.Status.PUBLISHED
    ).select_related("brand", "category")[:8]

    return Response(
        {
            "brand_name": "نوبازار",
            "is_sample_data": True,
            "categories": categories,
            "hero": {
                "badge": "انتخاب فصل · نسخه نمونه توسعه",
                "title": "فناوری و لوازم روزمره با تأمین شفاف و گارانتی معتبر",
                "subtitle": (
                    "خرید مستقیم از انبار نوبازار یا تأمین‌کنندگان مجاز با قیمت‌گذاری دقیق "
                    "به تومان و پیگیری لحظه‌ای سفارش."
                ),
                "cta_label": "مشاهده محصولات منتخب",
            },
            "featured_products": [_serialize_product_card(p) for p in featured_qs],
            "smart_choice": {
                "title": "انتخاب هوشمندانه",
                "description": (
                    "نوبازار موجودی انبار خود را با پیشنهادهای تأمین‌کنندگان معتبر مقایسه می‌کند "
                    "تا بهترین ترکیب قیمت، زمان ارسال و گارانتی را به شما نمایش دهد."
                ),
            },
        }
    )


@api_view(["GET"])
def product_detail(request, slug: str):
    product = get_object_or_404(
        CanonicalProduct.objects.select_related("brand", "category"),
        slug=slug,
        status=CanonicalProduct.Status.PUBLISHED,
    )
    offers = [
        {
            "id": o.id,
            "supplier_name": o.supplier.name,
            "delivery_days": o.delivery_days,
            "warranty_text": o.warranty_text,
            "stock_estimate": o.stock_estimate,
            "freshness_status": o.freshness_status,
        }
        for o in product.supplier_offers.select_related("supplier").all()
    ]
    return Response(
        {
            **_serialize_product_card(product),
            "warranty_summary": product.warranty_summary,
            "shipping_summary": product.shipping_summary,
            "color_name": product.color_name,
            "short_description": product.short_description,
            "description": product.description,
            "features": product.features_json,
            "specifications": product.specs_json,
            "supplier_offers": offers,
        }
    )


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def admin_dashboard(request):
    if not _has_role(request.user, ADMIN_DASHBOARD_ROLES):
        return Response({"detail": "دسترسی مجاز نیست."}, status=status.HTTP_403_FORBIDDEN)

    can_view_finance = _has_role(request.user, COST_VIEW_ROLES)
    total_products = CanonicalProduct.objects.count()
    published_count = CanonicalProduct.objects.filter(
        status=CanonicalProduct.Status.PUBLISHED
    ).count()
    unpublished_count = CanonicalProduct.objects.exclude(
        status=CanonicalProduct.Status.PUBLISHED
    ).count()
    suppliers = [
        {
            "id": s.id,
            "name": s.name if can_view_finance else "تأمین‌کننده مجاز",
            "code": s.code if can_view_finance else None,
            "sync_status": s.sync_status,
            "reliability_score": s.reliability_score,
            "is_active": s.is_active,
        }
        for s in Supplier.objects.all()
    ]

    return Response(
        {
            "is_sample_data": True,
            "kpis": {
                "online_users": 142,
                "sales_toman": 184500000 if can_view_finance else None,
                "profit_toman": 27675000 if can_view_finance else None,
                "orders_count": 38,
            },
            "weekly_sales": (
                [
                    {"day": "شنبه", "sales_toman": 21000000},
                    {"day": "یکشنبه", "sales_toman": 24500000},
                    {"day": "دوشنبه", "sales_toman": 19800000},
                    {"day": "سه‌شنبه", "sales_toman": 28400000},
                    {"day": "چهارشنبه", "sales_toman": 31200000},
                    {"day": "پنج‌شنبه", "sales_toman": 35600000},
                    {"day": "جمعه", "sales_toman": 24000000},
                ]
                if can_view_finance
                else []
            ),
            "attention_items": [
                {
                    "id": "att-1",
                    "title": f"{unpublished_count} محصول در انتظار بررسی و انتشار",
                    "severity": "warning",
                },
                {
                    "id": "att-2",
                    "title": "موجودی ۲ قلم کالا در انبار تهران کمتر از آستانه است",
                    "severity": "info",
                },
            ],
            "recent_orders": [
                {
                    "order_code": "NB-1405-1042",
                    "customer": (
                        "سارا محمدی (نمونه)"
                        if (can_view_finance or request.user.role == User.Role.SUPPORT_AGENT)
                        else "مشتری (محرمانه)"
                    ),
                    "total_toman": 14800000 if can_view_finance else None,
                    "status": "در حال آماده‌سازی",
                },
                {
                    "order_code": "NB-1405-1041",
                    "customer": (
                        "امیرحسین رضایی (نمونه)"
                        if (can_view_finance or request.user.role == User.Role.SUPPORT_AGENT)
                        else "مشتری (محرمانه)"
                    ),
                    "total_toman": 6250000 if can_view_finance else None,
                    "status": "ارسال شده",
                },
                {
                    "order_code": "NB-1405-1040",
                    "customer": (
                        "مریم کریمی (نمونه)"
                        if (can_view_finance or request.user.role == User.Role.SUPPORT_AGENT)
                        else "مشتری (محرمانه)"
                    ),
                    "total_toman": 31900000 if can_view_finance else None,
                    "status": "تأیید پرداخت",
                },
            ],
            "suppliers": suppliers,
            "catalog_summary": {
                "total_products": total_products,
                "published_count": published_count,
            },
        }
    )


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def admin_product_hub(request):
    if not _has_role(request.user, CATALOG_READ_ROLES):
        return Response({"detail": "دسترسی مجاز نیست."}, status=status.HTTP_403_FORBIDDEN)

    can_view_costs = _has_role(request.user, COST_VIEW_ROLES)
    q = request.GET.get("q", "").strip()
    status_filter = request.GET.get("status", "").strip()

    qs = CanonicalProduct.objects.select_related("brand", "category").prefetch_related(
        "supplier_offers__supplier"
    )
    if q:
        qs = qs.filter(Q(title__icontains=q) | Q(model_code__icontains=q))
    if status_filter:
        qs = qs.filter(status=status_filter)

    products_data = []
    for p in qs:
        offers = [
            {
                "id": o.id,
                "supplier_name": o.supplier.name if can_view_costs else "تأمین‌کننده مجاز",
                "supplier_sku": o.supplier_sku if can_view_costs else None,
                "acquisition_cost_toman": o.acquisition_cost_toman if can_view_costs else None,
                "stock_estimate": o.stock_estimate,
                "delivery_days": o.delivery_days,
                "warranty_text": o.warranty_text,
                "freshness_status": o.freshness_status,
                "is_selected": o.is_selected,
            }
            for o in p.supplier_offers.all()
        ]
        proposed_price, rule_label = preview_product_price(p)
        products_data.append(
            {
                **_serialize_product_card(p),
                "status_label": p.get_status_display(),
                "base_cost_toman": p.base_cost_toman if can_view_costs else None,
                "proposed_selling_price_toman": proposed_price if can_view_costs else None,
                "profit_rule_label": rule_label if can_view_costs else None,
                "supplier_offers": offers,
            }
        )

    total = CanonicalProduct.objects.count()
    unpublished = CanonicalProduct.objects.exclude(
        status=CanonicalProduct.Status.PUBLISHED
    ).count()
    active_sources = Supplier.objects.filter(is_active=True).count()
    matches_count = sum(len(p["supplier_offers"]) for p in products_data)

    return Response(
        {
            "permissions": {
                "can_view_costs": can_view_costs,
                "can_publish": _has_role(request.user, CATALOG_PUBLISH_ROLES),
            },
            "counts": {
                "products": total,
                "matches": matches_count,
                "unpublished": unpublished,
                "active_sources": active_sources,
            },
            "products": products_data,
        }
    )


@api_view(["POST"])
@permission_classes([IsAuthenticated])
@transaction.atomic
def admin_product_publish(request, product_id: int):
    if not _has_role(request.user, CATALOG_PUBLISH_ROLES):
        return Response({"detail": "مجوز انتشار محصول را ندارید."}, status=status.HTTP_403_FORBIDDEN)
    product = get_object_or_404(CanonicalProduct, id=product_id)
    proposed_price = request.data.get("selling_price_toman", product.selling_price_toman)
    try:
        proposed_price = int(proposed_price)
    except (TypeError, ValueError):
        return Response(
            {"detail": "قیمت فروش نامعتبر است."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    if product.base_cost_toman <= 0:
        return Response(
            {"detail": "قیمت تمام‌شده معتبر برای انتشار ثبت نشده است."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    if product.supply_mode == CanonicalProduct.SupplyMode.SUPPLIER:
        cutoff = timezone.now() - timedelta(hours=24)
        if not product.supplier_offers.filter(
            freshness_status="fresh",
            observed_at__gte=cutoff,
        ).exists():
            return Response(
                {"detail": "پیشنهاد تازه از تأمین‌کننده برای انتشار این کالا وجود ندارد."},
                status=status.HTTP_400_BAD_REQUEST,
            )

    if proposed_price < product.base_cost_toman:
        return Response(
            {"detail": "قیمت فروش نمی‌تواند کمتر از قیمت تمام‌شده باشد."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    old_price = product.selling_price_toman
    preview_price, rule_label = preview_product_price(product)
    is_override = preview_price is None or proposed_price != preview_price
    product.selling_price_toman = proposed_price
    product.status = CanonicalProduct.Status.PUBLISHED
    product.save(update_fields=["selling_price_toman", "status", "updated_at"])
    if old_price != proposed_price:
        record_price_change(
            product=product,
            old_price_toman=old_price,
            new_price_toman=proposed_price,
            rule_name=rule_label,
            actor_phone=request.user.phone_number,
            is_manual_override=is_override,
        )
    return Response(
        {
            "id": product.id,
            "status": product.status,
            "selling_price_toman": product.selling_price_toman,
        }
    )
