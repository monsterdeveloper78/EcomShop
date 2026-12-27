from decimal import Decimal, ROUND_HALF_UP


def toman_to_rial(toman: int) -> int:
    """Convert exact integer Toman to Rial (1 Toman = 10 Rial)."""
    if not isinstance(toman, int) or isinstance(toman, bool):
        raise TypeError("toman must be an integer")
    return toman * 10


def rial_to_toman(rial: int) -> int:
    """Convert exact integer Rial to Toman (divisible by 10)."""
    if not isinstance(rial, int) or isinstance(rial, bool):
        raise TypeError("rial must be an integer")
    if rial % 10 != 0:
        raise ValueError("rial amount must be a multiple of 10 for exact Toman conversion")
    return rial // 10


def apply_percentage_markup(cost_toman: int, markup_percent: Decimal) -> int:
    """Compute selling price in integer Toman using exact Decimal arithmetic."""
    if cost_toman < 0:
        raise ValueError("cost_toman cannot be negative")
    multiplier = Decimal("1") + (markup_percent / Decimal("100"))
    result = (Decimal(cost_toman) * multiplier).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
    return int(result)


def apply_gross_margin_target(cost_toman: int, margin_percent: Decimal) -> int:
    """Compute selling price for a target gross margin: price = cost / (1 - margin)."""
    if cost_toman < 0:
        raise ValueError("cost_toman cannot be negative")
    if margin_percent >= Decimal("100") or margin_percent < Decimal("0"):
        raise ValueError("margin_percent must be in [0, 100)")
    divisor = Decimal("1") - (margin_percent / Decimal("100"))
    result = (Decimal(cost_toman) / divisor).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
    return int(result)
