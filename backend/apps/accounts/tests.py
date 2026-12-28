from datetime import timedelta
import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import CustomerAddress, OTPChallenge, User


@pytest.mark.django_db
def test_otp_verify_single_use_and_attempt_limit():
    client = APIClient()
    phone = "09123456789"
    code = "654321"
    OTPChallenge.objects.create(
        phone_number=phone,
        code_hash=OTPChallenge.hash_code(phone, code),
        expires_at=timezone.now() + timedelta(minutes=3),
    )

    # Wrong code increments attempts
    bad = client.post("/api/auth/otp/verify/", {"phone_number": phone, "code": "000000"}, format="json")
    assert bad.status_code == 400

    # Correct code logs in and marks challenge used
    ok = client.post("/api/auth/otp/verify/", {"phone_number": phone, "code": code}, format="json")
    assert ok.status_code == 200
    assert ok.json()["phone_number"] == phone

    # Replay of same code fails
    replay = client.post("/api/auth/otp/verify/", {"phone_number": phone, "code": code}, format="json")
    assert replay.status_code == 400


@pytest.mark.django_db
def test_new_otp_invalidates_older_unused_otp():
    client = APIClient()
    phone = "09123456780"
    old_code = "111111"
    OTPChallenge.objects.create(
        phone_number=phone,
        code_hash=OTPChallenge.hash_code(phone, old_code),
        expires_at=timezone.now() + timedelta(minutes=3),
    )
    req = client.post("/api/auth/otp/request/", {"phone_number": phone}, format="json")
    assert req.status_code == 200

    # Old code must now be invalidated
    old_try = client.post("/api/auth/otp/verify/", {"phone_number": phone, "code": old_code}, format="json")
    assert old_try.status_code == 400


@pytest.mark.django_db
def test_password_login_throttling(settings):
    settings.PASSWORD_LOGIN_MAX_ATTEMPTS = 2
    User.objects.create_user("09123456781", password="CorrectPassword123!")
    client = APIClient()

    r1 = client.post("/api/auth/login/", {"phone_number": "09123456781", "password": "wrong"}, format="json")
    assert r1.status_code == 401
    r2 = client.post("/api/auth/login/", {"phone_number": "09123456781", "password": "wrong"}, format="json")
    assert r2.status_code == 401
    r3 = client.post("/api/auth/login/", {"phone_number": "09123456781", "password": "CorrectPassword123!"}, format="json")
    assert r3.status_code == 429


@pytest.mark.django_db
def test_cross_user_address_isolation():
    u1 = User.objects.create_user("09120000001", password="StrongPass123!")
    u2 = User.objects.create_user("09120000002", password="StrongPass123!")
    CustomerAddress.objects.create(
        user=u1,
        title="انبار ۱",
        recipient_name="کاربر اول",
        province="تهران",
        city="تهران",
        postal_address="خیابان ولیعصر",
        postal_code="1234567890",
    )

    client = APIClient()
    client.force_authenticate(user=u2)
    res = client.get("/api/auth/addresses/")
    assert res.status_code == 200
    assert res.json()["addresses"] == []
