from django.db import models

from apps.catalog.models import CanonicalProduct, Category, Supplier


class PricingRule(models.Model):
    class Scope(models.TextChoices):
        GLOBAL = "global", "سراسری"
        CATEGORY = "category", "دسته‌بندی"
        SUPPLIER = "supplier", "تأمین‌کننده"
        PRODUCT = "product", "محصول"

    class RuleType(models.TextChoices):
        FIXED_MARKUP = "fixed_markup", "سود ثابت"
        PERCENT_MARKUP = "percent_markup", "درصد روی قیمت تمام‌شده"
        TARGET_MARGIN = "target_margin", "حاشیه سود هدف"
        COMBINED = "combined", "ترکیبی (درصد + ثابت)"

    name = models.CharField(max_length=120)
    scope = models.CharField(max_length=20, choices=Scope.choices, default=Scope.GLOBAL)
    category = models.ForeignKey(Category, null=True, blank=True, on_delete=models.CASCADE)
    supplier = models.ForeignKey(Supplier, null=True, blank=True, on_delete=models.CASCADE)
    product = models.ForeignKey(CanonicalProduct, null=True, blank=True, on_delete=models.CASCADE)
    rule_type = models.CharField(max_length=20, choices=RuleType.choices, default=RuleType.PERCENT_MARKUP)
    fixed_amount_toman = models.BigIntegerField(default=0)
    percent_value = models.DecimalField(max_digits=6, decimal_places=2, default=0)
    min_profit_toman = models.BigIntegerField(default=0)
    priority = models.PositiveIntegerField(default=100)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["priority", "id"]


class PriceHistory(models.Model):
    product = models.ForeignKey(CanonicalProduct, on_delete=models.CASCADE, related_name="price_history")
    old_price_toman = models.BigIntegerField()
    new_price_toman = models.BigIntegerField()
    rule_name = models.CharField(max_length=120, blank=True, default="")
    is_manual_override = models.BooleanField(default=False)
    actor_phone = models.CharField(max_length=20, blank=True, default="system")
    reason = models.CharField(max_length=255, blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)
