from django.db import models


class Account(models.Model):
    class AccountType(models.TextChoices):
        ASSET = "asset", "دارایی"
        LIABILITY = "liability", "بدهی"
        EQUITY = "equity", "سرمایه"
        REVENUE = "revenue", "درآمد"
        EXPENSE = "expense", "هزینه"

    code = models.CharField(max_length=20, unique=True)
    name = models.CharField(max_length=120)
    account_type = models.CharField(max_length=20, choices=AccountType.choices)

    def __str__(self) -> str:
        return f"{self.code} - {self.name}"


class JournalEntry(models.Model):
    reference_code = models.CharField(max_length=80, unique=True)
    description = models.CharField(max_length=255)
    is_finalized = models.BooleanField(default=True)
    reversed_entry = models.ForeignKey(
        "self",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="reversals",
    )
    created_at = models.DateTimeField(auto_now_add=True)


class JournalLine(models.Model):
    entry = models.ForeignKey(JournalEntry, on_delete=models.CASCADE, related_name="lines")
    account = models.ForeignKey(Account, on_delete=models.PROTECT, related_name="lines")
    debit_toman = models.BigIntegerField(default=0)
    credit_toman = models.BigIntegerField(default=0)
