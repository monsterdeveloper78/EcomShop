from django.db import models


class Category(models.Model):
    name = models.CharField(max_length=120)
    slug = models.SlugField(max_length=120, unique=True, allow_unicode=True)
    display_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["display_order", "id"]

    def __str__(self) -> str:
        return self.name


class Brand(models.Model):
    name = models.CharField(max_length=120)
    slug = models.SlugField(max_length=120, unique=True, allow_unicode=True)

    def __str__(self) -> str:
        return self.name


class CanonicalProduct(models.Model):
    class SupplyMode(models.TextChoices):
        OWNED = "owned", "موجود در انبار"
        SUPPLIER = "supplier", "تأمین از تأمین‌کننده"
        HYBRID = "hybrid", "انبار + تأمین‌کننده"

    class Status(models.TextChoices):
        DRAFT = "draft", "پیش‌نویس"
        APPROVED = "approved", "تأیید شده"
        PUBLISHED = "published", "منتشر شده"
        SUSPENDED = "suspended", "معلق"
        ARCHIVED = "archived", "بایگانی"

    title = models.CharField(max_length=255)
    slug = models.SlugField(max_length=255, unique=True, allow_unicode=True)
    model_code = models.CharField(max_length=100, blank=True, default="")
    brand = models.ForeignKey(Brand, on_delete=models.PROTECT, related_name="products")
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name="products")
    supply_mode = models.CharField(
        max_length=20,
        choices=SupplyMode.choices,
        default=SupplyMode.OWNED,
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.DRAFT,
    )
    # Exact integer Toman
    base_cost_toman = models.BigIntegerField(default=0)
    selling_price_toman = models.BigIntegerField(default=0)
    owned_stock = models.PositiveIntegerField(default=0)
    warranty_summary = models.CharField(max_length=200, default="۱۸ ماه گارانتی شرکتی")
    shipping_summary = models.CharField(max_length=200, default="ارسال فوری از انبار تهران")
    color_name = models.CharField(max_length=80, default="مشکی")
    rating = models.DecimalField(max_digits=3, decimal_places=1, default=4.5)
    review_count = models.PositiveIntegerField(default=0)
    short_description = models.TextField(blank=True, default="")
    description = models.TextField(blank=True, default="")
    features_json = models.JSONField(default=list, blank=True)
    specs_json = models.JSONField(default=list, blank=True)
    image_url = models.CharField(max_length=500, blank=True, default="")
    is_featured = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-is_featured", "-updated_at"]

    def __str__(self) -> str:
        return self.title


class Supplier(models.Model):
    name = models.CharField(max_length=150)
    code = models.CharField(max_length=60, unique=True)
    source_type = models.CharField(max_length=60, default="authorized_feed")
    is_active = models.BooleanField(default=True)
    reliability_score = models.PositiveSmallIntegerField(default=95)
    sync_status = models.CharField(max_length=40, default="healthy")
    last_sync_at = models.DateTimeField(null=True, blank=True)

    def __str__(self) -> str:
        return self.name


class SupplierOffer(models.Model):
    product = models.ForeignKey(
        CanonicalProduct,
        on_delete=models.CASCADE,
        related_name="supplier_offers",
    )
    supplier = models.ForeignKey(
        Supplier,
        on_delete=models.CASCADE,
        related_name="offers",
    )
    supplier_sku = models.CharField(max_length=100)
    acquisition_cost_toman = models.BigIntegerField()
    stock_estimate = models.PositiveIntegerField(default=0)
    delivery_days = models.PositiveSmallIntegerField(default=2)
    warranty_text = models.CharField(max_length=200, default="گارانتی اصلی")
    freshness_status = models.CharField(max_length=30, default="fresh")
    observed_at = models.DateTimeField(auto_now=True)
    is_selected = models.BooleanField(default=False)

    class Meta:
        ordering = ["acquisition_cost_toman"]

    def __str__(self) -> str:
        return f"{self.supplier.name} - {self.product.title}"
