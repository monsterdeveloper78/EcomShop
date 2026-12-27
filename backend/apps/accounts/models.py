import hashlib
import hmac
import re
from django.conf import settings
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.db import models
from django.utils import timezone


def normalize_iran_phone(phone: str) -> str:
    digits = re.sub(r"\D", "", phone or "")
    if digits.startswith("98") and len(digits) == 12:
        digits = "0" + digits[2:]
    if not re.match(r"^09\d{9}$", digits):
        raise ValueError("شماره موبایل باید با 09 شروع شود و ۱۱ رقم باشد.")
    return digits


class UserManager(BaseUserManager):
    def create_user(self, phone_number: str, password: str | None = None, **extra_fields):
        normalized = normalize_iran_phone(phone_number)
        user = self.model(phone_number=normalized, **extra_fields)
        if password:
            user.set_password(password)
        else:
            user.set_unusable_password()
        user.save(using=self._db)
        return user

    def create_superuser(self, phone_number: str, password: str, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("is_phone_verified", True)
        extra_fields.setdefault("role", User.Role.SUPERUSER)
        return self.create_user(phone_number, password, **extra_fields)


class User(AbstractBaseUser, PermissionsMixin):
    class Role(models.TextChoices):
        SUPERUSER = "superuser", "مدیر کل"
        STORE_MANAGER = "store_manager", "مدیر فروشگاه"
        FINANCE_MANAGER = "finance_manager", "مدیر مالی"
        WAREHOUSE_MANAGER = "warehouse_manager", "مدیر انبار"
        CONTENT_MANAGER = "content_manager", "مدیر محتوا"
        SUPPORT_AGENT = "support_agent", "کارشناس پشتیبانی"
        CUSTOMER = "customer", "مشتری"

    phone_number = models.CharField(max_length=15, unique=True)
    full_name = models.CharField(max_length=150, blank=True, default="")
    role = models.CharField(max_length=30, choices=Role.choices, default=Role.CUSTOMER)
    is_phone_verified = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    date_joined = models.DateTimeField(default=timezone.now)

    USERNAME_FIELD = "phone_number"
    REQUIRED_FIELDS = []

    objects = UserManager()

    def __str__(self) -> str:
        return self.phone_number


class OTPChallenge(models.Model):
    phone_number = models.CharField(max_length=15, db_index=True)
    code_hash = models.CharField(max_length=64)
    purpose = models.CharField(max_length=30, default="login")
    expires_at = models.DateTimeField()
    attempts = models.PositiveSmallIntegerField(default=0)
    max_attempts = models.PositiveSmallIntegerField(default=5)
    is_used = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    @staticmethod
    def hash_code(phone_number: str, code: str) -> str:
        return hmac.new(
            settings.SECRET_KEY.encode("utf-8"),
            f"{phone_number}:{code}".encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()

    def is_expired(self) -> bool:
        return timezone.now() > self.expires_at


class CustomerAddress(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="addresses")
    title = models.CharField(max_length=80, default="منزل")
    recipient_name = models.CharField(max_length=150)
    province = models.CharField(max_length=80)
    city = models.CharField(max_length=80)
    postal_address = models.TextField()
    postal_code = models.CharField(max_length=20)
    is_default = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-is_default", "-created_at"]
