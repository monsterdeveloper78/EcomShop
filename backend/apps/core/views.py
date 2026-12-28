from django.db import connection
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.accounts.models import User
from apps.catalog.models import CanonicalProduct
from apps.orders.models import Order
from .admin_registry import ADMIN_REGISTRY
from .models import ScheduledJob


@api_view(["GET"])
def health_check(request):
    with connection.cursor() as cursor:
        cursor.execute("SELECT 1")
    return Response({"status": "ok", "service": "ecomshop-backend"})


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def admin_registry_list(request):
    items = []
    for entry in ADMIN_REGISTRY.values():
        if request.user.is_superuser or request.user.role in entry.allowed_roles:
            items.append(
                {
                    "key": entry.key,
                    "label_fa": entry.label_fa,
                    "list_fields": list(entry.list_fields),
                    "writable_fields": list(entry.writable_fields),
                }
            )
    if not items:
        return Response({"detail": "دسترسی مجاز نیست."}, status=status.HTTP_403_FORBIDDEN)
    return Response({"models": items})


@api_view(["GET", "POST"])
@permission_classes([IsAuthenticated])
def admin_registry_records(request, model_key: str):
    entry = ADMIN_REGISTRY.get(model_key)
    if not entry:
        return Response({"detail": "مدل در رجیستری یافت نشد."}, status=status.HTTP_404_NOT_FOUND)

    if not (request.user.is_superuser or request.user.role in entry.allowed_roles):
        return Response({"detail": "دسترسی مجاز نیست."}, status=status.HTTP_403_FORBIDDEN)

    if request.method == "GET":
        rows = list(entry.model.objects.values(*entry.list_fields)[:100])
        return Response({"model": entry.key, "records": rows})

    payload = {
        field: request.data[field]
        for field in entry.writable_fields
        if field in request.data
    }
    obj = entry.model.objects.create(**payload)
    return Response(
        {field: getattr(obj, field) for field in entry.list_fields},
        status=status.HTTP_201_CREATED,
    )


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def admin_reports_summary(request):
    if not (
        request.user.is_superuser
        or request.user.role
        in (User.Role.SUPERUSER, User.Role.STORE_MANAGER, User.Role.FINANCE_MANAGER)
    ):
        return Response({"detail": "دسترسی مجاز نیست."}, status=status.HTTP_403_FORBIDDEN)

    return Response(
        {
            "orders_total": Order.objects.count(),
            "products_published": CanonicalProduct.objects.filter(
                status=CanonicalProduct.Status.PUBLISHED
            ).count(),
            "products_draft": CanonicalProduct.objects.filter(
                status=CanonicalProduct.Status.DRAFT
            ).count(),
        }
    )


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def admin_jobs_list(request):
    if not (
        request.user.is_superuser
        or request.user.role in (User.Role.SUPERUSER, User.Role.STORE_MANAGER)
    ):
        return Response({"detail": "دسترسی مجاز نیست."}, status=status.HTTP_403_FORBIDDEN)

    jobs = [
        {
            "code": j.code,
            "name_fa": j.name_fa,
            "interval_minutes": j.interval_minutes,
            "is_enabled": j.is_enabled,
            "is_running": j.is_running,
            "last_status": j.last_status,
        }
        for j in ScheduledJob.objects.all()
    ]
    return Response({"jobs": jobs})
