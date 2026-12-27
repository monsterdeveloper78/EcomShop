# Clearly labeled development-only shipping methods.
# Replace with real carrier/address rate calculation in production.
DEV_SHIPPING_METHODS: dict[str, dict[str, int | str]] = {
    "standard": {
        "label_fa": "ارسال عادی (پیش‌فرض توسعه)",
        "fee_toman": 50000,
    },
    "express": {
        "label_fa": "ارسال پیشتاز (پیش‌فرض توسعه)",
        "fee_toman": 95000,
    },
}


def resolve_shipping_fee(method_code: str) -> int:
    method = DEV_SHIPPING_METHODS.get(method_code)
    if not method:
        raise ValueError("روش ارسال انتخاب‌شده معتبر نیست.")
    return int(method["fee_toman"])
