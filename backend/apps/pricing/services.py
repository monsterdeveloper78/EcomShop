from decimal import Decimal
from apps.catalog.models import CanonicalProduct, Supplier
from apps.core.money import apply_gross_margin_target, apply_percentage_markup
from .models import PriceHistory, PricingRule


def select_pricing_rule(
    product: CanonicalProduct,
    supplier: Supplier | None = None,
) -> PricingRule | None:
    """Deterministic precedence: PRODUCT > SUPPLIER > CATEGORY > GLOBAL."""
    qs = PricingRule.objects.filter(is_active=True)
    rule = qs.filter(scope=PricingRule.Scope.PRODUCT, product=product).first()
    if rule:
        return rule
    if supplier:
        rule = qs.filter(scope=PricingRule.Scope.SUPPLIER, supplier=supplier).first()
        if rule:
            return rule
    rule = qs.filter(scope=PricingRule.Scope.CATEGORY, category=product.category).first()
    if rule:
        return rule
    return qs.filter(scope=PricingRule.Scope.GLOBAL).first()


def preview_product_price(product: CanonicalProduct) -> tuple[int | None, str]:
    selected_offer = product.supplier_offers.filter(is_selected=True).first()
    rule = select_pricing_rule(
        product,
        supplier=selected_offer.supplier if selected_offer else None,
    )
    if not rule:
        return None, "بدون قانون قیمت‌گذاری فعال"
    return evaluate_pricing_rule(product.base_cost_toman, rule), rule.name


def record_price_change(
    *,
    product: CanonicalProduct,
    old_price_toman: int,
    new_price_toman: int,
    rule_name: str,
    actor_phone: str,
    is_manual_override: bool = False,
    reason: str = "انتشار محصول",
) -> PriceHistory:
    return PriceHistory.objects.create(
        product=product,
        old_price_toman=old_price_toman,
        new_price_toman=new_price_toman,
        rule_name=rule_name,
        is_manual_override=is_manual_override,
        actor_phone=actor_phone,
        reason=reason,
    )


def evaluate_pricing_rule(cost_toman: int, rule: PricingRule) -> int:
    if cost_toman < 0:
        raise ValueError("cost_toman cannot be negative")

    if rule.rule_type == PricingRule.RuleType.FIXED_MARKUP:
        price = cost_toman + rule.fixed_amount_toman
    elif rule.rule_type == PricingRule.RuleType.PERCENT_MARKUP:
        price = apply_percentage_markup(cost_toman, rule.percent_value)
    elif rule.rule_type == PricingRule.RuleType.TARGET_MARGIN:
        price = apply_gross_margin_target(cost_toman, rule.percent_value)
    elif rule.rule_type == PricingRule.RuleType.COMBINED:
        price = apply_percentage_markup(cost_toman, rule.percent_value) + rule.fixed_amount_toman
    else:
        raise ValueError("نوع قانون قیمت‌گذاری نامعتبر است.")

    floor = cost_toman + rule.min_profit_toman
    return max(price, floor)
