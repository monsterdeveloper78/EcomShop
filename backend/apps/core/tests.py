from decimal import Decimal
import pytest

from apps.core.models import ScheduledJob
from apps.core.money import (
    apply_gross_margin_target,
    apply_percentage_markup,
    rial_to_toman,
    toman_to_rial,
)


def test_toman_rial_conversions():
    assert toman_to_rial(1500) == 15000
    assert rial_to_toman(15000) == 1500
    with pytest.raises(ValueError):
        rial_to_toman(15005)


def test_markup_and_margin_arithmetic():
    assert apply_percentage_markup(1000000, Decimal("15")) == 1150000
    assert apply_gross_margin_target(800000, Decimal("20")) == 1000000


@pytest.mark.django_db
def test_scheduler_overlap_prevention():
    ScheduledJob.objects.create(code="supplier-sync", name_fa="همگام‌سازی تأمین‌کنندگان")
    assert ScheduledJob.acquire_lock("supplier-sync") is True
    # Overlapping execution is blocked
    assert ScheduledJob.acquire_lock("supplier-sync") is False
    ScheduledJob.release_lock("supplier-sync", "success")
    assert ScheduledJob.acquire_lock("supplier-sync") is True
