import secrets
from datetime import timedelta

from django.conf import settings
from django.contrib.auth import authenticate, login, logout
from django.core.cache import cache
from django.db import transaction
from django.utils import timezone
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from .models import CustomerAddress, OTPChallenge, User, normalize_iran_phone
from .sms import get_sms_provider


@api_view(["POST"])
@transaction.atomic
def otp_request(request):
    raw_phone = request.data.get("phone_number", "")
    try:
        phone = normalize_iran_phone(raw_phone)
    except ValueError as exc:
        return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)

    # Configurable throttle: max N challenges in window
    window_minutes = getattr(settings, "OTP_WINDOW_MINUTES", 5)
    max_requests = getattr(settings, "OTP_MAX_REQUESTS_PER_WINDOW", 3)
    recent_count = OTPChallenge.objects.filter(
        phone_number=phone,
        created_at__gte=timezone.now() - timedelta(minutes=window_minutes),
    ).count()
    if recent_count >= max_requests:
        return Response(
            {"detail": "تعداد درخواست‌ها بیش از حد مجاز است. لطفاً چند دقیقه صبر کنید."},
            status=status.HTTP_429_TOO_MANY_REQUESTS,
        )

    # Invalidate any prior unused OTPs so older codes cannot be reused
    OTPChallenge.objects.filter(phone_number=phone, is_used=False).update(is_used=True)

    code = f"{secrets.randbelow(900000) + 100000}"
    OTPChallenge.objects.create(
        phone_number=phone,
        code_hash=OTPChallenge.hash_code(phone, code),
        expires_at=timezone.now() + timedelta(minutes=3),
    )

    provider = get_sms_provider()
    result = provider.send_otp(phone, code)

    return Response(
        {
            "detail": "درخواست کد تأیید ثبت شد.",
            "provider": result.provider,
        },
        status=status.HTTP_200_OK,
    )


@api_view(["POST"])
@transaction.atomic
def otp_verify(request):
    raw_phone = request.data.get("phone_number", "")
    code = str(request.data.get("code", "")).strip()
    try:
        phone = normalize_iran_phone(raw_phone)
    except ValueError as exc:
        return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)

    challenge = (
        OTPChallenge.objects.select_for_update()
        .filter(phone_number=phone, is_used=False)
        .order_by("-created_at")
        .first()
    )
    if not challenge:
        return Response(
            {"detail": "کد تأیید نامعتبر یا منقضی شده است."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    if challenge.is_expired():
        return Response(
            {"detail": "کد تأیید منقضی شده است."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    if challenge.attempts >= challenge.max_attempts:
        return Response(
            {"detail": "تعداد تلاش‌های ناموفق بیش از حد مجاز است."},
            status=status.HTTP_429_TOO_MANY_REQUESTS,
        )

    expected_hash = OTPChallenge.hash_code(phone, code)
    if not secrets.compare_digest(challenge.code_hash, expected_hash):
        challenge.attempts += 1
        challenge.save(update_fields=["attempts"])
        return Response(
            {"detail": "کد تأیید نادرست است."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    challenge.is_used = True
    challenge.save(update_fields=["is_used"])

    user, _ = User.objects.get_or_create(
        phone_number=phone,
        defaults={"is_phone_verified": True},
    )
    if not user.is_active:
        return Response(
            {"detail": "ورود امکان‌پذیر نیست."},
            status=status.HTTP_403_FORBIDDEN,
        )
    if not user.is_phone_verified:
        user.is_phone_verified = True
        user.save(update_fields=["is_phone_verified"])

    login(request, user)
    return Response(
        {
            "id": user.id,
            "phone_number": user.phone_number,
            "full_name": user.full_name,
            "role": user.role,
        }
    )


@api_view(["POST"])
def password_login(request):
    raw_phone = request.data.get("phone_number", "")
    password = request.data.get("password", "")
    try:
        phone = normalize_iran_phone(raw_phone)
    except ValueError:
        return Response(
            {"detail": "شماره موبایل یا رمز عبور نادرست است."},
            status=status.HTTP_401_UNAUTHORIZED,
        )

    cache_key = f"pwd_login_attempts:{phone}"
    max_attempts = getattr(settings, "PASSWORD_LOGIN_MAX_ATTEMPTS", 5)
    window_seconds = getattr(settings, "PASSWORD_LOGIN_WINDOW_MINUTES", 10) * 60
    attempts = cache.get(cache_key, 0)
    if attempts >= max_attempts:
        return Response(
            {"detail": "تعداد تلاش‌های ناموفق بیش از حد مجاز است. لطفاً بعداً تلاش کنید."},
            status=status.HTTP_429_TOO_MANY_REQUESTS,
        )

    user = authenticate(request, username=phone, password=password)
    if user is None:
        if cache.add(cache_key, 1, timeout=window_seconds) is False:
            cache.incr(cache_key)
        return Response(
            {"detail": "شماره موبایل یا رمز عبور نادرست است."},
            status=status.HTTP_401_UNAUTHORIZED,
        )

    cache.delete(cache_key)
    login(request, user)
    return Response(
        {
            "id": user.id,
            "phone_number": user.phone_number,
            "full_name": user.full_name,
            "role": user.role,
        }
    )


@api_view(["POST"])
def logout_view(request):
    logout(request)
    return Response({"detail": "خروج با موفقیت انجام شد."})


@api_view(["GET", "PATCH"])
@permission_classes([IsAuthenticated])
def me_view(request):
    user: User = request.user
    if request.method == "PATCH":
        full_name = str(request.data.get("full_name", user.full_name)).strip()[:150]
        user.full_name = full_name
        user.save(update_fields=["full_name"])

    return Response(
        {
            "id": user.id,
            "phone_number": user.phone_number,
            "full_name": user.full_name,
            "role": user.role,
            "is_phone_verified": user.is_phone_verified,
        }
    )


@api_view(["GET", "POST"])
@permission_classes([IsAuthenticated])
def addresses_view(request):
    if request.method == "GET":
        items = [
            {
                "id": a.id,
                "title": a.title,
                "recipient_name": a.recipient_name,
                "province": a.province,
                "city": a.city,
                "postal_address": a.postal_address,
                "postal_code": a.postal_code,
                "is_default": a.is_default,
            }
            for a in CustomerAddress.objects.filter(user=request.user)
        ]
        return Response({"addresses": items})

    addr = CustomerAddress.objects.create(
        user=request.user,
        title=str(request.data.get("title", "منزل"))[:80],
        recipient_name=str(request.data.get("recipient_name", ""))[:150],
        province=str(request.data.get("province", ""))[:80],
        city=str(request.data.get("city", ""))[:80],
        postal_address=str(request.data.get("postal_address", "")),
        postal_code=str(request.data.get("postal_code", ""))[:20],
        is_default=bool(request.data.get("is_default", False)),
    )
    return Response({"id": addr.id, "title": addr.title}, status=status.HTTP_201_CREATED)
