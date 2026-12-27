from django.db import models

from apps.catalog.models import CanonicalProduct


class Warehouse(models.Model):
    name = models.CharField(max_length=120)
    code = models.CharField(max_length=40, unique=True)
    is_active = models.BooleanField(default=True)

    def __str__(self) -> str:
        return self.name


class StockLevel(models.Model):
    warehouse = models.ForeignKey(Warehouse, on_delete=models.CASCADE, related_name="stock_levels")
    product = models.ForeignKey(CanonicalProduct, on_delete=models.CASCADE, related_name="stock_levels")
    owned_qty = models.PositiveIntegerField(default=0)
    reserved_qty = models.PositiveIntegerField(default=0)
    damaged_qty = models.PositiveIntegerField(default=0)
    low_stock_threshold = models.PositiveIntegerField(default=3)

    class Meta:
        unique_together = ("warehouse", "product")

    @property
    def available_qty(self) -> int:
        return max(0, self.owned_qty - self.reserved_qty - self.damaged_qty)


class InventoryMovement(models.Model):
    stock_level = models.ForeignKey(StockLevel, on_delete=models.CASCADE, related_name="movements")
    delta_qty = models.IntegerField()
    reason = models.CharField(max_length=120)
    reference_code = models.CharField(max_length=80, blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)


class StockReservation(models.Model):
    stock_level = models.ForeignKey(StockLevel, on_delete=models.CASCADE, related_name="reservations")
    quantity = models.PositiveIntegerField()
    reference_code = models.CharField(max_length=80, db_index=True)
    expires_at = models.DateTimeField()
    is_released = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
