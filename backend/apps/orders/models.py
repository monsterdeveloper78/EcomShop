from django.db import models

from apps.accounts.models import User
from apps.catalog.models import CanonicalProduct


class Order(models.Model):
    class Status(models.TextChoices):
        PENDING_PAYMENT = "pending_payment", "در انتظار پرداخت"
        PAID = "paid", "پرداخت شده"
        PREPARING = "preparing", "در حال آماده‌سازی"
        SHIPPED = "shipped", "ارسال شده"
        DELIVERED = "delivered", "تحویل شده"
        CANCELLED = "cancelled", "لغو شده"
        REFUNDED = "refunded", "مرجوع و مسترد شده"

    ALLOWED_TRANSITIONS = {
        Status.PENDING_PAYMENT: {Status.PAID, Status.CANCELLED},
        Status.PAID: {Status.PREPARING, Status.CANCELLED, Status.REFUNDED},
        Status.PREPARING: {Status.SHIPPED, Status.CANCELLED},
        Status.SHIPPED: {Status.DELIVERED, Status.REFUNDED},
        Status.DELIVERED: {Status.REFUNDED},
        Status.CANCELLED: set(),
        Status.REFUNDED: set(),
    }

    order_code = models.CharField(max_length=40, unique=True)
    checkout_idempotency_key = models.CharField(max_length=100, null=True, blank=True)
    checkout_request_hash = models.CharField(max_length=64, blank=True, default="")
    user = models.ForeignKey(User, on_delete=models.PROTECT, related_name="orders")
    status = models.CharField(max_length=30, choices=Status.choices, default=Status.PENDING_PAYMENT)
    total_toman = models.BigIntegerField(default=0)
    shipping_toman = models.BigIntegerField(default=0)
    price_lock_expires_at = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)

    def transition_to(self, new_status: str) -> None:
        if new_status not in self.ALLOWED_TRANSITIONS.get(self.status, set()):
            raise ValueError(f"تغییر وضعیت از {self.status} به {new_status} مجاز نیست.")
        self.status = new_status
        self.save(update_fields=["status"])


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey(CanonicalProduct, on_delete=models.PROTECT)
    quantity = models.PositiveIntegerField()
    unit_price_toman = models.BigIntegerField()
    unit_cost_toman = models.BigIntegerField()


class PaymentTransaction(models.Model):
    class Status(models.TextChoices):
        INITIATED = "initiated", "ایجاد شده"
        VERIFIED = "verified", "تأیید شده"
        FAILED = "failed", "ناموفق"
        UNCERTAIN = "uncertain", "نامشخص"

    order = models.ForeignKey(Order, on_delete=models.PROTECT, related_name="payments")
    idempotency_key = models.CharField(max_length=100, unique=True)
    amount_toman = models.BigIntegerField()
    provider = models.CharField(max_length=50, default="null_dev")
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.INITIATED)
    created_at = models.DateTimeField(auto_now_add=True)


class Cart(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="cart")
    updated_at = models.DateTimeField(auto_now=True)


class CartItem(models.Model):
    cart = models.ForeignKey(Cart, on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey(CanonicalProduct, on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField(default=1)

    class Meta:
        unique_together = ("cart", "product")


class CheckoutQuote(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="checkout_quotes")
    shipping_method = models.CharField(max_length=40, default="standard")
    shipping_toman = models.BigIntegerField()
    total_toman = models.BigIntegerField()
    items_snapshot = models.JSONField(default=list)
    expires_at = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)
